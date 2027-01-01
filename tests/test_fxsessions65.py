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
        return page.evaluate("window.__fxStats || {boxes:0,labels:0,ors:0,fibs:0,targets:0,candles:0,flags:0,tboxes:0,tableRows:0,instances:[]}")
    def open_fx(tab="style"):
        page.evaluate("document.querySelector('.ind-lrow[data-indkey=\"sessions\"] [data-act=\"gear\"]').click()")
        page.wait_for_timeout(600)
        if tab:
            page.click(f'.indset-tab[data-indtab="{tab}"]'); page.wait_for_timeout(500)
    def close_modal():
        page.evaluate("document.querySelector('#indSettingsModal [data-close]').click()")
        page.wait_for_timeout(400)
    def set_chk(sel, val):
        page.evaluate("""([s, v]) => { const el = document.querySelector(s); el.checked = v; el.dispatchEvent(new Event('change', {bubbles: true})); }""", [sel, val])
        page.wait_for_timeout(450)

    page.evaluate("if (!settings.sessions) document.querySelector('#sessionsBtn').click()")
    page.wait_for_timeout(700)
    ok("sessions ON + boxes > 0", stats()["boxes"] > 0, str(stats()))
    page.screenshot(path="/tmp/s65_chart0.png")

    # --- Style tab: TV sections + defaults ---
    open_fx("style")
    heads = page.evaluate("[...document.querySelectorAll('#indSetBody .fx64-sec')].map(e => e.textContent.trim())")
    ok("Style sections exact TV order", heads == ["// BOX //", "// LABELS //", "// OPENING RANGE //", "// CANDLE //", "// FIBONACCI LEVELS //", "// INFORMATION //", "// ALERTS VISUALISED //", "GRAPHIC OBJECTS", "OUTPUT VALUES", "INPUT VALUES"], str(heads))
    d = page.evaluate("""() => ({bw: document.querySelector('[data-fxg="borderWid"]').value, bgOn: document.querySelector('[data-fxg="bgOn"]').checked,
      dots: document.querySelector('[data-fxg="dots"]').checked, endBar: document.querySelector('[data-fxg="endBar"]').checked,
      labOn: document.querySelector('[data-fxg="labOn"]').checked, labSize: document.querySelector('[data-fxg="labSize"]').value,
      labName: document.querySelector('[data-fxg="labName"]').checked, labDay: document.querySelector('[data-fxg="labDay"]').checked,
      labPlace: document.querySelector('[data-fxg="labPlace"]').value, orMins: document.querySelector('[data-fxg="orMins"]').value,
      orScheme: document.querySelector('[data-fxg="orScheme"]').value, orTextColor: document.querySelector('[data-fxg="orTextColor"]').value})""")
    ok("BOX/LABELS defaults match screenshot", d["bw"]=="2" and d["bgOn"]==True and d["dots"]==False and d["endBar"]==True and d["labOn"]==True and d["labSize"]=="small" and d["labName"]==True and d["labDay"]==False and d["labPlace"]=="outside" and d["orMins"]=="15" and d["orScheme"]=="redGreen" and d["orTextColor"]=="white", str(d))
    page.evaluate("document.querySelector('#indSetBody').scrollTop = 0")
    page.wait_for_timeout(300)
    page.screenshot(path="/tmp/s65_style.png")
    page.evaluate("document.querySelector('#indSetBody').scrollTop = 650")
    page.wait_for_timeout(300)
    page.screenshot(path="/tmp/s65_style2.png")

    # --- Inputs: per-session Label row gayab, Bar rows 4 ---
    page.click('.indset-tab[data-indtab="inputs"]'); page.wait_for_timeout(500)
    ok("Inputs me per-session Label row nahi", page.evaluate("document.querySelectorAll('[data-fxk=\"label\"]').length") == 0)
    ok("Bar rows 4 sessions", page.evaluate("document.querySelectorAll('[data-fxk=\"barOn\"]').length") == 4)

    # --- Style features ON: dots, targets, target boxes, breakout, table, current-only ---
    page.click('.indset-tab[data-indtab="style"]'); page.wait_for_timeout(500)
    set_chk('[data-fxg="dots"]', True)
    ok("Dots ON par boxes bane rahe", stats()["boxes"] > 0, str(stats()))
    set_chk('[data-fxg="dots"]', False)
    set_chk('[data-fxg="showTargets"]', True)
    set_chk('[data-fxg="targetBoxes"]', True)
    set_chk('[data-fxg="breakoutFlag"]', True)
    set_chk('[data-fxg="orCurrentOnly"]', True)
    set_chk('[data-fxg="dataTable"]', True)
    st = stats()
    ok("targets > 0", st["targets"] > 0, str(st))
    ok("target boxes > 0", st["tboxes"] > 0, str(st))
    ok("data table rows > 0", st["tableRows"] > 0, str(st))
    close_modal()
    page.screenshot(path="/tmp/s65_chart.png")

    # --- CANDLE section ---
    open_fx("style")
    page.evaluate("document.querySelector('#indSetBody').scrollTop = 650")
    page.wait_for_timeout(300)
    set_chk('[data-fxg="candleOn"]', True)
    ok("candle ON -> candles > 0", stats()["candles"] > 0, str(stats()))
    page.evaluate("""() => { const el = document.querySelector('[data-fxg="borderWid"]'); el.value = '4'; el.dispatchEvent(new Event('change', {bubbles: true})); }""")
    page.wait_for_timeout(400)
    ok("borderWid=4 save", page.evaluate("fxSessionsCfg().borderWid") == 4)
    close_modal()
    page.screenshot(path="/tmp/s65_candle.png")

    # --- Persistence reload ---
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1000)
    ok("reload par persisted (candleOn, borderWid4, dataTable)", page.evaluate("(() => { const c = fxSessionsCfg(); return c.candleOn === true && c.borderWid === 4 && c.dataTable === true && c.showTargets === true; })()") == True)
    ok("reload par boxes + candles wapas", stats()["boxes"] > 0 and stats()["candles"] > 0, str(stats()))

    # --- Reset defaults ---
    open_fx("style")
    page.click("#indSetReset"); page.wait_for_timeout(600)
    ok("reset par defaults (bw2, candle off, table off, labDay off)", page.evaluate("(() => { const c = fxSessionsCfg(); return c.borderWid === 2 && c.candleOn === false && c.dataTable === false && c.labDay === false && c.hist === 10; })()") == True)
    close_modal()

    errs = [e for e in errs if "favicon" not in e.lower()]
    ok("no page errors", len(errs) == 0, str(errs[:4]))

    fails = [n for n, c in results if not c]
    print(f"\nTOTAL FAILS: {len(fails)}  ({len(results)} checks) {fails if fails else ''}")
    b.close()
