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
        return page.evaluate("window.__fxStats || {boxes:0,labels:0,ors:0,fibs:0,targets:0,candles:0,flags:0,tboxes:0,tableRows:0,infos:0,alertsVis:0,plots:0,instances:[]}")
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
    page.wait_for_timeout(800)
    st = stats()
    ok("sessions ON + boxes > 0", st["boxes"] > 0, str(st))
    ok("plots default ON -> plots > 0", st["plots"] > 0, str(st))
    vt = page.evaluate("indValueText('sessions')")
    ok("status line value (Section 66)", "/" in vt, str(vt))
    ok("legend params Inputs-in-status-line default", "hist 10" in page.evaluate("document.querySelector('.ind-lrow[data-indkey=\"sessions\"] .ind-lparams').textContent"))
    page.screenshot(path="/tmp/s66_chart.png")

    # --- Style tab bottom sections ---
    open_fx("style")
    d = page.evaluate("""() => ({fibWid: document.querySelector('[data-fxg="fibWid"]').value, fibBorder: document.querySelector('[data-fxg="fibBorder"]').value,
      fibOn: document.querySelector('[data-fxg="fibOn"]').checked, infoOn: document.querySelector('[data-fxg="infoOn"]').checked,
      infoMode: document.querySelector('[data-fxg="infoMode"]').value, infoNum: document.querySelector('[data-fxg="infoNum"]').value,
      prec: document.querySelector('[data-fxprec]').value, plotRows: document.querySelectorAll('[data-fxsess]').length, crossRows: document.querySelectorAll('[data-fxcross]').length})""")
    ok("FIB/INFO/plots defaults TV jaisi", d["fibWid"]=="2" and d["fibBorder"]=="solid" and d["fibOn"]==True and d["infoOn"]==False and d["infoMode"]=="pips" and d["infoNum"]=="50" and d["prec"]=="default" and d["plotRows"]==8 and d["crossRows"]==8, str(d))
    page.evaluate("document.querySelector('#indSetBody').scrollTop = 99999")
    page.wait_for_timeout(400)
    page.screenshot(path="/tmp/s66_style.png")

    set_chk('[data-fxg="infoOn"]', True)
    ok("INFORMATION ON -> infos > 0", stats()["infos"] > 0, str(stats()))
    set_chk('[data-fxg="infoOn"]', False)
    set_chk('[data-fxg="alertStartEnd"]', True)
    ok("ALERTS start/end ON -> markers > 0", stats()["alertsVis"] > 0, str(stats()))
    set_chk('[data-fxg="alertStartEnd"]', False)
    page.evaluate("""() => { const el = document.querySelector('[data-fxg="fibWid"]'); el.value = '3'; el.dispatchEvent(new Event('change', {bubbles: true})); }""")
    page.wait_for_timeout(400)
    ok("fibWid=3 save", page.evaluate("fxSessionsCfg().fibWid") == 3)
    page.evaluate("""() => { const el = document.querySelector('[data-fxprec]'); el.value = '2'; el.dispatchEvent(new Event('change', {bubbles: true})); }""")
    page.wait_for_timeout(400)
    ok("precision=2 save + status text format", page.evaluate("fxSessionsCfg().precision") == "2" and "," in page.evaluate("indValueText('sessions')"), page.evaluate("indValueText('sessions')"))
    page.evaluate("""() => { const el = document.querySelector('[data-fxprec]'); el.value = 'default'; el.dispatchEvent(new Event('change', {bubbles: true})); }""")
    page.wait_for_timeout(400)
    set_chk('[data-fxout="statusValues"]', False)
    ok("statusValues OFF -> legend value khaali", page.evaluate("indValueText('sessions')") == "")
    set_chk('[data-fxout="statusValues"]', True)

    # --- Visibility tab (15m TF = Minutes category) ---
    page.click('.indset-tab[data-indtab="vis"]'); page.wait_for_timeout(500)
    ok("vis rows: 6 categories + Ticks + Ranges", page.evaluate("document.querySelectorAll('[data-fxvg]').length") == 6 and page.evaluate("!!document.querySelector('[data-fxvis2=\"visTicks\"]')") and page.evaluate("!!document.querySelector('[data-fxvis2=\"visRanges\"]')"))
    page.screenshot(path="/tmp/s66_vis.png")
    page.evaluate("document.querySelector('[data-fxvg=\"visMinOn\"]').click()")  # Minutes OFF
    page.wait_for_timeout(500)
    ok("Minutes OFF -> boxes 0 (15m hidden)", stats()["boxes"] == 0, str(stats()))
    page.evaluate("document.querySelector('[data-fxvg=\"visMinOn\"]').click()")  # Minutes ON
    page.wait_for_timeout(500)
    ok("Minutes ON -> boxes wapas", stats()["boxes"] > 0, str(stats()))
    page.evaluate("""() => { const el = document.querySelector('[data-fxvn="visMinHi"]'); el.value = '10'; el.dispatchEvent(new Event('change', {bubbles: true})); }""")
    page.wait_for_timeout(500)
    ok("visMinHi=10 -> 15m TF hidden (range gate)", stats()["boxes"] == 0 and page.evaluate("fxSessionsCfg().visMinHi") == 10, str(stats()))
    page.evaluate("""() => { const el = document.querySelector('[data-fxvn="visMinHi"]'); el.value = '59'; el.dispatchEvent(new Event('change', {bubbles: true})); }""")
    page.wait_for_timeout(500)
    ok("visMinHi=59 -> boxes wapas", stats()["boxes"] > 0, str(stats()))
    close_modal()

    # --- Persistence + Reset ---
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1000)
    ok("reload persisted (fibWid3, visMinHi59)", page.evaluate("(() => { const c = fxSessionsCfg(); return c.fibWid === 3 && c.visMinHi === 59 && c.visMinOn === true; })()") == True)
    open_fx("style")
    page.click("#indSetReset"); page.wait_for_timeout(600)
    ok("reset defaults (fibWid2, info off, precision default)", page.evaluate("(() => { const c = fxSessionsCfg(); return c.fibWid === 2 && c.infoOn === false && c.precision === 'default' && c.alertStartEnd === false; })()") == True)
    close_modal()

    errs = [e for e in errs if "favicon" not in e.lower()]
    ok("no page errors", len(errs) == 0, str(errs[:4]))

    fails = [n for n, c in results if not c]
    print(f"\nTOTAL FAILS: {len(fails)}  ({len(results)} checks) {fails if fails else ''}")
    b.close()
