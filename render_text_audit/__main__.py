"""python -m render_text_audit PAGE.html [--size 1280x720] [--png annotated.png]  (exit code 1 if issues found)"""
import argparse
import pathlib
import sys

from playwright.sync_api import sync_playwright

from . import audit, overlay, reasons

ap = argparse.ArgumentParser(prog="render_text_audit")
ap.add_argument("page", help="local HTML file or http(s) URL")
ap.add_argument("--size", default="1280x720", help="viewport WxH; use the full page size, text below the fold counts as clipped")
ap.add_argument("--png", help="write a screenshot with the issues outlined")
a = ap.parse_args()
w, h = (int(v) for v in a.size.lower().split("x"))
url = a.page if a.page.startswith(("http://", "https://", "file:")) else pathlib.Path(a.page).resolve().as_uri()
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": w, "height": h})
    pg.goto(url)
    pg.wait_for_load_state("networkidle")
    pg.evaluate("document.fonts.ready")
    issues = audit(pg)
    for i in issues:
        print(f"{i['type']:<13} {i['value']:<5} {i['text']!r}  at {i['box']}  ({i['by']})")
    for line in reasons(issues):
        print("-", line)
    if a.png:
        overlay(pg, issues)
        pg.screenshot(path=a.png)
    b.close()
print(f"{len(issues)} issue(s)" if issues else "clean")
sys.exit(1 if issues else 0)
