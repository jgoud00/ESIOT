"""The plant as an exported OpenModelica unit (FMU), advanced from Python one 200 us step at a time. SIMULATION ONLY.

    python sim/fmu_runner.py build    export both units and both stand-alone references -> plant/build/ (needs OpenModelica)

Everything else runs in the separate environment: .venv-fmu/Scripts/python sim/fmu_check.py
The FMU owns all physical states. Python sets the inputs, advances once, then reads the result.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "plant/build"
STEP = 2e-4  # s
SOURCES = ("SwitchedLoad.mo", "PumpGuardian.mo", "Native.mo", "export.mos")


def omc_home():
    """OPENMODELICAHOME, or the newest installation in the usual places."""
    found = [Path(os.environ["OPENMODELICAHOME"])] if os.environ.get("OPENMODELICAHOME") else []
    for base in (Path("D:/"), Path("C:/"), Path("C:/Program Files")):
        found += sorted(base.glob("OpenModelica*"), reverse=True)
    for p in found:
        if (p / "bin/omc.exe").exists():
            return p
    raise FileNotFoundError("OpenModelica was not found. Set OPENMODELICAHOME to its folder")


def build():
    """Compile in a temporary folder without spaces, then copy the results into the project."""
    home = omc_home()
    env = os.environ | {"OPENMODELICAHOME": str(home), "PATH": f"{home / 'bin'};{os.environ['PATH']}"}  # this process only
    BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="pg_", ignore_cleanup_errors=True) as tmp:
        for f in SOURCES:
            shutil.copy(ROOT / "plant" / f, tmp)
        r = subprocess.run([str(home / "bin/omc.exe"), "export.mos"], cwd=tmp, env=env, capture_output=True, text=True, timeout=1800)
        (BUILD / "build.log").write_text(r.stdout + r.stderr, encoding="utf8")
        wanted = ["SwitchedLoad.fmu", "PumpGuardian.fmu", "Native.Load.exe", "Native.Pump.exe"]
        missing = [f for f in wanted if not (Path(tmp) / f).exists()]
        print(r.stdout[-6000:], r.stderr[-2000:])
        if missing:
            raise RuntimeError(f"not built: {missing}. See {BUILD / 'build.log'}")
        for f in Path(tmp).iterdir():
            if f.name in wanted or f.name.startswith("Native.") and f.suffix in (".xml", ".json", ".bin"):  # the references need all their side files
                shutil.copy(f, BUILD)


def native(name, seconds, step=STEP, **parameters):
    """Run a stand-alone reference and return its table, sampled every step."""
    import pandas as pd
    home = omc_home()
    # Every copy would reserve memory for 20 threads it does not need
    env = os.environ | {"PATH": f"{home / 'bin'};{os.environ['PATH']}", "OPENBLAS_NUM_THREADS": "1"}
    with tempfile.TemporaryDirectory(prefix="pg_", ignore_cleanup_errors=True) as tmp:
        for f in BUILD.glob(f"{name}*"):
            shutil.copy(f, tmp)
        # This version does not take the end time and step on the command line, so set them in its start file
        settings = Path(tmp, f"{name}_init.xml")
        text = settings.read_text(encoding="utf8")
        for key, value in (("stopTime", seconds), ("stepSize", step)):
            text, found = re.subn(rf'(<DefaultExperiment[^>]*\b{key}\s*=\s*")[^"]*', rf"\g<1>{value!r}", text, count=1)
            if not found:
                raise RuntimeError(f"{key} not found in {settings.name}")
        settings.write_text(text, encoding="utf8")
        cmd = [f"{tmp}/{name}.exe", f"-r={tmp}/out.csv", "-noEventEmit"]
        cmd += ["-override=" + ",".join(f"{k}={v!r}" for k, v in parameters.items())] if parameters else []
        r = subprocess.run(cmd, cwd=tmp, env=env, capture_output=True, text=True, timeout=1200)
        if r.returncode or not Path(tmp, "out.csv").exists():
            raise RuntimeError(f"{name} failed: {(r.stdout + r.stderr)[-1500:]}")
        return pd.read_csv(Path(tmp, "out.csv"))


def matching_memory():
    """FMPy hands the unit memory functions of msvcrt, but OpenModelica 1.27 builds with ucrtbase. Mixing them corrupts memory on release."""
    import ctypes
    from fmpy import fmi2
    c = ctypes.CDLL("ucrtbase")
    c.calloc.argtypes, c.calloc.restype = [ctypes.c_size_t, ctypes.c_size_t], ctypes.c_void_p
    c.free.argtypes, c.free.restype = [ctypes.c_void_p], None
    f = fmi2.fmi2CallbackFunctions()
    f.logger, f.componentEnvironment = fmi2.defaultCallbacks.logger, None
    f.allocateMemory, f.freeMemory = fmi2.fmi2CallbackAllocateMemoryTYPE(c.calloc), fmi2.fmi2CallbackFreeMemoryTYPE(c.free)
    return f


class Fmu:
    """One running unit. Unknown names, wrong types and failed steps raise an error.

    The unit notices a contact breaking only at the end of a step, so `parts` splits each 200 us step into smaller ones.
    """

    def __init__(self, name, parts=1, **parameters):
        self.parts = parts
        from fmpy import extract, read_model_description
        from fmpy.fmi2 import FMU2Slave
        callbacks = matching_memory()
        path = BUILD / f"{name}.fmu"
        self.about = read_model_description(str(path))
        if self.about.coSimulation is None:
            raise ValueError(f"{path.name} cannot run on its own solver (no Co-Simulation)")
        self.folder = extract(str(path))
        self.vars = {v.name: v for v in self.about.modelVariables}
        self.unit = FMU2Slave(guid=self.about.guid, unzipDirectory=self.folder, modelIdentifier=self.about.coSimulation.modelIdentifier)
        self.unit.instantiate(callbacks=callbacks)
        self.tick, self.alive = 0, True
        self.unit.setupExperiment(startTime=0., tolerance=1e-6)
        self.set("parameter", **parameters)
        self.unit.enterInitializationMode()
        self.unit.exitInitializationMode()

    def set(self, kind="input", **values):
        for k, v in values.items():
            if k not in self.vars or self.vars[k].causality != kind:
                raise KeyError(f"{k} is not a {kind} of {self.about.modelName}")
            if self.vars[k].type == "Boolean":
                if not isinstance(v, (bool, np.bool_)):
                    raise TypeError(f"{k} must be true or false")
                self.unit.setBoolean([self.vars[k].valueReference], [bool(v)])
            else:
                if isinstance(v, (bool, np.bool_)) or not np.isfinite(v):
                    raise ValueError(f"{k} must be a finite number")
                self.unit.setReal([self.vars[k].valueReference], [float(v)])

    def reader(self, names):
        """A fast function that reads these real outputs."""
        refs = [self.vars[n].valueReference for n in names]
        return lambda: self.unit.getReal(refs)

    def flag(self, name):
        return bool(self.unit.getBoolean([self.vars[name].valueReference])[0])

    def step(self):
        """Advance 200 us. Time is counted in whole steps, so it cannot drift."""
        h = STEP / self.parts
        for k in range(self.tick * self.parts, (self.tick + 1) * self.parts):
            self.unit.doStep(currentCommunicationPoint=k * h, communicationStepSize=h)
        self.tick += 1

    def close(self):
        if self.alive:
            self.alive = False
            try:
                self.unit.terminate()
            finally:
                self.unit.freeInstance()
                shutil.rmtree(self.folder, ignore_errors=True)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def solver(name):
    """The solver settings stored inside the unit."""
    import zipfile
    with zipfile.ZipFile(BUILD / f"{name}.fmu") as z:
        flags = [n for n in z.namelist() if n.endswith("_flags.json")]
        return json.loads(z.read(flags[0])) if flags else {}


if __name__ == "__main__":
    if sys.argv[1:] != ["build"]:
        sys.exit(__doc__)
    build()
