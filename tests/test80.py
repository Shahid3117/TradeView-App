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
    page.on("dialog", lambda d: d.accept("1"))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1300)
    def ev(js, arg=None): return page.evaluate(js, arg)
    def w(ms): page.wait_for_timeout(ms)
    def noerr(tag):
        ok(f"no pageerror ({tag})", len([e for e in errs if "favicon" not in e.lower()]) == 0, str(errs[:2]))

    nchk = ev("document.querySelectorAll('.ind-chk[data-ind]').length")
    ok("panel checkboxes = 46 (35 purane + 11 naye)", nchk == 46, str(nchk))

    def enable(ind_id, legend_text):
        ev(f"document.querySelector('[data-ind=\"{ind_id}\"]').click()")
        try:
            page.wait_for_function(f"() => document.getElementById('indLegend').textContent.includes('{legend_text}')", timeout=15000)
            ok(f"{ind_id} ON + legend me '{legend_text}'", True)
        except Exception:
            ok(f"{ind_id} ON + legend me '{legend_text}'", False, ev("document.getElementById('indLegend').textContent")[:160])
        w(500)

    enable("tsi", "TSI")
    enable("uo", "Ultimate")
    enable("cmo", "CMO")
    enable("aroon", "Aroon")
    enable("custom1", "Visual Builder")
    enable("chaikin", "Chaikin Oscillator")
    enable("ad", "Accumulation")
    enable("pvt", "Price Volume Trend")
    enable("bbpct", "BB %B")

    # custom1 calc sanity (direct function)
    c1 = ev("""() => { const a = custom1Calc(state.candles, 0, 14, 1, 9); const b = custom1Calc(state.candles, 1, 14, 2, 9);
        const c = custom1Calc(state.candles, 2, 14, 1, 9);
        const last = x => x[x.length - 1];
        return [last(a) != null, last(b) != null && b[b.length-1] >= 0 && b[b.length-1] <= 100, last(c) != null]; }""")
    ok("custom1 teeno modes (Close/RSI/MACD) values dete hain", all(c1), str(c1))

    # divmark: enable + function shape (1d par divergence zyada milega)
    ev("document.querySelector('[data-ind=\"divmark\"]').click()")
    page.wait_for_function("() => document.getElementById('indLegend').textContent.includes('Divergence Marks')", timeout=15000)
    ok("divmark ON + legend title", True)
    ev("loadSymbol(state.symbol, '1d')")
    page.wait_for_function("() => state.candles && state.candles.length > 100", timeout=60000)
    w(800)
    dm = ev("""() => { const m = divMarkers80(state.candles, closes(), 14, 5);
        return {isArr: Array.isArray(m), n: m.length, shaped: m.every(x => x.time && x.position && x.shape)}; }""")
    ok("divMarkers80: array + sahi shape (1d par)", dm["isArr"] and dm["shaped"], str(dm))

    # volprofile
    ev("document.querySelector('[data-ind=\"volprofile\"]').click()")
    page.wait_for_function("() => document.getElementById('indLegend').textContent.includes('Volume Profile')", timeout=15000)
    page.wait_for_selector("#vpLayer80", timeout=10000)
    w(1200)
    vp = ev("""() => { const c = vpCompute80(null); return {poc: c ? c.pocPrice : null, on: vpOn80,
        w: vpLayer80 ? vpLayer80.width : 0}; }""")
    ok("volprofile: layer bani + POC compute hua", vp["on"] and vp["w"] > 0 and vp["poc"] and vp["poc"] > 0, str(vp))

    # screenshot (VP + TSI + divergence markers dikhen)
    ev("loadSymbol(state.symbol, '15m')")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    w(1800)
    page.screenshot(path="/home/user/section80-indicators.png")

    opts = ev("[...document.querySelectorAll('#chartTypeSel option')].length")
    ok("regression-lite: 17 chart types", opts == 17, str(opts))

    noerr("poora §80 flow")
    b.close()

fails = [r for r in results if not r[1]]
print(f"TOTAL FAILS: {len(fails)}  ({len(results)} checks)")
