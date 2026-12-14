"""Plant defects in synthetic pages, audit them, compare with DOM-only baselines. Writes analysis/results.json.

python analysis/run_benchmark.py [--n 40]
"""
import argparse
import json
import pathlib
import platform
import statistics as st
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import playwright
from playwright.sync_api import sync_playwright

from dom_only import dom_contrast, z_order_occluded
from pages import H, W, make, make_edge
from render_text_audit import audit

ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int, default=40)
n = ap.parse_args().n
KINDS = ["contrast", "occluded", "overlap", "clipped", "clean"]
res = {"n_per_kind": n, "viewport": [W, H], "kinds": {}, "timing_ms": {}}
times = {k: [] for k in KINDS}

with sync_playwright() as p:
    b = p.chromium.launch()
    res["chromium"] = b.version
    pg = b.new_page(viewport={"width": W, "height": H})
    pg.set_content(make("clean", 0)["html"])
    audit(pg)   # warm-up
    for kind in KINDS:
        r = {"pages": n, "caught": 0, "collateral_pages": 0, "false_alarm_pages": 0, "false_alarm_issues": [],
             "by_bg": {}, "computed_style": {"caught": 0, "false_alarm_pages": 0}, "axe_like": {"caught": 0, "undecided_pages": 0, "false_alarm_pages": 0},
             "z_order_only": {"caught": 0, "false_alarm_pages": 0}, "missed": []}
        for i in range(n):
            spec = make(kind, i)
            pg.set_content(spec["html"])
            t0 = time.perf_counter()
            issues = audit(pg)
            times[kind].append((time.perf_counter() - t0) * 1000)
            got = {x["type"] for x in issues}
            cs, ax, und = dom_contrast(pg, "Fair" if kind == "contrast" else None)   # contrast pages: judge the planted element, not the headline
            zo = z_order_occluded(pg)
            if kind == "clean":
                r["false_alarm_pages"] += bool(issues)
                r["false_alarm_issues"] += [{"i": i, "type": x["type"], "text": x["text"], "value": x["value"]} for x in issues]
                r["computed_style"]["false_alarm_pages"] += bool(cs)
                r["axe_like"]["false_alarm_pages"] += bool(ax)
                r["axe_like"]["undecided_pages"] += bool(und)
                r["z_order_only"]["false_alarm_pages"] += bool(zo)
                continue
            hit = spec["expect"] in got
            r["caught"] += hit
            r["collateral_pages"] += bool(got - {spec["expect"]})
            if not hit:
                r["missed"].append(i)
            bg = r["by_bg"].setdefault(spec["bg"], {"planted": 0, "caught": 0, "computed_style": 0, "axe_like": 0, "axe_like_undecided": 0})
            bg["planted"] += 1
            bg["caught"] += hit
            if kind == "contrast":
                bg["computed_style"] += bool(cs)
                bg["axe_like"] += bool(ax)
                bg["axe_like_undecided"] += bool(und)
                r["computed_style"]["caught"] += bool(cs)
                r["axe_like"]["caught"] += bool(ax)
                r["axe_like"]["undecided_pages"] += bool(und)
            if kind == "occluded":
                r["z_order_only"]["caught"] += bool(zo)
        res["kinds"][kind] = r
    # threshold accuracy: solid backgrounds, 24px text at a known ratio just below / just above the 4.5:1 limit
    edge = {}
    for name, fail in (("just_below_4.5", True), ("just_above_4.5", False)):
        flagged = 0
        for i in range(n):
            pg.set_content(make_edge(i, fail)["html"])
            flagged += any(x["type"] == "low_contrast" for x in audit(pg))
        edge[name] = {"pages": n, "flagged": flagged}
    res["threshold_edge"] = edge
    # second, timing-only pass over the same pages (warm caches) to check the first numbers are stable
    again = []
    for kind in KINDS:
        for i in range(n):
            pg.set_content(make(kind, i)["html"])
            t0 = time.perf_counter()
            audit(pg)
            again.append((time.perf_counter() - t0) * 1000)
    b.close()

allt = [t for k in KINDS for t in times[k]]
q = lambda v, f: sorted(v)[min(len(v) - 1, int(len(v) * f))]
res["timing_ms"] = {"mean": round(st.mean(allt), 1), "median": round(st.median(allt), 1), "p95": round(q(allt, .95), 1),
                    "second_pass_median": round(st.median(again), 1),
                    "by_kind_median": {k: round(st.median(times[k]), 1) for k in KINDS}}
res["env"] = {"python": platform.python_version(), "playwright": getattr(playwright, "__version__", "?"), "os": platform.platform()}
pathlib.Path(__file__).with_name("results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
for k, r in res["kinds"].items():
    print(k, {x: r[x] for x in ("caught", "collateral_pages", "false_alarm_pages") if r[x]}, "missed", r["missed"][:10])
print(res["timing_ms"], res["threshold_edge"])
