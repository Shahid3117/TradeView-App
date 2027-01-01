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
    page.on("dialog", lambda d: d.accept("15m"))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1200)
    def ev(js, arg=None): return page.evaluate(js, arg)
    def w(ms): page.wait_for_timeout(ms)
    def noerr(tag):
        ok(f"no pageerror ({tag})", len([e for e in errs if "favicon" not in e.lower()]) == 0, str(errs[:2]))

    # 1) 2-Stack layout
    page.select_option("#multiLayoutSel", "2v")
    page.wait_for_function("() => multi78.panes.length === 2 && multi78.panes.every(p => p.candles.length > 50)", timeout=60000)
    rects = ev("multi78.panes.map(p => { const r = p.el.getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)]; })")
    ok("2-Stack: pane1 neeche hai (y zyada), widths barabar", rects[1][1] > rects[0][1] + 100 and abs(rects[0][2] - rects[1][2]) < 40, str(rects))
    ok("layout preference save hua (2v)", ev("localStorage.getItem('tv_multi_layout')") == "2v")

    # 2) 3-Pane layout
    page.select_option("#multiLayoutSel", "3")
    page.wait_for_function("() => multi78.panes.length === 3 && multi78.panes.every(p => p.candles.length > 30)", timeout=90000)
    rects3 = ev("multi78.panes.map(p => { const r = p.el.getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y), Math.round(r.width)]; })")
    ok("3-Pane: teeno ek row me (x badhta, y same)", rects3[1][0] > rects3[0][0] + 100 and rects3[2][0] > rects3[1][0] + 100 and abs(rects3[0][1] - rects3[2][1]) < 30, str(rects3))

    # 3) Back to 2 + Fullscreen toggle
    page.select_option("#multiLayoutSel", "2")
    page.wait_for_function("() => multi78.panes.length === 2 && multi78.panes.every(p => p.candles.length > 50)", timeout=60000)
    page.locator('.mpane78').nth(1).locator('.mpane-fs78').click(); w(600)
    fs = ev("({d0: getComputedStyle(multi78.panes[0].el).display, w1: multi78.panes[1].el.getBoundingClientRect().width})")
    ok("fullscreen: pane0 chhupa, pane1 poora bada", fs["d0"] == "none" and fs["w1"] > 800, str(fs))
    page.locator('.mpane78').nth(1).locator('.mpane-fs78').click(); w(500)
    ok("fullscreen wapas: pane0 dikha", ev("getComputedStyle(multi78.panes[0].el).display") != "none")

    # 4) Active pane + unlock routing + TF select
    page.locator('.mpane78').nth(1).locator('.mpane-body78').click(position={"x": 120, "y": 120}); w(400)
    ok("active pane = pane1 (class lagi)", ev("multi78.panes[1].el.classList.contains('mpane-active78')") and ev("multi78.activeIdx") == 1)
    page.locator("#multiLock78").click(); w(300)  # unlock
    before0 = ev("multi78.panes[0].symbol")
    ev("pickSymbol('SOLUSDT')")
    page.wait_for_function("() => multi78.panes[1].symbol === 'SOLUSDT'", timeout=30000)
    ok("unlock: external symbol sirf active pane (pane1) par", ev("multi78.panes[0].symbol") == before0, f"pane0={before0}")
    # TF select unlocked on pane0
    page.locator('.mpane78').nth(0).locator('select.mpane-tf78').select_option("1h")
    page.wait_for_function("() => multi78.panes[0].tf === '1h'", timeout=15000)
    ok("pane TF select: pane0 1h, pane1 pehla TF", ev("multi78.panes[1].tf") != "1h", f"pane1tf={ev('multi78.panes[1].tf')}")

    # 5) Exit saves '1'; select 2 saves '2'; reload auto-restore
    page.locator("#multiExit78").click(); w(500)
    ok("exit par layout pref = 1", ev("localStorage.getItem('tv_multi_layout')") == "1")
    page.select_option("#multiLayoutSel", "2")
    page.wait_for_function("() => multi78.panes.length === 2 && multi78.panes.every(p => p.candles.length > 50)", timeout=60000)
    ok("select 2 par pref = 2", ev("localStorage.getItem('tv_multi_layout')") == "2")
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => window.multi78 && multi78.on && multi78.panes.length === 2 && multi78.panes.every(p => p.candles.length > 20)", timeout=90000)
    ok("reload par saved layout auto-restore (2-pane)", True)

    # 6) PDF report popup
    got_popup = False
    try:
        with page.expect_popup(timeout=12000) as pop_info:
            page.locator("#pdfBtn78").click()
        pop = pop_info.value
        pop.wait_for_load_state("load", timeout=15000)
        pc = pop.content()
        got_popup = "Chart Report" in pc and ("BTC" in pc or "ETH" in pc or "SOL" in pc)
        ok("PDF button: report popup khula jisme chart+stats", got_popup)
        pop.close()
    except Exception as e:
        ok("PDF button: report popup khula jisme chart+stats", False, str(e)[:120])

    # cleanup exit + regression-lite
    ev("exitMulti78()"); w(600)
    ok("cleanup: single mode wapas", ev("document.getElementById('multiWrap78').style.display") == "none")
    opts = ev("[...document.querySelectorAll('#chartTypeSel option')].length")
    ok("regression-lite: 17 chart types", opts == 17, str(opts))
    ok("regression-lite: layout select options 5", ev("[...document.querySelectorAll('#multiLayoutSel option')].length") == 5)

    noerr("poora §79 flow")
    b.close()

fails = [r for r in results if not r[1]]
print(f"TOTAL FAILS: {len(fails)}  ({len(results)} checks)")
