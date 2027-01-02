# Phase 10 | The 3D replay

**Simulation only. No real pump was filmed or measured.**

**Open [viewer/index.html](viewer/index.html) in a browser.** It works without a network and without installing anything.

It plays back seven recorded runs. Nothing is calculated in the browser.

| Run | What it shows |
|---|---|
| A | A dip in the supply. The pump recovers and keeps running |
| B | The same dip, then the water is lost. The pump is stopped, tried again twice and locked off |
| C | The same as B with a dead connection. The pump is protected in the same way, but the farmer gets no alert |
| D | The suction pipe is 90% closed |
| E | The outlet valve is shut while the pump is full of water |
| F | A healthy pump at 160 L/min, protected by a simple current limit. It is stopped by mistake |
| G | The same healthy pump with its own power limit. It keeps running |

You can pause, jump, slow down to 1/20 and lay a second run over the first. **F against G shows why the project uses power.** **D and E look almost the same in the electrical curves.** That is why the [adviser](22_diagnosis.md) only says "abnormal load, inspect" for both.

![Run F, stopped by a current limit, over run G](docs/images/replay_f.png)

![Run B just after the trip, compared with run A](docs/images/replay_b.png)

## Checks

| Check | Result |
|---|---|
| Opens from the disk with every network name blocked | Pass, in Chrome ([A](docs/images/replay_a.png), [B](docs/images/replay_b.png), [C](docs/images/replay_c.png), [E](docs/images/replay_e.png)) |
| Pause, jump, slow playback and dropped frames show the same values and events | Pass ([test](tests/test_replay.py)) |
| Every state change and switch movement appears at its recorded time | Pass |
| A and B are the same until the water is lost | Pass |
| B and C differ only in the messages | Pass |
| F and G are the same until the current limit stops the pump | Pass |

## What is real and what is drawn

- **Recorded:** curves (one value every 20 ms, with the highest current of each cycle), states, rules, switch movements, messages, water level.
- **Only drawn:** sizes are not to scale, the shaft turns 40 times slower than recorded, and the drops only show the direction and amount of flow.
- **The first stop in D and E gives the wrong message.** Both say "probably running without water". In D there is some water, and in E the pump is full. Stopping is right in both cases.
- **One departure from the plan:** it named Three.js. The viewer uses the browser's own WebGL instead, so nothing had to be downloaded.

## Rebuild

```powershell
& "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup --python scripts/build_pump_model.py
python sim/export_replay.py      # about 2 minutes
python -m pytest tests/test_replay.py
```
