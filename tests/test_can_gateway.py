"""Frames, commands, buffering and properties P5 and P6. Run: python -m pytest tests/test_can_gateway.py"""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sim"))
from can_bus import ID, SPEC, Link, crc8, decode, encode, newer  # noqa: E402
from gateway import LINKS, REASONS, STATES, TEXT, Gateway, Reporter, code  # noqa: E402
from supervisor import R, Supervisor, ticks  # noqa: E402

VECTORS = json.loads((Path(__file__).parent / "fixtures/can_vectors.json").read_text(encoding="utf8"))


def reading(on, **change):
    base = {"bad": "", "v": 1., "v_low": 1., "unbalance": 0., "lines": (.95,) * 3 if on else (0.,) * 3, "backwards": False,
            "ratio": 1. if on else 0., "contact": float(on), "misfit": float("nan"), "sums": (0., 0.)}
    return SimpleNamespace(**base | change)


class Bench:
    """A supervisor whose contacts follow at once, with both ends of the link."""

    def __init__(self, fault=lambda tick: (), back=None, seed=0):
        down, up = Link(fault, seed), Link(back or fault, seed + 1)
        self.s, self.reporter, self.gateway, self.states = Supervisor(.6, R.restart_s), Reporter(down, up), Gateway(down, up), {}

    def run(self, n, **change):
        for _ in range(n):
            self.reporter.commands(self.s)
            r = reading(self.s.on, **(change if self.s.on else {}))
            self.s.tick(r, start=self.reporter.start, reset=self.reporter.reset)
            self.states[self.s.k] = self.s.state
            self.reporter.report(self.s, r)
            self.gateway.tick()
        return self


def dry(fault, seed=0):
    return Bench(fault, seed=seed).run(15).run(120, ratio=.3)


def test_the_checksum_is_the_published_one():
    assert crc8(b"123456789") == 0x4B


@pytest.mark.parametrize("v", VECTORS["valid"])
def test_valid_vectors(v):
    message = encode(v["kind"], *v["fields"][:5], tick=v["fields"][5])
    assert (hex(message[0]), message[1].hex()) == (v["id"], v["data"])
    assert list(decode(message)) == [v["kind"], *v["fields"]]


@pytest.mark.parametrize("v", VECTORS["invalid"])
def test_invalid_vectors(v):
    assert decode((int(v["id"], 16), bytes.fromhex(v["data"]))) is None, v["why"]


def test_every_single_flipped_bit_is_found():
    number, data = encode("status", 7, 0x42, 1, 100, 99, tick=1234)
    for bit in range(64):
        assert decode((number, bytes(x ^ (1 << bit % 8 if k == bit // 8 else 0) for k, x in enumerate(data)))) is None


def test_counters_wrap():
    assert newer(2, 254) == 4 and newer(254, 2) == 0 and newer(5, 5) == 0 and newer(3, 65534, 65536) == 5


def test_every_trip_reason_has_a_code_and_a_message():
    for rule, reason in (("R1", "a phase is lost"), ("R1", "voltages are unbalanced"), ("R1", "voltage too low"), ("R1", "voltage too high"), ("R1", "contactor does not stay closed"),
                         ("R2", "overcurrent"), ("R3", "underload"), ("R4", "underload and advice"), ("R0", "V ab stuck"), ("", "contacts did not open"), ("", "retry 2")):
        assert REASONS[code(rule, reason)] in TEXT, reason


@pytest.mark.parametrize("name", list(LINKS))
def test_p5_the_link_never_changes_protection(name):
    for seed in range(5):
        a, b = dry(lambda tick: ()), dry(LINKS[name](seed), seed)
        assert a.s.log == b.s.log and a.states == b.states
        sent = [q for kind, q, _ in b.reporter.sent if kind == "status"]
        assert sent == list(range(1, len(sent) + 1))
        assert len(b.reporter.outbox) <= SPEC["outbox"]


@pytest.mark.parametrize("name", list(LINKS))
def test_p6_every_accepted_state_was_true(name):
    for seed in range(5):
        b = dry(LINKS[name](seed), seed)
        seen = [(f.tick, STATES[f.a & 15]) for _, f in b.gateway.accepted if f.kind != "event"]
        assert all(b.states[t] == s for t, s in seen)
        assert (len(seen) == 0) == (name == "all frames lost")
        order = [f.tick for _, f in b.gateway.accepted if f.kind == "status"]
        assert order == sorted(set(order))  # never a repeat, never backwards


@pytest.mark.parametrize("name", ["30% lost", "30% damaged", "delayed, repeated, reordered, replayed", "off from 5 s to 20 s"])
def test_events_arrive_once_in_spite_of_a_bad_link(name):
    b = dry(LINKS[name](3), 3).run(60)
    events = [f.seq for _, f in b.gateway.accepted if f.kind == "event"]
    assert sorted(events) == list(range(1, b.reporter.seq["event"] + 1)) and not b.reporter.outbox


def test_a_full_outbox_drops_the_oldest_and_says_so():
    b = Bench(lambda tick: ("lose",) if tick < 4000 else ())
    for _ in range(12):
        b.run(15).run(100, ratio=.3)
        b.s.tick(reading(False), reset=True)
        b.s.tick(reading(False))
    assert len(b.reporter.outbox) == SPEC["outbox"] and b.reporter.dropped > 0
    seqs = [e[0] for e in b.reporter.outbox]
    assert seqs == list(range(seqs[0], seqs[0] + len(seqs)))


def test_remote_reset_works_once_and_only_as_a_press():
    b = dry(lambda tick: ())
    assert b.s.state == "LOCKOUT"
    b.run(20)
    assert b.s.state == "LOCKOUT"
    b.gateway.command("reset")
    b.run(3)
    assert b.s.on
    replay = next(m for m in b.gateway.up.old if m[1][1] == SPEC["commands"]["reset"])
    b.run(15).run(120, ratio=.3)
    assert b.s.state == "LOCKOUT"
    b.gateway.up.send(replay)
    b.run(5)
    assert b.s.state == "LOCKOUT" and b.reporter.refused[-1][1] == "repeated"


def test_a_late_reset_is_refused():
    b = dry(lambda tick: ())
    b.gateway.command("reset")
    held = b.gateway.up.queue.pop()
    b.run(SPEC["command_max_age_ticks"] + 2)
    b.gateway.up.send(held[1])
    b.run(3)
    assert b.s.state == "LOCKOUT" and b.reporter.refused[-1][1] == "too old"


def test_reconnecting_does_not_restart_the_pump():
    b = dry(lambda tick: ("lose",) if 60 <= tick < 200 else ())
    assert b.s.state == "LOCKOUT"
    b.run(150)
    assert b.s.state == "LOCKOUT" and b.gateway.linked and any("back" in m["message"] for m in b.gateway.messages)


def test_a_remote_start_cannot_beat_the_rules():
    b = dry(lambda tick: ())
    b.gateway.command("start")
    b.run(5)
    assert b.s.state == "LOCKOUT"


def test_remote_stop_and_start():
    b = Bench().run(15)
    b.gateway.command("stop")
    b.run(3)
    assert b.s.state == "IDLE"
    b.gateway.command("start")
    b.run(3)
    assert b.s.on


def test_the_gateway_has_no_way_to_the_contactor():
    assert ID["command"] == 0x200 and set(SPEC["commands"]) == {"start", "stop", "reset", "acknowledge"}
    b = Bench().run(15)
    assert not [x for x in vars(b.gateway).values() if isinstance(x, (Supervisor, Reporter))]
