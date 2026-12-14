"""Baselines that never look at pixels.

computed_style: text colour vs the nearest opaque background-color up the ancestor chain (white if none). What a CSS linter does.
axe_like:       same, but says "undecided" (not a failure) when it sees a background-image, a gradient or an <img> behind the text,
                which is how axe-core's color-contrast rule behaves.
z_order:        occlusion from elementsFromPoint alone (an image above the text), with no pixel check.
"""
from render_text_audit.audit import COVER_FRACTION, collect, threshold

_JS = """() => {
  const cv = document.createElement('canvas'); cv.width = cv.height = 1; const cx = cv.getContext('2d', {willReadFrequently: true});
  const rgba = c => { cx.clearRect(0, 0, 1, 1); cx.fillStyle = c; cx.fillRect(0, 0, 1, 1); const d = cx.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const lin = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); };
  const lum = c => .2126 * lin(c[0]) + .7152 * lin(c[1]) + .0722 * lin(c[2]);
  const out = [], w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n;
  while ((n = w.nextNode())) {
    if (!n.textContent.trim()) continue;
    const el = n.parentElement; if (!el || el.closest('[aria-hidden],script,style')) continue;
    const cs = getComputedStyle(el); let bg = [255, 255, 255], layers = [], unknown = false;
    for (let p = el; p; p = p.parentElement) {
      const s = getComputedStyle(p);
      if (s.backgroundImage !== 'none') unknown = true;
      const c = rgba(s.backgroundColor); if (c[3] > 0) { layers.push(c); if (c[3] >= .99) break; }
    }
    for (const c of layers.reverse()) bg = bg.map((v, i) => c[i] * c[3] + v * (1 - c[3]));
    const r = n.parentElement.getBoundingClientRect(), stack = document.elementsFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    if (stack.some(e => e.tagName === 'IMG' && !e.contains(el))) unknown = true;
    const fg = rgba(cs.color), a = fg[3], f = fg.slice(0, 3).map((v, i) => v * a + bg[i] * (1 - a));
    const l1 = lum(f), l2 = lum(bg);
    out.push({text: n.textContent.trim().slice(0, 40), ratio: (Math.max(l1, l2) + .05) / (Math.min(l1, l2) + .05), unknown,
              size: parseFloat(cs.fontSize), weight: parseInt(cs.fontWeight) || 400});
  }
  return out;
}"""


def dom_contrast(page, skip_suffix=None):
    """(computed_style_flags, axe_like_flags, axe_like_undecided) as counts of text elements on the page.
    Elements whose text ends with skip_suffix are ignored (the benchmark uses it to look at the planted element only)."""
    cs = ax = und = 0
    for e in page.evaluate(_JS):
        if skip_suffix and e["text"].endswith(skip_suffix):
            continue
        low = e["ratio"] < threshold(e["size"], e["weight"])
        cs += low
        if e["unknown"]:
            und += 1
        else:
            ax += low
    return cs, ax, und


def z_order_occluded(page):
    """Number of text elements with at least COVER_FRACTION of their sample points under an image (no pixel check)."""
    return sum(1 for it in collect(page)["items"] if it["covered"] >= COVER_FRACTION)
