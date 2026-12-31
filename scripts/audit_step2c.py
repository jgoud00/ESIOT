"""Convert complete NLN Motor 4 groups from verified CSVs and audit the saved NPZs."""
import argparse
import hashlib
import json
from pathlib import Path
import zlib

import numpy as np
import pandas as pd

root = Path(__file__).resolve().parents[1] / "research" / "level5"
folder = root / "step2c"
inventory = pd.read_csv(root / "NLN/archive_inventory.csv", dtype=str)
channels = ["i1_A", "i2_A", "i3_A", "v1_V", "v2_V", "v3_V"]
groups = [(796 + 6*i, 32+i, f"discharge_{i+1}") for i in range(5)]
groups += [(826 + 6*i, 28+i, f"suction_{i+1}") for i in range(4)]
groups += [(880, 39, "healthy_2")]


def convert(temp, first, name):
    target = folder / (name + ".npz")
    if target.exists():
        return
    files = [temp / f"{i}.csv" for i in range(first, first+6)]
    if not all(p.exists() and p.stat().st_size == int(inventory.iloc[i-250].Size)
               for i, p in enumerate(files, first)):
        return
    arrays, provenance = {}, []
    for i, (path, key) in enumerate(zip(files, channels)):
        record = inventory.iloc[first+i-250]
        expected = name.replace("_", " ")
        if name != "healthy_2":
            expected = "cavitation " + expected
        assert record.Path.endswith(f"time-{expected}-ch{i+1}.csv")
        raw = path.read_bytes()
        assert f"{zlib.crc32(raw):08X}" == record.CRC
        provenance.append(dict(file=record.Path, crc32=record.CRC,
                               sha256=hashlib.sha256(raw).hexdigest()))
        del raw
        df = pd.read_csv(path, float_precision="round_trip")
        if i == 0:
            arrays["time_s"] = df.time.to_numpy()
            columns = list(df.columns)
        assert list(df.columns) == columns
        assert np.array_equal(df.time.to_numpy(), arrays["time_s"])
        arrays[key] = df.iloc[:, 1:].to_numpy()
        del df
    np.savez_compressed(target, **arrays)
    target.with_suffix(".json").write_text(json.dumps(dict(
        columns=columns, channels=provenance, archive="10.4121/2b61183e-c14f-4131-829b-cc4822c369d0.v4"
    ), indent=2), encoding="utf8")


def audit(temp=None):
    sheet = pd.read_excel(root / "NLN/measurement overview.xlsx", header=1)
    result, traces = [], []
    for first, order, name in groups:
        if temp:
            convert(temp, first, name)
        path = folder / (name + ".npz")
        if not path.exists():
            continue
        meta = json.loads(path.with_suffix(".json").read_text())
        with np.load(path, allow_pickle=False) as data:
            t = data["time_s"]
            assert len(t) == 300000 and np.allclose(t, np.arange(1,300001)/20000, rtol=0, atol=1e-9)
            values = {}
            for i, key in enumerate(channels):
                source = inventory.iloc[first+i-250]
                assert source.CRC == meta["channels"][i]["crc32"]
                assert source.Path == meta["channels"][i]["file"]
                x = data[key]
                assert x.shape == (len(t), len(meta["columns"])-1)
                assert np.isfinite(x).all()
                values[key] = np.sqrt(np.mean(x*x, axis=0))
            r = sheet.iloc[order-1]
            assert r.iloc[0] == order and r.iloc[1].strip() == "motor 4"
            assert r.iloc[4] == .7
            frame = pd.DataFrame(values)
            frame.insert(0, "column", meta["columns"][1:])
            frame.insert(0, "condition", name)
            traces.append(frame)
            result.append([name, order, *r.iloc[5:8], len(frame),
                           frame[channels[:3]].mean(axis=1).median(),
                           frame[channels[3:]].mean(axis=1).median()])
    if not result:
        raise ValueError("No complete groups")
    df = pd.DataFrame(result, columns=["condition", "workbook_order", "rpm", "discharge_bar",
                     "flow_m3_h", "trace_columns", "median_channel_mean_rms_A",
                     "median_channel_mean_rms_V"])
    print(df.to_string(index=False))
    if len(df) != len(groups):
        raise ValueError("Partial inventory. Do not publish as complete.")
    for unit in ("A", "V"):
        values = df["median_channel_mean_rms_" + unit]
        baseline = values.loc[df.condition == "healthy_2"].item()
        df["pct_vs_healthy_" + unit] = 100*(values/baseline-1)
    df.to_csv(folder / "motor4_summary.csv", index=False, float_format="%.6f")
    pd.concat(traces).to_csv(folder / "motor4_trace_rms.csv", index=False, float_format="%.6f")
    searches = [json.loads((folder / f"dc{i}.json").read_text()) for i in range(12)]
    pd.DataFrame([(s["query"], s["total"], len(s["records"])) for s in searches],
                 columns=["query", "hits", "saved"]).to_csv(folder / "search.csv", index=False)
    print("Distinct DOIs", len({r[0] for s in searches for r in s["records"]}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv-dir", type=Path, help="Optional 7-Zip member-indexed CSV staging folder")
    audit(parser.parse_args().csv_dir)
