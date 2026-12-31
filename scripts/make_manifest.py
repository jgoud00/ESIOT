"""Lists every file a release would contain, with its SHA-256 -> release_manifest.json. Run: python scripts/make_manifest.py [check]"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "release_manifest.json"


def main():
    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, encoding="utf8", check=True).stdout
    names = sorted(n for n in set(git("-c", "core.quotepath=off", "ls-files", "-co", "--exclude-standard").splitlines()) if n != FILE.name and (ROOT / n).is_file())
    # line endings are unified first, because git may change them on another computer
    files = {n: hashlib.sha256((ROOT / n).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for n in names}
    if sys.argv[1:] == ["check"]:
        old = json.loads(FILE.read_text(encoding="utf8"))["files"]
        changed = sorted(n for n in old.keys() | files.keys() if old.get(n) != files.get(n))
        print(len(files), "files,", len(changed), "differ from the manifest", *changed[:20], sep="\n" if changed else " ")
        sys.exit(bool(changed))
    FILE.write_text(json.dumps({"about": "SIMULATION ONLY. SHA-256 of every released file, with CRLF read as LF. Check: python scripts/make_manifest.py check",
                                "based_on_commit": git("rev-parse", "HEAD").strip(), "uncommitted_changes": bool(git("status", "--porcelain").strip()), "files": files}, indent=1) + "\n", encoding="utf8", newline="\n")
    print(len(files), "files")


if __name__ == "__main__":
    main()
