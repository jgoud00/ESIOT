# Phase 1 | Is the comparison new?

**31 December 2026 · Rapid search, not a systematic review**

**Verdict:** The question is still usable, but the claim must be narrow. Active-power dry-run protection is already sold and patented. Voltage-compensated power-factor protection is also patented. No source found here measures how fixed current, voltage-adjusted current and active power compare for dry-run detection when **both supply voltage and water load** change.

## What the paper can say

> Active-power and power-factor protection against dry running are established. This paper measures, on one simulated farm pump, how fixed-current, voltage-adjusted-current and active-power limits trade false trips against missed dry runs as supply voltage and water load change.

Do not write "first", "novel method" or "no one has done this".

## Closest sources

| Source | What it already covers | What it leaves open |
|---|---|---|
| [Siemens SIMOCODE white paper, 2020](https://assets.new.siemens.com/siemens/assets/api/uuid:d5f830cc-69a2-4a1b-9fa6-ed70dc1f30d9/simocode-white-paper-teil-partl-i-ii.pdf) (vendor) | Power-based dry-run trip, tested on four real pumps at different flows. Needs power at minimum flow below 80% of power at best flow | No comparison with current and no voltage sweep found in the text |
| [Rahmawan et al., 2026](https://bestijournal.org/index.php/go/article/download/383/360) (journal) | Real 125 W household pump. When dry, current fell 42% and power fell 60%. Compared current-only and power-based features | All methods scored 100% on 12 test samples. One session per condition. Voltage and power factor were not recorded |
| [Franklin Electric, US4703387, 1987](https://patents.google.com/patent/US4703387A/en) (patent) | Shows power factor at half load shifting with voltage for five motors at 103, 115 and 127 V, and compensates for it to avoid false trips | Power factor only. No false-trip or missed-trip rates |
| [Environment One, US8678303, 2014](https://patents.google.com/patent/US8678303B2/en) (patent) | Power fell from about 750 W to 460 W when dry; current changed only about 3% | One example. No voltage compensation described |
| [Sinthusonthishat, 2019](https://ph02.tci-thaijo.org/index.php/ET/article/download/243929/165433/849323) (journal, Thai) | Real 3.7 kW motor, no load to full load, balanced and unbalanced voltage. Average input power estimated load best in every voltage condition | Load estimation, not pumps or dry running. Accuracy fell well above rated voltage, which the author links to core saturation |
| P012, Tsvetkov (journal) | Power reference with voting on an irrigation station; 140 bench tests | No voltage sweep reported in the evidence held here |

## What this changes

1. **The expected result is not a surprise.** Makers already prefer power. The useful output is *how much* better it is, and *where* current fails.
2. **Power factor is the missing competitor.** It uses the same two sensors and has the oldest voltage-compensation patent found. Reviewers are likely to ask for it. It was added before the Phase 2 limits were fixed.
3. **Dry-run load can be checked against real pumps.** Siemens (PDF page 11, table 3.1) measured a KSB 40-25-160 pump on a **2.2 kW** motor, the same motor rating as ours: 1095 W at best flow, 830 W at minimum flow, 796 W with no flow but full of water, and **314 W dry** (29% of best flow). It is one dry reading on a different, lightly loaded pump with a trimmed impeller. The household pump above drew 40% when dry. Use both as sanity checks, not calibration.
4. **Test high voltage carefully.** Both the small test and the Thai study point to saturation as the hard case.

## Search limits

- Searched: the project's 4,495 saved records (keyword filter), Crossref, Semantic Scholar, general web and Google Patents.
- Terms: dry run/dry running/underload with active power, power factor, current, voltage variation, sensorless, submersible and irrigation pump, simulation.
- OpenAlex refused every query and Semantic Scholar refused most (rate limits). IEEE Xplore, Scopus and Google Scholar were **not** searched directly.
- **Checked on 1 January 2027:** a search of OpenAlex, a public index that includes IEEE and Elsevier papers, with eight phrases. 400 hits gave nine on pumps with dry running and voltage or power. None compares the signals. IEEE Xplore and Scopus were still not searched directly.
- **Unread:** Harihara's Texas A&M dissertation, [*Sensorless Fault Diagnosis of Centrifugal Pumps*](https://core.ac.uk/download/79653716.pdf). Its contents list a dry-running section and its abstract says the method is insensitive to supply variations. Both sites that hold it refuse automated reading. An [open chapter by the same authors](https://doi.org/10.5772/26439) was searched: the method compares the harmonics of the current with a model, and the chapter has no result for dry running and no comparison with power limits. So it is a different kind of method, but the dissertation itself should be read.
- [Jorkesh and Poshtan, 2021](https://doi.org/10.1049/smt2.12068) is not a competitor: its abstract treats dry running as a disturbance while finding motor faults.
- Patent findings come from page extracts, not a legal review.

## Figures quoted in the paper, checked at the source

| Source | Read | Result |
|---|---|---|
| Siemens white paper | Full text | Correct. The four pumps are in Part II. Voltage and current are only watched for hardware faults |
| Rahmawan et al. | Full text | Correct: 42%, 60%, 12 test samples, all methods 100%, no voltage |
| Patents US4703387 and US8678303 | Full text | Correct |
| Sinthusonthishat | Conclusion, in Thai | Correct |
| Tsvetkov, Kini et al., and the three controllers [1] to [3] | Abstract only | Agree with what the paper says |
