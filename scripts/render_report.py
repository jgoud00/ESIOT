"""Render Pump Guardian markdown: replace [P###] markers with numeric references and append a reference list."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CMAP = json.loads((ROOT / "research" / "corpus" / "citation_map.json").read_text(encoding="utf-8"))
CIT = re.compile(r"\[(P\d{3}(?:\s*[-,]\s*P\d{3})*)\]")


def expand(body: str) -> list[str]:
    out = []
    for part in body.split(","):
        part = part.strip()
        if "-" in part:
            a, b = [x.strip() for x in part.split("-")]
            lo, hi = int(a[1:]), int(b[1:])
            out.extend(f"P{n:03d}" for n in range(lo, hi + 1))
        else:
            out.append(part)
    return out


def render(src: Path, dst: Path) -> tuple[list[str], set[str], dict[str, int]]:
    text = src.read_text(encoding="utf-8")
    cited: dict[str, int] = {}
    missing: set[str] = set()

    def repl(m: re.Match) -> str:
        refs = []
        for pid in expand(m.group(1)):
            if pid not in CMAP:
                missing.add(pid)
                continue
            ref_no = CMAP[pid]["ref_no"]
            cited[pid] = ref_no
            refs.append(ref_no)
        return "[" + ", ".join(str(r) for r in sorted(set(refs))) + "]"

    body = CIT.sub(repl, text).rstrip()
    if missing:
        raise SystemExit(f"{src.name}: unknown PIDs {sorted(missing)}")
    refs_md = ["\n\n---\n\n## References (cited in this document)\n"]
    for pid, ref_no in sorted(cited.items(), key=lambda kv: kv[1]):
        c = CMAP[pid]
        authors = ", ".join(a.strip() for a in (c.get("authors") or "").split(";") if a.strip())
        venue = (c.get("venue") or "Unknown venue").strip().rstrip(".")
        refs_md.append(
            f"[{ref_no}] {authors}. \"{c['title'].rstrip('.')}.\" *{venue}*, {c['year']}. https://doi.org/{c['doi']} (corpus {c['pid']})\n"
        )
    dst.write_text(body + "\n".join(refs_md), encoding="utf-8")
    return sorted(cited), missing, cited


def main() -> None:
    pairs = [
        ("report_src/03_literature_review.md", "03_literature_review.md"),
        ("report_src/04_gap_analysis.md", "04_gap_analysis.md"),
        ("report_src/05_solution_proposal.md", "05_solution_proposal.md"),
        ("report_src/06_simulation_plan.md", "06_simulation_plan.md"),
        ("report_src/08_citation_verification_notes.md", "08_citation_verification_notes.md"),
    ]
    usage = {}
    all_cited: set[str] = set()
    for s, d in pairs:
        src, dst = ROOT / s, ROOT / d
        if not src.exists():
            print(f"skip missing {s}")
            continue
        cited, _, _ = render(src, dst)
        usage[d] = {"cited_count": len(cited), "cited_pids": cited}
        all_cited.update(cited)
        print(f"{d}: cited {len(cited)} unique papers, {dst.stat().st_size} bytes")
    uncited = sorted(set(CMAP) - all_cited, key=lambda x: CMAP[x]["ref_no"])
    usage["all_deliverables"] = {
        "cited_count": len(all_cited),
        "corpus_count": len(CMAP),
        "uncited_count": len(uncited),
        "uncited_pids": uncited,
    }
    (ROOT / "research" / "corpus" / "citation_usage.json").write_text(
        json.dumps(usage, indent=1, ensure_ascii=False), encoding="utf-8"
    )
    print(f"all deliverables: {len(all_cited)}/{len(CMAP)} unique; uncited={len(uncited)}")


if __name__ == "__main__":
    main()
