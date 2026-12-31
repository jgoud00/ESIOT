"""The exported unit. Run in its own environment: .venv-fmu/Scripts/python -m pytest tests/test_fmu.py"""
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("fmpy")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sim"))
import fmu_check  # noqa: E402
import fmu_runner  # noqa: E402
import plant  # noqa: E402
from fmu_runner import BUILD, Fmu  # noqa: E402

pytestmark = pytest.mark.skipif(not (BUILD / "PumpGuardian.fmu").exists(), reason="build it first: python sim/fmu_runner.py build")


def test_it_is_a_windows_co_simulation_unit_with_units_and_cvode():
    import zipfile
    for name in ("SwitchedLoad", "PumpGuardian"):
        with Fmu(name) as u:
            assert u.about.fmiVersion == "2.0" and u.about.modelExchange is None and u.about.coSimulation is not None
            assert all(v.unit for v in u.about.modelVariables if v.causality in ("input", "output") and v.type == "Real")
        assert f"binaries/win64/{name}.dll" in zipfile.ZipFile(BUILD / f"{name}.fmu").namelist()
        assert fmu_runner.solver(name) == {"s": "cvode"}


def test_default_values_match_the_python_plant():
    row = plant.prepare([plant.nominal()]).iloc[0]
    with Fmu("PumpGuardian") as u:
        for k in fmu_check.SAME:
            assert float(u.vars[k].start) == pytest.approx(row[k], rel=1e-12), k
    text = (fmu_runner.ROOT / "plant/PumpGuardian.mo").read_text(encoding="utf8")
    for name, values in (("FLOWS", plant.FLOWS), ("HEADS", plant.HEADS), ("SHAFTS", plant.SHAFTS), ("NPSHR", plant.NPSHR)):
        listed = text.split(f"{name}[8] = {{")[1].split("}")[0]
        assert np.allclose([float(x) for x in listed.split(",")], values), name


def test_wrong_input_is_refused():
    with Fmu("PumpGuardian") as u:
        for values, error in (({"voltage": 1.}, KeyError), ({"r1": 1.}, KeyError), ({"energise": 1}, TypeError), ({"v_supply": np.nan}, ValueError), ({"v_supply": True}, ValueError)):
            with pytest.raises(error):
                u.set(**values)
    with pytest.raises(KeyError):
        Fmu("PumpGuardian", resistance=1.)


def test_a_wrong_unit_is_reported():
    with Fmu("PumpGuardian") as u:
        assert fmu_check.wrong_units(u.about) == []
        assert fmu_check.wrong_units(u.about, {"Q": "m3/s"}) == ["Q: l/min instead of m3/s"]


def test_a_failed_step_is_reported_as_an_invalid_run(monkeypatch):
    monkeypatch.setitem(fmu_check.EVERY, "impossible", {"j": 0.})  # a shaft without inertia cannot be solved
    name, wave, _, why = fmu_check.one_case("impossible")
    assert wave is None and why


def test_it_repeats_exactly_and_agrees_with_the_python_plant():
    row = plant.nominal() | {"t_on": .01, "t_off": .8}
    a, b = fmu_check.drive(row, 1), fmu_check.drive(row, 1)
    assert all(np.array_equal(a[k], b[k]) for k in a)
    ours, theirs = fmu_check.windows(a), plant.run([row], 1)
    assert ours["rpm"][3] == pytest.approx(theirs["rpm"][3, 0], rel=.002) and ours["I"][3] == pytest.approx(theirs["I"][3, 0], rel=.005)
    assert np.abs(a["ia"][-1]) < .01  # switched off


def test_a_controller_can_stop_it():
    asked = []

    def control(k, wave):
        asked.append(wave.shape)
        return np.array([k < 2])
    out = fmu_check.drive(plant.nominal(), 1, control=control)
    assert asked == [(8, 1000, 1)] * 5
    assert out["closed"][round(.5 / 2e-4)] == 1 and out["closed"][-1] == 0
