from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8000/"
fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra else ""), flush=True)
    if not cond: fails.append(name)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1400, "height": 850})
    pg = ctx.new_page()
    page_errors = []
    pg.on("pageerror", lambda e: page_errors.append(str(e)) if "WebSocket" not in str(e) and "favicon" not in str(e) else None)
    pg.goto(URL)
    pg.wait_for_function("state.candles.length > 100 && !document.querySelector('#loader').classList.contains('show')", timeout=90000)
    pg.wait_for_timeout(1200)
    # sma20 on for status-line tests
    pg.evaluate("document.querySelector('.ind-chk[data-ind=\"sma20\"]').click()")
    pg.wait_for_timeout(500)

    def open_settings():
        pg.click("#settingsBtn"); pg.wait_for_timeout(600)
    def in_modal():
        return pg.evaluate("document.querySelector('#settingsModal').classList.contains('open')")
    def click_tab(name):
        pg.click(f'.cs-tab[data-cstab="{name}"]'); pg.wait_for_timeout(400)
    def pane_visible(name):
        return pg.evaluate(f"document.querySelector('#csPane-{name}').classList.contains('active')")
    def ok_click():
        pg.click("#csOk"); pg.wait_for_timeout(600)
    def cancel_click():
        pg.click("#csCancel"); pg.wait_for_timeout(700)

    open_settings()
    check("settings modal opens", in_modal())
    tabs = pg.evaluate("[...document.querySelectorAll('#settingsModal .cs-tab')].map(b => b.textContent.trim())")
    check("7 sidebar tabs exact labels", tabs == ["Symbol","Status line","Scales and lines","Canvas","Trading","Alerts","Events"], str(tabs))
    check("Symbol tab active default + pane", pane_visible("symbol"))
    check("footer Template button + Cancel/OK (S59)", pg.evaluate("!!document.querySelector('#csTemplateBtn') && !!document.querySelector('#csCancel') && !!document.querySelector('#csOk')"))
    check("dark dialog bg", pg.evaluate("getComputedStyle(document.querySelector('#settingsModal .cs-modal')).backgroundColor") == "rgb(19, 19, 19)")  # S57 bg #131313
    pg.screenshot(path="/tmp/set49_symbol.png")

    for name in ["statusline","scales","canvas","trading","alerts","events"]:
        click_tab(name)
        check(f"tab {name} pane shows", pane_visible(name))
    pg.screenshot(path="/tmp/set49_events.png")
    click_tab("symbol"); pg.wait_for_timeout(300)

    # --- Body/Border/Wick part toggles + colors ---
    pg.evaluate("""() => { const c = document.querySelector('#csUpBody'); c.value = '#ff00ff';
      c.dispatchEvent(new Event('input', {bubbles:true})); }""")
    pg.wait_for_timeout(500)
    check("custom up color previews in pal()", pg.evaluate("pal().up") == "#ff00ff", pg.evaluate("pal().up"))
    pg.uncheck("#csBodyOnChk"); pg.wait_for_timeout(500)
    check("body OFF -> preset color", pg.evaluate("pal().up") == "#26a69a", pg.evaluate("pal().up"))
    pg.check("#csBodyOnChk"); pg.wait_for_timeout(500)
    check("body ON -> custom color back", pg.evaluate("pal().up") == "#ff00ff")
    pg.uncheck("#csWickOnChk"); pg.wait_for_timeout(500)
    check("wick OFF -> preset wick", pg.evaluate("pal().upWick") == "#26a69a", pg.evaluate("pal().upWick"))
    pg.check("#csWickOnChk"); pg.wait_for_timeout(400)

    # --- Color bars based on previous close ---
    pg.check("#csColorPrevChk"); pg.wait_for_timeout(900)
    prevtest = pg.evaluate("""() => { try { const d = mainSeries.data();
      const cs = state.candles;
      for (let i = cs.length - 1; i > 10; i--) {
        const pt = d.find(p => p.time === cs[i].time);
        if (pt && pt.open != null) return {open: pt.open, prevClose: cs[i-1].close, realOpen: cs[i].open, ok: pt.open === cs[i-1].close};
      } return {ok: false}; } catch(e) { return {ok:false, err:String(e)}; } }""")
    check("prev-close coloring: body open == prev close", prevtest.get("ok") == True, str(prevtest))
    pg.uncheck("#csColorPrevChk"); pg.wait_for_timeout(900)

    # --- Precision ---
    pg.select_option("#csPrecisionSel", "4"); pg.wait_for_timeout(900)
    prec = pg.evaluate("try { mainSeries.options().priceFormat.precision } catch(e) { -1 }")
    check("precision 4 applied", prec == 4, str(prec))
    pg.select_option("#csPrecisionSel", ""); pg.wait_for_timeout(900)
    auto_prec = pg.evaluate("Math.min(8, Math.max(2, (fmt(state.candles[state.candles.length-1].close).split('.')[1] || '').length))")
    prec2 = pg.evaluate("try { mainSeries.options().priceFormat.precision } catch(e) { -1 }")
    check("precision Default = auto", prec2 == auto_prec, f"{prec2} vs auto {auto_prec}")

    # --- Timezone preview + Cancel restore ---
    tz_before = pg.evaluate("chartTz")
    pg.select_option("#csTzSel", "Asia/Kolkata"); pg.wait_for_timeout(600)
    tz_mid = pg.evaluate("chartTz")
    check("tz preview changes chartTz", tz_mid == "Asia/Kolkata", tz_mid)
    cancel_click()
    check("Cancel restores tz", pg.evaluate("chartTz") == tz_before and pg.evaluate("localStorage.getItem('tv_tz')") == tz_before)
    check("modal closed after Cancel", not in_modal())

    # --- Status line pane toggles (Section 60: Instrument/Indicators, preview live) ---
    open_settings(); click_tab("statusline")
    pg.uncheck("#csChartValuesChk"); pg.wait_for_timeout(500)
    check("chart values hide preview (S60)", pg.evaluate("!document.querySelector('#legend').innerHTML.includes('>O</span>')"))
    pg.check("#csChartValuesChk"); pg.wait_for_timeout(500)
    check("chart values show preview (S60)", pg.evaluate("document.querySelector('#legend').innerHTML.includes('>O</span>')"))
    pg.uncheck("#csIndTitlesChk"); pg.wait_for_timeout(400)
    pg.uncheck("#csIndArgsChk"); pg.wait_for_timeout(400)
    pg.uncheck("#csIndLegendValuesChk"); pg.wait_for_timeout(500)
    check("indicator legend hide preview (S60 teeno OFF)", pg.evaluate("getComputedStyle(document.querySelector('#indLegend')).display") == "none")
    pg.check("#csIndTitlesChk"); pg.wait_for_timeout(400)
    pg.check("#csIndArgsChk"); pg.wait_for_timeout(400)
    pg.check("#csIndLegendValuesChk"); pg.wait_for_timeout(500)
    check("indicator legend show preview (S60)", pg.evaluate("document.querySelectorAll('#indLegend .ind-lrow').length") >= 1)
    pg.uncheck("#csIndLegendValuesChk"); pg.wait_for_timeout(500)
    check("last values hide preview", pg.evaluate("document.querySelector('#indLegend .ind-lval')") is None)
    pg.check("#csIndLegendValuesChk"); pg.wait_for_timeout(500)
    check("last values show preview", pg.evaluate("document.querySelector('#indLegend .ind-lval')") is not None)
    pg.screenshot(path="/tmp/set49_statusline.png")

    # Cancel discards chart-values hide
    pg.uncheck("#csChartValuesChk"); pg.wait_for_timeout(400)
    cancel_click()
    check("Cancel restores OHLC legend visible (S60)", pg.evaluate("document.querySelector('#legend').innerHTML.includes('>O</span>')"))
    check("Cancel discards draft (magenta gone)", pg.evaluate("settings.cs ? (settings.cs.upBody || '') : ''") != "#ff00ff", pg.evaluate("settings.cs ? (settings.cs.upBody || '') : ''"))

    # --- Trading: default qty + OK commit + reload persist ---
    open_settings(); click_tab("trading")
    pg.fill("#csPaperQty", "2.5"); pg.keyboard.press("Tab"); pg.wait_for_timeout(400)
    ok_click()
    check("OK commits paperQtyDefault", pg.evaluate("settings.paperQtyDefault") == 2.5 and pg.evaluate("document.querySelector('#paperQty').value") == "2.5")
    pg.reload()
    pg.wait_for_function("state.candles.length > 100 && !document.querySelector('#loader').classList.contains('show')", timeout=90000)
    pg.wait_for_timeout(1000)
    check("paper qty persists after reload", pg.evaluate("document.querySelector('#paperQty').value") == "2.5", pg.evaluate("document.querySelector('#paperQty').value"))

    # --- Alerts pane: sound toggle commit ---
    open_settings(); click_tab("alerts")
    notif_txt = pg.evaluate("document.querySelector('#csNotifState').textContent")
    check("notif permission state shown", "Permission" in notif_txt, notif_txt)
    pg.uncheck("#csAlertSoundChk"); pg.wait_for_timeout(400)
    ok_click()
    check("alert sound OFF committed", pg.evaluate("settings.cs && settings.cs.alertSound") == False)
    open_settings(); click_tab("alerts")
    check("alert sound checkbox syncs OFF on reopen", pg.evaluate("document.querySelector('#csAlertSoundChk').checked") == False)
    pg.check("#csAlertSoundChk"); pg.wait_for_timeout(300); ok_click()

    # --- Template menu (Section 59): Apply defaults preview + cancel restore ---
    preset_before = pg.evaluate("settings.preset")
    open_settings()
    pg.click("#csTemplateBtn"); pg.wait_for_timeout(450)
    check("template menu items (S59)", pg.evaluate("[...document.querySelectorAll('#csTemplateMenu .cs-tpl-item')].map(b=>b.textContent.trim())")[:2] == ["Save as…","Apply defaults"])
    pg.click("#csTplDefaults"); pg.wait_for_timeout(600)
    check("apply defaults preview changes pal", pg.evaluate("pal().up") == "#26a69a", pg.evaluate("pal().up"))
    cancel_click()
    check("Cancel restores preset", pg.evaluate("settings.preset") == preset_before, f"{preset_before} -> {pg.evaluate('settings.preset')}")

    # --- Canvas regression: theme toggle + layout controls present ---
    open_settings(); click_tab("canvas")
    pg.click("#thDark"); pg.wait_for_timeout(500)
    check("canvas theme dark works", pg.evaluate("document.body.classList.contains('light')") == False)
    check("layout controls present", pg.evaluate("!!document.querySelector('#layoutName') && !!document.querySelector('#layoutSave')"))
    cancel_click()

    # --- OK commits candle color; reopen syncs ---
    open_settings()
    pg.evaluate("""() => { const c = document.querySelector('#csUpWick'); c.value = '#abcdef';
      c.dispatchEvent(new Event('input', {bubbles:true})); }""")
    pg.wait_for_timeout(500)
    ok_click()
    check("OK commits wick color", pg.evaluate("settings.cs.upWick") == "#abcdef")
    open_settings()
    check("reopen syncs wick color", pg.evaluate("document.querySelector('#csUpWick').value") == "#abcdef")
    cancel_click()

    check("no page errors", len(page_errors) == 0, str(page_errors[:3]))
    print(f"TOTAL FAILS: {len(fails)} {fails}")
    b.close()
