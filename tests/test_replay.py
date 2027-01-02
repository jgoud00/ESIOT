"""The replay shows exactly what was recorded. Needs `python sim/export_replay.py` first. Run: python -m pytest tests/test_replay.py"""
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
FILES = sorted((ROOT / "runs").glob("*/replay.json"))
pytestmark = pytest.mark.skipif(not FILES, reason="export it first: python sim/export_replay.py")
RUNS = {f.parent.name: json.loads(f.read_text(encoding="utf8")) for f in FILES}


def test_every_run_is_complete():
    assert {n[0] for n in RUNS} == set("abcdefg")
    for r in RUNS.values():
        assert {len(c) for c in r["channels"].values()} == {round(r["seconds"] / r["step"])}
        assert "SIMULATION ONLY" in r["note"]


def test_a_recovers_and_b_locks_out_after_the_same_dip():
    a, b = RUNS["a_dip_recovery"], RUNS["b_dip_water_lost"]
    assert not [e for e in a["events"] if e["rule"]] and a["events"][-1]["state"] == "RUNNING"
    assert [e["rule"] for e in b["events"] if e["rule"]] == ["R3"] * 3 and b["events"][-1]["state"] == "LOCKOUT"
    k = round(7.3 / a["step"])  # until the water is lost the two runs are the same
    assert a["channels"]["P"][:k] == b["channels"]["P"][:k]


def test_b_and_c_differ_only_in_the_messages():
    b, c = RUNS["b_dip_water_lost"], RUNS["c_no_connection"]
    assert b["events"] == c["events"] and b["contacts"] == c["contacts"] and b["channels"] == c["channels"]
    assert any("without water" in m["message"] for m in b["messages"])
    assert [m["message"] for m in c["messages"]] == ["No connection to the pump. Its protection keeps working on its own."]


def test_a_trip_follows_the_full_chain():
    """Evidence for one second, then command, contacts apart, no current, coast-down, message."""
    r = RUNS["b_dip_water_lost"]
    trip = next(e["t"] for e in r["events"] if e["rule"] == "R3")
    ticks = [round(trip / r["tick"]) - 1 - k for k in range(5)]
    assert all(r["ratio"][k] <= r["limit"] for k in ticks)
    apart = next(e["t"] for e in r["contacts"] if e["what"] == "contacts apart" and e["t"] > trip)
    dead = next(e["t"] for e in r["contacts"] if e["what"] == "current stopped" and e["t"] > trip)
    told = next(m for m in r["messages"] if "without water" in m["message"])
    assert trip < apart < dead < trip + .05 and trip <= told["received_s"] <= trip + .4 and told["happened_s"] == pytest.approx(trip)
    speed = r["channels"]["rpm"]
    assert speed[round((dead + 1) / r["step"])] < speed[round(trip / r["step"])]


def test_f_and_g_are_the_same_healthy_pump_and_only_the_current_limit_stops_it():
    f, g = RUNS["f_current_limit"], RUNS["g_power_limit"]
    assert (f["signal"], g["signal"]) == ("current", "power")
    stop = next(e["t"] for e in f["events"] if e["rule"] == "R3")
    assert not [e for e in g["events"] if e["rule"]] and g["events"][-1]["state"] == "RUNNING"
    k = round(stop / f["step"])
    assert f["channels"]["P"][:k] == g["channels"]["P"][:k] and min(f["channels"]["Q"][k - 20:k]) > 150


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_pause_seek_slow_motion_and_dropped_frames_change_nothing():
    script = """
const { Replay } = require(process.argv[1]), run = JSON.parse(require("fs").readFileSync(process.argv[2]));
const show = r => [r.state().state, r.closed(), r.value("P"), r.total("angle"), r.messages().length, (r.rule() || {}).t];
const out = {};
const a = new Replay(run); a.playing = true; a.speed = .05;
let k = 0; const steps = [.016, .5, .001, 3, .25];            // uneven and dropped frames
while (a.t < 9.3) { a.advance(Math.min(steps[k++ % 5], (9.3 - a.t) / a.speed + 1e-9)); if (k % 7 === 0) { a.playing = false; a.advance(5); a.playing = true; } }
const b = new Replay(run); b.seek(20); b.seek(9.3);
a.seek(9.3); out.same = JSON.stringify(show(a)) === JSON.stringify(show(b));
const c = new Replay(run); out.edges = run.events.map(e => { c.seek(e.t - .001); const before = c.state().t; c.seek(e.t); return before < e.t && c.state().t === e.t; });
out.contacts = run.contacts.filter(e => e.what !== "current stopped").map(e => { c.seek(e.t); return c.closed() === (e.what === "contacts closed"); });
out.values = run.channels.P.every((p, k) => { c.seek((k + 1) * run.step); return c.value("P") === p; });
c.seek(1e9); out.end = c.t; c.playing = true; c.advance(1); out.stopped = !c.playing;
console.log(JSON.stringify(out));
"""
    for f in FILES:
        r = subprocess.run(["node", "-e", script, str(ROOT / "viewer/replay.js"), str(f)], capture_output=True, text=True, check=True)
        out = json.loads(r.stdout)
        assert out["same"] and out["values"] and out["stopped"] and out["end"] == RUNS[f.parent.name]["seconds"]
        events = RUNS[f.parent.name]["events"]
        assert all(ok or a["t"] == b["t"] for ok, a, b in zip(out["edges"], events, events[1:] + [{"t": None}])) and all(out["contacts"])


def test_the_viewer_holds_the_same_runs_and_needs_no_network():
    text = (ROOT / "viewer/data.js").read_text(encoding="utf8")
    data = json.loads(text.split("const DATA = ", 1)[1].rstrip().rstrip(";"))
    assert data["runs"] == RUNS
    for f in ("index.html", "replay.js", "scene.js"):
        source = (ROOT / "viewer" / f).read_text(encoding="utf8")
        assert not [x for x in ("http://", "https://", "fetch(", "import(", "XMLHttpRequest") if x in source], f
    assert np.isfinite([x for r in RUNS.values() for c in r["channels"].values() for x in c]).all()
