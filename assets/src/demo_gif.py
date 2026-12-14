"""Runs the real audit on the demo poster, then writes assets/overlay.png (all issues outlined) and assets/demo.gif (issues appear one by one)."""
import pathlib, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "examples"), str(pathlib.Path(__file__).parent)]
from playwright.sync_api import sync_playwright
from demo_page import html
from gif import encode
from render_text_audit import audit, overlay

OUT = pathlib.Path(__file__).resolve().parents[1]
FPS = 12
BAR = """(txt) => { let d = document.getElementById('bar'); if (!d) { d = document.createElement('div'); d.id = 'bar';
  d.style.cssText = 'position:fixed;left:0;right:0;bottom:0;height:30px;background:#0b0c0e;color:#9ee6d6;font:600 14px/30px monospace;padding:0 14px;z-index:2147483647'; document.body.appendChild(d); }
  d.textContent = txt; }"""

with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 960, "height": 540})
    pg.set_content(html())
    issues = audit(pg)
    frames = [0] * 8 + [k for k in range(1, len(issues) + 1) for _ in range(9)] + [len(issues)] * 18
    for f, k in enumerate(frames):
        pg.evaluate("document.querySelectorAll('[data-audit-overlay]').forEach(e => e.remove())")
        overlay(pg, issues[:k])
        pg.evaluate(BAR, f"render_text_audit  |  {k} issue{'s' if k != 1 else ''} found" if k else "render_text_audit  |  auditing the rendered page ...")
        pg.screenshot(path=f"{tmp}/f{f:04d}.png")
    pg.screenshot(path=str(OUT / "overlay.png"))
    b.close()
    encode(tmp, OUT / "demo.gif", FPS)
