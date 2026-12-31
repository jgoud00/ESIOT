"""Offline inventory of Step 2B sources. No uploaded notebook is executed."""
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np
import pandas as pd

root = Path(__file__).resolve().parents[1] / "research" / "level5" / "step2b"


def meta(name):
    return json.loads((root / name).read_text(encoding="utf8"))


def verify(name, record):
    assert hashlib.md5((root / name).read_bytes()).hexdigest() == record["checksum"].split(":")[1]


verify("agh.zip", meta("agh.json")["files"][0])
for file in meta("creator.json")["files"]["entries"].values():
    verify(file["key"], file)

rows = []
with zipfile.ZipFile(root / "agh.zip") as z:
    assert z.testzip() is None
    for member in sorted(z.namelist()):
        if member.startswith("__") or not member.endswith(".dat"):
            continue
        group, volts = Path(member).stem.split("_")
        x = np.loadtxt(io.BytesIO(z.read(member).replace(b",", b".")))
        assert x.shape[1] == 2 and np.isfinite(x).all()
        dt = np.diff(x[:, 0])
        assert (dt > 0).all()
        rows.append([member, group, int(volts), len(x), x[0, 0], x[-1, 0], round(1/np.median(dt), 4)])
runs = pd.DataFrame(rows, columns=["file", "machine_code", "voltage_label_V", "samples",
                                  "first_s", "last_s", "median_rate_Hz"])
print(runs.groupby("machine_code").voltage_label_V.agg(["size", "min", "max"]))
runs.to_csv(root / "startups.csv", index=False)

rows = []
with zipfile.ZipFile(root / "Induction_motor.zip") as z:
    assert z.testzip() is None
    for member in sorted(z.namelist()):
        if not member.endswith(".csv") or "Drive_cycle_" not in member:
            continue
        frame = pd.read_csv(io.BytesIO(z.read(member)))
        t = frame.Time
        assert np.isfinite(frame.values).all()
        rows.append([member, len(t), t.iloc[0], t.iloc[-1], (t.diff() <= 0).sum()])
cycles = pd.DataFrame(rows, columns=["file", "rows", "first_s", "last_s", "non_increasing"])
print(len(cycles), cycles.non_increasing.sum())
cycles.to_csv(root / "cycles.csv", index=False)

search = [meta("dc%d.json" % i) for i in range(10)]
print("Unique DOIs", len({r[0] for s in search for r in s["records"]}))
pd.DataFrame([(s["query"], s["total"], len(s["records"])) for s in search],
             columns=["query", "results", "saved"]).to_csv(root / "search.csv", index=False)
