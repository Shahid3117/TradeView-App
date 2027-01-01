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
    page.wait_for_timeout(1100)

    def stats():
        return page.evaluate("window.__fxStats || {boxes:0,plots:0,instances:[]}")
    def open_fx(tab="style"):
        page.evaluate("document.querySelector('.ind-lrow[data-indkey=\"sessions\"] [data-act=\"gear\"]').click()")
        page.wait_for_timeout(600)
        if tab:
            page.click(f'.indset-tab[data-indtab="{tab}"]'); page.wait_for_timeout(500)

    # --- Default ON: bina click kiye chart par pehle se laga ---
    ok("fresh load par sessions ON by default", page.evaluate("settings.sessions") == True)
    ok("menu button active by default", page.evaluate("document.querySelector('#sessionsBtn').classList.contains('active')") == True)
    ok("legend row pehle se maujood", page.evaluate("!!document.querySelector('.ind-lrow[data-indkey=\"sessions\"]')") == True)
    ok("boxes pehle se bane hue (bina click)", stats()["boxes"] > 0, str(stats()))
    page.screenshot(path="/tmp/s68_chart.png")

    # --- Panel: dark + TV footer + bgOpacity row gayab ---
    open_fx("inputs")
    ok("panel dark class (TV jaisa)", page.evaluate("document.querySelector('#indSettingsModal').classList.contains('fx68-dark')") == True)
    ok("footer Ok + Defaults + Cancel visible", page.evaluate("document.querySelector('#indSetDone').textContent") == "Ok" and page.evaluate("document.querySelector('#indSetReset').textContent") == "Defaults" and page.evaluate("document.querySelector('#indSetCancel').style.display") != "none")
    ok("Background opacity row nahi (screenshot me nahi hai)", page.evaluate("document.querySelectorAll('[data-fxg=\"bgOpacity\"]').length") == 0)
    page.screenshot(path="/tmp/s68_panel_inputs.png")
    page.click('.indset-tab[data-indtab="style"]'); page.wait_for_timeout(500)
    page.screenshot(path="/tmp/s68_panel_style.png")

    # --- Cancel: hist 10 -> 7 change, Cancel par wapas 10 ---
    page.click('.indset-tab[data-indtab="inputs"]'); page.wait_for_timeout(500)
    page.evaluate("""() => { const el = document.querySelector('[data-fxg="hist"]'); el.value = '7'; el.dispatchEvent(new Event('change', {bubbles: true})); }""")
    page.wait_for_timeout(450)
    ok("change live apply (hist=7)", page.evaluate("fxSessionsCfg().hist") == 7)
    page.click("#indSetCancel"); page.wait_for_timeout(600)
    ok("Cancel par hist wapas 10 + modal band", page.evaluate("fxSessionsCfg().hist") == 10 and page.evaluate("document.querySelector('#indSettingsModal').classList.contains('open')") == False)

    # --- Ok: hist 7 phir se, Ok par persisted ---
    open_fx("inputs")
    page.evaluate("""() => { const el = document.querySelector('[data-fxg="hist"]'); el.value = '7'; el.dispatchEvent(new Event('change', {bubbles: true})); }""")
    page.wait_for_timeout(450)
    page.click("#indSetDone"); page.wait_for_timeout(500)
    ok("Ok par hist=7 persisted + modal band", page.evaluate("fxSessionsCfg().hist") == 7 and page.evaluate("document.querySelector('#indSettingsModal').classList.contains('open')") == False)

    # --- Dusra indicator: footer normal (Done/Reset defaults, dark nahi) ---
    page.evaluate("openIndSettings('sma20')"); page.wait_for_timeout(600)
    ok("dusra indicator footer normal", page.evaluate("document.querySelector('#indSetDone').textContent") == "Done" and page.evaluate("document.querySelector('#indSetReset').textContent") == "Reset defaults" and page.evaluate("document.querySelector('#indSettingsModal').classList.contains('fx68-dark')") == False)
    page.click("#indSetDone"); page.wait_for_timeout(400)

    # --- Percent toggle drawing par (no errors, plots bane rahe) ---
    open_fx("style")
    page.evaluate("document.querySelector('[data-fxsessmode=\"0\"]').click()")
    page.wait_for_timeout(500)
    ok("percent ON par plots bane rahe", page.evaluate("fxSessionsCfg().plots.sess[0].mode") == "percent" and stats()["plots"] > 0, str(stats()))
    page.evaluate("document.querySelector('#indSettingsModal [data-close]').click()")
    page.wait_for_timeout(400)

    # --- User OFF kare to reload par OFF hi rahe (marker sirf ek baar) ---
    page.evaluate("document.querySelector('#sessionsBtn').click()")  # ON -> OFF
    page.wait_for_timeout(500)
    ok("user ne OFF kiya", page.evaluate("settings.sessions") == False)
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1000)
    ok("reload par OFF hi raha (jabardasti ON nahi)", page.evaluate("settings.sessions") == False and page.evaluate("localStorage.getItem('tv_fx_on68')") == "1")

    errs = [e for e in errs if "favicon" not in e.lower()]
    ok("no page errors", len(errs) == 0, str(errs[:4]))

    fails = [n for n, c in results if not c]
    print(f"\nTOTAL FAILS: {len(fails)}  ({len(results)} checks) {fails if fails else ''}")
    b.close()
