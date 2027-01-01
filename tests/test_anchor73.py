from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

BASE = "http://127.0.0.1:8000/"
ANCHOR_JS = """() => {
  const lastT = state.candles[state.candles.length - 1].time;
  const pick = a => (a || []).filter(Boolean).filter(z => z.s1 <= lastT).map(z => ({name: z.name, s0: z.s0, s1: z.s1, hi: z.hi, lo: z.lo}));
  return {fx: pick(window.__fxLatestInfo), sh: pick(window.__shLatestInfo)};
}"""
PIXEL_JS = """() => {
  const lastT = state.candles[state.candles.length - 1].time;
  const ts = chart.timeScale(), W = container.clientWidth, H = container.clientHeight;
  const ctx = document.getElementById('drawLayer').getContext('2d');
  const dpr = window.devicePixelRatio || 1;
  const alphaAt = (x, y) => ctx.getImageData(Math.round(x * dpr), Math.round(y * dpr), 1, 1).data[3];
  const tries = [...(window.__fxLatestInfo || []), ...(window.__shLatestInfo || [])].filter(Boolean).filter(z => z.s1 <= lastT);
  for (const z of tries) {
    const i0 = state.candles.findIndex(c => c.time >= z.s0);
    if (i0 < 0) continue;
    const x = ts.timeToCoordinate(state.candles[Math.min(state.candles.length - 1, i0 + 1)].time);
    const yMid = mainSeries.priceToCoordinate((z.hi + z.lo) / 2);
    if (x == null || yMid == null) continue;
    if (x < 8 || x > W - 8 || yMid < 8 || yMid > H - 8) continue;
    return {found: true, name: z.name, x: Math.round(x), y: Math.round(yMid), alpha: alphaAt(x, yMid)};
  }
  return {found: false};
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1200)
    page.evaluate("document.querySelector('#shahidBtn').click()")
    page.wait_for_timeout(600)
    page.locator('[data-tf="1h"]').first.click()
    page.wait_for_timeout(2500)
    page.evaluate("() => { settings.autoScale = false; saveSettings(); try { applyScales61(); } catch(e){} drawDrawings(); }")
    page.wait_for_timeout(600)

    def anchors(): return page.evaluate(ANCHOR_JS)
    def pixel(): return page.evaluate(PIXEL_JS)
    def locked(tag):
        px = pixel()
        ok(f"{tag}: overlay pixel-locked to candles", px.get("found") and px.get("alpha", 0) > 40, str(px))
        return px

    A0 = anchors()
    print("anchors0 fx:", A0["fx"], "sh:", A0["sh"])
    ok("baseline: dono indicators ke closed anchors maujood", len(A0["fx"]) >= 2 and len(A0["sh"]) >= 2)
    locked("shuru me")

    box = page.locator("#chart").bounding_box()
    cx, cy = box["x"] + box["width"] * 0.45, box["y"] + box["height"] * 0.5
    ax = box["x"] + box["width"] - 25  # price axis zone

    # --- Time pan drag (pane ko drag) ---
    page.mouse.move(cx, cy); page.mouse.down()
    page.mouse.move(cx + 110, cy, steps=12); page.mouse.up()
    page.wait_for_timeout(600)
    ok("time-pan ke baad anchors unchanged (market coords)", anchors() == A0)
    locked("time-pan ke baad")
    page.screenshot(path="/tmp/s73_1h_panned.png")

    # --- Wheel zoom (pane) ---
    page.mouse.move(cx, cy)
    page.mouse.wheel(0, -1200)
    page.wait_for_timeout(800)
    ok("wheel-zoom ke baad anchors unchanged", anchors() == A0)
    locked("wheel-zoom ke baad")

    # --- Price-axis wheel (time-range subscription nahi fire hota; container sync redraw cover) ---
    page.mouse.move(ax, cy); page.wait_for_timeout(250)
    page.mouse.wheel(0, -1500)
    page.wait_for_timeout(600)
    ok("price-axis wheel ke baad anchors unchanged", anchors() == A0)
    locked("price-axis wheel ke baad")

    # --- Price-axis drag pan ---
    page.mouse.move(ax, cy); page.mouse.down()
    page.mouse.move(ax, cy + 130, steps=12); page.mouse.up()
    page.wait_for_timeout(500)
    ok("price-axis drag ke baad anchors unchanged", anchors() == A0)
    locked("price-axis drag ke baad")

    # --- Resize ---
    page.set_viewport_size({"width": 1100, "height": 750})
    page.wait_for_timeout(1000)
    ok("resize ke baad anchors unchanged", anchors() == A0)
    cvs = page.evaluate("""() => { const c = document.getElementById('drawLayer');
      const dpr = window.devicePixelRatio || 1;
      return {bw: c.width, expect: Math.round(container.clientWidth * dpr), sw: c.style.width, cw: container.clientWidth, tr: c.style.transform}; }""")
    print(" canvas:", cvs)
    ok("resize ke baad canvas backing == container*dpr (no scale mismatch)", cvs["bw"] == cvs["expect"], str(cvs))
    locked("resize ke baad")
    page.set_viewport_size({"width": 1400, "height": 900})
    page.wait_for_timeout(900)
    ok("wapas resize par anchors unchanged", anchors() == A0)
    locked("wapas resize ke baad")

    # --- §72 behavior retained: 1h compact + clearOverlays ---
    page.evaluate("drawDrawings()"); page.wait_for_timeout(400)
    fb = page.evaluate("window.__fxStats.boxes"); sb = page.evaluate("window.__shStats.boxes")
    ok("1h compact retained (boxes <=9 each)", 0 < fb <= 9 and 0 < sb <= 9, f"fx={fb} sh={sb}")
    ok("clearOverlays() abhi bhi maujood", page.evaluate("typeof clearOverlays") == "function")
    ok("scheduleSessionRedraw73 maujood", page.evaluate("typeof scheduleSessionRedraw73") == "function")

    errs = [e for e in errs if "favicon" not in e.lower()]
    ok("no page errors", len(errs) == 0, str(errs[:4]))
    b.close()

fails = [r for r in results if not r[1]]
print(f"TOTAL FAILS: {len(fails)}  ({len(results)} checks)")
