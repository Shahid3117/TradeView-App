from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

BASE = "http://127.0.0.1:8000/"
with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1200)
    page.evaluate("document.querySelector('#shahidBtn').click()")  # dono indicators ON (coexistence)
    page.wait_for_timeout(800)

    def fx(): return page.evaluate("window.__fxStats")
    def sh(): return page.evaluate("window.__shStats")
    def set_tf(tf):
        page.locator(f'[data-tf="{tf}"]').first.click()
        page.wait_for_timeout(2500)

    # --- 15m baseline (compact behavior pehle jaisa) ---
    f15, s15 = fx(), sh()
    print("15m fx boxes:", f15["boxes"], "sh boxes:", s15["boxes"])
    ok("15m par dono indicators boxes banate hain", f15["boxes"] > 3 and s15["boxes"] > 3, f"fx={f15['boxes']} sh={s15['boxes']}")
    ok("15m par instances == boxes (consistency)", len(f15["instances"]) == f15["boxes"] and len(s15["instances"]) == s15["boxes"])

    # --- clearOverlays exists + stats reset ---
    ok("clearOverlays() function maujood hai", page.evaluate("typeof clearOverlays") == "function")
    page.evaluate("clearOverlays()")
    page.wait_for_timeout(300)
    ok("clearOverlays se stats zero", fx()["boxes"] == 0 and sh()["boxes"] == 0 and page.evaluate("window.__fxLatestInfo.length") == 0)
    page.evaluate("drawDrawings()")
    page.wait_for_timeout(500)
    ok("clearOverlays ke baad redraw se boxes wapas", fx()["boxes"] > 3 and sh()["boxes"] > 3)

    # --- 1h: compact (latest 3 per session => max 9 per indicator) ---
    set_tf("1h")
    f1, s1 = fx(), sh()
    print("1h fx boxes:", f1["boxes"], f1["instances"], "sh boxes:", s1["boxes"], s1["instances"])
    ok("1h par FX boxes compact (<=9, pehle 30 the)", 0 < f1["boxes"] <= 9, f"fx={f1['boxes']}")
    ok("1h par Shahid boxes compact (<=9, pehle 30 the)", 0 < s1["boxes"] <= 9, f"sh={s1['boxes']}")
    ok("1h par dono indicators saath render (coexistence)", f1["boxes"] > 0 and s1["boxes"] > 0)
    ok("1h instances == boxes", len(f1["instances"]) == f1["boxes"] and len(s1["instances"]) == s1["boxes"])

    # --- 1h strict-end data check: latest closed sessions ke end coords visible/W ke andar clamp ---
    ends = page.evaluate("""() => {
      const ts = chart.timeScale(), W = container.clientWidth, cs = state.candles, lastT = cs[cs.length-1].time;
      const out = [];
      [window.__fxLatestInfo, window.__shLatestInfo].forEach(arr => (arr||[]).filter(Boolean).forEach(z => {
        out.push({name: z.name, s1: z.s1, s1closed: z.s1 <= lastT, xEnd: ts.timeToCoordinate(z.s1), W});
      }));
      return out;
    }""")
    print("latest ends:", ends)
    closed_ok = all((e["xEnd"] is not None and e["xEnd"] <= e["W"] + 1) for e in ends if e["s1closed"]) if ends else False
    ok("closed sessions ke end coords right-edge ke andar (strict end)", closed_ok and len(ends) >= 4, str(ends)[:200])

    # --- 1h scale-tag dedupe registry: max 4 tags (2 indicators x hi/lo), duplicates nahi ---
    reg = page.evaluate("window.__sessTagYs || []")
    print("tag registry Ys:", [round(y) for y in reg])
    ok("1h par scale tags deduped (registry <=4)", 0 < len(reg) <= 4, str([round(y) for y in reg]))
    sorted_reg = sorted(reg)
    mind = min([b - a for a, b in zip(sorted_reg, sorted_reg[1:])], default=999)
    ok("1h tags me koi 14px ke andar collision nahi", mind >= 14, f"minGap={mind}")

    page.screenshot(path="/tmp/s72_1h_after.png")

    # --- extend abhi bhi kaam karta hai (strict clamp extend par bypass) ---
    page.evaluate("""() => { const c = fxSessionsCfg(); c.sessions[0].extend = true; fxSaveCfg(c); drawDrawings(); }""")
    page.wait_for_timeout(600)
    ok("extend=true par boxes bane rahe (right-edge clamp bypass)", fx()["boxes"] > 0)
    page.evaluate("""() => { const c = fxSessionsCfg(); c.sessions[0].extend = false; fxSaveCfg(c); drawDrawings(); }""")
    page.wait_for_timeout(500)

    # --- Replay safety on 1h (candles slice -> koi future instance nahi) ---
    page.evaluate("""() => { state.candles = state.candles.slice(0, Math.floor(state.candles.length * 0.6)); drawDrawings(); }""")
    page.wait_for_timeout(700)
    rs = page.evaluate("""() => { const lastT = state.candles[state.candles.length-1].time;
      const chk = a => (a||[]).filter(Boolean).filter(z => z.s0 > lastT).length;
      return {fxFuture: chk(window.__fxLatestInfo), shFuture: chk(window.__shLatestInfo)}; }""")
    ok("1h replay-safe: slice ke baad future instances 0", rs["fxFuture"] == 0 and rs["shFuture"] == 0, str(rs))

    # --- TF switch round-trip 1h -> 15m: stale overlays nahi (15m counts/config wapas) ---
    set_tf("15m")
    f15b, s15b = fx(), sh()
    print("back15m fx:", f15b["boxes"], "sh:", s15b["boxes"])
    ok("15m par wapas aane par counts normal (stale nahi)", f15b["boxes"] > 3 and s15b["boxes"] > 3 and len(f15b["instances"]) == f15b["boxes"])
    page.screenshot(path="/tmp/s72_back15m_after.png")

    errs = [e for e in errs if "favicon" not in e.lower()]
    ok("no page errors", len(errs) == 0, str(errs[:4]))
    b.close()

fails = [r for r in results if not r[1]]
print(f"TOTAL FAILS: {len(fails)}  ({len(results)} checks)")
