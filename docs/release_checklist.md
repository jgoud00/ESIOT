# Release checklist

**2 January 2027.** The code and results are on [GitHub](https://github.com/jgoud00/ESIOT). The paper is a draft.

## Done

- [x] Frozen study kept apart and unchanged ([archive](../archive/frozen_2026-12-31/README.md))
- [x] Every later study has its limits written down before the run, and its failures listed
- [x] Versions listed ([requirements.txt](../requirements.txt), [requirements-sim.lock](../requirements-sim.lock)) and a [rebuild guide](rebuild.md)
- [x] Results repeated on this computer ([log](../results/reproduction_log.md))
- [x] [Manifest](../release_manifest.json) with a checksum of every file
- [x] Raw datasets, manuals and abstracts of other authors excluded from the public copy
- [x] 3D replay works without a network
- [x] Paper corrected: it no longer promises a bench test, and it says where the results are
- [x] A fresh download from GitHub matches the manifest, passes 140 tests and builds the paper
- [x] Quoted figures checked at the source: full texts where open, abstracts for the others ([list](../14_novelty_check.md))

## Needs a person

- [ ] **Authors, department and email** in [build_paper.py](../paper/build_paper.py)
- [ ] **A licence** for the code and data. Without one, nobody may reuse them
- [ ] **One dissertation to read by hand**, and a search in IEEE Xplore and Scopus, which need access ([novelty check](../14_novelty_check.md))

## Not done, and not claimed

- A check on a second computer
- The improved rules on the exported model ([not finished](../26_final_checks.md))
- Any comparison with a real pump ([status](measurement_status.md))
