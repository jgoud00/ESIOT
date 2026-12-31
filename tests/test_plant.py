"""Physics checks of the coupled plant. Run: python -m pytest tests/test_plant.py"""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
from plant import CONFIG, DT, PARAMETERS, W_RATED, nominal, prepare, run, water  # noqa: E402
from small_test import CURVE, I_RATED, N_RATED, P_RATED, V_RATED, Motor, flow, shaft_power  # noqa: E402

IDEAL = {"r_source": 0, "x_source": 0, "r_cable": 0, "x_cable": 0, "lift": -1, "sump_area": 1e6, "cw": 1e9, "cf": 1e9}
STEADY = {
    "ideal": IDEAL, "full": {}, "low voltage": IDEAL | {"v0": .8}, "high voltage": IDEAL | {"v0": 1.15},
    "unbalance": {"unbalance": .02}, "harmonics": {"h5": .06, "h7": .05}, "no phase at start": {"t_lost": 0}, "phase lost": {"t_lost": 1.2},
    "phase lost after tap": {"t_lost": 1.2, "lost_at_supply": 0}, "phase back": {"t_lost": 1.2, "t_found": 1.6},
    "off": {"t_off": 1.5}, "deep dip": {"dip_t": 1.5, "dip_v": .3, "dip_len": .3}, "shallow dip": {"dip_t": 1.5, "dip_v": .7, "dip_len": .3},
    "valve 30": {"t_fault": 1, "ramp": .1, "valve_closed": .3}, "valve 60": {"t_fault": 1, "ramp": .1, "valve_closed": .6},
    "shut": {"t_fault": 1, "ramp": .1, "valve_closed": 1}, "suction 80": {"t_fault": 1, "ramp": .1, "suction_closed": .8},
    "suction shut": {"t_fault": 1, "ramp": .1, "suction_closed": 1}, "dry": {"t_fault": 1, "drain": .2, "prime_left": 0},
    "half prime": {"t_fault": 1, "drain": .2, "prime_left": .5}, "refilled": {"t_fault": 1, "drain": .2, "prime_left": 0, "t_recover": 1.5, "fill": .3},
    "dry start": {"prime0": 0}, "jammed": {"t_fault": 1, "ramp": .1, "jam": 5}, "worn": {"wear": .2}, "low sump": {"cover": .002, "inflow": 0, "drain": .2},
}


@pytest.fixture(scope="module")
def end():
    """Every condition is simulated together; each test reads its own run. Values are the last 0.2 s unless a time is given."""
    names = list(STEADY)
    o = run([nominal() | c | ({"v1": c["v0"]} if "v0" in c else {}) for c in STEADY.values()], 3)
    for k in "VI":
        x = o[f"{k}_lines"]
        o[f"{k}_spread"] = np.abs(x / (x.mean(0) + 1e-12) - 1).max(0)
    return lambda name, k, t=3.: float(o[k][round(t / .2) - 1, names.index(name)])


def test_every_parameter_is_traceable():
    for k, c in PARAMETERS.items():
        assert c["low"] <= c["value"] <= c["high"] and c["unit"] and c["status"] and c["source"], k
    plate = CONFIG["pedrollo_f32_160b"]["nameplate"]
    assert (plate["voltage_V"] / 3**.5, plate["current_A"], plate["power_W"], plate["speed_rpm"]) == (V_RATED, I_RATED, P_RATED, N_RATED)


def test_bad_input_is_refused():
    for bad in ({"volts": 1}, {"v0": np.nan}, {"prime_left": 2}, {"static": 30}):
        with pytest.raises(ValueError):
            run([nominal() | bad], .2)
    with pytest.raises(ValueError):
        run([{"v0": 1}], .2)


def test_catalogue_point(end):
    assert end("full", "Q") == pytest.approx(300, rel=.01) and end("full", "head") == pytest.approx(25, rel=.01)


@pytest.mark.parametrize("name, v", [("ideal", 1), ("low voltage", .8), ("high voltage", 1.15)])
def test_settles_to_the_separate_steady_solution(end, name, v):
    n = nominal()
    m = Motor(*(n[k] for k in ("r1", "x", "sat", "iron", "mech")))
    rpm, i, power, _ = m.settle(v, lambda s: shaft_power(flow(s, 300), s))
    assert end(name, "rpm") == pytest.approx(rpm, rel=1e-3)
    assert end(name, "I") == pytest.approx(i, rel=.01) and end(name, "P") == pytest.approx(power, rel=.005)


def test_settled_power_balance(end):
    for name in ("ideal", "full", "unbalance", "harmonics", "phase lost", "worn", "dry"):
        used = sum(end(name, k) for k in ("stator_loss", "rotor_loss", "iron_loss", "friction_loss", "pump_W"))
        assert end(name, "P_motor") == pytest.approx(used, rel=.005), name
    # Supply power is motor power plus cable loss
    cable = 3 * nominal()["r_cable"] * end("full", "I")**2
    assert end("full", "P") == pytest.approx(end("full", "P_motor") + cable, rel=.001)


def test_voltage_unbalance_is_magnified_in_current(end):
    assert 3 < end("unbalance", "I_spread") / end("unbalance", "V_spread") < 12  # commonly quoted as 6-10 for motors at full load


def test_lost_phase(end):
    assert abs(end("no phase at start", "rpm")) < 1  # two wires give no starting torque
    for name in ("phase lost", "phase lost after tap"):
        assert end(name, "rpm") > 2700 and end(name, "I") > 1.0 * end("full", "I")  # a running motor carries on, overloaded
        assert end(name, "Q") > 280
    assert end("phase back", "I") == pytest.approx(end("full", "I"), rel=.01)


def test_motor_missing_a_phase_stays_still():
    o = run([nominal() | {"t_lost": 0, "v0": v, "v1": v} for v in (.8, 1.15)], 9)
    assert np.abs(o["rpm"]).max() < 1 and (o["I"][-1] > .5 * I_RATED).all()


def test_contactor():
    o = run([nominal() | {"t_off": .5}, nominal() | {"t_off": .5, "t_lost": .4}], .6, window=DT)
    i = np.array([o[k] for k in ("ia", "ib", "ic")])
    apart = round(.51 / DT)  # contacts separate 10 ms after the coil is released
    assert np.abs(i[:, apart - 10]).max(0).min() > 1
    assert np.abs(i[:, apart + round(.012 / DT):]).max() < 1e-6  # every pole has broken within about half a cycle
    lost = slice(round(.42 / DT), apart - 5)
    assert np.abs(i[0, lost, 1]).max() < 1e-6 and np.allclose(i[1, lost, 1], -i[2, lost, 1], atol=1e-6)


def test_switch_off_and_dips(end):
    assert end("off", "closed") == 0 and end("off", "I") < 1e-6
    assert 0 < end("off", "rpm", 2.) < end("off", "rpm", 1.4)
    assert end("deep dip", "closed", 1.8) < 1 and end("shallow dip", "closed", 1.8) == 1
    assert end("deep dip", "rpm") == pytest.approx(end("full", "rpm"), rel=.002)  # recloses and recovers


def test_outlet_and_suction_restriction_differ(end):
    q = [end(k, "Q") for k in ("full", "valve 30", "valve 60", "shut")]
    assert q == sorted(q, reverse=True) and q[-1] < 1
    assert end("shut", "head") == pytest.approx(31 * (end("shut", "rpm") / N_RATED)**2, rel=.002)  # catalogue head at zero flow
    assert end("shut", "npsh_margin") > end("full", "npsh_margin") > end("suction 80", "npsh_margin")
    assert end("shut", "delivery_m") > end("full", "delivery_m") > end("suction shut", "delivery_m")
    assert end("suction shut", "Q") < 5 and end("suction shut", "npsh_margin") < 0


def test_required_suction_head_means_three_percent_loss():
    row = prepare([nominal()]).iloc[0]
    state = (0., W_RATED, 300., 0., 1.)  # no fault, rated speed, 300 L/min, normal level, full of water
    row["p_atm"] -= water(row, *state)[4]  # lower the air pressure until available equals required
    assert water(row, *state)[4] == pytest.approx(0, abs=1e-9)
    assert water(row, *state)[0] == pytest.approx(.97 * 25)
    row["p_atm"] += 5
    assert water(row, *state)[0] == pytest.approx(25, rel=1e-3)


def test_loss_of_prime(end):
    assert end("dry", "Q") == 0 and end("dry start", "Q") == 0 and end("low sump", "Q") == 0
    assert end("dry", "P") < end("half prime", "P") < end("full", "P")
    assert end("dry", "pump_W") == pytest.approx(.3 * 2000 * (end("dry", "rpm") / N_RATED)**3, rel=.001)
    assert end("refilled", "Q") == pytest.approx(end("full", "Q"), rel=.01)


def test_jam_and_wear(end):
    assert abs(end("jammed", "rpm")) < 30 and end("jammed", "I") > 4 * I_RATED
    assert end("worn", "Q") < .97 * end("full", "Q")


def test_smaller_step_changes_little():
    rows = [nominal() | c for c in ({}, {"t_fault": .4, "drain": .2, "prime_left": 0}, {"t_lost": .4}, {"dip_t": .4, "dip_v": .3, "dip_len": .1})]
    a, b = run(rows, .8), run(rows, .8, dt=DT / 2)
    assert np.abs(a["I"] - b["I"]).max() < .01 * I_RATED * 7  # 1 % of a typical starting current
    assert np.abs(a["I"] - b["I"])[-1].max() < .01 * I_RATED and np.abs(a["P"] - b["P"])[-1].max() < .01 * P_RATED
    assert (np.abs(a["rpm"] - b["rpm"])[-1] < 5).all()
