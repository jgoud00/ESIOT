"""Rebuild the Week 1 measurement audit offline. No simulation or model fitting."""
import hashlib
import json
import re
import zipfile
from pathlib import Path

import fitz
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1] / "research" / "level5"


def read_json(file):
    return file.read_text(encoding="utf-8")


def check_files():
    for line in read_json(ROOT / "SHA256SUMS").splitlines():
        digest, name = line.split("  ", 1)
        with (ROOT / name).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                raise ValueError(f"Source changed: {name}")


def pump_curve():
    # Specific to the hashed F series PDF, page 3 left panel. Refuse silent revisions.
    with fitz.open(ROOT / "pedrollo_F_EN_50Hz.pdf") as doc:
        page = doc[2]
        if "F 32/160B 2.2 3 31 30.5 29.8 28.7 27 25 22 18" not in " ".join(page.get_text().split()):
            raise ValueError("Check manufacturer table manually")
        drawing = page.get_drawings()

    def digitize(series, frame, lower, upper, flow):
        # Trace cubic Bezier paths in PDF points. Convert using plot border ticks.
        box = drawing[frame]["rect"]
        t = np.linspace(0, 1, 501)
        weights = np.stack([(1-t)**3, 3*t*(1-t)**2, 3*t*t*(1-t), t**3], axis=1)
        xy = np.vstack([weights @ np.array([list(p) for p in seg[1:]])
                        for seg in drawing[series]["items"] if seg[0] == "c"])
        x = 50 + 450*(xy[:, 0]-box.x0)/box.width
        y = lower + (upper-lower)*(box.y1-xy[:, 1])/box.height
        assert x.min() < 102 and x.max() > 398
        return np.interp(flow, x, y)

    out = []
    for flow, head in zip([0, 100, 150, 200, 250, 300, 350, 400], [31, 30.5, 29.8, 28.7, 27, 25, 22, 18]):
        row = dict(flow_L_min=flow, flow_m3_s=flow/60000, head_table_m=head)
        if flow:
            p2 = digitize(221, 112, .5, 3.5, flow)
            npsh = digitize(230, 84, 0, 4, flow)
            assert abs(digitize(228, 83, 10, 40, flow)-head) < .5
            eta = 998.1 * 9.80665 * (flow/60000) * head / (1000*p2)
            assert 0 < eta < 1
            row.update(shaft_kW_approx=round(p2, 2), NPSH_chart_m_approx=round(npsh, 2),
                       hydraulic_efficiency_pct_derived=round(100*eta, 1))
        out.append(row)
    pd.DataFrame(out).to_csv(ROOT / "pedrollo_curve.csv", index=False)


def qb80():
    folder = ROOT / "23876928"
    sessions = pd.read_csv(folder / "Sessions_Date.csv")
    windows = pd.read_csv(folder / "Data_model4.2_with_split.csv")
    assert sessions.Source_File.is_unique and len(sessions) == 180 and len(windows) == 52777
    assert set(sessions.Source_File) == set(windows.Source_File)
    assert sessions.session_date.nunique() == 9
    assert not windows.duplicated(["Source_File", "Window_Index"]).any()
    labels = windows.groupby("Source_File").Label
    assert labels.nunique().eq(1).all()
    assert sessions.Source_File.map(labels.first()).equals(sessions.Label)
    sessions["feature_windows"] = sessions.Source_File.map(windows.Source_File.value_counts())
    sessions["has_local_raw"] = sessions.Source_File.map(lambda name: (folder / name).is_file())
    # Group by collection date across ALL pumps. Imbalance occurs on a single date.
    groups = {"01-27": "explore", "01-29": "explore", "02-02": "explore",
              "02-04": "development", "02-05": "development",
              "02-06": "reserve", "02-09": "reserve", "02-10": "reserve",
              "02-12": "single_session_only"}
    sessions["audit_group"] = sessions.session_date.str[5:].map(groups)
    assert sessions.audit_group.notna().all()
    assert sessions.loc[sessions.has_local_raw, "audit_group"].eq("explore").all()
    sessions.to_csv(ROOT / "qb80_groups.csv", index=False)
    summary = []
    for path in sorted(folder.glob("Pump2*.xlsx")):
        with zipfile.ZipFile(path) as book:
            # These four files have seven ordered columns, no blank numeric cells.
            tags = re.findall(rb"<t>([^<]+)</t>", book.read("xl/sharedStrings.xml"))
            assert tags == b"Time_Sec Vib_g Cur_A Flow_Lmin P1_Bar P1_Raw P2_Raw".split()
            xml = book.read("xl/worksheets/sheet1.xml")
            n = xml.count(b"<row ") - 1
            assert xml.count(b"<v>") == 7*(n+1)
            times = np.fromiter((float(x[1]) for x in re.finditer(
                rb'<c r="A[0-9]+"[^>]*><v>([^<]+)</v>', xml)), dtype=float)[1:]
            assert len(times) == n
            summary.append([path.name, n, times[0], times[-1], np.median(np.diff(times)),
                            int((np.diff(times) <= 0).sum())])
            del xml
    assert len(summary) == 4
    pd.DataFrame(summary, columns=["record", "rows", "first_s", "last_s",
                 "median_dt_s", "nonincreasing_steps"]).to_csv(ROOT / "qb80_raw.csv", index=False)


def nln():
    folder = ROOT / "NLN"
    inv = pd.read_csv(folder / "archive_inventory.csv", dtype=str).set_index("Path")
    assert len(inv) == 1277 and inv.index.is_unique
    entries = []
    for path in sorted(folder.glob("*.npz")):
        meta = json.loads(read_json(path.with_suffix(".json")))
        assert len(meta) == 6
        with np.load(path, allow_pickle=False) as ar:
            t = ar["time_s"]
            assert len(t) == 300000 and np.allclose(np.diff(t), .00005, atol=2e-10)
            for info in meta:
                assert inv.loc[info["path"], "CRC"] == info["crc32"]
                x = ar[info["channel"]]
                assert x.shape == (len(t), info["columns"]) and np.isfinite(x).all()
                rms = np.sqrt(np.mean(x**2, axis=0))
                peaks = (np.abs(np.fft.rfft(x, axis=0))[1:].argmax(axis=0)+1)*20000/len(t)
                entries.append([path.stem, info["channel"], len(t), len(rms),
                                rms.min(), rms.max(), peaks.min(), peaks.max()])
    assert len(entries) == 18
    pd.DataFrame(entries, columns=["group", "channel", "samples", "columns",
        "min_rms", "max_rms", "min_peak_Hz", "max_peak_Hz"]).to_csv(
            ROOT / "nln_waveforms.csv", index=False, float_format="%.5f")


def cira():
    summary = []
    for path in sorted((ROOT / "CIRA").glob("*.csv")):
        with path.open(encoding="utf-8-sig") as f:
            european = ";" in f.readline()
        frame = pd.read_csv(path, sep=";" if european else ",", decimal="," if european else ".")
        assert len(frame.columns) == 11
        t = pd.to_datetime(frame.Timestamp, utc=True, format="mixed")
        dt = t.diff().dt.total_seconds()
        summary.append([path.name, len(t), len(frame.columns), dt.median(),
                        dt.max(), t.duplicated().sum(), frame.isna().sum().sum()])
    assert len(summary) == 8
    pd.DataFrame(summary, columns=["record", "rows", "fields", "median_dt_s",
        "max_dt_s", "duplicate_times", "missing_cells"]).to_csv(ROOT / "cira_audit.csv", index=False)


if __name__ == "__main__":
    check_files()
    pump_curve()
    qb80()
    nln()
    cira()
    print("Week 1 source integrity and data checks passed.")
