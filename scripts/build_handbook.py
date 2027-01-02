"""Build a static, offline reading copy of the project record and evidence."""
from pathlib import Path
import re
from html import escape
import markdown

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "deliverables" / "Pump_Guardian_Handbook.html"
CHAPTERS = [
    ("13", "Project record and roadmap"),
    ("HANDOFF", "Development handoff"),
    ("09", "Engineering checklist"),
    ("10", "Reference pump"),
    ("11", "Motor measurements"),
    ("12", "Voltage and restriction tests"),
    ("research/level5/README", "External data guide"),
    ("docs/measurement_status", "Phases 6 and 7: no measurements"),
    ("21", "Improved protection"),
    ("22", "Naming the fault"),
    ("23", "Messages to the farmer"),
    ("24", "Wider benchmark"),
    ("25", "3D replay"),
    ("26", "Final checks"),
    ("docs/release_checklist", "Release checklist"),
]
STYLE = """
*{box-sizing:border-box} html{scroll-padding-top:24px} body{margin:0;background:#f4f6f6;color:#162e3a;font:16px/1.62 'Segoe UI',sans-serif}
main{margin:auto;max-width:1280px;display:grid;grid-template-columns:245px minmax(0,1fr);gap:38px;padding:34px}
nav{position:sticky;top:30px;align-self:start;max-height:92vh;overflow:auto}nav a{display:block;color:#163447;text-decoration:none;font-weight:600;font-size:14px;padding:10px 0;border-bottom:1px solid #c6d4d6}
nav a:hover,a:hover{color:#9e4a13}a{color:#006863;text-underline-offset:3px}small{font-weight:700;letter-spacing:.12em;color:#006863}
article{padding:4% 5%;background:white;border-top:5px solid #09786d;margin-bottom:30px;overflow-wrap:anywhere}
h1,h2,h3{line-height:1.22;break-after:avoid}h1{font-size:clamp(26px,3vw,38px);letter-spacing:-.035em;margin-top:12px}
h2{margin:2em 0 .6em;border-top:1px solid #c6d4d6;padding-top:1em;font-size:24px}h3{margin-top:1.8em;font-size:19px}
table{border-collapse:collapse;font-size:14px;width:100%;line-height:1.48}td,th{padding:10px;text-align:left;vertical-align:top;border:1px solid #ccdcdc}
th{background:#153747;color:white}tr:nth-child(even){background:#f0f6f5}tr{break-inside:avoid}li{margin:6px 0}ul,ol{padding-left:24px}img{max-width:100%}
pre,blockquote{margin:1em 0;padding:14px 18px;background:#edf5f4;border-left:4px solid #08766b}pre{white-space:pre-wrap}code{font-size:.9em}
@media(max-width:850px){main{display:block;padding:12px}nav{position:static;max-height:none;margin-bottom:20px}td,th{padding:5px;font-size:12px}}
@media print{main{display:block;padding:0}nav{position:static;max-height:none}article{break-before:page;padding:0;border:none}body{font-size:10pt;background:white}td,th{font-size:9pt;color:#132e3a;padding:5px}a{color:inherit}}
"""


def build():
    files = [next(ROOT.glob(code + ("_*.md" if code.isdigit() else ".md"))) for code, _ in CHAPTERS]
    anchors = {path: "#part" + str(i) for i, path in enumerate(files, 1)}
    nav = []
    body = []
    for i, ((_, title), path) in enumerate(zip(CHAPTERS, files), 1):
        nav.append(f'<a href="#part{i}">{i:02} &nbsp; {escape(title)}</a>')
        content = markdown.markdown(path.read_text(encoding="utf8"), extensions=["tables", "fenced_code", "sane_lists"])

        def rewrite(match):
            kind, url = match.groups()
            if url.startswith(("https://", "http://", "#")):
                return match[0]
            dest = (path.parent / url).resolve()
            href = anchors.get(dest, "../" + dest.relative_to(ROOT).as_posix())
            return f'{kind}="{href}"'

        content = re.sub('(href|src)="([^"]+)"', rewrite, content)
        content = content.replace("<li>[x] ", "<li>☑ ").replace("<li>[ ] ", "<li>☐ ")
        body.append(f'<article id="part{i}"><small>CHAPTER {i:02} / {len(CHAPTERS):02}</small>{content}</article>')
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Pump Guardian | Project handbook</title><style>{STYLE}</style></head>
<body><main><nav><small>PUMP GUARDIAN</small><h2>Project handbook</h2>
{''.join(nav)}<p>31 December 2026<br>Simulation research</p>
<p>Keep this file in deliverables to open local data and reports. External publications require internet access.</p></nav>
<div>{''.join(body)}</div></main></body></html>"""
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(page, encoding="utf8")
    print(OUTPUT.name, len(files), "chapters")


if __name__ == "__main__":
    build()
