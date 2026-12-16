<p align="center"><img src="assets/hero.png" alt="The DOM says fine. The screenshot says it's under a photo. 160 of 160 planted defects caught, 0 of 40 clean pages flagged." width="100%"></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-191919?style=flat-square" alt="MIT"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-338ced?style=flat-square" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/tests-15_passing-00a888?style=flat-square" alt="15 tests passing">
  <img src="https://img.shields.io/badge/measured-160%2F160_planted_%C2%B7_0%2F40_false_alarms-d28e05?style=flat-square" alt="measured result">
</p>

<h1 align="center">🔍 Caught 160 of 160 planted text defects<br>with 0 false alarms on 40 clean pages.</h1>

<h3 align="center">A Playwright audit that judges what the browser actually painted: text under images, contrast against the real pixels, clipped text, text on text.<br>Measured on synthetic pages with planted defects, against DOM-only checks.</h3>

<br>

<table align="center"><tr>
<td align="center" width="33%"><h2>🎨 40/40 vs 10/40</h2><b>low-contrast pages caught</b><br><sub>render-text-audit vs an axe-like DOM check (undecided on the other 30)</sub></td>
<td align="center" width="33%"><h2>🖼️ 0 vs 5</h2><b>false alarms on a transparent PNG over text</b><br><sub>pixel diff vs z-order alone, 40 clean pages</sub></td>
<td align="center" width="33%"><h2>⏱️ 69 ms</h2><b>median per page</b><br><sub>800x450 in Chromium, p95 135 ms</sub></td>
</tr></table>

<p align="center"><a href="#-install">🚀 Install</a> · <a href="#-results">📊 Results</a> · <a href="#%EF%B8%8F-how-it-works">⚙️ How it works</a> · <a href="#%EF%B8%8F-limits">⚠️ Limits</a> · <a href="README.ko.md">🇰🇷 한국어</a></p>

<p align="center"><img src="assets/results.png" alt="What each check catches on planted defects" width="100%"></p>

> [!NOTE]
> The pages are synthetic and every defect is planted clearly, so 160/160 is a sanity check, not a real-world recall figure. The interesting part is the comparison column and the false-alarm count. See [Limits](#%EF%B8%8F-limits).

<p align="center"><img src="assets/demo.gif" alt="The audit outlines four problems on a fictional night-market poster, one by one" width="88%"></p>

## 🙋 New here?

If you make posters, slides, social-media cards or emails from templates, a headline can end up unreadable in ways you only notice by looking: pale text on a pale photo, text hidden under a sticker, text pushed off the edge, or two lines printed on top of each other. A program that only reads the page's code cannot see this, because the code looks fine. `render-text-audit` opens the page in a real browser, takes screenshots, and checks what was actually painted on screen, then draws outlines around the problems. It is for people who generate many designs automatically and want a robot to look at each one. The headline "160 of 160 caught, 0 false alarms" means: in a test with 160 pages that had a problem planted on purpose, every one was found, and none of the 40 clean pages was wrongly flagged. The note under it is honest: the test pages are easy, so this proves the checks work, not that real-world pages will score perfectly.

### 📖 Words used here

- **Playwright / Chromium / headless**: a tool that controls a real web browser (Chromium) from code, without needing you to watch it.
- **DOM**: the page's structure as the browser holds it in memory: its text, images and styles, but not the final picture.
- **DOM-only check / axe-like**: a check that reads the code of the page, not the picture. "axe" is a well-known accessibility checker, and "axe-like" means a small script imitating how it behaves.
- **Render / painted pixels**: what the browser actually draws on the screen, dot by dot.
- **Z-order**: which element is drawn on top of which, like stacked paper.
- **Occluded**: covered. Text is occluded when an image sits on top of it and hides it.
- **Low contrast / WCAG ratio / 4.5:1**: how different the text colour is from the background colour. WCAG is the accessibility standard; the ratio must be at least 4.5 to 1 for normal text (3 to 1 for large text) to be easy to read.
- **Clipped**: cut off because it sticks out past the edge of the visible area (the viewport).
- **Viewport**: the visible area of the page, here the size of the poster or card.
- **Text overlap / ink band**: two separate lines of text printed over each other; the ink band is the middle part of a text line where the letters actually are.
- **Glyph**: the shape of one letter as drawn.
- **Line box / bounding box**: the rectangle around one line of text.
- **Opacity / transparent PNG**: how see-through something is; a PNG picture whose corners have no colour, so what is behind it shows.
- **CSS / `background-image` / `<img>`**: the style language of web pages; a picture set as background; a picture placed in the page.
- **Shadow DOM / iframe / canvas**: web page parts that this tool cannot see into.
- **False alarm / recall / planted defect**: a clean page wrongly flagged; the share of real problems found; a problem inserted on purpose for testing.
- **Median / p95 / ms**: the middle time; the time that 95% of pages beat; a thousandth of a second.
- **Seed**: a number that makes the "random" test pages the same every run.
- **Exit code**: the small number a command returns at the end; here 1 means something was found.
- **pip / pytest**: Python's installer and its automatic test runner.

## Before → After

<p align="center"><img src="assets/before-after.png" alt="Before and after" width="100%"></p>

The demo poster as the browser paints it (left) and after `python -m render_text_audit demo.html --png` (right): the 4 planted problems are outlined on the real pixels. Regenerate with `python analysis/before_after.py`.

## 🤔 Why

Reading CSS tells you what the browser was asked to draw, not what a person sees. A headline can pass a computed-colour check and still sit on a photo, behind a sticker, past the edge of the canvas, or on top of another line. If you generate pages or cards from templates and data (posters, slides, social images, emails), those mistakes appear only for some inputs, so a human sees them last.

`render-text-audit` takes a loaded Playwright page and screenshots it a few times with CSS switches (text transparent, images hidden) to measure what was really painted.

| Issue | How it is detected | Needs pixels |
|---|---|:-:|
| `occluded` | an image is above the text in z-order, **and** hiding the image makes the glyph pixels come back | yes |
| `low_contrast` | WCAG ratio of the text colour against screenshot pixels behind the text box (text made transparent) | yes |
| `clipped` | more than 25% of a line box is outside the viewport | no |
| `text_overlap` | ink bands of two unrelated text elements intersect (nested `<mark>`/`<b>` are skipped) | no |

## 🚀 Install

<p align="center"><img src="assets/terminal.gif" alt="Terminal: demo page, audit output, 15 tests passing" width="80%"></p>

```bash
git clone https://github.com/Cray5TP/render-text-audit && cd render-text-audit
pip install -e ".[dev]" && playwright install chromium
python -m render_text_audit page.html --size 1280x720 --png annotated.png   # exit code 1 if anything is found
python -m pytest -q
```

From Python:

```python
from playwright.sync_api import sync_playwright
from render_text_audit import audit, overlay, reasons

with sync_playwright() as p:
    page = p.chromium.launch().new_page(viewport={"width": 1280, "height": 720})
    page.goto("file:///path/to/page.html")
    issues = audit(page)          # [{type, text, value, by, box, el}], [] means clean
    print(reasons(issues))        # ["Text contrast is too low: Lantern row (1.32)", ...]
    overlay(page, issues)         # draws labelled outlines, then page.screenshot(...)
```

Set the viewport to the full size of the thing you are auditing: anything outside it counts as clipped.

## 📊 Results

<table>
<tr>
<td width="50%"><img src="assets/fig1-bg.png" alt="Low-contrast catch rate by background type"><br><sub><b>Fig. 1</b> Low-contrast pages caught, by what is behind the text. The computed-style check gets 10/10 on solid colours and 2/10, 7/10, 4/10 on gradient, CSS photo and &lt;img&gt; photo, partly by luck (it assumes a white page); the axe-like check abstains on all 30.</sub></td>
<td width="50%"><img src="assets/fig2-false.png" alt="Clean pages wrongly flagged"><br><sub><b>Fig. 2</b> Clean pages wrongly flagged (of 40). Computed-style: 6, z-order only: 5, render-text-audit: 0.</sub></td>
</tr>
<tr>
<td width="50%"><img src="assets/fig3-time.png" alt="Median audit time per page"><br><sub><b>Fig. 3</b> Median time of <code>audit()</code> per page: 57 to 70 ms, 105 ms when an image is above text and two more screenshots are needed.</sub></td>
<td width="50%"><img src="assets/overlay.png" alt="Audit overlay on the demo poster"><br><sub><b>Fig. 4</b> The overlay on the fictional demo poster (<code>examples/demo_page.py</code>): four planted problems, four outlines.</sub></td>
</tr>
</table>

How it was measured: `python analysis/run_benchmark.py` (raw numbers in `analysis/results.json`), 2026-12-14, Windows, Python 3.12.8, Playwright 1.64.1, Chromium 156. 40 pages per defect type, 40 clean controls, one defect per page plus a clean headline, seeded so the pages are identical on every run. Background kinds for the low-contrast pages: 10 each of solid, gradient, CSS photo and `<img>` photo. Clean controls include tight line stacks, an inline `<mark>`, a transparent PNG above the text, and text near (but inside) the edges. A second pair of 40 pages puts 24px text just on either side of the 4.5:1 limit: 40/40 below it are flagged, 0/40 above it.

The DOM-only baselines are small scripts in `analysis/dom_only.py`, not the real axe-core. "Axe-like" mimics its documented behaviour of not deciding when it sees a background image or gradient.

**How to read the numbers.** Pages caught: higher is better, and 40 of 40 is the goal; the comparison (10 of 40 for the DOM-only check) shows how much a code-only check misses. False alarms on clean pages: the good value is 0, because every false alarm wastes a person's time and teaches them to ignore the robot. Time per page: lower is better; about 70 ms means you can check hundreds of designs in under a minute. The pair of pages just above and below the 4.5:1 limit (40 of 40 flagged below, 0 of 40 above) shows the cut-off is sharp where it should be.

## ⚙️ How it works

1. **DOM pass** (`collect`): walk visible text nodes, get each line box with `Range.getClientRects`, the colour, size, weight and effective opacity, and sample 8 points per line with `elementsFromPoint` to see whether an image is above the text.
2. **Contrast**: add `-webkit-text-fill-color: transparent` and screenshot. The pixels under each line box are what the text is drawn on. Each pixel gets a WCAG ratio (text opacity blended in); a text element fails when more than 35% of its pixels are below 4.5 (3.0 for large text).
3. **Occlusion**: only when an image candidate exists, two more screenshots with the images hidden. Visible glyph pixels with the image / glyph pixels without it; below 0.7 means occluded. A transparent corner of a PNG leaves the glyphs visible, so it is not reported.
4. **Geometry**: line boxes outside the viewport give `clipped`; the middle 74% of each line box (the "ink band", fonts have empty descent) is intersected across elements for `text_overlap`.

Tunables are module constants in `render_text_audit/audit.py` (`FAIL_FRACTION`, `VISIBLE_MIN`, `CLIP_MAX`, ...), and `audit()` takes `cover_selector` / `skip_selector` (default skips `[aria-hidden]`).

## ⚠️ Limits

- Synthetic pages with clear-cut planted defects: a perfect score here says the checks work as designed, not that real designs will score 100%. I have not run it on a corpus of real pages.
- It audits the viewport only. Text below the fold or inside an `overflow:hidden` box that is still on screen is not reported as clipped.
- Contrast is a per-pixel ratio under the text box, so a busy photo behind small text is judged by how many pixels fail, not by what a human can read. Text shadows and outlines are part of the background in the screenshot, which usually helps but is not modelled.
- Text in shadow DOM, iframes or `<canvas>` is not seen. Images are only the elements matched by `cover_selector`; a CSS `background-image` above text is not an "image" here.
- Speed: contrast is a pure-Python loop over a 72 px thumbnail per line box, fine for tens of text elements per page. Timing was not taken on a dedicated idle machine, so treat the milliseconds as an order of magnitude.
- The baselines are my approximations of DOM-only checks, not axe-core itself.

## ⭐ If this helped

A star helps others find it. Issues with a page that fools the audit are the most useful thing you can send.

## 📄 License

MIT, see [LICENSE](LICENSE). Third-party notes in [CREDITS.md](CREDITS.md).
