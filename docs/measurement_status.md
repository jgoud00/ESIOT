# Phases 6 and 7 | Real measurements

**Closed on 31 December 2026 without measurements, by decision. The project stays simulation only.**

| Phase | Needs | Status |
|---|---|---|
| 6 Matching measurements | Recordings of this pump: voltage, current, speed, flow and pressure, running normally and dry | **Not done.** The collection has none |
| 7 Calibrate and validate | The recordings of Phase 6 | **Not possible** without them |

The [coverage table](../research/level5/coverage.csv) lists 30 combinations of condition and signal for the Pedrollo F 32/160B: nominal, fixed-frequency voltage sweep, hydraulic load change, dry-run onset, sag recovery. **None has an independent recording.** The other machines in the collection are different pumps, so they cannot stand in for it.

A [possible source](#a-lead-found-on-1-january-2027) was found later.

No files were made for a calibration that did not happen. The [request draft](../research/level5/step2c/data_request.md) is unsent.

## What this means for every claim

- **Level 5 is not reached** and may not be claimed for any signal or condition.
- "Validated", "accurate" and "proven on a pump" may not be used. "In simulation, with assumed values" must be.
- The largest unknown is the power the pump draws when dry. Published figures for other pumps run from 0.29 to 0.61 of normal ([list](../16_results.md)). The [improved rules](../21_improvements.md) set each pump's limit without a dry test, so a dry pump that draws more power than its limit is **missed**.
- Reopening these phases needs new recordings, kept apart by session before any fitting, as the [roadmap](../13_project_record_and_roadmap.md) describes.

## A lead found on 1 January 2027

Two papers report a farm near Irbid, Jordan, that used **this exact pump**. Both were read in full text. The phases stay closed until recordings are in hand.

| Source | What it confirms |
|---|---|
| [Sheline, Grant et al., 2026](https://doi.org/10.1016/j.atech.2026.102147), pages 7, 8, 15, 16 | Pedrollo F32/160B, 2.2 kW, three-phase IE3. One field on solar power with a variable-speed drive, one on the grid with a Carlo Gavazzi EM24 meter. Flow and pressure sensors. "Data will be made available on request" |
| Van de Zande et al., ASME IDETC 2024, pages 6 and 7 | Same pump model. Flow on the main line every 5 s, pressure after each valve, 7 May to 25 July 2023 |

- **Probably one set of recordings, not two.** Same region, pump, sensors, months and authors. They may not be counted as independent sessions until the authors say so.
- **Not stated:** whether voltage, current and power were saved or only energy, how often, the supply voltage and frequency, and any dry run. Neither paper reports a dry run.
- **Even with the data, both phases could only be done in part.** It could check steady power against flow and pressure. It could not check starting, dips, speed or, without a recorded event, dry running.
- **The published chart cannot be used as a check.** Figure 4a of the first paper, read by eye, gives about 980 MJ/ha for 16,500 m³/ha on the grid field. That is 0.017 kWh/m³, enough to lift water only 6 m without any loss. This pump makes about 30 m at those flows, and the simulation gives about 0.3 kWh/m³. The unit or the scaling of the chart needs an explanation from the authors.
- **It already helped once:** its section flows of 75 to 90 L/min are lower than any healthy run here, which exposed a [limit of the protection](../21_improvements.md).

## A second search, 1 January 2027

A wider search of public datasets found **no recording of this pump, and no recording of an identified pump with voltage and current, normal and dry**. Three new sources were checked by their public descriptions only. No data file was opened.

| Source | What it has | Why it does not reopen the phases |
|---|---|---|
| [AI-NILM, irrigation pumps in China](https://doi.org/10.21227/bf5a-th71) | Three-phase RMS voltage and current, about 10 readings a second, 42.5 hours, pumps of 7.5 to 18 kW | Larger, unnamed pumps. No dry run, flow or power. It could show how the current of a real pump follows its supply voltage, as a separate case. The search reported that the files need an IEEE DataPort subscription |
| [Water supply pumps of a university](https://doi.org/10.5281/zenodo.13808085) | A year of power and pressure readings | The search reported one-minute means and no voltage or dry run |
| [Small pump with an ESP32](https://github.com/Ashish-1506/water-pump-digital-twin-edge-ml) | Three sessions labelled dry run and three normal, one current sensor | Pump not named, no voltage. The licence is unclear: "MIT" and "All rights reserved" in the same section. "Below 0.4 A" is a class description, not a measured result |

The household pump in that search, 0.40 of normal power when dry, was [already in the list](../16_results.md).
