"""build_mockup.py -- inject the exported day JSONs into the HTML template -> one self-contained page.

    python -X utf8 -I build_mockup.py 2026-10-22 2026-10-21
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOCK = os.path.join(HERE, "..", "mockup")

if __name__ == "__main__":
    days = sys.argv[1:] or ["2026-10-22"]
    bundle = {}
    for d in days:
        with open(os.path.join(MOCK, f"data_{d}.json"), encoding="utf-8") as f:
            bundle[d] = json.load(f)
    with open(os.path.join(MOCK, "oi_edge.template.html"), encoding="utf-8") as f:
        tpl = f.read()
    blob = json.dumps(bundle, separators=(",", ":")).replace("</", "<\\/")
    out = tpl.replace("/*__DATA__*/null", blob)
    path = os.path.join(MOCK, "oi_edge.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(out)
    print(f"wrote {path} ({os.path.getsize(path)/1e6:.1f} MB) days {days}")
