from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

BASE = "http://127.0.0.1:8000/"
ANSWER = ["ETHUSDT"]
with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("dialog", lambda d: d.accept(ANSWER[0]))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1300)
    def ev(js, arg=None): return page.evaluate(js, arg)
    def w(ms): page.wait_for_timeout(ms)
    def noerr(tag):
        ok(f"no pageerror ({tag})", len([e for e in errs if "favicon" not in e.lower()]) == 0, str(errs[:2]))

    initSym = ev("state.symbol")
    ok("single mode default: multiWrap hidden", ev("getComputedStyle(document.getElementById('multiWrap78')).display") == "none")

    # 1) 2-Pane enter
    page.select_option("#multiLayoutSel", "2")
    page.wait_for_function("() => window.multi78 && multi78.panes.length === 2 && multi78.panes.every(p => p.candles && p.candles.length > 50)", timeout=60000)
    w(800)
    syms = ev("multi78.panes.map(p => p.symbol)")
    ok("2 panes bane, pane0 = current symbol", syms[0] == initSym, str(syms))
    ok("pane1 dusra symbol (ETHUSDT)", syms[1] == "ETHUSDT", str(syms))
    sizes = ev("multi78.panes.map(p => { const r = p.el.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })")
    ok("dono pane visible size wale", all(s[0] > 250 and s[1] > 180 for s in sizes), str(sizes))
    ok("multiWrap show ho gaya", ev("document.getElementById('multiWrap78').style.display") == "flex")

    # 2) Crosshair sync: pane0 par mouse -> lastSync set
    bb = page.locator('.mpane78').first.locator('.mpane-body78').bounding_box()
    page.mouse.move(bb["x"] + bb["width"] * 0.55, bb["y"] + bb["height"] * 0.5, steps=6)
    try:
        page.wait_for_function("() => window.multi78 && multi78.lastSync != null", timeout=10000)
        ok("crosshair move pane0 par detect hua (sync handler chala)", True)
    except Exception:
        ok("crosshair move pane0 par detect hua (sync handler chala)", False)

    # 3) Resize drag: vertical splitter kheecho
    sp = page.locator('.msplit-v78').first.bounding_box()
    w0 = ev("multi78.panes[0].el.getBoundingClientRect().width")
    cx, cy = sp["x"] + sp["width"] / 2, sp["y"] + sp["height"] / 2
    page.mouse.move(cx, cy); page.mouse.down()
    page.mouse.move(cx + 150, cy, steps=10); page.mouse.up()
    w(700)
    w1 = ev("multi78.panes[0].el.getBoundingClientRect().width")
    ok("splitter drag se pane0 bada hua", w1 > w0 + 80, f"{w0:.0f} -> {w1:.0f}")

    # 4) Visible range sync: pane0 range badlo, pane1 par bhi aaye
    ev("""() => { const p = multi78.panes; const t = p[0].candles[100].time;
        p[0].chart.timeScale().setVisibleRange({from: t, to: t + 3600 * 24 * 5}); }""")
    synced = True
    try:
        page.wait_for_function("""() => { const a = multi78.panes[0].chart.timeScale().getVisibleRange();
            const b = multi78.panes[1].chart.timeScale().getVisibleRange();
            return a && b && (Math.abs(a.from - b.from) + Math.abs(a.to - b.to)) < 7200; }""", timeout=20000)
    except Exception:
        synced = False
    rng = ev("""() => { const a = multi78.panes[0].chart.timeScale().getVisibleRange();
        const b = multi78.panes[1].chart.timeScale().getVisibleRange(); return [a, b]; }""")
    ok("range sync: pane1 ka range pane0 jaisa", synced, str(rng)[:120])

    # 5) Sync Lock ON: main symbol badlo -> saare pane badlein
    ev("pickSymbol('SOLUSDT')")
    page.wait_for_function("() => multi78.panes.every(p => p.symbol === 'SOLUSDT')", timeout=30000)
    page.wait_for_function("() => multi78.panes.every(p => p.candles.length > 50)", timeout=60000)
    ok("lock ON: symbol change saare panes par gaya (SOLUSDT)", True)

    # 6) Lock OFF: main symbol badlo -> pane NA badlein; phir pane-level change sirf usi pane par
    page.locator("#multiLock78").click(); w(400)
    ok("lock OFF persisted", ev("localStorage.getItem('tv_multi_lock')") == "0")
    ev("pickSymbol('ETHUSDT')")
    w(3000)
    still = ev("multi78.panes.map(p => p.symbol)")
    ok("lock OFF: main change se panes nahi badle", still == ["SOLUSDT", "SOLUSDT"], str(still))
    ANSWER[0] = "BTCUSDT"
    page.locator('.mpane78').nth(1).locator('.mpane-sym78').click()
    page.wait_for_function("() => multi78.panes[1].symbol === 'BTCUSDT'", timeout=15000)
    ok("unlocked pane change: sirf pane1 BTCUSDT, pane0 SOLUSDT", ev("multi78.panes[0].symbol") == "SOLUSDT")

    # 7) 4-Grid
    page.select_option("#multiLayoutSel", "4")
    page.wait_for_function("() => multi78.panes.length === 4 && multi78.panes.every(p => p.candles && p.candles.length > 20)", timeout=90000)
    w(800)
    ok("4 panes grid: saare visible", ev("document.querySelectorAll('.mpane78').length") == 4 and ev("document.querySelectorAll('.msplit-v78').length") == 2 and ev("document.querySelectorAll('.msplit-h78').length") == 1)

    # 8) Exit -> single chart intact
    page.locator("#multiExit78").click(); w(800)
    ok("exit: multiWrap hidden + select 1", ev("document.getElementById('multiWrap78').style.display") == "none" and ev("document.getElementById('multiLayoutSel').value") == "1")
    page.wait_for_function("() => { const c = document.querySelector('#chart canvas'); return c && c.getBoundingClientRect().width > 200; }", timeout=20000)
    ok("exit ke baad main chart canvas wapas visible", True)
    ev("pickSymbol('BTCUSDT')")
    page.wait_for_function("() => state.symbol === 'BTCUSDT' && state.candles && state.candles.length > 50", timeout=60000)
    ok("single mode me symbol switch abhi bhi kaam karta", True)

    # 9) Regression-lite
    opts = ev("[...document.querySelectorAll('#chartTypeSel option')].length")
    ok("regression-lite: 17 chart types", opts == 17, str(opts))
    ok("regression-lite: sync+screener buttons", page.locator("#syncBtn").count() == 1 and page.locator("#screenerBtn").count() == 1)
    ok("regression-lite: multi select hai", page.locator("#multiLayoutSel").count() == 1)

    noerr("poora M5-lite flow")
    b.close()

fails = [r for r in results if not r[1]]
print(f"TOTAL FAILS: {len(fails)}  ({len(results)} checks)")
