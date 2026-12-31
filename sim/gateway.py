"""Both ends of the link: Reporter beside the supervisor, Gateway that turns frames into messages for the farmer. SIMULATION ONLY.

    python sim/gateway.py    the same faults with a good, a bad and a dead link -> link_loss.csv, link_messages.csv

The Reporter reads the supervisor and never waits for the link. A command only reaches the supervisor's normal start and
reset inputs, so every protection rule still applies to it. Limits and results: 23_messages.md
"""
from collections import deque

import numpy as np
import pandas as pd

from can_bus import SPEC, Link, decode, encode, newer
from supervisor import WINDOW

STATES, RULES, REASONS, ADVICE, COMMANDS = SPEC["states"], SPEC["rules"], SPEC["reasons"], SPEC["advice"], SPEC["commands"]
ON = ("STARTING", "RUNNING", "CONFIRMING")
TEXT = {  # reason -> severity, message
    "underload": ("warning", "The pump is probably running without water. It was stopped. Check the water level and the suction pipe."),
    "underload and advice": ("warning", "The pump is probably running without water. It was stopped. Check the water level and the suction pipe."),
    "a phase is lost": ("urgent", "One of the three supply wires is dead. The pump was stopped. Call an electrician."),
    "voltages are unbalanced": ("urgent", "The three supply voltages are uneven. The pump was stopped to protect the motor."),
    "voltage too low": ("warning", "The supply voltage is too low. The pump was stopped."),
    "voltage too high": ("warning", "The supply voltage is too high. The pump was stopped."),
    "contactor does not stay closed": ("warning", "The pump switch does not stay on. The supply may be too weak."),
    "overcurrent": ("urgent", "The pump draws far too much current and may be jammed. It was stopped. Switch off the supply before you look inside."),
    "contacts did not open": ("urgent", "The pump switch did not open. The pump may still be running. Switch off the main supply now."),
    "sensor": ("urgent", "The measurements cannot be trusted, so the pump was stopped. The sensors need a check."),
    "retry": ("info", "The pump is starting again to see whether the problem is gone."),
    "start requested": ("info", "The pump is starting."), "stopped by hand": ("info", "The pump was stopped by hand."), "reset by hand": ("info", "The pump was reset by hand."),
}


def code(rule, reason):
    """Reason code of a log entry."""
    if rule == "R0":
        return REASONS.index("sensor")
    return next((k for k, r in enumerate(REASONS) if r and (reason == r or r == "retry" and reason.startswith(r))), 0)


class Reporter:
    """Sends what the supervisor did. Its only way back into the supervisor is `start` and a one-tick `reset`."""

    def __init__(self, down, up):
        self.down, self.up = down, up
        self.seq = {"status": 0, "event": 0, "heartbeat": 0}
        self.outbox, self.dropped, self.read, self.told = deque(), 0, 0, None
        self.start, self.reset, self.refused, self.sent = True, False, [], []

    def commands(self, s):
        """Take commands before the supervisor's tick."""
        self.reset = False
        for message in self.up.receive():
            f = decode(message)
            if f is None or f.kind != "command":
                self.refused.append((s.k, "damaged"))
            elif f.a == COMMANDS["acknowledge"]:
                self.outbox = deque(e for e in self.outbox if e[0] % 256 != f.b)
            elif self.told is not None and not newer(f.seq, self.told):
                self.refused.append((s.k, "repeated"))
            elif (s.k - f.tick) % 65536 > SPEC["command_max_age_ticks"]:
                self.refused.append((s.k, "too old"))
            else:
                self.told = f.seq
                if f.a == COMMANDS["reset"]:
                    self.reset = True
                elif f.a in (COMMANDS["start"], COMMANDS["stop"]):
                    self.start = f.a == COMMANDS["start"]
                else:
                    self.refused.append((s.k, "unknown command"))

    def send(self, kind, *fields, tick):
        self.seq[kind] += 1
        self.down.send(encode(kind, self.seq[kind], *fields, tick=tick))
        self.sent.append((kind, self.seq[kind], tick))

    def report(self, s, r, advice=None):
        """After the supervisor's tick."""
        level = [min(round(100 * max(x, 0)), 255) if x == x else 0 for x in (r.ratio, r.v)]
        for e in s.log[self.read:]:
            if e["to"] != e["from"]:
                self.seq["event"] += 1
                if len(self.outbox) == SPEC["outbox"]:
                    self.outbox.popleft()
                    self.dropped += 1
                self.outbox.append((self.seq["event"], STATES.index(e["to"]) | RULES.index(e["rule"]) << 4, code(e["rule"], e["reason"]), *level, round(e["t"] / WINDOW)))
        self.read = len(s.log)
        last = s.log[-1] if s.log else {"rule": "", "reason": ""}
        self.send("status", STATES.index(s.state) | RULES.index(last["rule"]) << 4, code(last["rule"], last["reason"]), *level, tick=s.k)
        for seq, a, b, c, d, tick in list(self.outbox)[:4]:  # oldest first, again and again until acknowledged
            self.down.send(encode("event", seq, a, b, c, d, tick))
        if s.k % SPEC["frames"]["heartbeat"]["every_ticks"] == 0:
            name, sure = advice or ("", 0.)
            self.send("heartbeat", STATES.index(s.state) | (s.state in ON) << 7, bool(s.bad) | bool(self.dropped) << 1, ADVICE.index(name) if name in ADVICE else 0, round(100 * sure), tick=s.k)


class Gateway:
    """Accepts good, new frames, acknowledges events and writes messages. It cannot operate the contactor."""

    def __init__(self, down, up):
        self.down, self.up, self.k, self.silent = down, up, 0, 0
        self.latest, self.seq, self.events, self.command_seq = {}, 0, {}, 0
        self.accepted, self.refused, self.messages, self.linked = [], [], [], True

    def say(self, severity, text, tick=None):
        self.messages.append({"received_s": round(self.k * WINDOW, 1), "happened_s": None if tick is None else round(tick * WINDOW, 1), "severity": severity, "message": text})

    def command(self, name):
        """Ask for start, stop or reset, as a person pressing a button would."""
        self.command_seq += 1
        self.up.send(encode("command", self.command_seq, COMMANDS[name], tick=max((f.tick for f in self.latest.values()), default=0)))

    def tick(self):
        self.k += 1
        self.silent += 1
        for message in self.down.receive():
            f = decode(message)
            if f is None:
                self.refused.append((self.k, "damaged"))
                continue
            if f.kind == "event":
                self.up.send(encode("command", 0, COMMANDS["acknowledge"], f.seq))
                if self.events.get(f.seq) == f.tick:
                    self.refused.append((self.k, "repeated"))
                    continue
                self.events[f.seq] = f.tick
                reason = REASONS[f.b]
                if reason in TEXT:
                    self.say(*TEXT[reason], f.tick)
                if STATES[f.a & 15] == "LOCKOUT" and reason != "contacts did not open":
                    self.say("urgent", "The pump stays off until someone checks it and presses reset.", f.tick)
            else:
                old = self.latest.get(f.kind)
                if old and not newer(f.tick, old.tick, 65536):  # the tick always grows, also over a long silence
                    self.refused.append((self.k, "repeated"))
                    continue
                self.latest[f.kind] = f
            self.silent = 0
            self.accepted.append((self.k, f))
            if not self.linked:
                self.linked = True
                self.say("info", "The connection to the pump is back.")
        if self.silent >= SPEC["link_timeout_ticks"] and self.linked:
            self.linked = False
            self.say("warning", "No connection to the pump. Its protection keeps working on its own.")


# ---------------------------------------------------------------- the same faults over different links

def random_faults(names, share, seed):
    rng = np.random.default_rng(seed)
    table = [set(np.array(names)[rng.random(len(names)) < share]) for _ in range(4000)]
    return lambda tick: table[tick]


LINKS = {
    "good link": lambda seed: lambda tick: (),
    "all frames lost": lambda seed: lambda tick: ("lose",),
    "30% lost": lambda seed: random_faults(["lose"], .3, seed),
    "30% damaged": lambda seed: random_faults(["corrupt"], .3, seed),
    "delayed, repeated, reordered, replayed": lambda seed: random_faults(["delay", "duplicate", "reorder", "replay"], .3, seed),
    "off from 5 s to 20 s": lambda seed: lambda tick: ("lose",) if 25 <= tick < 100 else (),
}


def main():
    from protect import CASES, IDEAL, SITE, Loop, frozen_limits, learn, nominal, run
    faults = ["healthy", "dip, then water lost", "water lost for good", "jammed while running", "phase lost"]
    jobs = [(c, k) for c in faults for k in LINKS]
    pump = nominal()
    ref = learn([pump])[0]
    pairs = []
    for n, (_, k) in enumerate(jobs):
        down, up = Link(LINKS[k](n), n), Link(LINKS[k](1000 + n), n)
        pairs.append((Reporter(down, up), Gateway(down, up)))
    loop = Loop([IDEAL | {"noise_seed": faults.index(c)} for c, _ in jobs], [ref] * len(jobs), [SITE] * len(jobs), frozen_limits(), links=pairs)
    out = run([pump | CASES[c] for c, _ in jobs], 26, control=loop)
    history = pd.DataFrame(loop.ticks).set_index(0)
    states = {n: dict(zip((g[1] / WINDOW).round().astype(int), g[3])) for n, g in history.groupby(level=0)}
    rows, messages = [], []
    for n, (c, k) in enumerate(jobs):
        reporter, gateway = pairs[n]
        good = c, "good link"
        base, s = loop.sup[jobs.index(good)], loop.sup[n]
        moves = lambda j: [(t, what) for m, t, what in loop.contacts if m == j]
        wrong = sum(STATES[f.a & 15] != states[n][f.tick] for _, f in gateway.accepted if f.kind != "event")
        told = {f.seq for _, f in gateway.accepted if f.kind == "event"}
        delay = [(k_ - f.tick) * WINDOW for k_, f in gateway.accepted if f.kind == "event"]
        rows.append({"fault": c, "link": k, "same_decisions": s.log == base.log, "same_contact_motion": moves(n) == moves(jobs.index(good)),
                     "same_water_pumped": bool((out["Q"][:, n] == out["Q"][:, jobs.index(good)]).all()), "states_shown_wrong": wrong, "events": reporter.seq["event"], "events_received": len(told),
                     "slowest_alert_s": max(delay, default=np.nan), "frames_refused": len(gateway.refused), "waiting_events": len(reporter.outbox), "events_dropped": reporter.dropped})
        messages += [{"fault": c, "link": k} | m for m in gateway.messages]
    d = pd.DataFrame(rows)
    from dynamic import OUT
    d.round(2).to_csv(OUT / "link_loss.csv", index=False)
    pd.DataFrame(messages).to_csv(OUT / "link_messages.csv", index=False)
    pd.set_option("display.width", 250, "display.max_columns", 20, "display.max_colwidth", 110)
    print(d.round(2).to_string(index=False))
    print(pd.DataFrame(messages).query("fault == 'dip, then water lost' and link in ['good link', 'off from 5 s to 20 s', 'all frames lost']").to_string(index=False))


if __name__ == "__main__":
    main()
