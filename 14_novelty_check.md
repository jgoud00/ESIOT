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
2. **Power factor is the missing competitor.** It uses the same two sensors and has the oldest voltage-compensation patent found. Reviewers are likely to ask for it. Recommendation: add it as a fourth signal before Phase 2 limits are fixed. Not yet adopted.
3. **Dry-run load can be checked against real pumps.** Siemens (PDF page 11, table 3.1) measured a KSB 40-25-160 pump on a **2.2 kW** motor, the same motor rating as ours: 1095 W at best flow, 830 W at minimum flow, 796 W with no flow but full of water, and **314 W dry** (29% of best flow). It is one dry reading on a different, lightly loaded pump with a trimmed impeller. The household pump above drew 40% when dry. Use both as sanity checks, not calibration.
4. **Test high voltage carefully.** Both the small test and the Thai study point to saturation as the hard case.

## Search limits

- Searched: the project's 4,495 saved records (keyword filter), Crossref, Semantic Scholar, general web and Google Patents.
- Terms: dry run/dry running/underload with active power, power factor, current, voltage variation, sensorless, submersible and irrigation pump, simulation.
- OpenAlex refused every query and Semantic Scholar refused most (rate limits). IEEE Xplore, Scopus and Google Scholar were **not** searched directly.
- **Must check:** a 2007 Texas A&M thesis, *Sensorless Fault Diagnosis of Centrifugal Pumps* ([PDF](https://core.ac.uk/download/79653716.pdf)). A search summary says it covers dry running and is insensitive to supply voltage. The site blocked automated reading, so this is unconfirmed.
- Also unread: [an electro-pump study](https://doi.org/10.1049/smt2.12068) that tests dry running and unbalanced supply. It targets motor faults according to its abstract.
- Patent findings come from page extracts, not a legal review.
