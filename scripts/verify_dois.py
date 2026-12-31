"""Resolve every Pump Guardian corpus DOI through doi.org (HEAD, no download)."""
from __future__ import annotations

import csv
import json
import os
import re
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORPUS = os.path.join(ROOT, "research", "corpus")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


opener = urllib.request.build_opener(NoRedirect)


def check(doi: str) -> dict:
    url = "https://doi.org/" + doi
    last = ""
    for _ in range(2):
        try:
            req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "ESDI-Research/1.0 (DOI verification)"})
            resp = opener.open(req, timeout=25)
            return {"status": resp.status, "resolved": True, "location": resp.headers.get("Location", ""), "error": ""}
        except urllib.error.HTTPError as exc:
            loc = exc.headers.get("Location", "") if exc.headers else ""
            if exc.code in (301, 302, 303, 307, 308) and loc:
                return {"status": exc.code, "resolved": True, "location": loc, "error": ""}
            last = f"HTTP {exc.code}"
        except Exception as exc:
            last = str(exc)[:120]
        time.sleep(1)
    return {"status": "", "resolved": False, "location": "", "error": last}


def main() -> None:
    with open(os.path.join(CORPUS, "papers.csv"), encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    out = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(check, r["doi"]): r for r in rows}
        for fut in as_completed(futs):
            r = futs[fut]
            res = fut.result()
            out.append({"pid": r["pid"], "cid": r["cid"], "doi": r["doi"],
                        "format_valid": bool(re.match(r"^10\.\d{4,9}/\S+$", r["doi"].strip())), **res})
    out.sort(key=lambda x: x["pid"])
    with open(os.path.join(CORPUS, "doi_verification.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["pid", "cid", "doi", "format_valid", "resolved", "status", "location", "error"])
        w.writeheader()
        w.writerows(out)
    summary = {
        "checked": len(out),
        "format_valid": sum(1 for x in out if x["format_valid"]),
        "resolved_via_doi_org": sum(1 for x in out if x["resolved"]),
        "unresolved": [{"pid": x["pid"], "cid": x["cid"], "doi": x["doi"], "error": x["error"]} for x in out if not x["resolved"]],
    }
    with open(os.path.join(CORPUS, "doi_verification_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
