# Model card | Advisory fault naming

**Simulation only. Never use it to protect a real pump.**

| Item | Value |
|---|---|
| Purpose | Names a likely fault for the farmer. It cannot open or close the contactor |
| Type | Logistic regression, 30 inputs, 6 names, 186 numbers, 7 kB file |
| Inputs | Mean, slope and spread over 1 s of ten signals worked out from three voltages and three currents, compared with values learned at commissioning |
| Never used as input | Speed, flow, pressure, temperature, fault times, labels, run numbers |
| Training data | 60 simulated pumps, 18 runs each. 20 other pumps for choosing settings, 20 for one test. [Split](../configs/synthetic_split.json) |
| Excluded from training | Supply below 87% of rated voltage |
| Test score | Macro-F1 0.71 (0.68–0.75). Rules alone 0.57 |
| Says UNKNOWN | Below 69% confidence, with missing values, or far outside the training range. 50% of test windows |
| Wrong when it answers | 3.8% of windows |
| Time for one answer | About 10 µs on a PC. Not measured on a controller |

## Do not rely on it for

- Telling a restricted outlet from a restricted suction pipe. Both are shown as "abnormal load, inspect".
- Any other pump, or any real pump.
- Wear, bearing damage or cavitation noise. They were never simulated with an electrical signature.

Results and limits: [22 Diagnosis](../22_diagnosis.md). Rebuild: `python sim/train.py data`, then `fit`, `test`, `loop`.
