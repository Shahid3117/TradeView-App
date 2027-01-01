from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

def set_color(page, sel, val):
    page.evaluate("""([s, v]) => { const el = document.querySelector(s); el.value = v; el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); }""", [sel, val])
    page.wait_for_timeout(250)

def open_canvas(page):
    page.click("#settingsBtn")
    page.wait_for_timeout(400)
    page.click('.cs-tab[data-cstab="canvas"]')
    page.wait_for_timeout(300)

BASE = "http://127.0.0.1:8000/"
with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(900)

    # --- S1: structure & defaults ---
    open_canvas(page)
    heads = page.evaluate("[...document.querySelectorAll('#csPane-canvas .cs-sec')].map(e => e.textContent.trim())")
    ok("5 sections TV jaisi", heads == ["Chart Basic Styles", "Scales", "Buttons", "Margins", "Layouts"], str(heads))
    ok("bg mode solid + color2 hidden", page.evaluate("document.querySelector('#csBgModeSel').value") == "solid" and page.evaluate("document.querySelector('#csBgColor2Wrap').style.display") == "none")
    ok("grid checks default on", page.evaluate("[document.querySelector('#csGridVertChk').checked, document.querySelector('#csGridHorzChk').checked]") == [True, True])
    ok("cursor defaults dashed 1px", page.evaluate("[document.querySelector('#csCursorStyleSel').value, document.querySelector('#csCursorWidthSel').value]") == ["dashed", "1"])
    ok("watermark summary default", page.evaluate("document.querySelector('#csWmSum').textContent") == "Ticker, replay mode")
    ok("scale text size 12, buttons mouseover, margins 7/2/0", page.evaluate("[document.querySelector('#csScaleTextSizeSel').value, document.querySelector('#csNavBtnsSel').value, document.querySelector('#csPaneBtnsSel').value, document.querySelector('#csMarginTopInput').value, document.querySelector('#csMarginBottomInput').value, document.querySelector('#csMarginRightInput').value]") == ["12", "mouseover", "mouseover", "7", "2", "0"])
    ok("legacy controls removed", page.evaluate("[document.querySelector('#csBgSolidBtn'), document.querySelector('#csBgGradBtn'), document.querySelector('#csGridVertOpacity'), document.querySelector('#csWatermarkChk'), document.querySelector('#csWatermarkOpacity')].every(e => !e)") == True)
    page.screenshot(path="/tmp/s62_pane_test.png")

    # --- S2: background gradient via select ---
    page.select_option("#csBgModeSel", "gradient"); page.wait_for_timeout(400)
    ok("gradient: wrap bg + color2 dikha", "linear-gradient" in page.evaluate("document.querySelector('#chartWrap').style.background") and page.evaluate("document.querySelector('#csBgColor2Wrap').style.display") != "none")
    page.select_option("#csBgModeSel", "solid"); page.wait_for_timeout(300)
    ok("solid wapas: wrap bg khaali", page.evaluate("document.querySelector('#chartWrap').style.background") == "")

    # --- S3: grid toggle + picker opacity (virtual range) ---
    page.uncheck("#csGridVertChk"); page.wait_for_timeout(300)
    ok("vertical grid off live", page.evaluate("chart.options().grid.vertLines.visible") == False)
    page.check("#csGridVertChk"); page.wait_for_timeout(300)
    page.evaluate("document.querySelector('#csGridHorzColor').parentElement.querySelector('.tv-color-swatch').click()")
    page.wait_for_timeout(450)
    ok("picker khula + opacity row dikhi", page.evaluate("!document.querySelector('#tvColorPop55').hidden") == True and page.evaluate("document.querySelector('.tv-color-opacityrow').style.display") == "flex")
    page.evaluate("(() => { const r = document.querySelector('.tv-color-oprange'); r.value = '40'; r.dispatchEvent(new Event('input', {bubbles: true})); })()")
    page.wait_for_timeout(450)
    ok("picker opacity 40 -> cs + chart par", page.evaluate("settings.cs.gridHorzOpacity") == 40 and "0.4" in (page.evaluate("chart.options().grid.horzLines.color") or ""), str(page.evaluate("chart.options().grid.horzLines.color")))
    page.keyboard.press("Escape"); page.wait_for_timeout(300)
    ok("picker band", page.evaluate("document.querySelector('#tvColorPop55').hidden") == True)
    page.evaluate("draftCs.gridHorzOpacity = 100; previewChartSettings();")
    page.wait_for_timeout(250)

    # --- S4: cursor lines ---
    page.select_option("#csCursorStyleSel", "dotted"); page.wait_for_timeout(300)
    ok("cursor dotted = style 1", page.evaluate("chart.options().crosshair.vertLine.style") == 1, str(page.evaluate("chart.options().crosshair.vertLine.style")))
    page.select_option("#csCursorWidthSel", "3"); page.wait_for_timeout(300)
    ok("cursor width 3", page.evaluate("chart.options().crosshair.vertLine.width") == 3)
    set_color(page, "#csCursorColor", "#ff0000")
    cc = page.evaluate("chart.options().crosshair.vertLine.color") or ""
    ok("cursor color laal + alpha .8", cc.startswith("rgba(255,0,0"), cc)
    page.click("#csCancel"); page.wait_for_timeout(700)
    ok("Cancel: cursor dashed/1px wapas", page.evaluate("chart.options().crosshair.vertLine.style") == 2 and page.evaluate("chart.options().crosshair.vertLine.width") == 1)

    # --- S5: watermark modes ---
    open_canvas(page)
    page.click("#csWmBtn"); page.wait_for_timeout(250)
    ok("wm popup open, Ticker+Replay checked default", page.evaluate("!document.querySelector('#csWmPop').hidden") == True and page.evaluate("[document.querySelector('#csWmTickerChk').checked, document.querySelector('#csWmReplayChk').checked, document.querySelector('#csWmIntervalChk').checked, document.querySelector('#csWmDescriptionChk').checked]") == [True, True, False, False])
    page.uncheck("#csWmTickerChk"); page.wait_for_timeout(350)
    ok("ticker OFF -> watermark hidden", page.evaluate("getComputedStyle(document.querySelector('#watermark')).display") == "none")
    page.check("#csWmTickerChk"); page.check("#csWmIntervalChk"); page.wait_for_timeout(400)
    wmtxt = page.evaluate("document.querySelector('#watermark').textContent")
    tf = page.evaluate("state.tf")
    ok("ticker+interval text me", tf in wmtxt and page.evaluate("displaySymbol(state.symbol)") in wmtxt, wmtxt)
    page.check("#csWmDescriptionChk"); page.wait_for_timeout(400)
    wmtxt2 = page.evaluate("document.querySelector('#watermark').textContent")
    nm = page.evaluate("NAME_MAP[state.symbol] || ''")
    ok("description text me", nm != "" and nm in wmtxt2, wmtxt2)
    page.evaluate("replay.on = true; updateWatermark62();")
    page.wait_for_timeout(250)
    ok("replay ON -> Replay line aayi", "Replay" in page.evaluate("document.querySelector('#watermark').textContent"))
    page.evaluate("replay.on = false; updateWatermark62();")
    page.wait_for_timeout(250)
    ok("replay OFF -> Replay line gayi", "Replay" not in page.evaluate("document.querySelector('#watermark').textContent"))
    page.uncheck("#csWmTickerChk"); page.uncheck("#csWmIntervalChk"); page.uncheck("#csWmDescriptionChk"); page.uncheck("#csWmReplayChk"); page.wait_for_timeout(350)
    ok("sab OFF -> summary Hidden + div hidden", page.evaluate("document.querySelector('#csWmSum').textContent") == "Hidden" and page.evaluate("getComputedStyle(document.querySelector('#watermark')).display") == "none")
    page.click("#csCancel"); page.wait_for_timeout(700)
    ok("Cancel: ticker watermark wapas", page.evaluate("getComputedStyle(document.querySelector('#watermark')).display") != "none")

    # --- S6: scales text + lines ---
    open_canvas(page)
    set_color(page, "#csScaleTextColor", "#ff8800")
    ok("scale text color live", page.evaluate("chart.options().layout.textColor") == "#ff8800", str(page.evaluate("chart.options().layout.textColor")))
    page.select_option("#csScaleTextSizeSel", "14"); page.wait_for_timeout(300)
    ok("scale text size 14 live", page.evaluate("chart.options().layout.fontSize") == 14)
    set_color(page, "#csScaleLinesColor", "#445566")
    ok("scale lines color live (dono borders)", page.evaluate("chart.options().rightPriceScale.borderColor") == "#445566" and page.evaluate("chart.options().timeScale.borderColor") == "#445566")
    page.click("#csCancel"); page.wait_for_timeout(700)
    ok("Cancel: text/lines defaults wapas", page.evaluate("chart.options().layout.textColor") == "#151a2d" and page.evaluate("chart.options().layout.fontSize") == 12 and page.evaluate("chart.options().rightPriceScale.borderColor") == "#d6dae3")

    # --- S7: buttons (nav + pane visibility) ---
    open_canvas(page)
    page.select_option("#csNavBtnsSel", "always")
    page.select_option("#csPaneBtnsSel", "always")
    page.click("#csOk"); page.wait_for_timeout(600)
    page.mouse.move(12, 12); page.wait_for_timeout(350)
    ok("nav always: bina hover dikhe", page.evaluate("document.querySelector('#navBtns62').style.display") == "flex")
    page.evaluate("state.indicators.rsi = true; refreshIndicators();")
    page.wait_for_timeout(600)
    ok("pane always: lacts dikhe bina hover", page.evaluate("getComputedStyle(document.querySelector('.ind-lacts')).display") != "none")
    vr0 = page.evaluate("chart.timeScale().getVisibleLogicalRange()")
    page.click("#navRight62"); page.wait_for_timeout(400)
    vr1 = page.evaluate("chart.timeScale().getVisibleLogicalRange()")
    ok("navRight -> chart right scroll hua", vr1["from"] > vr0["from"] + 1, f"{vr0} -> {vr1}")
    page.click("#navLatest62"); page.wait_for_timeout(500)
    vrl = page.evaluate("(() => { const vr = chart.timeScale().getVisibleLogicalRange(); return {to: vr.to, n: state.candles.length}; })()")
    ok("navLatest -> aakhri candle right edge par", vrl["to"] >= vrl["n"] - 3, str(vrl))
    open_canvas(page)
    lv = page.evaluate("[document.querySelector('#csNavBtnsSel').value, document.querySelector('#csPaneBtnsSel').value]")
    ok("buttons selects persist sync (OK ke baad reopen)", lv == ["always", "always"], str(lv))
    page.select_option("#csNavBtnsSel", "mouseover")
    page.select_option("#csPaneBtnsSel", "mouseover")
    page.click("#csOk"); page.wait_for_timeout(600)
    page.mouse.move(12, 12); page.wait_for_timeout(450)
    ok("mouseover mode: bina hover nav+lacts hidden", page.evaluate("document.querySelector('#navBtns62').style.display") == "none" and page.evaluate("getComputedStyle(document.querySelector('.ind-lacts')).display") == "none")
    page.mouse.move(700, 300); page.wait_for_timeout(450)
    ok("mouseover mode: chart hover par nav+lacts dikhe", page.evaluate("document.querySelector('#navBtns62').style.display") == "flex" and page.evaluate("getComputedStyle(document.querySelector('.ind-lacts')).display") != "none")

    # --- S8: margins ---
    open_canvas(page)
    page.evaluate("(() => { const el = document.querySelector('#csMarginRightInput'); el.value = '12'; el.dispatchEvent(new Event('change', {bubbles: true})); })()")
    page.wait_for_timeout(400)
    ok("margin right 12 bars live", page.evaluate("chart.options().timeScale.rightOffset") == 12, str(page.evaluate("chart.options().timeScale.rightOffset")))
    page.evaluate("(() => { const el = document.querySelector('#csMarginTopInput'); el.value = '20'; el.dispatchEvent(new Event('change', {bubbles: true})); })()")
    page.wait_for_timeout(400)
    topm = page.evaluate("chart.priceScale('right').options().scaleMargins.top")
    ok("margin top 20% live", topm is not None and abs(topm - 0.2) < 0.001, str(topm))
    page.click("#csCancel"); page.wait_for_timeout(700)
    ok("Cancel: margins defaults wapas", page.evaluate("chart.options().timeScale.rightOffset") == 0 and abs(page.evaluate("chart.priceScale('right').options().scaleMargins.top") - 0.07) < 0.001)

    # --- S9: persistence (cursor solid + nav hidden) ---
    open_canvas(page)
    page.select_option("#csCursorStyleSel", "solid")
    page.select_option("#csNavBtnsSel", "hidden")
    page.click("#csOk"); page.wait_for_timeout(600)
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1000)
    ok("reload: nav hidden persist", page.evaluate("document.querySelector('#navBtns62').style.display") == "none")
    open_canvas(page)
    ok("reload: pane values persist", page.evaluate("[document.querySelector('#csCursorStyleSel').value, document.querySelector('#csNavBtnsSel').value]") == ["solid", "hidden"])
    page.click("#csCancel"); page.wait_for_timeout(400)

    ok("no page errors", len(errs) == 0, str(errs[:3]))
    page.screenshot(path="/tmp/s62_final.png")
    b.close()

fails = sum(1 for _, c in results if not c)
print(f"TOTAL FAILS: {fails}  ({len(results)} checks)")
