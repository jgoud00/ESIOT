"""Build citation_map.json/.csv from the final Pump Guardian corpus."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "research" / "corpus"


def main() -> None:
    rows = list(csv.DictReader((CORPUS / "papers.csv").open(encoding="utf-8")))
    rows.sort(key=lambda r: int(r["pid"][1:]))
    cmap = {}
    csv_rows = []
    for r in rows:
        ref_no = int(r["pid"][1:])
        entry = {
            "ref_no": ref_no,
            "pid": r["pid"],
            "cid": r["cid"],
            "title": r["title"],
            "authors": r["authors"],
            "venue": r["venue"],
            "year": r["year"],
            "doi": r["doi"],
            "theme": r["theme"],
            "manual_cited": r["manual_cited"] == "True",
        }
        cmap[r["pid"]] = entry
        csv_rows.append(entry)
    (CORPUS / "citation_map.json").write_text(json.dumps(cmap, indent=1, ensure_ascii=False), encoding="utf-8")
    with (CORPUS / "citation_map.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)
    print(f"Wrote citation map for {len(cmap)} papers")


if __name__ == "__main__":
    main()
