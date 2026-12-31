"""Prepare candidate table from raw OpenAlex pump/motor-harvest (no network)."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "research" / "corpus" / "raw"
OUT = ROOT / "research" / "corpus"

WHITELIST = [
    "Institute of Electrical and Electronics Engineers", "Elsevier",
    "Multidisciplinary Digital Publishing Institute", "Springer",
    "Association for Computing Machinery", "Nature", "Wiley", "Taylor",
    "SAGE", "Institution of Engineering and Technology", "IOP Publishing",
    "Frontiers", "Hindawi", "SAE International", "Oxford University Press",
    "Cambridge University Press", "World Scientific", "AAAI",
    "Association for the Advancement of Artificial Intelligence",
    "Now Publishers", "Emerald", "ASME", "American Society of Civil Engineers",
    "International Society of Automation", "IWA Publishing",
    "Institution of Mechanical Engineers", "American Chemical Society",
    "AIP Publishing", "IOP", "Institution of Engineering",
]
VENUE_HINTS = [
    "ieee", "acm", "springer", "elsevier", "mdpi", "sensors", "applied sciences",
    "electronics", "energies", "machines", "processes", "water", "agriculture",
    "sustainability", "inventions", "actuators", "symmetry", "mathematics",
    "scientific reports", "nature", "wiley", "taylor", "iet", "asme",
    "measurement", "mechanical systems and signal processing", "isa transactions",
    "engineering failure analysis", "journal of sound and vibration",
    "iwa", "irrigation science", "computers and electronics in agriculture",
    "energy conversion and management", "applied energy", "renewable energy",
    "electric power systems research", "international journal of electrical power",
    "electric machines", "ieee transactions", "ieee access", "ieee sensors",
]
SHORT = {
    "Institute of Electrical and Electronics Engineers": "IEEE",
    "Multidisciplinary Digital Publishing Institute": "MDPI",
    "Elsevier BV": "Elsevier", "Springer Science+Business Media": "Springer",
    "Association for Computing Machinery": "ACM", "Springer Nature": "Springer",
    "Nature Portfolio": "Nature", "Springer International Publishing": "Springer",
    "IEEE Communications Society": "IEEE", "IEEE Sensors Council": "IEEE",
    "Hindawi Publishing Corporation": "Hindawi/Wiley", "Frontiers Media": "Frontiers",
    "Institution of Engineering and Technology": "IET", "Wiley": "Wiley",
    "SAE International": "SAE", "Oxford University Press": "OUP",
    "ASME International": "ASME", "American Society of Civil Engineers (ASCE)": "ASCE",
    "ISA - International Society of Automation": "ISA", "IWA Publishing": "IWA",
}


def abstract(rec: dict) -> str:
    inv = rec.get("abstract_inverted_index")
    if not inv:
        return ""
    pos = {}
    for word, idxs in inv.items():
        for i in idxs:
            pos[i] = word
    return " ".join(pos[i] for i in sorted(pos))


def source(rec: dict) -> dict:
    return ((rec.get("primary_location") or {}).get("source") or {})


def publisher(rec: dict) -> str:
    return source(rec).get("host_organization_name") or ""


def venue(rec: dict) -> str:
    s = source(rec)
    return s.get("display_name") or (rec.get("primary_location") or {}).get("raw_source_name") or ""


def main() -> None:
    recs = [json.loads(line) for line in (RAW / "openalex_candidates.jsonl").read_text(encoding="utf-8").splitlines()]
    rows = []
    for r in recs:
        p, v = publisher(r), venue(r)
        is_wl = any(w.lower() in p.lower() for w in WHITELIST) or any(h in v.lower() for h in VENUE_HINTS)
        pl = r.get("primary_location") or {}
        authors = [a.get("raw_author_name") or (a.get("author") or {}).get("display_name") or "" for a in r.get("authorships", [])]
        rows.append({
            "openalex_id": r["id"].rsplit("/", 1)[-1],
            "doi": (r.get("doi") or "").replace("https://doi.org/", ""),
            "title": (r.get("title") or "").strip(),
            "abstract": abstract(r),
            "year": r.get("publication_year"),
            "publication_date": r.get("publication_date") or "",
            "type": r.get("type") or "",
            "venue": v,
            "publisher": p,
            "publisher_short": SHORT.get(p, p or v),
            "authors": "; ".join(a for a in authors if a),
            "author_count": len(authors),
            "cited_by_count": r.get("cited_by_count") or 0,
            "is_oa": (r.get("open_access") or {}).get("is_oa", False),
            "oa_url": (r.get("open_access") or {}).get("oa_url") or "",
            "pdf_url": pl.get("pdf_url") or "",
            "landing_url": pl.get("landing_page_url") or "",
            "whitelisted": is_wl,
            "has_doi": bool(r.get("doi")),
            "has_abstract": bool(r.get("abstract_inverted_index")),
            "primary_query": r["_harvest"][0]["query_slug"],
            "query_slugs": "|".join(sorted({h["query_slug"] for h in r["_harvest"]})),
            "n_queries": len(r["_harvest"]),
        })
    rows.sort(key=lambda x: (x["primary_query"], -x["cited_by_count"], -(x["year"] or 0)))
    for i, row in enumerate(rows, 1):
        row["cid"] = f"C{i:03d}"
    fields = list(rows[0].keys())
    with (OUT / "candidates_all.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    lines = []
    for row in rows:
        if row["whitelisted"] and row["has_doi"] and row["has_abstract"]:
            lines.append(f"{row['cid']} {row['year']} c{row['cited_by_count']:<5} {row['publisher_short'][:14]:<14} {row['primary_query'][:20]:<20} {row['title'][:115]}")
    (RAW / "candidate_ids.txt").write_text("\n".join(lines), encoding="utf-8")
    n_wl = sum(1 for r in rows if r["whitelisted"])
    n_doi = sum(1 for r in rows if r["has_doi"])
    n_abs = sum(1 for r in rows if r["has_abstract"])
    print(f"rows={len(rows)} whitelisted={n_wl} has_doi={n_doi} has_abstract={n_abs} whitelisted_with_doi_abstract={len(lines)}")


if __name__ == "__main__":
    main()
