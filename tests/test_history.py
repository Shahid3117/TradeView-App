from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto("http://127.0.0.1:8000/", wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(800)

    def chart_box():
        return page.evaluate("(() => { const r = document.querySelector('#chart').getBoundingClientRect(); return {x:r.x, y:r.y, w:r.width, h:r.height}; })()")
    def at(fx, fy):
        bx = chart_box()
        return (bx["x"] + bx["w"] * fx, bx["y"] + bx["h"] * fy)
    def trend_xy():
        return page.evaluate("""(() => { const d = drawings.find(x => x.type === 'trend'); if (!d) return null; const r = document.querySelector('#chart').getBoundingClientRect(); return {x: r.x + (drawX(d.p1.time) + drawX(d.p2.time)) / 2, y: r.y + (mainSeries.priceToCoordinate(d.p1.price) + mainSeries.priceToCoordinate(d.p2.price)) / 2}; })()""")
    def trend_pts():
        return page.evaluate("(() => { const d = drawings.find(x => x.type === 'trend'); return d ? JSON.stringify([d.p1, d.p2]) : null; })()")
    def dispatch_key(init):
        page.evaluate("""(init) => { document.dispatchEvent(new KeyboardEvent('keydown', Object.assign({bubbles: true, cancelable: true}, init))); }""", init)
        page.wait_for_timeout(300)
    def wait_symbol(sym):
        page.wait_for_function(f"() => state.symbol === '{sym}' && state.candles.length > 50 && !document.querySelector('#loader').classList.contains('show')", timeout=60000)
        page.wait_for_timeout(700)

    # --- 1. initial button states ---
    ok("undo/redo glyphs", page.evaluate("document.querySelector('#undoBtn').textContent.trim()") == "↩" and page.evaluate("document.querySelector('#redoBtn').textContent.trim()") == "↪")
    ok("initially both disabled", page.evaluate("document.querySelector('#undoBtn').disabled") == True and page.evaluate("document.querySelector('#redoBtn').disabled") == True)
    ok("disabled dimmed (opacity)", page.evaluate("parseFloat(getComputedStyle(document.querySelector('#undoBtn')).opacity)") < 0.6)

    # --- 2. create trendline -> undo enabled ---
    page.evaluate("setMode('trend')")
    x1, y1 = at(0.35, 0.62); x2, y2 = at(0.55, 0.42)
    page.mouse.click(x1, y1); page.wait_for_timeout(140); page.mouse.click(x2, y2); page.wait_for_timeout(350)
    ok("trendline created", page.evaluate("drawings.some(d => d.type === 'trend')"))
    ok("undo enabled after add, redo disabled", page.evaluate("!document.querySelector('#undoBtn').disabled") and page.evaluate("document.querySelector('#redoBtn').disabled"))
    P1 = trend_pts()

    # --- 3. Ctrl+Z / Ctrl+Y ---
    page.keyboard.press("Control+z")
    page.wait_for_timeout(300)
    ok("Ctrl+Z removes drawing", page.evaluate("drawings.some(d => d.type === 'trend')") == False)
    ok("after undo-all: undo disabled, redo enabled", page.evaluate("document.querySelector('#undoBtn').disabled") and not page.evaluate("document.querySelector('#redoBtn').disabled"))
    page.keyboard.press("Control+y")
    page.wait_for_timeout(300)
    ok("Ctrl+Y restores drawing (exact points)", trend_pts() == P1)

    # --- 4. Mac shortcuts: Cmd+Shift+Z redo, Cmd+Z undo ---
    page.keyboard.press("Control+z")
    page.wait_for_timeout(300)
    dispatch_key({"key": "Z", "metaKey": True, "shiftKey": True})
    ok("Cmd+Shift+Z redoes", page.evaluate("drawings.some(d => d.type === 'trend')"))
    dispatch_key({"key": "z", "metaKey": True})
    ok("Cmd+Z undoes", page.evaluate("drawings.some(d => d.type === 'trend')") == False)
    page.keyboard.press("Control+y")
    page.wait_for_timeout(300)
    ok("back to 1 drawing", page.evaluate("drawings.filter(d => d.type === 'trend').length") == 1)

    # --- 5. move/resize undo-redo ---
    mid = trend_xy()
    page.mouse.move(mid["x"], mid["y"]); page.mouse.down()
    page.mouse.move(mid["x"] + 50, mid["y"] + 25, steps=8); page.mouse.up()
    page.wait_for_timeout(350)
    P2 = trend_pts()
    ok("drag moved drawing", P2 != P1)
    page.keyboard.press("Control+z")
    page.wait_for_timeout(300)
    ok("undo move restores exact points", trend_pts() == P1)
    page.keyboard.press("Control+y")
    page.wait_for_timeout(300)
    ok("redo move reapplies", trend_pts() == P2)

    # --- 6. floatbar color edit undo/redo ---
    mid = trend_xy()
    page.mouse.click(mid["x"], mid["y"])
    page.wait_for_timeout(300)
    ok("floatbar open on select", page.evaluate("document.querySelector('#floatBar').classList.contains('open')"))
    page.click('#fbSwatches [data-c="#ef5350"]')
    page.wait_for_timeout(300)
    ok("swatch applied red", page.evaluate("drawings.find(d => d.type === 'trend').color") == "#ef5350")
    dispatch_key({"key": "z", "ctrlKey": True})
    ok("undo color edit", page.evaluate("drawings.find(d => d.type === 'trend').color") != "#ef5350")
    dispatch_key({"key": "y", "ctrlKey": True})
    ok("redo color edit", page.evaluate("drawings.find(d => d.type === 'trend').color") == "#ef5350")

    # --- 7. floatbar width edit undo/redo (undo/redo deselect karte hain, pehle re-select) ---
    mid = trend_xy()
    page.mouse.click(mid["x"], mid["y"])
    page.wait_for_timeout(300)
    page.select_option("#fbWidthSel", "4")
    page.wait_for_timeout(300)
    ok("width 4 applied", page.evaluate("drawings.find(d => d.type === 'trend').width") == 4)
    dispatch_key({"key": "z", "ctrlKey": True})
    ok("undo width edit", page.evaluate("drawings.find(d => d.type === 'trend').width") != 4)
    dispatch_key({"key": "y", "ctrlKey": True})
    ok("redo width edit", page.evaluate("drawings.find(d => d.type === 'trend').width") == 4)

    # --- 8. text edit via settings modal undo/redo ---
    mid = trend_xy()
    page.mouse.click(mid["x"], mid["y"])
    page.wait_for_timeout(300)
    page.click("#fbSettingsBtn")
    page.wait_for_timeout(350)
    ok("drawing settings modal open", page.evaluate("document.querySelector('#drawSettingsModal').classList.contains('open')"))
    page.evaluate("""(() => { const el = document.querySelector('#dpTextInput'); el.value = '1H OB'; el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); })()""")
    page.wait_for_timeout(250)
    ok("text applied to drawing", page.evaluate("drawings.find(d => d.type === 'trend').text") == "1H OB")
    page.click("#dsDone")
    page.wait_for_timeout(250)
    dispatch_key({"key": "z", "ctrlKey": True})
    ok("undo text edit", page.evaluate("drawings.find(d => d.type === 'trend').text") != "1H OB")
    dispatch_key({"key": "y", "ctrlKey": True})
    ok("redo text edit", page.evaluate("drawings.find(d => d.type === 'trend').text") == "1H OB")

    # --- 9. delete + undo ---
    mid = trend_xy()
    page.mouse.click(mid["x"], mid["y"])
    page.wait_for_timeout(250)
    page.keyboard.press("Delete")
    page.wait_for_timeout(300)
    ok("Delete key removes drawing", page.evaluate("drawings.some(d => d.type === 'trend')") == False)
    page.keyboard.press("Control+z")
    page.wait_for_timeout(300)
    ok("undo delete restores", page.evaluate("drawings.some(d => d.type === 'trend')"))

    # --- 10. typing guard: Ctrl+Z inside watchlist input must NOT undo drawings ---
    n_hist = page.evaluate("histPast.length")
    n_draw = page.evaluate("drawings.length")
    page.evaluate("document.body.classList.remove('wl-hidden'); fitChart();")
    page.wait_for_timeout(500)
    wl = page.locator("input[placeholder*='Symbol add']")
    wl.click()
    wl.press_sequentially("xyz123", delay=30)
    page.keyboard.press("Control+z")
    page.wait_for_timeout(350)
    ok("typing guard: history untouched in input", page.evaluate("histPast.length") == n_hist and page.evaluate("drawings.length") == n_draw)
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)

    # --- 11. persistence setup: broker symbol + rect + prefs ---
    page.evaluate("pickSymbol('OANDA:XAUUSD')")
    wait_symbol("OANDA:XAUUSD")
    ok("on OANDA:XAUUSD", page.evaluate("state.symbol") == "OANDA:XAUUSD")
    page.evaluate("setMode('rect')")
    x1, y1 = at(0.55, 0.50); x2, y2 = at(0.68, 0.66)
    page.mouse.click(x1, y1); page.wait_for_timeout(140); page.mouse.click(x2, y2); page.wait_for_timeout(350)
    rect_before = page.evaluate("(() => { const d = drawings.find(x => x.type === 'rect'); return d ? JSON.stringify([d.p1, d.p2]) : null; })()")
    ok("rect created on broker feed", rect_before is not None)
    saved = page.evaluate("JSON.parse(localStorage.getItem('tv_drawings_OANDA:XAUUSD') || '[]')")
    ok("auto-saved under broker key (exact ts/price)", any(s.get("type") == "rect" and s.get("p1") and s["p1"].get("time") for s in saved), str(saved)[:120])

    page.click('[data-tf="1h"]')
    page.wait_for_function("() => state.tf === '1h' && state.candles.length > 50 && !document.querySelector('#loader').classList.contains('show')", timeout=60000)
    page.wait_for_timeout(600)
    ok("TF saved tv_tf=1h", page.evaluate("localStorage.getItem('tv_tf')") == "1h")
    ok("drawing survives TF switch (exact)", page.evaluate("(() => { const d = drawings.find(x => x.type === 'rect'); return d ? JSON.stringify([d.p1, d.p2]) : null; })()") == rect_before)

    page.click("#magnetBtn")
    page.wait_for_timeout(250)
    ok("magnet Weak + saved", page.evaluate("magnetMode") == 1 and page.evaluate("localStorage.getItem('tv_magnet')") == "1" and page.evaluate("document.querySelector('#magnetBtn').classList.contains('active')"))
    page.click("#stayModeBtn")
    page.wait_for_timeout(250)
    ok("stay mode ON + saved", page.evaluate("stayInDrawMode") == True and page.evaluate("localStorage.getItem('tv_staydraw')") == "1" and page.evaluate("document.querySelector('#stayModeBtn').classList.contains('active')"))

    page.click("#tzBtn")
    page.wait_for_timeout(300)
    page.evaluate("[...document.querySelectorAll('#tzMenu button')].find(b => b.textContent.includes('IST'))?.click()")
    page.wait_for_timeout(350)
    ok("timezone IST + saved", page.evaluate("tzShortLabel()") == "IST" and page.evaluate("localStorage.getItem('tv_tz')") == "Asia/Kolkata")

    page.click("#settingsBtn")
    page.wait_for_timeout(350)
    page.evaluate("""(() => { const el = document.querySelector('#csUpBody'); el.value = '#123456'; el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); })()""")
    page.wait_for_timeout(250)
    page.click("#csOk")
    page.wait_for_timeout(350)
    ok("chart settings saved", page.evaluate("(JSON.parse(localStorage.getItem('tv_settings') || '{}').cs || {}).upBody") == "#123456")

    # --- 12. reload: everything restored ---
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50 && state.symbol === 'OANDA:XAUUSD'", timeout=60000)
    page.wait_for_timeout(1000)
    ok("reload: symbol restored", page.evaluate("state.symbol") == "OANDA:XAUUSD")
    ok("reload: TF 1h restored + button active", page.evaluate("state.tf") == "1h" and page.evaluate("document.querySelector('[data-tf=\"1h\"]').classList.contains('active')"))
    ok("reload: rect exact points restored", page.evaluate("(() => { const d = drawings.find(x => x.type === 'rect'); return d ? JSON.stringify([d.p1, d.p2]) : null; })()") == rect_before)
    ok("reload: magnet Weak restored", page.evaluate("magnetMode") == 1 and page.evaluate("document.querySelector('#magnetBtn').classList.contains('active')"))
    ok("reload: stay mode restored", page.evaluate("stayInDrawMode") == True and page.evaluate("document.querySelector('#stayModeBtn').classList.contains('active')"))
    ok("reload: timezone IST restored", page.evaluate("tzShortLabel()") == "IST")
    ok("reload: candle color restored", page.evaluate("mainSeries.options().upColor") == "#123456")
    ok("reload: undo stack fresh (btn disabled)", page.evaluate("document.querySelector('#undoBtn').disabled") == True)

    # --- 13. toolbar buttons click path ---
    page.evaluate("setMode('trend')")
    x1, y1 = at(0.35, 0.60); x2, y2 = at(0.52, 0.44)
    page.mouse.click(x1, y1); page.wait_for_timeout(140); page.mouse.click(x2, y2); page.wait_for_timeout(350)
    ok("trendline added after reload", page.evaluate("drawings.some(d => d.type === 'trend')") and not page.evaluate("document.querySelector('#undoBtn').disabled"))
    page.click("#undoBtn")
    page.wait_for_timeout(300)
    ok("undoBtn click removes it", page.evaluate("drawings.some(d => d.type === 'trend')") == False and not page.evaluate("document.querySelector('#redoBtn').disabled"))
    page.click("#redoBtn")
    page.wait_for_timeout(300)
    ok("redoBtn click restores it", page.evaluate("drawings.some(d => d.type === 'trend')"))

    # --- 14. broker separation ---
    page.evaluate("pickSymbol('FOREXCOM:XAUUSD')")
    wait_symbol("FOREXCOM:XAUUSD")
    ok("FOREXCOM feed has its own (empty) drawings", page.evaluate("drawings.length") == 0)
    ok("no saved key yet for FOREXCOM", page.evaluate("localStorage.getItem('tv_drawings_FOREXCOM:XAUUSD')") is None)
    page.evaluate("pickSymbol('OANDA:XAUUSD')")
    wait_symbol("OANDA:XAUUSD")
    ok("back on OANDA: rect intact", page.evaluate("(() => { const d = drawings.find(x => x.type === 'rect'); return d ? JSON.stringify([d.p1, d.p2]) : null; })()") == rect_before)

    page.screenshot(path="/tmp/history_final.png")
    ok("no JS page errors", len(errs) == 0, "; ".join(errs[:3]))
    b.close()

fails = [r for r in results if not r[1]]
print(f"\n=== {len(results) - len(fails)}/{len(results)} PASS ===")
if fails:
    print("FAILED:", [f[0] for f in fails])
