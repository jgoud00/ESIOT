# Release checklist

**31 December 2026. Not released.** Everything is on this computer only.

## Done

- [x] Frozen study kept apart and unchanged ([archive](../archive/frozen_2026-12-31/README.md))
- [x] Every later study has its limits written down before the run, and its failures listed
- [x] Versions listed ([requirements.txt](../requirements.txt), [requirements-sim.lock](../requirements-sim.lock)) and a [rebuild guide](rebuild.md)
- [x] Results repeated on this computer ([log](../results/reproduction_log.md))
- [x] [Manifest](../release_manifest.json) with a checksum of every file
- [x] Raw datasets, manuals and abstracts of other authors excluded from the public copy
- [x] 3D replay works without a network
- [x] Paper corrected: it no longer promises a bench test, and it says that the results are not uploaded yet

## Needs a person

- [ ] **Authors, department and email** in [build_paper.py](../paper/build_paper.py)
- [ ] **A licence** for the code and data. Without one, nobody may reuse them
- [ ] **Commit and push.** The public repository holds only the first small test (2bee120). After that, change the availability sentence in the paper and build it again
- [ ] **One thesis to read by hand**, and a search in IEEE Xplore and Scopus ([novelty check](../14_novelty_check.md))
- [ ] **Quoted figures** checked against the full papers. The review used abstracts

## Not done, and not claimed

- A check on a second computer or from a fresh download
- Any comparison with a real pump ([status](measurement_status.md))
