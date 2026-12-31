# Phase 9 | Messages to the farmer

**Simulation only. No real bus, controller or phone was used.** Code: [can_bus.py](sim/can_bus.py), [gateway.py](sim/gateway.py). Frames: [can_frames.json](configs/can_frames.json).

The [supervisor](19_protection.md) protects the pump on its own. This phase adds messages. **A bad or dead connection must never change what the protection does.**

- **Three frames go out:** status every 0.2 s, an event whenever the state changes, and a heartbeat every second. Each has a counter, a time and a checksum.
- **Events are repeated** until the gateway confirms them. Up to 32 can wait.
- **Commands are only button presses.** Start, stop and reset go to the supervisor's normal inputs, so every protection rule still applies. Old and repeated commands are refused.
- **The link is a queue in memory.** It says nothing about the timing or wiring of a real CAN bus.

## Limits, written before the study was run (31 December 2026)

Five faults, each over six links: good, dead, 30% of frames lost, 30% damaged, 30% late, repeated, reordered or replayed, and off from 5 s to 20 s. The [unit tests](tests/test_can_gateway.py) of frames and commands had already passed.

| Check | Pass if |
|---|---|
| **P5** Protection does not depend on the link | Decisions, switch movements and pumped water are the same on every link |
| **P6** No wrong state is shown | Every accepted state equals the supervisor's state at that moment |
| Every event arrives | All of them, on every link that works at the end of the run |
| Speed on a good link | At most 0.4 s from the event to the message |
| Dead link | The farmer is told that there is no connection within 2.4 s |

Limits are not changed afterwards.

---

## Results

Tables: [every fault and link](results/link_loss.csv), [every message](results/link_messages.csv).

| Check | Observed | Verdict |
|---|---|---|
| **P5** Protection does not depend on the link | Same decisions, switch movements and water in all 30 runs | **Pass** |
| **P6** No wrong state is shown | 0 wrong states | **Pass** |
| Every event arrives | All events on all five working links | Pass |
| Speed on a good link | In the same 0.2 s step | Pass |
| Dead link | Reported after 2.0 s | Pass |

| Link | Slowest message about an event |
|---|---:|
| Good | under 0.2 s |
| 30% lost | 0.6 s |
| 30% damaged, or late and repeated | 0.4 s |
| Off from 5 s to 20 s | 14.0 s, right after the connection came back |
| Dead | Never. The farmer only sees "No connection to the pump. Its protection keeps working on its own." |

**Example, water lost after a dip:** the pump is stopped at 9.2 s on every link. On a good link the farmer reads "The pump is probably running without water. It was stopped. Check the water level and the suction pipe." at once. With the link off from 5 s to 20 s the same message comes at 20.2 s and says that it happened at 9.2 s.

## What this does not show

- **Timing on a real bus.** A real controller has bus traffic, shared wiring and its own delays.
- **Security.** The checksum finds damaged frames, not forged ones. Anyone on the bus could send a valid reset. A real device needs signed commands.
- **A phone or SMS service.** Messages are only written to a table.
