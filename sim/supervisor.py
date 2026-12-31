"""The protection supervisor: the only part allowed to ask for the contactor to open or close. SIMULATION ONLY.

It is called once per 200 ms window with the readings of that window and answers "keep the contactor energised?".
Rules, states and timer resets: 19_protection.md, improvements: 21_improvements.md. Thresholds: configs/protection.json
"""
from types import SimpleNamespace

from acquisition import CHECKS, RULES
from plant import WINDOW

ON = ("STARTING", "RUNNING", "CONFIRMING")
LATCHED = ("LOCKOUT", "SENSOR_FAULT")
R = SimpleNamespace(**RULES)


def ticks(seconds):
    return round(seconds / WINDOW)


class Supervisor:
    def __init__(self, limit, restart_s=R.start_s):
        self.limit = limit  # underload limit, share of the healthy signal
        self.restart_s = restart_s  # wait after a sag opened the contactor for a moment; Phase 4 used the full start_s
        self.improved = restart_s < R.start_s
        self.state, self.k, self.log, self.bad = "IDLE", 0, [], ""
        self.tries, self.again, self.reset_held, self.told = 0, False, False, None
        self.clear()

    @property
    def on(self):
        return self.state in ON

    def clear(self):
        """Timers of the current start. The retry count is kept."""
        self.closed_for = self.open_for = self.low = self.high = self.uneven = self.over = 0
        self.under = self.advised = self.backwards = self.healthy = self.waited = self.uncal = self.misfit = self.leak = self.blind = 0
        self.wait = ticks(R.start_s)
        self.since_sag = ticks(R.sag_grace_s)

    def go(self, state, rule="", reason=""):
        self.log.append({"t": round(self.k * WINDOW, 6), "from": self.state, "to": state, "rule": rule, "reason": reason})
        if (state in ON) != self.on or state in ("IDLE", "RETRY"):
            self.clear()
        self.state = state

    def trip(self, rule, reason, again):
        self.again = again
        self.go("TRIP", rule, reason)

    def invalid(self, r, closed):
        """R0: failed self-check, or readings that contradict each other or the contact position."""
        self.backwards = self.backwards + 1 if closed and r.backwards and min(r.lines) > R.live_line and r.v_low >= R.under_v else 0
        if r.bad:
            return r.bad
        if closed and r.v >= R.under_v and max(r.lines) < R.dead_line:
            return "no current although the contacts are closed"
        if closed and r.v < .1 and max(r.lines) > R.live_line:
            return "no voltage although current flows"
        # The current goes on for some milliseconds after the contacts part, so one window proves nothing
        self.leak = self.leak + 1 if r.contact <= 0 and max(r.lines) > R.live_line else 0
        if self.leak >= 2:
            return "current although the contacts are open"
        if self.backwards >= ticks(CHECKS["wiring_s"]):
            return "channels swapped"
        # Phase 5b: small but lasting contradictions. `misfit` is NaN if the motor was not learned at this voltage
        steady = closed and self.closed_for >= self.wait and r.v_low >= R.under_v and r.v <= R.over_v and r.unbalance <= R.unbalance and max(r.lines) <= R.over_i
        self.uncal = self.uncal + 1 if steady and self.improved and max(r.sums) > CHECKS["small_sum"] else 0
        self.misfit = self.misfit + 1 if steady and abs(r.misfit) > CHECKS["misfit"] else 0
        if self.uncal >= ticks(CHECKS["slow_s"]):
            return "three channels do not quite add to zero"
        if self.misfit >= ticks(CHECKS["slow_s"]):
            return "current and voltage do not fit this motor"
        return ""

    def tick(self, r, start=True, reset=False, advice=None):
        """r: readings of the last window, plus `ratio` and `contact` (share of the window with contacts closed).

        advice is (fault name, confidence) from a classifier, or None.
        """
        self.k += 1
        pressed, self.reset_held = reset and not self.reset_held, reset
        closed, normal = r.contact >= 1, R.under_v <= r.v <= R.over_v and r.v_low >= R.under_v
        self.bad = self.invalid(r, closed)
        if (advice and advice[0]) != self.told:
            self.told = advice and advice[0]
            if advice:
                self.log.append({"t": round(self.k * WINDOW, 6), "from": self.state, "to": self.state, "rule": "R5",
                                 "reason": f"advice: {advice[0]} {advice[1]:.2f}"})

        if self.state in LATCHED:
            if pressed and not self.bad and r.contact <= 0:
                self.tries = 0
                self.go("IDLE", "", "reset by hand")
        elif self.bad:
            self.go("SENSOR_FAULT", "R0", self.bad)
        elif self.state == "TRIP":
            self.waited += 1
            if r.contact <= 0 and max(r.lines) < R.dead_line:
                self.go("RETRY" if self.again and self.tries < R.retries else "LOCKOUT", "", "contacts open")
            elif self.waited >= ticks(R.contact_s):
                self.go("LOCKOUT", "", "contacts did not open")
        elif not start:
            if self.state != "IDLE":
                self.go("IDLE", "", "stopped by hand")
        elif self.state == "IDLE":
            if normal:
                self.go("STARTING", "", "start requested")
        elif self.state == "RETRY":
            self.waited = self.waited + 1 if normal else 0
            if self.waited >= ticks(R.cooldown_s):
                self.tries += 1
                self.go("STARTING", "", f"retry {self.tries}")
        else:
            self.watch(r, closed, advice)
        return self.on

    def watch(self, r, closed, advice):
        """R1 to R4 while the contactor is asked to be closed."""
        if closed:
            self.closed_for, self.open_for = self.closed_for + 1, 0
        else:
            if self.closed_for >= self.wait:  # it was running until now
                self.wait = ticks(self.restart_s)
            self.closed_for, self.open_for = 0, self.open_for + 1
            if self.open_for > ticks(R.coast_s):
                self.wait = ticks(R.start_s)
        armed = self.closed_for > self.wait
        sag = r.v_low < R.under_v
        self.since_sag = 0 if sag else self.since_sag + 1
        self.low, self.high = (n + 1 if out else 0 for n, out in ((self.low, r.v < R.under_v), (self.high, r.v > R.over_v)))
        self.uneven = self.uneven + 1 if armed and r.unbalance > R.unbalance else 0
        self.over = self.over + 1 if armed and max(r.lines) > R.over_i else 0
        steady = armed and not sag and r.v <= R.over_v
        self.blind = 0 if steady else self.blind + 1
        if steady:
            self.under = self.under + 1 if r.ratio <= self.limit else 0
        elif not self.improved or self.blind > ticks(R.coast_s + self.restart_s):  # a short sag proves nothing, so the count waits
            self.under = 0
        believed = advice and advice[0] == "DRY_RUN" and advice[1] >= R.advised_confidence
        self.advised = self.advised + 1 if steady and believed and r.ratio <= R.advised_limit else 0

        if closed and min(r.lines) < R.dead_line and max(r.lines) > R.live_line:
            self.trip("R1", "a phase is lost", again=False)
        elif self.uneven >= ticks(R.unbalance_s):
            self.trip("R1", "voltages are unbalanced", again=False)
        elif self.low >= ticks(R.supply_s):
            self.trip("R1", "voltage too low", again=not self.over)  # a jam can pull a weak supply down, so do not retry into it
        elif self.high >= ticks(R.supply_s):
            self.trip("R1", "voltage too high", again=True)
        elif self.open_for > ticks(R.close_s):
            self.trip("R1", "contactor does not stay closed", again=True)
        elif self.over and (self.since_sag > ticks(R.sag_grace_s) or self.over >= ticks(R.supply_s)):  # repeated sags cannot hide a jam
            self.trip("R2", "overcurrent", again=False)
        elif self.under >= ticks(R.confirm_s):
            self.trip("R3", "underload", again=True)
        elif self.advised >= ticks(R.confirm_s):
            self.trip("R4", "underload and advice", again=True)
        else:
            state = "STARTING" if self.closed_for < self.wait else "CONFIRMING" if self.under or self.advised else "RUNNING"
            if state != self.state:
                self.go(state, "", "" if closed else "the contactor opened by itself")
            self.healthy = self.healthy + 1 if state == "RUNNING" else 0
            if self.healthy >= ticks(R.healthy_s):
                self.tries = 0
