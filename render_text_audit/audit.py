"""Audit a rendered Playwright page for text that a human would call broken.

Four checks, all on what the browser actually painted:

1. occluded      an image sits above the text (z-order) AND hiding the image makes
                 the glyph pixels reappear (pixel diff), so transparent PNG corners don't count.
2. low_contrast  WCAG contrast of the text colour against the pixels behind it, measured in a
                 screenshot taken with the text itself made transparent (gradients and photos count).
3. clipped       more than 25% of a line box lies outside the viewport.
4. text_overlap  two unrelated text elements whose ink bands intersect.
"""
from io import BytesIO

from PIL import Image, ImageChops

COVER_SELECTOR = "img,video,canvas,picture,svg image"
SKIP_SELECTOR = "[aria-hidden],script,style,noscript"   # decorative / hidden text is not audited
MIN_OPACITY = .3            # effective opacity below this: treated as intentionally faint
LARGE_PX, LARGE_WEIGHT, LARGE_ANY_PX = 32, 600, 40      # WCAG "large text" (about 24pt / 18.66pt bold)
MIN_SMALL, MIN_LARGE = 4.5, 3.0
FAIL_FRACTION = .35         # share of box pixels below the threshold that counts as low contrast
COVER_FRACTION = .2         # share of sample points under an image that makes it a candidate
CLIP_MAX = .25
VISIBLE_MIN = .7            # visible glyph pixels / all glyph pixels below this: occluded
SAMPLE_PX = 72              # contrast is sampled on a box thumbnailed to this size
DIFF_T = 24
OVERLAP_PX = 3              # intersection must exceed this in both axes ...
OVERLAP_FRACTION = .08      # ... and cover this share of the smaller ink band
INSET_TOP, INSET_BOTTOM = .08, .18   # line boxes are trimmed to an "ink band"; fonts have empty descent

_JS = """o => {
  const W = innerWidth, H = innerHeight, byEl = new Map();
  // color-mix() computes to 'color(srgb ...)': normalise every colour through a canvas
  const cv = document.createElement('canvas'); cv.width = cv.height = 1;
  const cx = cv.getContext('2d', {willReadFrequently: true});
  const rgba = c => { cx.clearRect(0, 0, 1, 1); cx.fillStyle = c; cx.fillRect(0, 0, 1, 1);
    const d = cx.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walker.nextNode())) {
    if (!n.textContent.trim()) continue;
    const el = n.parentElement;
    if (!el || el.closest(o.skip)) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none') continue;
    const r = document.createRange(); r.selectNodeContents(n);
    let cut = 0;
    const rects = [...r.getClientRects()].map(b => {
      const x0 = Math.max(0, b.left), y0 = Math.max(0, b.top), x1 = Math.min(W, b.right), y1 = Math.min(H, b.bottom);
      const full = b.width * b.height, kept = Math.max(0, x1 - x0) * Math.max(0, y1 - y0);
      if (full > 4) cut = Math.max(cut, 1 - kept / full);
      return [x0, y0, x1 - x0, y1 - y0];
    }).filter(b => b[2] > 1 && b[3] > 1);
    if (!rects.length) continue;
    if (!byEl.has(el)) byEl.set(el, {rects: [], text: '', cut: 0});
    const rec = byEl.get(el); rec.rects.push(...rects); rec.text += n.textContent.trim() + ' '; rec.cut = Math.max(rec.cut, cut);
  }
  const out = [], els = [];
  for (const [el, rec] of byEl) {
    const cs = getComputedStyle(el);
    let op = 1; for (let p = el; p; p = p.parentElement) op *= parseFloat(getComputedStyle(p).opacity);
    if (op < o.minOpacity) continue;
    let pts = 0, covered = 0, coverer = null;
    for (const [x, y, w, h] of rec.rects) {
      for (let i = 0; i < 4; i++) for (let j = 0; j < 2; j++) {
        const stack = document.elementsFromPoint(x + w * (i + .5) / 4, y + h * (j + .5) / 2);
        const ti = stack.findIndex(e => e === el || e.contains(el));
        const ii = stack.findIndex(e => e.matches(o.img) && !e.contains(el));
        pts++;
        if (ii >= 0 && (ti < 0 || ii < ti)) { covered++; coverer = coverer || stack[ii].tagName.toLowerCase(); }
      }
    }
    const plain = (/rgba?[(][^)]*, *0[)]$/.test(cs.backgroundColor) || cs.backgroundColor === 'transparent') && cs.backgroundImage === 'none';
    const b = el.getBoundingClientRect();
    els.push(el);
    out.push({idx: els.length - 1, cut: rec.cut, text: rec.text.trim().slice(0, 40),
              tag: el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (el.classList[0] ? '.' + el.classList[0] : ''),
              rects: rec.rects, color: rgba(cs.color), opacity: op, size: parseFloat(cs.fontSize),
              weight: parseInt(cs.fontWeight) || 400, covered: pts ? covered / pts : 0, coverer,
              plate: plain ? null : [b.left, b.top, b.width, b.height]});   // text on a filled box: the whole box can hide other text
  }
  const pairs = [];
  for (const a of out) for (const b of out) {
    if (a.idx >= b.idx) continue;
    if (els[a.idx].contains(els[b.idx]) || els[b.idx].contains(els[a.idx])) continue;   // <mark> inside <p> etc.
    const core = r => [r[0], r[1] + r[3] * o.insetTop, r[2], r[3] * (1 - o.insetTop - o.insetBottom)];
    const hit = (P, Q) => { let m = 0; for (const [ax, ay, aw, ah] of P) for (const [bx, by, bw, bh] of Q) {
      const iw = Math.min(ax + aw, bx + bw) - Math.max(ax, bx), ih = Math.min(ay + ah, by + bh) - Math.max(ay, by);
      if (iw > o.overlapPx && ih > o.overlapPx) m = Math.max(m, (iw * ih) / (bw * bh));
    } return m; };
    const ca = a.rects.map(core), cb = b.rects.map(core);
    const best = Math.max(hit(ca, cb), hit(cb, ca), a.plate ? hit([a.plate], cb) : 0, b.plate ? hit([b.plate], ca) : 0);
    if (best > o.overlapFraction) pairs.push([a.idx, b.idx, best]);
  }
  return {items: out, pairs};
}"""
_POINTER_CSS = "*{pointer-events:auto!important}"                    # elementsFromPoint skips pointer-events:none
_NOTEXT_CSS = "*{-webkit-text-fill-color:transparent!important}"    # glyphs vanish, backgrounds stay
_NOIMG_CSS = "{}{{visibility:hidden!important}}"


def _lin(c: float) -> float:
    c /= 255
    return c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4


_LUT = [_lin(i) for i in range(256)]


def _lum(rgb) -> float:
    r, g, b = (_LUT[min(255, max(0, int(round(v))))] for v in rgb[:3])
    return .2126 * r + .7152 * g + .0722 * b


def contrast_ratio(a, b) -> float:
    """WCAG 2 contrast ratio of two (r, g, b) colours, 1..21."""
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + .05) / (min(la, lb) + .05)


def threshold(size: float, weight: int) -> float:
    """Required contrast: 3.0 for large text (>=32px bold or >=40px), else 4.5."""
    return MIN_LARGE if (size >= LARGE_PX and weight >= LARGE_WEIGHT) or size >= LARGE_ANY_PX else MIN_SMALL


def collect(page, cover_selector=COVER_SELECTOR, skip_selector=SKIP_SELECTOR) -> dict:
    """DOM pass: every visible text element with its line boxes, colour, size and how much of it lies under an image."""
    tag = page.add_style_tag(content=_POINTER_CSS)
    try:
        return page.evaluate(_JS, {"img": cover_selector, "skip": skip_selector, "minOpacity": MIN_OPACITY,
                                   "insetTop": INSET_TOP, "insetBottom": INSET_BOTTOM,
                                   "overlapPx": OVERLAP_PX, "overlapFraction": OVERLAP_FRACTION})
    finally:
        page.evaluate("s => s.remove()", tag)


def _shot(page) -> Image.Image:
    return Image.open(BytesIO(page.screenshot())).convert("RGB")


def _with_css(page, css):
    """Context-free helper: add a style tag, return a function that removes it."""
    tag = page.add_style_tag(content=css)
    return lambda: page.evaluate("s => s.remove()", tag)


def _contrast_stats(notext: Image.Image, item: dict) -> tuple[float, float]:
    """(share of pixels below the threshold, median contrast). Text opacity is blended into the visible colour."""
    r, g, b, a = item["color"]
    a *= item["opacity"]
    vals = []
    for x, y, w, h in item["rects"]:
        x, y, w, h = (int(round(v)) for v in (x, y, w, h))
        if w < 1 or h < 1:
            continue
        c = notext.crop((x, y, x + w, y + h))
        c.thumbnail((SAMPLE_PX, SAMPLE_PX))
        raw = c.tobytes()
        for p in zip(raw[0::3], raw[1::3], raw[2::3]):
            fg = (r * a + p[0] * (1 - a), g * a + p[1] * (1 - a), b * a + p[2] * (1 - a))
            vals.append(contrast_ratio(fg, p))
    if not vals:
        return 0.0, 21.0
    vals.sort()
    t = threshold(item["size"], item["weight"])
    return sum(1 for v in vals if v < t) / len(vals), vals[len(vals) // 2]


def _diff_count(a: Image.Image, b: Image.Image, rects) -> int:
    d = ImageChops.difference(a, b).convert("L").point(lambda v: 255 if v > DIFF_T else 0)
    n = 0
    for x, y, w, h in rects:
        x, y, w, h = (int(round(v)) for v in (x, y, w, h))
        if w > 0 and h > 0:
            n += d.crop((x, y, x + w, y + h)).histogram()[255]
    return n


def _box(rects) -> list[int]:
    x0, y0 = min(r[0] for r in rects), min(r[1] for r in rects)
    x1, y1 = max(r[0] + r[2] for r in rects), max(r[1] + r[3] for r in rects)
    return [round(x0), round(y0), round(x1 - x0), round(y1 - y0)]


def audit(page, cover_selector=COVER_SELECTOR, skip_selector=SKIP_SELECTOR) -> list[dict]:
    """Audit the current viewport of a loaded page. Returns [{type, text, value, by, box, el}]; empty list = clean.

    type is occluded | low_contrast | clipped | text_overlap. Set the viewport to the full page size first.
    """
    got = collect(page, cover_selector, skip_selector)
    items, pairs = got["items"], got["pairs"]
    plain = _shot(page)
    undo = _with_css(page, _NOTEXT_CSS)
    notext = _shot(page)
    issues = []
    suspects = [it for it in items if it["covered"] >= COVER_FRACTION]
    if suspects:   # two more screenshots with the images hidden: how many glyph pixels does the image eat?
        undo_img = _with_css(page, _NOIMG_CSS.format(cover_selector))
        noimg_notext = _shot(page)
        undo()
        noimg_plain = _shot(page)
        undo_img()
        for it in suspects:
            full = _diff_count(noimg_plain, noimg_notext, it["rects"])
            seen = _diff_count(plain, notext, it["rects"])
            visible = seen / full if full >= 20 else None
            if visible is None or visible < VISIBLE_MIN:
                issues.append({"type": "occluded", "text": it["text"], "value": round(visible or 0, 2),
                               "by": it["coverer"], "box": _box(it["rects"]), "el": it["tag"]})
    else:
        undo()
    for it in items:
        if it["cut"] > CLIP_MAX:
            issues.append({"type": "clipped", "text": it["text"], "value": round(it["cut"], 2), "by": "viewport edge",
                           "box": _box(it["rects"]), "el": it["tag"]})
    by_idx = {it["idx"]: it for it in items}
    for a, b, frac in pairs:
        A, B = by_idx[a], by_idx[b]
        issues.append({"type": "text_overlap", "text": f"{A['text'][:16]} <-> {B['text'][:16]}", "value": round(frac, 2),
                       "by": B["tag"], "box": _box(A["rects"] + B["rects"]), "el": A["tag"]})
    occluded = {i["text"] for i in issues if i["type"] == "occluded"}
    for it in items:
        if it["text"] in occluded:   # already reported, its contrast is meaningless
            continue
        below, median = _contrast_stats(notext, it)
        if below > FAIL_FRACTION:
            t = threshold(it["size"], it["weight"])
            issues.append({"type": "low_contrast", "text": it["text"], "value": round(median, 2),
                           "by": f"needs {t} at {int(it['size'])}px", "box": _box(it["rects"]), "el": it["tag"]})
    return issues


_COLORS = {"occluded": "#e5484d", "low_contrast": "#f5a524", "clipped": "#a855f7", "text_overlap": "#2dd4bf"}


def overlay(page, issues: list[dict]) -> None:
    """Draw a labelled outline over every issue (for screenshots and review)."""
    page.evaluate("""([issues, colors]) => { for (const i of issues) {
      const d = document.createElement('div'), [x, y, w, h] = i.box;
      d.setAttribute('data-audit-overlay', ''); d.style.cssText = `position:fixed;left:${x - 3}px;top:${y - 3}px;width:${w + 6}px;height:${h + 6}px;` +
        `outline:2px solid ${colors[i.type]};background:${colors[i.type]}22;z-index:2147483647;pointer-events:none`;
      const l = document.createElement('span'); l.textContent = i.type + ' ' + i.value;
      l.style.cssText = `position:absolute;left:-2px;top:-20px;font:600 11px/16px monospace;color:#111;background:${colors[i.type]};padding:0 5px;white-space:nowrap`;
      d.appendChild(l); document.body.appendChild(d); } }""", [issues, _COLORS])


def reasons(issues: list[dict]) -> list[str]:
    """One human-readable sentence per issue type (first three examples each)."""
    out = []
    for kind, msg, fmt in (("occluded", "Text is hidden behind an image", lambda i: i["text"]),
                           ("low_contrast", "Text contrast is too low", lambda i: f"{i['text']} ({i['value']})"),
                           ("clipped", "Text is cut off by the viewport edge", lambda i: i["text"]),
                           ("text_overlap", "Text overlaps other text", lambda i: i["text"])):
        ex = [fmt(i) for i in issues if i["type"] == kind][:3]
        if ex:
            out.append(f"{msg}: " + " | ".join(ex))
    return out
