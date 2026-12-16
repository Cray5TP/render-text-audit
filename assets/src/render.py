"""Renders the README stills from the HTML files here (data comes from data.js, written by analysis/make_figures.py)."""
import pathlib, sys
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
import ko_util
KO = "--ko" in sys.argv   # python render.py --ko -> *.ko.png, Korean text from ko_texts.py (numbers stay from the English page)
SUF = ".ko" if KO else ""
if KO:
    import ko_texts
OUT = HERE.parent
SIZES = {"hero": (1280, 640), "results": (1280, 720), "fig1-bg": (760, 430), "fig2-false": (760, 430), "fig3-time": (760, 430)}

def shoot(page, name, w, h):
    page.set_viewport_size({"width": w, "height": h})
    src = HERE / f"{name}.html"
    if KO:
        src = HERE / f"_{name}.ko.html"
        src.write_text(ko_util.localize((HERE / f"{name}.html").read_text(encoding="utf-8"), ko_texts.PAIRS[name]), encoding="utf-8")
    page.goto(src.as_uri())
    page.wait_for_load_state("networkidle")
    page.evaluate("document.fonts.ready")
    page.screenshot(path=str(OUT / f"{name}{SUF}.png"), clip={"x": 0, "y": 0, "width": w, "height": h})
    if KO:
        src.unlink()

if __name__ == "__main__":
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(device_scale_factor=2)
        for n in [a for a in sys.argv[1:] if a != "--ko"] or list(SIZES):
            shoot(page, n, *SIZES[n])
            print("wrote", OUT / f"{n}{SUF}.png")
        b.close()
    if KO:
        (HERE / ko_util.CSS).unlink(missing_ok=True)
