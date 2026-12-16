"""Before/after for render-text-audit: the demo page as painted vs the same page with the audit's findings outlined.

  python analysis/before_after.py        (needs playwright + chromium, see README)
"""
import os
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

import matplotlib
from PIL import Image, ImageDraw, ImageFont

KO = "--ko" in sys.argv   # python analysis/before_after.py --ko -> before-after.ko.png only
KO_FONT = "C:/Windows/Fonts/NotoSansKR-VF.ttf"   # any Korean TTF; override with env KO_FONT


def _ko(size, path=None, bold=False):
    f = ImageFont.truetype(path or os.environ.get("KO_FONT", KO_FONT), size)
    try:  # 가변 글꼴은 기본이 Thin이라 굵기를 지정한다
        f.set_variation_by_name("Bold" if bold else "Medium" if size >= 24 else "Regular")
    except (OSError, AttributeError):
        pass  # 가변 글꼴이 아님
    return f
W, PAD, PH = 1600, 40, 620  # canvas width, padding, panel image height
BG, PANEL, FG, DIM = (24, 24, 27), (39, 39, 42), (244, 244, 245), (161, 161, 170)


def _font(size, bold=False):
    if KO:
        return _ko(size, bold=bold)
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / name), size)


def grid(imgs, cols=2, w=380, h=300):
    """Tile images into a grid of cells (each fitted into w x h on white)."""
    rows = -(-len(imgs) // cols)
    g = Image.new("RGB", (cols * w, rows * h), "white")
    for i, im in enumerate(imgs):
        im = im.convert("RGB")
        im.thumbnail((w - 8, h - 8))
        g.paste(im, ((i % cols) * w + (w - im.width) // 2, (i // cols) * h + (h - im.height) // 2))
    return g


def compose(before, after, cap_before, cap_after, out):
    """Two labelled panels on a dark background, a short caption under each."""
    pw = (W - 3 * PAD) // 2
    ims = []
    for im in (before, after):
        im = im.convert("RGB")
        im.thumbnail((pw - 24, PH - 24))
        ims.append(im)
    ph = max(im.height for im in ims) + 24
    canvas = Image.new("RGB", (W, PAD + 70 + ph + 120), BG)
    d = ImageDraw.Draw(canvas)
    for k, (im, label, cap, col) in enumerate(zip(ims, ("이전", "이후") if KO else ("Before", "After"), (cap_before, cap_after),
                                                  ((239, 120, 70), (52, 211, 153)))):
        x = PAD + k * (pw + PAD)
        d.text((x, PAD), label, font=_font(34, True), fill=col)
        d.rounded_rectangle((x, PAD + 70, x + pw, PAD + 70 + ph), 12, fill=PANEL)
        canvas.paste(im, (x + (pw - im.width) // 2, PAD + 70 + (ph - im.height) // 2))
        d.multiline_text((x, PAD + 70 + ph + 18), "\n".join(textwrap.wrap(cap, 34 if KO else 62)), font=_font(19), fill=DIM, spacing=6)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
tmp = Path(tempfile.mkdtemp())
page = tmp / "demo.html"
subprocess.run([sys.executable, str(ROOT / "examples" / "demo_page.py"), str(page)], check=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 960, "height": 540})
    pg.goto(page.as_uri())
    pg.wait_for_timeout(500)
    pg.screenshot(path=str(tmp / "before.png"))
    b.close()
# exit code 1 means "issues found", which is the expected result here
r = subprocess.run([sys.executable, "-m", "render_text_audit", str(page), "--size", "960x540", "--png", str(tmp / "after.png")],
                   cwd=ROOT, capture_output=True, text=True)
compose(Image.open(tmp / "before.png"), Image.open(tmp / "after.png"),
        "그려진 그대로의 데모 포스터: 심어 둔 글자 문제 네 개, 눈으로는 놓치기 쉬워요" if KO else "Demo poster as painted: four planted text problems, easy to miss by eye",
        "render_text_audit를 돌린 같은 페이지: 찾은 문제를 실제 픽셀 위에 윤곽선으로 표시 (종료 코드 1)" if KO else "Same page after render_text_audit: each finding outlined on the real pixels (exit code 1)",
        ROOT / "assets" / ("before-after.ko.png" if KO else "before-after.png"))
print(r.stdout)
