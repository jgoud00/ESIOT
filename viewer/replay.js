// Playback logic without any drawing, so that it can be tested alone (tests/test_replay.py).
"use strict";

class Replay {
  constructor(run) {
    this.run = run;
    this.t = 0;
    this.speed = 1;
    this.playing = false;
  }
  get end() { return this.run.seconds; }

  // Time comes from the clock, never from the number of frames drawn. A slow or dropped frame changes nothing.
  advance(realSeconds) {
    if (!this.playing) return;
    this.seek(this.t + realSeconds * this.speed);
    if (this.t >= this.end) this.playing = false;
  }
  seek(t) { this.t = Math.min(Math.max(t, 0), this.end); }

  // Value number k covers the time from k*step to (k+1)*step
  index(t = this.t) { return Math.min(Math.max(Math.ceil(t / this.run.step - 1e-6) - 1, 0), this.run.channels.V.length - 1); }
  value(name, t = this.t) { return this.run.channels[name][this.index(t)]; }

  // Running totals (shaft angle, litres) are known at the end of each step and move evenly in between
  total(name, t = this.t) {
    const c = this.run.channels[name], k = this.index(t), before = k ? c[k - 1] : 0;
    return before + (c[k] - before) * Math.min(Math.max(t / this.run.step - k, 0), 1);
  }
  static last(list, t, key = "t") {
    let found = null;
    for (const e of list) { if (e[key] <= t + 1e-6) found = e; else break; }
    return found;
  }
  state(t = this.t) { return Replay.last(this.run.events, t) || { t: 0, state: "IDLE", rule: "", reason: "" }; }
  rule(t = this.t) { return Replay.last(this.run.events.filter(e => e.rule), t); }
  advice(t = this.t) { return Replay.last(this.run.advice, t); }
  ratio(t = this.t) { const k = Math.floor(t / this.run.tick + 1e-6) - 1; return k < 0 ? null : this.run.ratio[Math.min(k, this.run.ratio.length - 1)]; }
  messages(t = this.t) { return this.run.messages.filter(m => m.received_s <= t + 1e-6); }
  // Exact, from the log of contact movements and not from the 20 ms values
  closed(t = this.t) { const c = Replay.last(this.run.contacts.filter(e => e.what !== "current stopped"), t); return !!c && c.what === "contacts closed"; }
}

if (typeof module !== "undefined") module.exports = { Replay };
