import base64
import pathlib
import subprocess
import sys
from io import BytesIO

import pytest
from PIL import Image

from render_text_audit import audit, contrast_ratio, reasons, threshold

ROOT = pathlib.Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def browser():
    sync_playwright = pytest.importorskip("playwright.sync_api").sync_playwright
    p = sync_playwright().start()
    try:
        b = p.chromium.launch()
    except Exception as e:   # chromium not installed: `playwright install chromium`
        p.stop()
        pytest.skip(f"playwright chromium not available: {e}")
    yield b
    b.close()
    p.stop()


def run(browser, body, css=""):
    page = browser.new_page(viewport={"width": 600, "height": 300})
    page.set_content(f"<style>*{{margin:0}}body{{width:600px;height:300px;position:relative;overflow:hidden;font:700 28px Arial}}"
                     f".a{{position:absolute}}{css}</style>{body}")
    try:
        return audit(page)
    finally:
        page.close()


def png_uri(color):
    buf = BytesIO()
    Image.new("RGBA", (120, 120), color).save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def types(issues):
    return sorted(i["type"] for i in issues)


def test_contrast_ratio_known_values():
    assert contrast_ratio((0, 0, 0), (255, 255, 255)) == pytest.approx(21.0)
    assert contrast_ratio((119, 119, 119), (255, 255, 255)) == pytest.approx(4.48, abs=.02)
    assert contrast_ratio((10, 20, 30), (10, 20, 30)) == pytest.approx(1.0)


def test_threshold_large_text():
    assert threshold(16, 400) == 4.5
    assert threshold(32, 700) == 3.0
    assert threshold(32, 400) == 4.5
    assert threshold(40, 400) == 3.0


def test_clean_page_has_no_issues(browser):
    assert run(browser, '<div class=a style="left:20px;top:20px;color:#111;background:#fff;width:560px;height:260px">Hello there</div>') == []


def test_low_contrast_on_solid_background(browser):
    out = run(browser, '<div class=a style="left:20px;top:20px;color:#bbb;background:#fff">pale grey</div>')
    assert types(out) == ["low_contrast"] and out[0]["value"] < 2


def test_low_contrast_found_on_gradient_the_dom_cannot_see(browser):
    # the element's own background is transparent; the gradient lives on a sibling
    body = ('<div class=a style="inset:0;background:linear-gradient(90deg,#fff,#eee)"></div>'
            '<div class=a style="left:20px;top:20px;color:#fafafa">white on near-white</div>')
    assert types(run(browser, body)) == ["low_contrast"]


def test_large_text_uses_the_lower_threshold(browser):
    # #959595 on white is about 3.0:1: fails at 28px, passes as 48px text
    small = run(browser, '<div class=a style="left:10px;top:10px;color:#949494;background:#fff;font-size:28px">grey</div>')
    big = run(browser, '<div class=a style="left:10px;top:10px;color:#949494;background:#fff;font-size:48px">grey</div>')
    assert types(small) == ["low_contrast"] and big == []


def test_text_under_opaque_image_is_occluded(browser):
    body = (f'<div class=a style="left:20px;top:20px;color:#fff;background:#222">covered words</div>'
            f'<img class=a style="left:10px;top:10px;width:200px;height:60px" src="{png_uri((200, 30, 30, 255))}">')
    out = run(browser, body)
    assert "occluded" in types(out) and out[0]["by"] == "img"


def test_text_under_transparent_image_is_not_occluded(browser):
    body = (f'<div class=a style="left:20px;top:20px;color:#fff;background:#222;padding:4px">visible words</div>'
            f'<img class=a style="left:10px;top:10px;width:200px;height:60px" src="{png_uri((0, 0, 0, 0))}">')
    assert run(browser, body) == []


def test_text_above_image_is_not_occluded(browser):
    body = (f'<img class=a style="left:10px;top:10px;width:300px;height:60px" src="{png_uri((20, 20, 20, 255))}">'
            f'<div class=a style="left:20px;top:20px;color:#fff">on top of it</div>')
    assert run(browser, body) == []


def test_clipped_by_viewport_edge(browser):
    out = run(browser, '<div class=a style="left:420px;top:20px;white-space:nowrap;color:#000;background:#fff">cut off at the right edge</div>')
    assert types(out) == ["clipped"] and out[0]["value"] > .25


def test_overlapping_text(browser):
    body = ('<div class=a style="left:20px;top:20px;color:#000;background:#fff;white-space:nowrap">first line here</div>'
            '<div class=a style="left:30px;top:28px;color:#003;background:#ff0;white-space:nowrap">second line here</div>')
    assert "text_overlap" in types(run(browser, body))


def test_nested_inline_text_is_not_an_overlap_and_stacked_lines_are_fine(browser):
    body = ('<p class=a style="left:20px;top:20px;color:#000;background:#fff;line-height:1.2">some <mark>marked</mark> words</p>'
            '<div class=a style="left:20px;top:80px;color:#000;background:#fff">next block</div>')
    assert run(browser, body) == []


def test_aria_hidden_text_is_skipped(browser):
    assert run(browser, '<div aria-hidden=true class=a style="left:20px;top:20px;color:#fff;background:#fff">decor</div>') == []


def test_reasons_sentences():
    issues = [{"type": "low_contrast", "text": "x", "value": 1.2}, {"type": "text_overlap", "text": "a <-> b", "value": .5}]
    assert reasons(issues) == ["Text contrast is too low: x (1.2)", "Text overlaps other text: a <-> b"]
    assert reasons([]) == []


def test_cli_reports_demo_page(browser, tmp_path):
    out = tmp_path / "demo.html"
    subprocess.run([sys.executable, str(ROOT / "examples" / "demo_page.py"), str(out)], check=True, capture_output=True)
    r = subprocess.run([sys.executable, "-m", "render_text_audit", str(out), "--size", "960x540", "--png", str(tmp_path / "a.png")],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 1
    for kind in ("occluded", "low_contrast", "clipped", "text_overlap"):
        assert kind in r.stdout
    assert (tmp_path / "a.png").stat().st_size > 1000
