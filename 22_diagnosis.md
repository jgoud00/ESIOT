# Phase 8 | Naming the fault

**Simulation only. No real pump was tested.** Code: [diagnosis.py](sim/diagnosis.py), [train.py](sim/train.py). Data split: [synthetic_split.json](configs/synthetic_split.json).

The [supervisor](19_protection.md) already stops the pump. This phase asks a smaller question: **can a compact model tell the farmer what is wrong, better than the supervisor's own rules can?** It only advises. It cannot open or close the contactor.

- **Six names:** healthy, dry run, outlet restricted, suction restricted, jam, supply fault. If it is unsure, it answers UNKNOWN.
- **Inputs:** ten electrical signals over the last second, compared with values learned at commissioning. Never speed, flow, pressure, fault times, labels or run numbers.
- **Data:** 1,800 simulated runs of 100 pumps: 60 for training, 20 for choosing settings, 20 for one final test. No pump is in two groups.
- **Harder test:** supply voltages below 87% are removed from training and tested separately.
- **Left out on purpose:** the change since the run began. In this simulation the flow only changes when a fault begins, so that input would give the answer away. Current harmonics are also left out, because the simulated pump makes no cavitation noise.

## Limits, written before training (31 December 2026)

| Check | Pass if |
|---|---|
| Better than rules | Macro-F1 on test pumps is higher than naming by rules, and the 95% ranges do not overlap |
| **H4**, naming a restricted outlet | F1 at least 0.60, and at most 30% of its windows given another name. Otherwise it may only be reported as "abnormal load, inspect" |
| Small against large model | The small model loses at most 5 points of macro-F1 |
| Learned current I_ref(V) | Within 5% at normal load in 95% of healthy windows |
| Authority | With the advice switched on, R0 to R3 trips come at the same moment and no healthy pump is stopped |
| Missing model, missing values, values far outside training | No advice or UNKNOWN |

The test pumps are scored once, after everything is chosen. Limits are not changed afterwards.

---

## Results

Tables: [scores](results/diagnosis_metrics.csv), [which name was given](results/diagnosis_confusion.csv), [advice in the loop](results/diagnosis_loop.csv). Model: [diagnosis_model.json](results/diagnosis_model.json), [model card](results/model_card.md).

| Check | Observed | Verdict |
|---|---|---|
| Better than rules | Macro-F1 0.71 (0.68–0.75) against 0.57 (0.53–0.59) | **Pass** |
| **H4**, restricted outlet | F1 0.44, and 51% of its windows given another name | **Fail** |
| Small against large model | 0.71 against 0.72, with 186 numbers against 6,534 | Pass |
| Learned current | 94.8% of windows within 5% | **Fail**, narrowly |
| Authority | In 360 runs, each with and without advice, every trip came at the same moment. No healthy pump was stopped | Pass |
| Missing or strange input | No advice or UNKNOWN ([test](tests/test_feature_isolation.py)) | Pass |

The model is a logistic regression. Macro-F1 is the average score over the six names, where 1 is perfect. The ranges come from redrawing the 20 test pumps.

F1 for each name on the test pumps:

| Name | Can the rules name it? | Model F1 | Low voltage, never trained |
|---|---|---:|---:|
| Jam | Yes | 1.00 | 1.00 |
| Supply fault | Yes | 0.92 | 0.96 |
| Dry run | Yes | 0.89 | 0.93 |
| Healthy | Yes | 0.79 | 0.85 |
| Outlet restricted | No | 0.44 | 0.28 |
| Suction restricted | No | 0.25 | 0.17 |

## What this means

- **The two restrictions cannot be told apart from current and voltage.** Both only reduce the load, as a normal low flow does. H4 failed, so both are shown as "abnormal load, inspect".
- **It answers only half of the time.** Otherwise it says UNKNOWN. When it does answer, 3.8% of its names are wrong. The rules always answer.
- **Dry run, jam and supply fault are named well, but the supervisor already recognises them.** The model adds little for the farmer.
- **The advice never stopped a pump earlier.** The supervisor's own underload rule was always at least as fast.
- **Voltage compensation did not help the naming.** Without it the score on the validation pumps was 0.698 instead of 0.701 ([comparison](results/diagnosis_inputs.csv)).
- All pumps, faults and labels are simulated. These scores say nothing about a real pump.
