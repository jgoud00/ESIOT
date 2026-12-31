"""Coupled three-phase plant: supply, contactor, cable, motor, shaft, pump, pipes, sump and heat. SIMULATION ONLY.

    from plant import nominal, run
    out = run([nominal() | {"t_fault": 5, "prime_left": 0}], 10)   # out["P"][window, run]

One set of equations is solved together, so every quantity affects the others. Unlike sim/dynamic.py, voltages and
currents are instantaneous, which allows unbalance, harmonics, a lost phase and contacts that break at current zero.
Parameters, ranges and sources: configs/. Events: EVENTS below. Checks: tests/test_plant.py
"""
import copy
import json
from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from small_test import CURVE, N_RATED, N_SYNC, P_RATED, ROOT, V_RATED, Motor, head, shaft_power

DT = 2e-4  # s, the 5 kHz step of the engineering plan
WINDOW = .2  # s
CONFIG = {n: json.loads((ROOT / f"configs/{n}.json").read_text(encoding="utf8"))
          for n in ("pedrollo_f32_160b", "supply", "hydraulics", "thermal")}
PARAMETERS = {k: v for c in CONFIG.values() for k, v in c["parameters"].items()}
MOTOR = ("r1", "x", "sat", "iron", "mech")
NEVER = 1e9
# What happens during a run. Voltages are per unit. Faults start at t_fault and clear at t_recover.
EVENTS = {
    "v0": 1, "v1": 1, "t_step": NEVER, "swing": 0, "period": 5, "phase": 0, "dip_t": NEVER, "dip_v": 1, "dip_len": 0, "freq": 50,
    "t_on": 0, "t_off": NEVER, "t_lost": NEVER, "t_found": NEVER, "lost_at_supply": 1,  # one phase lost; 0 = after the tap
    "flow": 300,             # L/min at 2900 rpm when healthy; sets the pipe friction
    "t_fault": NEVER, "t_recover": NEVER, "ramp": 1,
    "prime0": 1,             # share of the pump full of water at the start; 0 is a dry start
    "prime_left": 1,         # share left after the fault; 0 is full loss of prime
    "valve_closed": 0,       # share of the delivery valve area closed by the fault
    "suction_closed": 0,     # share of the suction area closed by the fault
    "friction": 1,           # delivery pipe friction multiplier during the fault
    "jam": 0,                # extra braking torque during the fault, share of rated torque
}
SOLVED = ["r2", "xm", "e0", "g", "rwf", "rfa", "k_suction", "k_valve", "k_pipe"]
FIELDS = [*PARAMETERS, *EVENTS, *SOLVED]

FLOWS = CURVE.flow_L_min.to_numpy(float)
HEADS = head(FLOWS, N_RATED)
SHAFTS = np.array([shaft_power(q, N_RATED) for q in FLOWS])  # W; the first value is replaced by p0
NPSHR = CURVE.NPSH_chart_m_approx.bfill().to_numpy(float)    # m; held at its 100 L/min value below that flow
SHAFT_NORMAL = float(np.interp(300, FLOWS, SHAFTS))
W_RATED, WS = N_RATED * 2 * np.pi / 60, 2 * np.pi * 50
RHO_G = 998 * 9.81 / 60000  # W per m of head per L/min
ALPHA_1, ALPHA_2, T_REF = .00393, .00403, 20.  # per K: copper, aluminium
CHANNELS = ("vab2 vbc2 vca2 ia2 ib2 ic2 P ia ib ic vab vbc vca rpm Q torque pump_W head suction_m delivery_m npsh_margin "
            "prime closed level winding_C frame_C P_motor stator_loss rotor_loss iron_loss friction_loss hydraulic_W "
            "cable_loss brake_loss pipe_loss_W stored_J water_J").split()  # the last two are values at the end of the window


# ---------------------------------------------------------------- parameters

def motor_row(m, rise=None, share=None):
    """Plant parameters of a small_test.Motor, with heat paths solved to give `rise` at rated load in 40 C air."""
    rise = PARAMETERS["rise"]["value"] if rise is None else rise
    share = PARAMETERS["share"]["value"] if share is None else share
    s = 1 - N_RATED / N_SYNC
    e = brentq(lambda e: abs(m.circuit(e, s)[2]) - V_RATED, 1, 1.3 * V_RATED)
    i1, _, vt = m.circuit(e, s)
    # Iron loss is drawn behind the stator resistance here, scaled to give the same watts at rated load
    g = m.iron / (3 * m.e0**2) * (e / abs(vt - i1 * m.r1))**2
    h = copy.copy(m)
    h.r1, h.r2 = m.r1 * (1 + ALPHA_1 * (20 + rise)), m.r2 * (1 + ALPHA_2 * (20 + rise))
    _, i, p, out = h.settle(1, lambda n: P_RATED * n / N_RATED)
    copper = 3 * i**2 * h.r1
    row = {k: getattr(m, k) for k in (*MOTOR, "r2", "xm", "e0")}
    return row | {"g": g, "rise": rise, "share": share, "rwf": share * rise / copper, "rfa": (1 - share) * rise / (p - out)}


def nominal():
    """Every parameter at its central value."""
    row = {k: v["value"] for k, v in PARAMETERS.items()}
    m = Motor(*(row[k] for k in MOTOR))
    assert m.ok
    return row | motor_row(m)


def prepare(rows):
    """Fill defaults, solve the pipe friction and check the input."""
    base = {k: v["value"] for k, v in PARAMETERS.items()} | EVENTS
    d = pd.DataFrame(rows if isinstance(rows, pd.DataFrame) else [base | r for r in rows]).reset_index(drop=True)
    d = d.drop(columns=[k for k in ("k_suction", "k_valve", "k_pipe") if k in d])
    unknown, missing = set(d) - set(FIELDS), set(SOLVED[:6]) - set(d)
    if unknown or missing:
        raise ValueError(f"unknown columns {sorted(unknown)}, missing columns {sorted(missing)}")
    d = d.assign(**{k: v for k, v in base.items() if k not in d}).astype(float)
    if not np.isfinite(d.to_numpy()).all():
        raise ValueError("inputs must be finite numbers")
    shares = ["prime0", "prime_left", "valve_closed", "suction_closed"]
    if ((d[shares] < 0) | (d[shares] > 1)).any(axis=None):
        raise ValueError(f"{shares} must be between 0 and 1")
    # Friction is set for the unworn pump, so wear lowers the flow as it would on a farm
    d["k_suction"] = d.suction_loss / 300**2
    rest = (np.interp(d.flow, FLOWS, HEADS) - d.static) / d.flow**2 - d.k_suction
    if (rest <= 0).any():
        raise ValueError("static head and suction loss leave no head for the flow that was asked for")
    d["k_valve"], d["k_pipe"] = rest * d.valve_loss, rest * (1 - d.valve_loss)
    return d


# ---------------------------------------------------------------- equations

def envelope(p, t):
    v = np.where(t < p.t_step, p.v0, p.v1) * (1 + p.swing * np.sin(2 * np.pi * t / p.period + p.phase))
    return np.where((t >= p.dip_t) & (t < p.dip_t + p.dip_len), v * p.dip_v, v)


def fault(p, t):
    """0 before the fault, 1 once fully developed, back to 0 after recovery."""
    return np.clip((t - p.t_fault) / p.ramp, 0, 1) * (1 - np.clip((t - p.t_recover) / p.ramp, 0, 1))


def water(p, f, w, q, z, prime):
    """Pump and pipes: head made, shaft power, pressure heads at the pump (m, relative to air), spare suction head, friction, dQ/dt."""
    r = np.maximum(w / W_RATED, 1e-3)
    inside = q / r + p.wear * 300  # flow through the impeller, scaled to 2900 rpm
    loss_s = p.k_suction * (q / np.maximum(1 - p.suction_closed * f, 1e-3))**2
    suction = z - p.lift - loss_s
    have, need = p.p_atm - p.p_vap + suction, r * r * np.interp(inside, FLOWS, NPSHR)
    cavitation = np.maximum(1 - .03 * np.exp(np.minimum((1 - have / need) / p.cav, 6)), 0)
    wet = prime * cavitation
    made = wet * r * r * np.interp(inside, FLOWS, HEADS)
    shaft = np.interp(inside, FLOWS, SHAFTS) + (p.p0 - SHAFTS[0]) * np.maximum(1 - inside / FLOWS[1], 0)
    power = r**3 * (wet * shaft + (1 - wet) * p.dry * SHAFT_NORMAL)
    loss = p.k_valve * (q / np.maximum(1 - p.valve_closed * f, 1e-3))**2 + p.k_pipe * (1 + (p.friction - 1) * f) * q * q
    dq = (suction + made - (p.static - p.lift) - loss) / (p.pipe_m / (np.pi / 4 * .05**2) / 9.81 / 60000)
    return made, power, suction, suction + made, have - need, loss + loss_s, np.where((q <= 0) & (dq < 0), 0, dq)  # check valve


def solve(table, dt, windows, per, newton=2, control=None):
    """Integrate many runs at once. Electrical and shaft states use RK4; water, prime and heat move once per step.

    control(window, wave) gets the six measured waveforms, the contact position and the share of poles carrying current,
    shaped (8, sample, run). It returns which contactors to keep energised from the next step on.
    """
    p = SimpleNamespace(**{f: table[f].to_numpy() for f in FIELDS})
    n = len(table)
    il1, il2 = WS / (p.x + p.x_source + p.x_cable), WS / p.x
    g0, g6, ipsi = (1 - p.sat) * WS / p.xm, p.sat * WS / p.xm, WS / (2**.5 * p.e0)
    r_line, ls, lc, lm = p.r_source + p.r_cable, p.x_source / WS, p.x_cable / WS, p.x / WS
    half = np.exp(1j * np.pi * p.freq * dt)
    unbalance, distorted = p.unbalance * np.exp(-1j * p.unbalance_angle), (p.h5 != 0).any() or (p.h7 != 0).any()
    poles = np.exp(2j * np.pi / 3 * np.arange(3))
    out = np.zeros((len(CHANNELS), windows, n))

    # Poles: 0 all closed, 1 one phase dead (direction u), 2 no current at all
    dead, pole, closed, since = np.full(n, 2), np.zeros(n, int), np.zeros(n, bool), np.full(n, NEVER)
    u = cu = np.ones(n, complex)
    along, across, any_dead = np.zeros(n), np.zeros(n), True
    ask, wave = np.full(n, control is None), np.zeros((8, per, n)) if control else None
    psi_s, psi_r, w, q, z = np.zeros(n, complex), np.zeros(n, complex), np.zeros(n), np.zeros(n), np.zeros(n)
    prime, tw, tf = p.prime0.copy(), p.tw0.copy(), p.tf0.copy()

    def source(rot, v):
        total = rot + unbalance * rot.conj()
        if distorted:
            r2 = rot * rot
            r4 = r2 * r2
            total = total + p.h5 * (r4 * rot).conj() + p.h7 * r4 * r2 * rot
        return v * total

    def flux(psi_s, psi_r, x):
        """Air-gap flux, stator and rotor current. Saturation depends on the flux size x, found by Newton steps."""
        s, r = psi_s * cu, psi_r * cu * il2
        n1, n2 = s.real * along + r.real, s.imag * across + r.imag
        for _ in range(newton):
            y = x * ipsi
            y2 = y * y
            y4 = y2 * y2
            g = g0 + g6 * y4 * y2
            b1, b2 = 1 / (along + il2 + g), 1 / (across + il2 + g)
            m1, m2 = (n1 * b1)**2, (n2 * b2)**2
            size = np.sqrt(m1 + m2) + 1e-15
            x = x + (size - x) / (1 + 6 * g6 * y4 * y * ipsi * (m1 * b1 + m2 * b2) / size)
        y2 = (x * ipsi)**2
        g = g0 + g6 * y2 * y2 * y2
        m = n1 / (along + il2 + g) + 1j * (n2 / (across + il2 + g))
        i_s = ((s.real - m.real) * along + 1j * ((s.imag - m.imag) * across)) * u
        m = m * u
        return m, i_s, (psi_r - m) * il2, x

    def emf(v, i_s):
        """Rate of change of stator flux. The iron-loss current flows with it."""
        e = (v - r_all * i_s) / (1 + r_all * p.g)
        if any_dead:
            c = e * cu
            e = (c.real * (along > 0) + 1j * (c.imag * (across > 0))) * u
        return e

    m, i_s, i_r, x = flux(psi_s, psi_r, np.full(n, 1e-3))
    for step in range(windows * per):
        t = step * dt
        volt = envelope(p, t + dt / 2)
        # Contactor: the coil closes it if switched on and the supply is strong enough
        want = ask & (t >= p.t_on) & (t < p.t_off) & (volt >= np.where(closed, p.dropout, p.pickup))
        since = np.where(want == closed, NEVER, np.minimum(since, t))
        moved = t - since >= np.where(closed, p.t_open, p.t_close) - 1e-9
        lost = (t >= p.t_lost) & (t < p.t_found)
        closed = closed ^ moved
        remake = closed & ((moved & (dead == 2)) | ((dead == 1) & ~lost))
        if remake.any():
            dead = np.where(remake, lost, dead)  # a line that is already dead never connects
            pole = np.where(remake, 0, pole)
            u = poles[pole]
            cu = u.conj()
            along, across, any_dead = np.where(dead == 0, il1, 0), np.where(dead <= 1, il1, 0), (dead > 0).any()

        r1, r2 = p.r1 * (1 + ALPHA_1 * (tw - T_REF)), p.r2 * (1 + ALPHA_2 * (tw - T_REF))
        r_all = r1 + r_line
        f = fault(p, t)
        made, power, suction, delivery, margin, friction, dq = water(p, f, w, q, z, prime)
        # Implicit step for the flow: a nearly shut valve makes this equation too stiff for a plain one
        slope = (water(p, f, w, q + 1e-3, z, prime)[-1] - dq) / 1e-3
        dq = dq / (1 - dt * np.minimum(slope, 0))
        brake = (p.jam * f * P_RATED / W_RATED + p.stick * np.exp(-(w / 10)**2)) * np.tanh(w / 2)
        load = power / np.maximum(w, 1e-3 * W_RATED) + brake
        peak = 2**.5 * V_RATED * volt
        rot = np.exp(2j * np.pi * p.freq * t)
        v1, v2 = source(rot, peak), source(rot * half, peak)
        v3 = source(rot * half * half, peak)

        def rates(v, i_s, i_r, m, psi_r, w):
            torque = 1.5 * (m.real * i_s.imag - m.imag * i_s.real)
            return emf(v, i_s), -r2 * i_r + 1j * w * psi_r, (torque - load - p.mech * w / W_RATED**2) / p.j, torque

        def at(k, h):
            a, b, c = psi_s + h * k[0], psi_r + h * k[1], w + h * k[2]
            m, i_s, i_r, _ = flux(a, b, x)
            return i_s, i_r, m, b, c

        k1 = rates(v1, i_s, i_r, m, psi_r, w)
        k2 = rates(v2, *at(k1, dt / 2))
        k3 = rates(v2, *at(k2, dt / 2))
        k4 = rates(v3, *at(k3, dt))
        psi_s, psi_r, w_new = (a + dt / 6 * (b + 2 * c + 2 * d + e) for a, b, c, d, e in zip((psi_s, psi_r, w), k1, k2, k3, k4))
        m_new, is_new, ir_new, x = flux(psi_s, psi_r, x)

        # Record the middle of the step
        e = (k2[0] + k3[0]) / 2
        i1, di, ir, wm = (i_s + is_new) / 2 + p.g * e, (is_new - i_s) / dt, (i_r + ir_new) / 2, (w + w_new) / 2
        panel = v2 - p.r_source * i1 - ls * di
        motor = r1 * i1 + lm * di + (m_new - m) / dt
        if any_dead:  # with the supply line itself lost, the tap sees the motor's own voltage on that line
            panel = np.where((dead == 1) & lost & (p.lost_at_supply > 0), motor + p.r_cable * i1 + lc * di, panel)
        va, vb, vc = ((panel * a.conj()).real for a in poles)
        ia, ib, ic = ((i1 * a.conj()).real for a in poles)
        vab, vbc, vca = va - vb, vb - vc, vc - va
        cu1, cu2 = 1.5 * r1 * (i1.real**2 + i1.imag**2), 1.5 * r2 * (ir.real**2 + ir.imag**2)
        fe, rub = 1.5 * p.g * (e.real**2 + e.imag**2), p.mech * (wm / W_RATED)**2
        k, last = step // per, per * ((step + 1) % per == 0)
        inertia = p.pipe_m / (np.pi / 4 * .05**2) / 9.81 / 60000  # m of head per (L/min)/s
        stored = p.j * w_new**2 / 2 + .75 * ((lc + lm) * abs(is_new)**2 + lm * abs(ir_new)**2
                                             + x * x * (g0 + g6 * (x * ipsi)**6 / 4)) if last else 0
        for c, value in enumerate((
                vab * vab, vbc * vbc, vca * vca, ia * ia, ib * ib, ic * ic, vab * ia - vbc * ic,  # two-wattmeter power
                ia, ib, ic, vab, vbc, vca, wm * 60 / (2 * np.pi), q, (k2[3] + k3[3]) / 2, power, made, suction, delivery, margin, prime,
                1 - (dead + (dead > 0)) / 3, z, tw, tf, 1.5 * (motor * i1.conj()).real, cu1, cu2, fe, rub, RHO_G * made * q,
                1.5 * p.r_cable * (i1.real**2 + i1.imag**2), brake * wm, RHO_G * friction * q, stored * last, RHO_G * inertia * q * q / 2 * last)):
            out[c, k] += value
        if control:
            wave[:, step % per] = vab, vbc, vca, ia, ib, ic, closed, 1 - (dead + (dead > 0)) / 3
            if (step + 1) % per == 0:
                ask = control(k, wave)

        # A pole can only break as its current passes through zero
        breaking = (dead < 2) & (~closed | (lost & (dead == 0)))
        if any_dead or breaking.any():
            was, now = (np.array([(i * a.conj()).real for a in poles]) for i in (i_s, is_new))
            zero = was * now <= 0
            other = np.take_along_axis(zero, ((pole + 1) % 3)[None], 0)[0]
            first = breaking & (dead == 0) & np.where(closed, zero[0], zero.any(0))
            last = breaking & (dead == 1) & ~closed & other
            if (first | last).any():
                pole = np.where(first, np.where(closed, 0, zero.argmax(0)), pole)
                u = poles[pole]
                cu = u.conj()
                dead = np.where(first, 1, np.where(last, 2, dead))
                along, across, any_dead = np.where(dead == 0, il1, 0), np.where(dead <= 1, il1, 0), True
                m_new, is_new, ir_new, x = flux(psi_s, psi_r, x)
            # A dead direction follows the motor's own flux, so it reconnects from zero current
            c, d = psi_s * cu, m_new * cu
            psi_s = np.where(dead == 0, psi_s, (d.real + 1j * np.where(dead == 1, c.imag, d.imag)) * u)
        m, i_s, i_r = m_new, is_new, ir_new

        # Slow states: water, heat, and how much of the pump is full of water
        w, q, z = w_new, np.maximum(q + dt * dq, 0), z + dt * (p.inflow - q) / 60000 / p.sump_area
        passed = (tw - tf) / p.rwf
        cooling = (tf - p.ambient) / (p.rfa * np.where(w > .5 * W_RATED, 1, p.still))
        tw, tf = tw + dt * (cu1 - passed) / p.cw, tf + dt * (cu2 + fe + rub + passed - cooling) / p.cf
        target = np.where(t < p.t_fault, p.prime0, np.where(t < p.t_recover, np.minimum(p.prime_left, p.prime0), 1))
        target = np.where(z < -p.cover, 0, target)
        prime = prime + np.clip(target - prime, -dt / p.drain, dt / p.fill)
    return out / per


def run(rows, seconds, dt=DT, window=WINDOW, workers=1, newton=2, control=None):
    """Simulate each row. Returns channel -> array (window, run); RMS voltage is per phase. window=dt gives raw waveforms.

    With workers above 1, call it from under `if __name__ == "__main__"`.
    """
    if control and workers > 1:
        raise ValueError("a controller has memory, so it must run in the same process as its pumps")
    table, per, windows = prepare(rows), round(window / dt), round(seconds / window)
    if workers > 1:
        parts = [table.iloc[k] for k in np.array_split(np.arange(len(table)), workers)]
        with ProcessPoolExecutor(workers) as pool:
            raw = np.concatenate(list(pool.map(solve, parts, *([a] * workers for a in (dt, windows, per, newton)))), axis=2)
    else:
        raw = solve(table, dt, windows, per, newton, control)
    bad = np.where(~np.isfinite(raw).all((0, 1)))[0]
    if len(bad):
        raise FloatingPointError("the solver produced a value that is not finite in these runs", bad.tolist())
    out = dict(zip(CHANNELS, raw))
    lines, currents = (np.array([out.pop(k) for k in names]) for names in (("vab2", "vbc2", "vca2"), ("ia2", "ib2", "ic2")))
    out["V_lines"], out["I_lines"] = np.sqrt(lines), np.sqrt(currents)
    out["V"], out["I"] = out["V_lines"].mean(0) / 3**.5, out["I_lines"].mean(0)
    out["pf"] = out["P"] / (3 * out["V"] * out["I"] + 1e-9)
    out["t"] = (np.arange(windows) + 1) * window
    return out
