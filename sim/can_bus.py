"""Frames, their checks and a virtual link that can fail on purpose. SIMULATION ONLY. Specification: configs/can_frames.json

The link is an in-memory queue stepped by the 200 ms tick. It says nothing about bus arbitration or the timing of a real controller.
"""
import json
import struct
from collections import namedtuple

import numpy as np

from small_test import ROOT

SPEC = json.loads((ROOT / "configs/can_frames.json").read_text(encoding="utf8"))
ID = {k: int(v["id"], 16) for k, v in SPEC["frames"].items()}
KIND = {v: k for k, v in ID.items()}
LAYOUT = ">BBBBBH"
Frame = namedtuple("Frame", "kind seq a b c d tick")


def crc8(data):
    c = 0xFF
    for byte in data:
        c ^= byte
        for _ in range(8):
            c = (c << 1 ^ 0x1D if c & 0x80 else c << 1) & 0xFF
    return c ^ 0xFF


def encode(kind, seq, a=0, b=0, c=0, d=0, tick=0):
    """-> (identifier, 8 bytes)"""
    data = struct.pack(LAYOUT, seq % 256, a, b, c, d, tick % 65536)
    return ID[kind], data + bytes([crc8(ID[kind].to_bytes(2, "big") + data)])


def decode(message):
    """-> Frame, or None if the identifier, length or checksum is wrong"""
    number, data = message
    if number not in KIND or len(data) != 8 or crc8(number.to_bytes(2, "big") + data[:7]) != data[7]:
        return None
    return Frame(KIND[number], *struct.unpack(LAYOUT, data[:7]))


def newer(a, b, size=256):
    """How far a counter moved on from b, or 0 if it did not (older or equal), allowing for wraparound."""
    step = (a - b) % size
    return step if step < size // 2 else 0


class Link:
    """One direction. fault(tick) -> set of: "lose", "corrupt", "delay", "duplicate", "reorder", "replay"."""

    def __init__(self, fault=lambda tick: (), seed=0):
        self.fault, self.rng, self.queue, self.old, self.tick = fault, np.random.default_rng(seed), [], [], 0
        self.counts = {"sent": 0, "lost": 0, "corrupted": 0}

    def send(self, message):
        now = self.fault(self.tick)
        self.counts["sent"] += 1
        if "lose" in now:
            self.counts["lost"] += 1
            return
        if "corrupt" in now:
            number, data = message
            k = self.rng.integers(64)  # one flipped bit
            data = bytes(x ^ (1 << (k % 8) if j == k // 8 else 0) for j, x in enumerate(data))
            message = number, data
            self.counts["corrupted"] += 1
        self.old = (self.old + [message])[-40:]
        due = self.tick + (int(self.rng.integers(1, 6)) if "delay" in now else 0)
        self.queue += [(due, message)] * (2 if "duplicate" in now else 1)
        if "replay" in now:
            self.queue.append((due, self.old[0]))

    def receive(self):
        """Everything that has arrived by now. Call once per tick."""
        here = [m for due, m in self.queue if due <= self.tick]
        self.queue = [(due, m) for due, m in self.queue if due > self.tick]
        if "reorder" in self.fault(self.tick):
            here = here[::-1]
        self.tick += 1
        return here
