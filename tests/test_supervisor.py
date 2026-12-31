"""Rules, states, timers and properties P1-P4 of the supervisor, without the plant. Run: python -m pytest tests/test_supervisor.py"""
import random
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sim"))
from acquisition import PER, RANGE, Sensors, read  # noqa: E402
from supervisor import LATCHED, ON, R, Supervisor, ticks  # noqa: E402

ALLOWED = {("IDLE", "STARTING"), ("IDLE", "SENSOR_FAULT"), ("STARTING", "RUNNING"), ("STARTING", "CONFIRMING"), ("STARTING", "TRIP"), ("STARTING", "SENSOR_FAULT"), ("STARTING", "IDLE"),
           ("RUNNING", "CONFIRMING"), ("CONFIRMING", "RUNNING"), ("RUNNING", "STARTING"), ("CONFIRMING", "STARTING"),
           ("RUNNING", "TRIP"), ("CONFIRMING", "TRIP"), ("RUNNING", "SENSOR_FAULT"), ("CONFIRMING", "SENSOR_FAULT"), ("RUNNING", "IDLE"), ("CONFIRMING", "IDLE"),
           ("TRIP", "RETRY"), ("TRIP", "LOCKOUT"), ("TRIP", "SENSOR_FAULT"), ("RETRY", "STARTING"), ("RETRY", "SENSOR_FAULT"), ("RETRY", "IDLE"),
           ("LOCKOUT", "IDLE"), ("SENSOR_FAULT", "IDLE")}
SEEN = set()


def reading(on=True, **change):
    base = {"bad": "", "v": 1., "v_low": 1., "unbalance": 0., "lines": (.95,) * 3 if on else (0.,) * 3, "backwards": False, "ratio": 1. if on else 0., "contact": 1. if on else 0., "misfit": float("nan"), "sums": (0., 0.)}
    return SimpleNamespace(**base | change)


def feed(s, n=1, start=True, reset=False, advice=None, **change):
    """n ticks in which the contacts follow the command. Returns the state after each."""
    states = []
    for _ in range(n):
        before = s.state
        s.tick(reading(s.on, **(change if s.on else {k: v for k, v in change.items() if k in ("v", "v_low", "bad")})), start, reset, advice)
        if before != s.state:
            SEEN.add((before, s.state))
        states.append(s.state)
    return states


@pytest.fixture
def running():
    s = Supervisor(.545)
    feed(s, 1 + ticks(R.start_s) + 1)
    assert s.state == "RUNNING"
    return s


def test_underload_trips_on_the_fifth_window(running):
    assert feed(running, 5, ratio=.4) == ["CONFIRMING"] * 4 + ["TRIP"]


@pytest.mark.parametrize("gap", [{}, {"ratio": .4, "v_low": .6}, {"ratio": .4, "contact": .5}])
def test_healthy_sag_or_open_contact_restarts_the_count(running, gap):
    feed(running, 4, ratio=.4)
    feed(running, 1, **gap)
    assert running.on and running.under == 0


def test_retries_then_lockout_until_a_new_press(running):
    for _ in range(R.retries):
        assert feed(running, 5, ratio=.4)[-1] == "TRIP"
        assert feed(running, 1) == ["RETRY"]
        assert feed(running, ticks(R.cooldown_s))[-2:] == ["RETRY", "STARTING"]
        feed(running, ticks(R.start_s) + 0, ratio=.4)
    feed(running, 5, ratio=.4)
    assert feed(running, 1) == ["LOCKOUT"]
    assert set(feed(running, 200)) == {"LOCKOUT"}
    assert feed(running, 1, reset=True) == ["IDLE"]


def test_a_held_reset_button_works_once(running):
    feed(running, 1, reset=True)
    assert feed(running, 1, reset=True, bad="V ab stuck") == ["SENSOR_FAULT"]
    assert set(feed(running, 20, reset=True)) == {"SENSOR_FAULT"}
    feed(running, 1)
    assert feed(running, 1, reset=True, bad="V ab stuck") == ["SENSOR_FAULT"]  # still broken
    feed(running, 1)
    assert feed(running, 1, reset=True) == ["IDLE"]


def test_waiting_starts_again_while_the_voltage_is_low(running):
    feed(running, 5, ratio=.4)
    feed(running, 1 + ticks(R.cooldown_s) - 1)
    feed(running, 1, v=.6, v_low=.6)
    assert set(feed(running, ticks(R.cooldown_s) - 1)) == {"RETRY"}
    assert feed(running, 1) == ["STARTING"]


def test_long_healthy_running_restores_the_retries(running):
    running.tries = 2
    feed(running, ticks(R.healthy_s))
    assert running.tries == 0


@pytest.mark.parametrize("change, count, rule, final", [
    ({"lines": (0., 1.8, 1.8)}, 1, "R1", "LOCKOUT"), ({"unbalance": .08}, 5, "R1", "LOCKOUT"), ({"v": .7, "v_low": .7}, 10, "R1", "RETRY"), ({"v": 1.25}, 10, "R1", "RETRY"),
    ({"v": .7, "v_low": .7, "lines": (4.,) * 3}, 10, "R1", "LOCKOUT"), ({"lines": (4.8,) * 3}, 1, "R2", "LOCKOUT"), ({"ratio": .4}, 5, "R3", "RETRY")])
def test_each_rule_trips_on_time(running, change, count, rule, final):
    assert feed(running, count, **change)[-1] == "TRIP" and (count == 1 or running.log[-1]["t"] - running.log[0]["t"] > 0)
    assert running.log[-1]["rule"] == rule
    assert feed(running, 1) == [final]


@pytest.mark.parametrize("both, rule", [
    ({"bad": "I a stuck", "lines": (0., 5., 5.)}, "R0"), ({"lines": (0., 5., 5.)}, "R1"), ({"bad": "I a stuck", "lines": (5., 5., 5.)}, "R0")])
def test_the_higher_rule_wins(running, both, rule):
    feed(running, 1, **both)
    assert running.log[-1]["rule"] == rule and not running.on


def test_low_voltage_blocks_underload(running):
    feed(running, 10, v=.7, v_low=.7, ratio=.4)
    assert running.log[-1]["rule"] == "R1"


def test_recovery_current_is_not_a_jam_but_a_lasting_one_is(running):
    feed(running, 3, v_low=.6)
    assert set(feed(running, ticks(R.sag_grace_s), lines=(4.,) * 3)) == {"RUNNING"}
    assert feed(running, 1, lines=(4.,) * 3) == ["TRIP"]


def test_repeated_sags_cannot_hide_a_jam(running):
    assert feed(running, ticks(R.supply_s), v_low=.6, lines=(4.,) * 3)[-1] == "TRIP"


def test_start_ignores_overcurrent_and_underload():
    s = Supervisor(.545)
    feed(s, 1)
    assert set(feed(s, ticks(R.start_s) - 1, lines=(7.,) * 3, ratio=0.)) == {"STARTING"}


def test_contactor_opened_by_a_sag_means_a_new_start(running):
    assert feed(running, 2, contact=0., lines=(0.,) * 3, ratio=0., v=.4, v_low=.4) == ["STARTING"] * 2
    assert feed(running, ticks(R.start_s))[-2:] == ["STARTING", "RUNNING"]


def test_contacts_that_do_not_open_are_reported(running):
    feed(running, 1, lines=(5.,) * 3)
    for _ in range(ticks(R.contact_s)):
        running.tick(reading(True))
    assert running.state == "LOCKOUT" and running.log[-1]["reason"] == "contacts did not open"


@pytest.mark.parametrize("change", [{"lines": (0.,) * 3}, {"v": 0., "v_low": 0.}, {"bad": "V bc jumping"}])
def test_readings_that_contradict_open_at_once(running, change):
    assert feed(running, 1, **change) == ["SENSOR_FAULT"]


def test_stop_by_hand(running):
    assert feed(running, 1, start=False) == ["IDLE"] and not running.on
    assert set(feed(running, 3, start=False)) == {"IDLE"}


def test_advice_needs_evidence_and_evidence_needs_time(running):
    assert set(feed(running, 50, advice=("DRY_RUN", 1.))) == {"RUNNING"}                         # advice alone
    assert set(feed(running, 50, ratio=.65)) == {"RUNNING"}                                      # weak evidence alone
    assert set(feed(running, 50, ratio=.65, advice=("DRY_RUN", .5))) == {"RUNNING"}              # not confident
    assert set(feed(running, 50, ratio=.65, advice=("JAM_OR_BLOCKAGE", 1.))) == {"RUNNING"}      # wrong name
    assert feed(running, 5, ratio=.65, advice=("DRY_RUN", 1.)) == ["CONFIRMING"] * 4 + ["TRIP"]
    assert running.log[-1]["rule"] == "R4"


def random_reading(rng, on):
    """Mostly plausible, with every kind of trouble mixed in and often held for many ticks."""
    pick = lambda p, a, b: a if rng.random() < p else b
    return {"bad": pick(.01, "stuck", ""), "v": pick(.1, rng.choice([0., .5, .74, 1.21]), 1.), "v_low": pick(.1, .6, 1.), "unbalance": pick(.1, .08, 0.),
            "lines": pick(.1, rng.choice([(0., 2., 2.), (5.,) * 3, (0.,) * 3]), (.9,) * 3 if on else (0.,) * 3), "backwards": rng.random() < .02,
            "ratio": rng.choice([.3, .6, 1.]) if on else 0., "contact": pick(.05, rng.choice([0., .5, 1.]), float(on)),
            "misfit": pick(.1, rng.choice([-.3, .3, float("nan")]), 0.), "sums": (pick(.1, .05, .01), .01)}


def test_properties_hold_on_random_input():
    """P1-P4 over 450,000 ticks. A twin gets the same input without advice: R0-R3 must act at the same moment."""
    trips = 0
    for seed in range(450):
        rng, wait = random.Random(seed), (R.start_s, R.restart_s)[seed % 2]
        s, twin, together, streak, closed = Supervisor(.545, wait), Supervisor(.545, wait), True, 0, 0
        x, press = random_reading(rng, False), False
        for _ in range(1000):
            if rng.random() < .3:
                x = random_reading(rng, s.on)
            held, press = press, rng.random() < .05
            advice = rng.choice([None, ("DRY_RUN", 1.), ("NORMAL", 1.), ("JAM_OR_BLOCKAGE", 1.)])
            before, start = s.state, rng.random() > .01
            r = SimpleNamespace(**x)
            on = s.tick(r, start, press, advice)
            assert on == (s.state in ON)
            if before != s.state:
                SEEN.add((before, s.state))
                assert (before, s.state) in ALLOWED
            if x["bad"] and before in ON:
                assert s.state == "SENSOR_FAULT" and not on                          # P1
            if before in LATCHED and s.state != before:
                assert press and not held and not x["bad"]                           # P2
            closed = closed + 1 if x["contact"] == 1 and before in ON else 0
            streak = streak + 1 if closed > ticks(R.start_s) and x["ratio"] <= .545 and x["v_low"] >= .75 and x["v"] <= 1.2 else 0
            assert not (on and streak > ticks(R.confirm_s) + 1)                      # P4
            if together:                                                            # P3
                twin.tick(r, start, press, None)
                last = s.log[-1]["rule"] if s.log else ""
                if last == "R4" and s.state == "TRIP" and before != "TRIP":
                    assert x["ratio"] <= R.advised_limit
                    together, trips = False, trips + 1
                else:
                    assert s.on == twin.on
    assert trips > 5  # advice did change something, so the comparison means something


@pytest.mark.parametrize("restart, open_windows, needed", [(R.restart_s, 3, 2), (R.restart_s, 7, 10), (R.start_s, 3, 10)])
def test_a_motor_that_still_turns_is_watched_sooner(restart, open_windows, needed):
    s = Supervisor(.6, restart)
    feed(s, 1 + ticks(R.start_s) + 1)
    feed(s, open_windows, contact=0., lines=(0.,) * 3, v_low=.4)
    assert s.on
    assert feed(s, needed + ticks(R.confirm_s), ratio=.4)[-2:] == ["CONFIRMING", "TRIP"]


@pytest.mark.parametrize("change", [{"misfit": .2}, {"misfit": -.2}, {"misfit": 0., "sums": (0., .05)}])
def test_a_lasting_small_contradiction_is_a_sensor_fault(change):
    running = Supervisor(.6, R.restart_s)
    feed(running, 1 + ticks(R.start_s) + 1)
    assert feed(running, 4, **change)[-1] == "RUNNING"
    feed(running, 1, misfit=0.)
    assert feed(running, 5, **change)[-2:] == ["RUNNING", "SENSOR_FAULT"]


def test_the_phase_4_rules_ignore_small_contradictions():
    s = Supervisor(.545)
    feed(s, 1 + ticks(R.start_s) + 1)
    assert feed(s, 20, sums=(0., .05))[-1] == "RUNNING"


def test_a_short_sag_does_not_erase_evidence():
    running = Supervisor(.6, R.restart_s)
    feed(running, 1 + ticks(R.start_s) + 1)
    feed(running, 3, ratio=.4)
    feed(running, 2, ratio=.4, v_low=.6)
    assert feed(running, 2, ratio=.4)[-2:] == ["CONFIRMING", "TRIP"]


@pytest.mark.parametrize("blind, then", [(8, "TRIP"), (9, "CONFIRMING")])
def test_how_long_evidence_is_kept(blind, then):
    s = Supervisor(.6, R.restart_s)
    feed(s, 1 + ticks(R.start_s) + 1)
    feed(s, 4, ratio=.4)
    feed(s, blind, ratio=.4, v_low=.6)
    assert feed(s, 1, ratio=.4)[-1] == then


def test_current_just_after_the_contacts_part_is_not_a_sensor_fault(running):
    feed(running, 1, contact=0., lines=(.5,) * 3, v_low=.4)
    assert running.on and running.bad == ""
    feed(running, 1, contact=0., lines=(.5,) * 3, v_low=.4)
    assert running.state == "SENSOR_FAULT"


def test_every_allowed_change_of_state_was_seen():
    assert ALLOWED == SEEN  # needs the tests above


# ---------------------------------------------------------------- sensors

def sample(windows=6, **spec):
    """A clean 1.0 pu supply feeding a balanced 4.6 A load at power factor 0.8, through the sensors."""
    t = np.arange(windows * PER) * 2e-4
    volts = [2**.5 * 400 * np.cos(100 * np.pi * t + np.pi / 6 - k * 2 * np.pi / 3) for k in range(3)]
    amps = [2**.5 * 4.6 * np.cos(100 * np.pi * t - np.arccos(.8) - k * 2 * np.pi / 3) for k in range(3)]
    s = Sensors([{"gain_v": 1., "gain_i": 1., "angle": 0., "noise_seed": 1} | spec])
    wave = np.array(volts + amps)[..., None]
    return [read(s.sample(k, wave[:, k * PER:(k + 1) * PER])) for k in range(windows)]


def test_a_good_sensor_reads_right():
    last = sample()[-1]
    assert last["bad"][0] == "" and not last["backwards"][0]
    assert last["v"][0] == pytest.approx(1, abs=.02) and last["I"][0] == pytest.approx(4.6, rel=.02) and last["P"][0] == pytest.approx(3**.5 * 400 * 4.6 * .8, rel=.03)


def test_phase_error_moves_power_the_expected_way():
    a, b = (np.mean([w["pf"][0] for w in sample(20, angle=x)[1:]]) for x in (0., 2.))
    assert b - a == pytest.approx(np.cos(np.arccos(.8) + np.radians(2)) - .8, abs=.002)


@pytest.mark.parametrize("fault, channels, size", [("missing", [1], None), ("zero", [4], None), ("stuck", [0], None), ("stuck", [0, 1, 2, 3, 4, 5], None),
                                                   ("gain", [3], 1.5), ("gain", [5], 30), ("noise", [2], .3)])
def test_a_broken_channel_is_found(fault, channels, size):
    seen = sample(fault=fault, channels=channels, size=size, t_sensor=.6)
    assert [w["bad"][0] == "" for w in seen] == [True] * 3 + [False] * 3


@pytest.mark.parametrize("channels", [[0, 1], [1, 2], [3, 4], [3, 5]])
def test_swapped_channels_show_as_power_flowing_back(channels):
    seen = sample(fault="swap", channels=channels, t_sensor=.6)
    assert [w["backwards"][0] for w in seen] == [False] * 3 + [True] * 3


def test_a_few_lost_samples_are_tolerated():
    x = Sensors([{"gain_v": 1., "gain_i": 1., "angle": 0., "noise_seed": 1}]).sample(0, np.zeros((6, PER, 1)))
    x[2, 100:140] = np.nan
    assert read(x)["bad"][0] == ""
    x[2, 100:160] = np.nan
    assert read(x)["bad"][0] == "V ca samples missing"
    assert RANGE.shape == (6, 1)
