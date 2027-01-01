from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

def set_color(page, sel, val):
    page.evaluate("""([s, v]) => { const el = document.querySelector(s); el.value = v; el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); }""", [sel, val])
    page.wait_for_timeout(220)

def set_range(page, sel, val):
    page.evaluate("""([s, v]) => { const el = document.querySelector(s); el.value = v; el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); }""", [sel, val])
    page.wait_for_timeout(220)

def series_opts(page):
    return page.evaluate("(() => { const o = mainSeries.options(); return {up: o.upColor, down: o.downColor, wickUp: o.wickUpColor, wickDown: o.wickDownColor, bUp: o.borderUpColor, priceLine: o.priceLineVisible, lastVal: o.lastValueVisible}; })()")

def chart_opts(page):
    return page.evaluate("""(() => { try { const o = chart.options(); return {bg: o.layout.background.color, gv: o.grid.vertLines.visible, gh: o.grid.horzLines.visible, gc: o.grid.vertLines.color}; } catch(e) { return {err: String(e)}; } })()""")

def saved_cs(page):
    return page.evaluate("JSON.parse(localStorage.getItem('tv_settings') || '{}').cs || null")

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto("http://127.0.0.1:8000/", wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(800)

    # --- 1. gear opens modal, tabs/footer present ---
    ok("modal hidden initially", not page.evaluate("document.querySelector('#settingsModal').classList.contains('open')"))
    page.click("#settingsBtn")
    page.wait_for_timeout(400)
    ok("gear opens Chart Settings modal", page.evaluate("document.querySelector('#settingsModal').classList.contains('open')"))
    tabs = page.evaluate("[...document.querySelectorAll('.cs-tab')].map(b => b.textContent.trim())")
    ok("7 sidebar tabs exact (S49 redesign)", tabs == ["Symbol","Status line","Scales and lines","Canvas","Trading","Alerts","Events"], str(tabs))
    foot = page.evaluate("document.querySelector('.cs-foot').innerText")
    ok("footer Reset/Cancel/OK", all(s in foot for s in ["Reset to Defaults", "Cancel", "OK"]))
    ok("Symbol pane active by default", page.evaluate("document.querySelector('#csPane-symbol').classList.contains('active')"))
    ok("6 candle pickers with values", page.evaluate("['csUpBody','csUpBorder','csUpWick','csDownBody','csDownBorder','csDownWick'].every(id => document.getElementById(id) && document.getElementById(id).value)"))
    page.screenshot(path="/tmp/cs_symbol.png")

    # --- 2. live preview: candle colors ---
    set_color(page, "#csUpBody", "#00ff00")
    o = series_opts(page)
    ok("live preview bullish body", o["up"] == "#00ff00", str(o))
    set_color(page, "#csDownWick", "#ff00ff")
    o = series_opts(page)
    ok("live preview bearish wick separate", o["wickDown"] == "#ff00ff", str(o))
    page.screenshot(path="/tmp/cs_live.png")

    # --- 3. Canvas tab: background solid + grid + watermark ---
    page.click('.cs-tab[data-cstab="canvas"]')
    page.wait_for_timeout(250)
    ok("Canvas pane active", page.evaluate("document.querySelector('#csPane-canvas').classList.contains('active')"))
    set_color(page, "#csBgColor", "#203040")
    co = chart_opts(page)
    ok("live preview background color", co.get("bg") == "#203040", str(co))
    page.uncheck("#csGridVertChk")
    page.wait_for_timeout(250)
    co = chart_opts(page)
    ok("vertical grid off live", co.get("gv") == False, str(co))
    page.evaluate("draftCs.gridHorzOpacity = 40; previewChartSettings();")  # Section 62: opacity ab picker ke andar
    page.wait_for_timeout(250)
    co = chart_opts(page)
    ok("horizontal grid opacity applied (rgba .4)", "0.4" in (page.evaluate("chart.options().grid.horzLines.color") or ""), str(co))
    page.click("#csWmBtn"); page.wait_for_timeout(250)
    page.uncheck("#csWmTickerChk")
    page.wait_for_timeout(200)
    ok("watermark hidden live", page.evaluate("getComputedStyle(document.querySelector('#watermark')).display") == "none")
    page.check("#csWmTickerChk")
    page.click("#csWmBtn"); page.wait_for_timeout(200)
    page.evaluate("draftCs.watermarkOpacity = 50; previewChartSettings();")
    page.wait_for_timeout(200)
    ok("watermark opacity 50 live", "0.5" in page.evaluate("document.querySelector('#watermark').style.color"), page.evaluate("document.querySelector('#watermark').style.color"))

    # gradient mode
    page.select_option("#csBgModeSel", "gradient")  # Section 62
    page.wait_for_timeout(300)
    wrapbg = page.evaluate("document.querySelector('#chartWrap').style.background")
    ok("gradient applied to chartWrap", "linear-gradient" in wrapbg and "rgb(32, 48, 64)" in wrapbg, wrapbg)
    page.select_option("#csBgModeSel", "solid")  # Section 62
    page.wait_for_timeout(250)
    ok("back to solid clears wrap bg", page.evaluate("document.querySelector('#chartWrap').style.background") == "")
    page.screenshot(path="/tmp/cs_canvas.png")

    # --- 4. Scales tab toggles live ---
    page.click('.cs-tab[data-cstab="scales"]')
    page.wait_for_timeout(250)
    page.uncheck("#csCountdownChk")
    page.wait_for_timeout(250)
    ok("countdown hidden live", page.evaluate("getComputedStyle(document.querySelector('#cdTimer')).display") == "none" and page.evaluate("document.querySelector('#cdTimer').textContent") == "")
    page.check("#csCountdownChk")
    page.wait_for_timeout(250)
    page.click("#csHlBtn"); page.wait_for_timeout(250)
    page.check("#csHlValueChk")
    page.wait_for_timeout(300)
    ok("hlValue on in draft settings (Section 61)", page.evaluate("settings.cs.hlValue") == True)
    page.click("#csHlBtn"); page.wait_for_timeout(200)
    page.click("#csSymBtn"); page.wait_for_timeout(250)
    page.uncheck("#csSymLineChk")
    page.wait_for_timeout(250)
    o = series_opts(page)
    ok("price line off live", o["priceLine"] == False, str(o))
    page.screenshot(path="/tmp/cs_scales.png")

    # --- 5. Cancel reverts everything, nothing saved ---
    page.click("#csCancel")
    page.wait_for_timeout(500)
    ok("Cancel closes modal", not page.evaluate("document.querySelector('#settingsModal').classList.contains('open')"))
    o = series_opts(page)
    ok("Cancel reverts candle colors", o["up"] == "#26a69a" and o["wickDown"] == "#ef5350", str(o))
    co = chart_opts(page)
    ok("Cancel reverts bg + grid", co.get("bg") in ("#ffffff", "#131722") and co.get("gv") == True, str(co))
    ok("Cancel: watermark back", page.evaluate("document.querySelector('#watermark').style.display") == "")
    ok("Cancel: priceLine back on", series_opts(page)["priceLine"] == True)
    cs_saved = saved_cs(page)
    ok("Cancel: localStorage untouched (no cs or defaults)", cs_saved is None or (cs_saved.get("upBody") != "#00ff00"), str(cs_saved)[:80])

    # --- 6. OK commits + persists after reload ---
    page.click("#settingsBtn")
    page.wait_for_timeout(350)
    set_color(page, "#csUpBody", "#ff00ff")
    page.click('.cs-tab[data-cstab="canvas"]')
    page.wait_for_timeout(200)
    set_color(page, "#csBgColor", "#203040")
    page.click("#csWmBtn"); page.wait_for_timeout(200)
    page.uncheck("#csWmTickerChk"); page.wait_for_timeout(200)
    page.click("#csWmBtn"); page.wait_for_timeout(150)
    page.click('.cs-tab[data-cstab="scales"]')
    page.wait_for_timeout(200)
    page.click("#csHlBtn"); page.wait_for_timeout(200)
    page.check("#csHlValueChk"); page.wait_for_timeout(200)
    page.click("#csHlBtn"); page.wait_for_timeout(150)
    page.click("#csSymBtn"); page.wait_for_timeout(200)
    page.uncheck("#csSymLineChk"); page.wait_for_timeout(200)
    page.click("#csSymBtn"); page.wait_for_timeout(150)
    page.uncheck("#csCountdownChk")
    page.click("#csOk")
    page.wait_for_timeout(400)
    ok("OK closes modal", not page.evaluate("document.querySelector('#settingsModal').classList.contains('open')"))
    cs_saved = saved_cs(page)
    ok("OK saved cs to localStorage", cs_saved and cs_saved.get("upBody") == "#ff00ff" and cs_saved.get("bgColor") == "#203040" and cs_saved.get("watermark") == False and cs_saved.get("hlValue") == True and cs_saved.get("symLine") == False and cs_saved.get("countdown") == False, str(cs_saved)[:160])

    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(900)
    o = series_opts(page)
    ok("after reload: candle color persisted", o["up"] == "#ff00ff", str(o))
    co = chart_opts(page)
    ok("after reload: bg persisted", co.get("bg") == "#203040", str(co))
    ok("after reload: watermark hidden persisted", page.evaluate("getComputedStyle(document.querySelector('#watermark')).display") == "none")
    ok("after reload: priceLine off persisted", o["priceLine"] == False)
    ok("after reload: countdown hidden persisted", page.evaluate("getComputedStyle(document.querySelector('#cdTimer')).display") == "none")
    ok("after reload: highLow persisted", page.evaluate("csEffective().highLow") == True)
    page.screenshot(path="/tmp/cs_reloaded.png")

    # modal reopens with saved values in controls
    page.click("#settingsBtn")
    page.wait_for_timeout(400)
    ok("reopen shows saved picker values", page.evaluate("document.querySelector('#csUpBody').value") == "#ff00ff" and page.evaluate("document.querySelector('#csBgColor').value") == "#203040" and page.evaluate("!document.querySelector('#csWmTickerChk').checked"))

    # --- 7. Reset to Defaults (preview) then Cancel keeps saved ---
    page.click("#csReset")
    page.wait_for_timeout(350)
    ok("Reset preview: bullish body back to TV green", page.evaluate("document.querySelector('#csUpBody').value") == "#26a69a")
    ok("Reset preview: watermark back on", page.evaluate("document.querySelector('#csWmTickerChk').checked") == True)
    page.click("#csCancel")
    page.wait_for_timeout(450)
    ok("Cancel after Reset keeps saved custom", series_opts(page)["up"] == "#ff00ff")

    # --- 8. Reset + OK saves defaults ---
    page.click("#settingsBtn")
    page.wait_for_timeout(300)
    page.click("#csReset")
    page.wait_for_timeout(250)
    page.click("#csOk")
    page.wait_for_timeout(400)
    cs_saved = saved_cs(page)
    ok("Reset+OK saved defaults", cs_saved and cs_saved.get("upBody") == "#26a69a" and cs_saved.get("watermark") == True and cs_saved.get("priceLine") == True, str(cs_saved)[:140])

    # --- 9. Escape cancels (revert) ---
    page.click("#settingsBtn")
    page.wait_for_timeout(300)
    set_color(page, "#csUpBody", "#0000ff")
    page.keyboard.press("Escape")
    page.wait_for_timeout(450)
    ok("Escape closes + reverts", not page.evaluate("document.querySelector('#settingsModal').classList.contains('open')") and series_opts(page)["up"] == "#26a69a", str(series_opts(page)))

    # --- 10. backdrop click cancels ---
    page.click("#settingsBtn")
    page.wait_for_timeout(300)
    set_color(page, "#csUpBody", "#00aaff")
    page.mouse.click(30, 30)  # modal backdrop corner
    page.wait_for_timeout(450)
    ok("backdrop click closes + reverts", not page.evaluate("document.querySelector('#settingsModal').classList.contains('open')") and series_opts(page)["up"] == "#26a69a")

    # --- 11. context menu Settings opens new modal ---
    box = page.evaluate("(() => { const r = document.querySelector('#chart').getBoundingClientRect(); return {x:r.x, y:r.y, w:r.width, h:r.height}; })()")
    page.mouse.click(box["x"] + box["w"] * 0.45, box["y"] + box["h"] * 0.45, button="right")
    page.wait_for_timeout(350)
    page.click('#chartCtxMenu [data-act="settings"]')
    page.wait_for_timeout(400)
    ok("context menu Settings opens Chart Settings", page.evaluate("document.querySelector('#settingsModal').classList.contains('open')") and page.evaluate("document.querySelector('.cs-modal') !== null"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)

    ok("no JS page errors", len(errs) == 0, "; ".join(errs[:3]))
    b.close()

fails = [r for r in results if not r[1]]
print(f"\n=== {len(results) - len(fails)}/{len(results)} PASS ===")
if fails:
    print("FAILED:", [f[0] for f in fails])
