"""Captures real command output for the terminal GIF, writes assets/src/data.js from results.json, renders every README image.

python analysis/make_figures.py   (run analysis/run_benchmark.py first)
"""
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "assets" / "src"


def run(args):
    r = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True)
    return (r.stdout + r.stderr).strip()


cmds = [("python examples/demo_page.py out/demo.html", ["examples/demo_page.py", "out/demo.html"]),
        ("python -m render_text_audit out/demo.html --size 960x540 --png out/audit.png",
         ["-m", "render_text_audit", "out/demo.html", "--size", "960x540", "--png", "out/audit.png"]),
        ("python -m pytest -q", ["-m", "pytest", "-q", "-p", "no:cacheprovider"])]
term = [[c, run(a).replace("\\", "/")] for c, a in cmds]
data = json.loads((ROOT / "analysis" / "results.json").read_text(encoding="utf-8"))
(SRC / "data.js").write_text("const D = " + json.dumps(data) + ";\nconst TERM = " + json.dumps(term) + ";\n", encoding="utf-8")
for script in ("render.py", "demo_gif.py"):
    subprocess.run([sys.executable, str(SRC / script)], check=True)
subprocess.run([sys.executable, str(SRC / "gif.py")], check=True)
