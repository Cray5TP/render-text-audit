"""A fictional night-market poster with four planted text problems. Images are generated here, nothing is bundled.

python examples/demo_page.py out/demo.html   then   python -m render_text_audit out/demo.html --size 960x540 --png out/demo.png
"""
import base64
import pathlib
import sys
from io import BytesIO

from PIL import Image, ImageDraw


def _uri(img: Image.Image) -> str:
    buf = BytesIO()
    img.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def _photo(w=520, h=280) -> Image.Image:
    """Synthetic sunset over water: warm sky gradient, bright sun, dark banded sea."""
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    horizon = int(h * .62)
    for y in range(horizon):
        t = y / horizon
        d.line([(0, y), (w, y)], fill=(int(70 + 185 * t), int(60 + 150 * t), int(120 + 40 * t) if t < .5 else int(180 - 120 * (t - .5))))
    d.ellipse([w * .55, horizon - 70, w * .55 + 120, horizon + 50], fill=(255, 238, 190))
    for y in range(horizon, h):
        t = (y - horizon) / (h - horizon)
        d.line([(0, y), (w, y)], fill=(int(40 - 20 * t), int(50 - 20 * t), int(80 - 30 * t)))
    return im


def _badge(s=150) -> Image.Image:
    """Round badge on a transparent square: the corners must not count as covering text."""
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([4, 4, s - 4, s - 4], fill=(231, 76, 60, 255), outline=(255, 255, 255, 255), width=5)
    return im


def html() -> str:
    return f"""<!doctype html><meta charset=utf-8><style>
*{{box-sizing:border-box;margin:0}} body{{width:960px;height:540px;position:relative;overflow:hidden;font-family:Arial,sans-serif;
background:linear-gradient(160deg,#101a33,#1d2b4f);color:#fff}}
.abs{{position:absolute}} h1{{font-size:56px;font-weight:800}} .sub{{font-size:20px;color:#c9d4f0}}
.photo{{left:40px;top:150px;width:520px;height:280px;border-radius:8px}}
.cap{{left:60px;top:292px;font-size:26px;font-weight:700;color:#f6e7c1}}
.badge{{left:560px;top:352px;width:150px;height:150px}}
.free{{left:600px;top:420px;font-size:24px;font-weight:700}}
.food{{left:600px;top:180px;font-size:30px;font-weight:700}}
.gates{{left:620px;top:190px;font-size:22px;color:#ffd166}}
.windy{{left:760px;top:476px;font-size:22px;color:#fff;white-space:nowrap}}
.date{{left:40px;top:456px;font-size:24px;font-weight:700;color:#7ee0c3}}
</style>
<h1 class=abs style="left:40px;top:34px">Harbor Lights</h1>
<div class="abs sub" style="left:42px;top:100px">Night Market &middot; every Saturday</div>
<img class="abs photo" src="{_uri(_photo())}">
<div class="abs cap">Lantern row at sunset</div>
<div class="abs free">Free entry</div>
<img class="abs badge" src="{_uri(_badge())}">
<div class="abs food">Food &middot; Music &middot; Crafts</div>
<div class="abs gates">Gates open 6 PM</div>
<div class="abs date">Pier 9, 7 PM to midnight</div>
<div class="abs windy">Bring a jacket, the pier gets windy</div>"""


if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "demo.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html(), encoding="utf-8")
    print("wrote", out)
