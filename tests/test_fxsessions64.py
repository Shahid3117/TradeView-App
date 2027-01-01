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
    page.wait_for_timeout(900)

    def stats():
        return page.evaluate("window.__fxStats || {boxes:0,labels:0,ors:0,fibs:0,targets:0,instances:[]}")
    def open_fx():
        page.evaluate("document.querySelector('.ind-lrow[data-indkey=\"sessions\"] [data-act=\"gear\"]').click()")
        page.wait_for_timeout(600)
    def close_modal():
        page.evaluate("document.querySelector('#indSettingsModal [data-close]').click()")
        page.wait_for_timeout(400)

    page.evaluate("if (!settings.sessions) document.querySelector('#sessionsBtn').click()")
    page.wait_for_timeout(700)
    ok("sessions ON + boxes > 0", stats()["boxes"] > 0, str(stats()))
    page.screenshot(path="/tmp/s64_chart.png")

    # --- Inputs tab: TV layout ---
    open_fx()
    ok("title Sessions", page.evaluate("document.querySelector('#indSetTitle').textContent") == "Sessions")
    heads = page.evaluate("[...document.querySelectorAll('#indSetBody .fx64-sec')].map(e => e.textContent.trim())")
    ok("Inputs sections GENERAL + #1..#4 SESSION", heads == ["// GENERAL //", "// #1 SESSION //", "// #2 SESSION //", "// #3 SESSION //", "// #4 SESSION //"], str(heads))
    d = page.evaluate("""() => ({extend: document.querySelector('[data-fxs="0"][data-fxk="extend"]').value,
      orOn: document.querySelector('[data-fxs="0"][data-fxk="orOn"]').value,
      fibOn: document.querySelector('[data-fxs="0"][data-fxk="fibOn"]').value,
      barOn: document.querySelector('[data-fxs="0"][data-fxk="barOn"]').value,
      from: document.querySelector('[data-fxs="0"][data-fxk="from"]').value,
      bord: document.querySelector('[data-fxs="0"][data-fxk="borderColor"]').value.toLowerCase(),
      bg: document.querySelector('[data-fxs="0"][data-fxk="bgColor"]').value.toLowerCase(),
      tz: document.querySelector('[data-fxg="tzOff"]').value, hist: document.querySelector('[data-fxg="hist"]').value})""")
    ok("London defaults Yes/No + time + colors", d["extend"]=="0" and d["orOn"]=="1" and d["fibOn"]=="0" and d["barOn"]=="1" and d["from"]=="08:00" and d["bord"]=="#66d9ef" and d["bg"]=="#66d9ef" and d["tz"]=="0" and d["hist"]=="10", str(d))
    page.evaluate("document.querySelector('#indSetBody').scrollTop = 0")
    page.wait_for_timeout(300)
    page.screenshot(path="/tmp/s64_inputs.png")

    # --- Bar OFF ---
    page.select_option('[data-fxs="0"][data-fxk="barOn"]', "0"); page.wait_for_timeout(500)
    ok("Bar=No save hua", page.evaluate("fxSessionsCfg().sessions[0].barOn") == False and page.evaluate("JSON.parse(localStorage.getItem('tv_fxsessions_v1')).sessions[0].barOn") == False)
    close_modal()
    page.wait_for_timeout(300)
    page.screenshot(path="/tmp/s64_baroff.png")

    # --- Time + border color change ---
    open_fx()
    page.evaluate("""() => { const el = document.querySelector('[data-fxs="0"][data-fxk="from"]'); el.value = '07:30'; el.dispatchEvent(new Event('change', {bubbles: true})); }""")
    page.wait_for_timeout(400)
    ok("time 07:30 -> cfg 0730", page.evaluate("fxSessionsCfg().sessions[0].from") == "0730")
    page.evaluate("""() => { const el = document.querySelector('[data-fxs="0"][data-fxk="borderColor"]'); el.value = '#ff0000'; el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); }""")
    page.wait_for_timeout(400)
    ok("borderColor #ff0000 save", page.evaluate("fxSessionsCfg().sessions[0].borderColor") == "#ff0000")

    # --- Style tab ---
    page.click('.indset-tab[data-indtab="style"]'); page.wait_for_timeout(500)
    heads2 = page.evaluate("[...document.querySelectorAll('#indSetBody .fx64-sec')].map(e => e.textContent.trim())")
    ok("Style sections BOX/LABELS/OPENING RANGE/CANDLE/FIB (Section 65)", heads2 == ["// BOX //", "// LABELS //", "// OPENING RANGE //", "// CANDLE //", "// FIBONACCI LEVELS //", "// INFORMATION //", "// ALERTS VISUALISED //", "GRAPHIC OBJECTS", "OUTPUT VALUES", "INPUT VALUES"], str(heads2))
    page.screenshot(path="/tmp/s64_style.png")

    # --- Visibility tab ---
    page.click('.indset-tab[data-indtab="vis"]'); page.wait_for_timeout(500)
    page.evaluate("document.querySelector('[data-fxvg=\"visMinOn\"]').click()")  # Minutes OFF
    page.wait_for_timeout(500)
    ok("vis uncheck -> boxes 0", stats()["boxes"] == 0, str(stats()))
    page.evaluate("document.querySelector('[data-fxvg=\"visMinOn\"]').click()")  # Minutes ON
    page.wait_for_timeout(500)
    ok("vis check -> boxes wapas", stats()["boxes"] > 0, str(stats()))
    close_modal()

    # --- Persistence reload ---
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1000)
    ok("reload par cfg persisted (barOn F, 0730, border red)", page.evaluate("(() => { const c = fxSessionsCfg(); return c.sessions[0].barOn === false && c.sessions[0].from === '0730' && c.sessions[0].borderColor === '#ff0000'; })()") == True)

    # --- Reset defaults ---
    open_fx()
    page.click("#indSetReset"); page.wait_for_timeout(600)
    ok("reset par defaults (0800, barOn, storage cleared)", page.evaluate("(() => { const c = fxSessionsCfg(); return c.sessions[0].from === '0800' && c.sessions[0].barOn === true && c.hist === 10; })()") == True and page.evaluate("localStorage.getItem('tv_fxsessions_v1')") is None)
    close_modal()

    errs = [e for e in errs if "favicon" not in e.lower()]
    ok("no page errors", len(errs) == 0, str(errs[:4]))

    fails = [n for n, c in results if not c]
    print(f"\nTOTAL FAILS: {len(fails)}  ({len(results)} checks) {fails if fails else ''}")
    b.close()
