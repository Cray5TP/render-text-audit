"""Renders the README stills from the HTML files here (data comes from data.js, written by analysis/make_figures.py)."""
import pathlib, sys
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).parent
OUT = HERE.parent
SIZES = {"hero": (1280, 640), "results": (1280, 720), "fig1-bg": (760, 430), "fig2-false": (760, 430), "fig3-time": (760, 430)}

def shoot(page, name, w, h):
    page.set_viewport_size({"width": w, "height": h})
    page.goto((HERE / f"{name}.html").as_uri())
    page.wait_for_load_state("networkidle")
    page.evaluate("document.fonts.ready")
    page.screenshot(path=str(OUT / f"{name}.png"), clip={"x": 0, "y": 0, "width": w, "height": h})

if __name__ == "__main__":
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(device_scale_factor=2)
        for n in sys.argv[1:] or list(SIZES):
            shoot(page, n, *SIZES[n])
            print("wrote", OUT / f"{n}.png")
        b.close()
