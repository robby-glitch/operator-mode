"""build_flow.py -- inject flow_<day>.json files into the flow template -> flow/mockup/flow_tape.html

    python -X utf8 -I build_flow.py 2026-10-22 2026-10-21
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
        with open(os.path.join(MOCK, f"flow_{d}.json"), encoding="utf-8") as f:
            bundle[d] = json.load(f)
    with open(os.path.join(MOCK, "flow_tape.template.html"), encoding="utf-8") as f:
        tpl = f.read()
    blob = json.dumps(bundle, separators=(",", ":")).replace("</", "<\\/")
    path = os.path.join(MOCK, "flow_tape.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(tpl.replace("/*__DATA__*/null", blob))
    print(f"wrote {path} ({os.path.getsize(path)/1e6:.1f} MB)")
