"""Fetch supplemental references (Crossref metadata + Semantic Scholar abstracts)."""
from __future__ import annotations

import html
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "research" / "corpus" / "raw"
OUT = RAW / "manual_refs.jsonl"

DOIS = [
    "10.1016/j.flowmeasinst.2024.102730",
    "10.1109/icsss66939.2025.11346287",
    "10.32634/0869-8155-2026-409-08-175-180",
    "10.1109/ciacon70148.2026.11688485",
    "10.1016/j.dib.2023.109987",
    "10.1016/j.ymssp.2021.107694",
    "10.1016/j.measurement.2026.124444",
    "10.1016/j.est.2024.110417",
    "10.1109/iconac.2019.8895057",
    "10.1016/j.measurement.2020.108676",
    "10.1007/s12647-022-00616-8",
    "10.1088/1757-899x/354/1/012018",
    "10.1002/eej.23508",
    "10.1016/j.ymssp.2019.106613",
    "10.1016/j.flowmeasinst.2026.103751",
    "10.1109/mi-sta57575.2023.10169628",
    "10.1109/access.2024.3351106",
    "10.1109/icaeca63854.2025.11012380",
    "10.31548/energiya4(86).2026.079",
    "10.1109/mmar.2017.8046959",
    "10.1109/icimia69818.2026.11744912",
    "10.3390/computers15120879",
    "10.1002/eng2.71221",
    "10.1016/j.aei.2025.103181",
    "10.37965/jdmd.2024.573",
]


def clean(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def get_json(url: str, tries: int = 2) -> dict | None:
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "ESDI-Pump-Research/1.0 (mailto:esdi.research@example.org)"})
            with urllib.request.urlopen(req, timeout=45) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt + 1 < tries:
                time.sleep(8.0)
                continue
            print(f"  HTTP {exc.code}: {url[:90]}", flush=True)
            return None
        except Exception as exc:
            print(f"  ERR {exc}: {url[:90]}", flush=True)
            time.sleep(2.0)
    return None


def crossref(doi: str) -> dict | None:
    data = get_json("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe=""))
    if not data:
        return None
    return data.get("message") or {}


def s2(doi: str) -> dict | None:
    fields = "title,abstract,year,authors,venue,externalIds,citationCount,openAccessPdf,publicationTypes,publicationDate"
    return get_json("https://api.semanticscholar.org/graph/v1/paper/DOI:" + urllib.parse.quote(doi, safe="") + "?fields=" + fields, tries=1)


def main() -> None:
    rows = []
    for doi in DOIS:
        print(f"[{doi}]", flush=True)
        cr = crossref(doi) or {}
        time.sleep(0.15)
        ss = s2(doi)
        if ss:
            time.sleep(1.2)
        title = clean((cr.get("title") or [""])[0] or (ss or {}).get("title") or "")
        abstract = clean(cr.get("abstract", "")) or clean((ss or {}).get("abstract") or "")
        authors = []
        for a in cr.get("author", []) or []:
            authors.append(" ".join(p for p in [a.get("given", ""), a.get("family", "")] if p).strip())
        if not authors and ss:
            authors = [a.get("name", "") for a in ss.get("authors") or []]
        date = ""
        for key in ("published-print", "published-online", "issued", "published"):
            parts = (cr.get(key) or {}).get("date-parts")
            if parts and parts[0]:
                date = "-".join(str(x) for x in parts[0])
                break
        if not date and ss:
            date = ss.get("publicationDate") or str(ss.get("year") or "")
        year = int(date[:4]) if date[:4].isdigit() else (ss or {}).get("year") or 0
        row = {
            "doi": doi.lower(),
            "title": title,
            "abstract": abstract,
            "year": year,
            "publication_date": date,
            "type": (cr.get("type") or "").replace("-", "_") if cr else "",
            "venue": clean((cr.get("container-title") or [""])[0]) if cr else ((ss or {}).get("venue") or ""),
            "publisher": cr.get("publisher", "") if cr else "",
            "authors": "; ".join(a for a in authors if a),
            "cited_by_count": (cr.get("is-referenced-by-count") or 0) if cr else ((ss or {}).get("citationCount") or 0),
            "crossref_found": bool(cr),
            "s2_found": bool(ss),
            "source": "crossref+s2",
        }
        rows.append(row)
        print(f"  title={title[:90]!r} year={year} abs={len(abstract)} cr={bool(cr)} s2={bool(ss)}", flush=True)
    with OUT.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Wrote {len(rows)} rows -> {OUT}", flush=True)


if __name__ == "__main__":
    main()
