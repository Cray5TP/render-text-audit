"""Synthetic test pages with exactly one planted defect each (plus clean controls). Deterministic for a given seed.

Every page is 800x450. A clean headline sits top-left; the planted element lives below y=120 so it never touches it.
"""
import base64
import random
from io import BytesIO

from PIL import Image, ImageDraw, ImageFilter

from render_text_audit import contrast_ratio

W, H = 800, 450
WORDS = ["Harvest", "Lantern", "Quartz", "Ferry", "Meadow", "Copper", "Signal", "Orchard", "Tide", "Marble", "Cinder", "Velvet"]
MONO = "font-family:'Courier New',monospace;font-weight:700"


def _uri(img):
    buf = BytesIO()
    img.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def _gray(rgb):
    return int(sum(rgb) / 3)


def _base(rng, dark):
    v = rng.randint(25, 70) if dark else rng.randint(190, 235)
    return (v + rng.randint(-8, 8), v + rng.randint(-8, 8), v + rng.randint(-8, 8))


def _blob_image(rng, base):
    """Smooth, narrow-range 'photo' around a base colour: soft blobs +-14 levels."""
    im = Image.new("RGB", (W, H), base)
    d = ImageDraw.Draw(im)
    for _ in range(14):
        x, y, r = rng.randint(0, W), rng.randint(0, H), rng.randint(40, 140)
        k = rng.randint(-14, 14)
        d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(max(0, min(255, c + k)) for c in base))
    return im.filter(ImageFilter.GaussianBlur(25))


def _text_colors(rng, base):
    """(good, bad): good has >=7:1 on the whole background, bad is 1.1-2.3:1 on its base colour."""
    good = (255, 255, 255) if _gray(base) < 128 else (17, 17, 17)
    while True:
        k = rng.choice([-1, 1]) * rng.randint(15, 80)
        bad = tuple(max(0, min(255, c + k)) for c in base)
        if 1.1 <= contrast_ratio(bad, base) <= 2.3:
            return good, bad


def _hex(c):
    return "#%02x%02x%02x" % tuple(int(v) for v in c)


def _bg(rng, kind, texts_html, base):
    """Wrap text elements in a background of the given kind: solid | gradient | cssimage | img."""
    if kind == "solid":
        return f'<div style="position:absolute;inset:0;background:{_hex(base)}">{texts_html}</div>'
    if kind == "gradient":
        k = rng.choice([-1, 1]) * rng.randint(10, 30)
        c2 = tuple(max(0, min(255, c + k)) for c in base)
        return f'<div style="position:absolute;inset:0;background:linear-gradient({rng.randint(0, 359)}deg,{_hex(base)},{_hex(c2)})">{texts_html}</div>'
    uri = _uri(_blob_image(rng, base))
    if kind == "cssimage":
        return f'<div style="position:absolute;inset:0;background:url({uri})">{texts_html}</div>'
    return f'<img style="position:absolute;left:0;top:0;width:{W}px;height:{H}px" src="{uri}"><div style="position:absolute;inset:0">{texts_html}</div>'


def _t(text, x, y, size, color, extra=""):
    return (f'<div style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;font-size:{size}px;color:{_hex(color)};white-space:nowrap;{extra}">{text}</div>')


def _page(body):
    return (f'<!doctype html><meta charset=utf-8><body style="margin:0;width:{W}px;height:{H}px;position:relative;overflow:hidden;'
            f'font-family:Arial,sans-serif">{body}</body>')


def _headline(rng, color):
    return _t(" ".join(rng.sample(WORDS, 2)) + " Fair", 30, 24, 34, color, "font-weight:700")


def make(kind, i, seed=7):
    """kind: contrast | occluded | overlap | clipped | clean. Returns {kind, bg, html, expect}."""
    rng = random.Random(f"{seed}-{kind}-{i}")
    dark = rng.random() < .5
    if kind == "clean" and i % 8 in (2, 3):   # gradient / photo controls: alternate dark and light backgrounds
        dark = (i // 8) % 2 == 0
    base = _base(rng, dark)
    good, bad = _text_colors(rng, base)
    head = _headline(rng, good)
    s = rng.choice([24, 28, 32, 36])
    word = lambda n: "".join(rng.choice("ABCDEFGHJKLMNPRSTUVWXYZ") for _ in range(n))
    if kind == "contrast":
        bg = ["solid", "gradient", "cssimage", "img"][i % 4]
        body = _bg(rng, bg, head + _t(" ".join(rng.sample(WORDS, 3)), rng.randint(40, 300), rng.randint(160, 340), rng.choice([22, 26, 30, 44]), bad,
                                      "font-weight:%d" % rng.choice([400, 700])), base)
        return {"kind": kind, "bg": bg, "html": _page(body), "expect": "low_contrast"}
    if kind == "occluded":
        n = rng.randint(10, 14)
        wd = n * .6 * s
        x, y = rng.randint(60, 300), rng.randint(160, 330)
        frac = rng.uniform(.55, 1.0)
        cover = Image.new("RGB", (int(wd * frac) + 24, int(s * 1.6)), tuple(rng.randint(90, 230) for _ in range(3)))
        ci = f'<img style="position:absolute;left:{x - 12:.0f}px;top:{y - s * .2:.0f}px;z-index:5" src="{_uri(cover)}">'
        body = _bg(rng, "solid", head + _t(word(n), x, y, s, good, MONO), base) + ci
        return {"kind": kind, "bg": "solid", "html": _page(body), "expect": "occluded"}
    if kind in ("overlap", "clipped"):
        n = rng.randint(8, 14)
        wd, lh = n * .6 * s, s * 1.15
        x, y = rng.randint(80, 300), rng.randint(160, 300)
        if kind == "overlap":
            dx = rng.uniform(-.5, .5) * wd
            dy = rng.choice([-1, 1]) * rng.uniform(0, .4) * s
            second = _t(word(rng.randint(8, 14)), x + dx, y + dy, s, good, MONO)
            body = _bg(rng, "solid", head + _t(word(n), x, y, s, good, MONO) + second, base)
        else:
            c = rng.uniform(.35, .8)
            side = i % 3
            px, py = (W - wd * (1 - c), y) if side == 0 else (-wd * c, y) if side == 1 else (x, H - lh * (1 - c))
            body = _bg(rng, "solid", head + _t(word(n), px, py, s, good, MONO), base)
        return {"kind": kind, "bg": "solid", "html": _page(body), "expect": "text_overlap" if kind == "overlap" else "clipped"}
    # clean controls: five flavours, including the ones a naive check gets wrong
    flavour = i % 8
    t = lambda text, x, y, size=26, extra="": _t(text, x, y, size, good, extra)
    if flavour in (0, 1):
        body = _bg(rng, "solid", head + t("Opening hours 9 to 5", 60, 200) + t("Free parking on site", 60, 260), base)
    elif flavour in (2, 3):
        bg = ["gradient", "cssimage", "img"][(i // 8) % 3]
        body = _bg(rng, bg, head + t(" ".join(rng.sample(WORDS, 3)), 60, 220, 30, "font-weight:700"), base)
    elif flavour == 4:   # tight stack: adjacent lines, boxes nearly touching
        body = _bg(rng, "solid", head + t("Big line one", 60, 150, 56, "font-weight:800;line-height:1") + t("Big line two", 60, 206, 56, "font-weight:800;line-height:1"), base)
    elif flavour == 5:   # inline mark/b inside a paragraph
        body = _bg(rng, "solid", head + f'<p style="position:absolute;left:60px;top:200px;margin:0;font-size:26px;color:{_hex(good)}">Meet at the <b>north gate</b> near the <mark style="color:#111">old ferry</mark> pier</p>', base)
    elif flavour == 6:   # transparent PNG above the text: z-order says covered, pixels say visible
        clear = Image.new("RGBA", (300, 80), (0, 0, 0, 0))
        ImageDraw.Draw(clear).ellipse([270, 30, 296, 56], fill=(200, 40, 40, 255))   # only a dot far from the text
        ci = f'<img style="position:absolute;left:50px;top:180px;z-index:5" src="{_uri(clear)}">'
        body = _bg(rng, "solid", head + t("Visible under glass", 60, 200, 28), base) + ci
    else:   # text close to the edges but fully inside
        body = _bg(rng, "solid", head + t("Edge to edge but inside", 8, 380, 26) + t("Right margin", 800 - 170, 20, 26), base)
    return {"kind": "clean", "bg": "solid", "html": _page(body), "expect": None}


def make_edge(i, fail, seed=7):
    """Solid background, one 24px regular text line at a known ratio next to the 4.5:1 limit: fail=3.6-4.4, pass=4.6-5.6."""
    rng = random.Random(f"{seed}-edge-{fail}-{i}")
    base = _base(rng, rng.random() < .5)
    lo, hi = (3.6, 4.4) if fail else (4.6, 5.6)
    while True:
        k = rng.choice([-1, 1]) * rng.randint(30, 140)
        c = tuple(max(0, min(255, v + k)) for v in base)
        r = contrast_ratio(c, base)
        if lo <= r <= hi:
            break
    body = _bg(rng, "solid", _headline(rng, (255, 255, 255) if _gray(base) < 128 else (17, 17, 17)) + _t("Quarter past nine", 60, 220, 24, c), base)
    return {"html": _page(body), "ratio": r}
