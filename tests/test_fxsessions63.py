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
    def set_chk(sel, val):
        page.evaluate("""([s, v]) => { const el = document.querySelector(s); el.checked = v; el.dispatchEvent(new Event('change', {bubbles: true})); }""", [sel, val])
        page.wait_for_timeout(400)
    def set_val(sel, val, kind="change"):
        page.evaluate("""([s, v, k]) => { const el = document.querySelector(s); el.value = v; el.dispatchEvent(new Event(k, {bubbles: true})); }""", [sel, val, kind])
        page.wait_for_timeout(400)

    # --- S1: enable via menu button, legend registration ---
    page.evaluate("if (!settings.sessions) document.querySelector('#sessionsBtn').click()")
    page.wait_for_timeout(700)
    ok("sessions ON (settings.sessions)", page.evaluate("settings.sessions") == True)
    ok("menu button active + label FX Market Sessions", page.evaluate("document.querySelector('#sessionsBtn').classList.contains('active')") and page.evaluate("document.querySelector('#sessionsBtn').textContent") == "FX Market Sessions")
    row = page.evaluate("""() => { const r = document.querySelector('.ind-lrow[data-indkey="sessions"]'); return r ? r.querySelector('.ind-ltitle').textContent : null; }""")
    ok("legend row title FX Market Sessions", row == "FX Market Sessions", str(row))
    st = stats()
    ok("boxes bane (>0)", st["boxes"] > 0, str(st))
    ok("labels == boxes (default on)", st["labels"] == st["boxes"], str(st))
    ok("OR boxes == boxes (default on)", st["ors"] == st["boxes"], str(st))
    ok("instances me London/New York/Tokyo", all(n in st["instances"] for n in ["London", "New York", "Tokyo"]), str(st["instances"][:6]))
    ok("Sydney default OFF (instances me nahi)", "Sydney" not in st["instances"], str(st["instances"][:6]))
    page.screenshot(path="/tmp/s63_chart.png")

    # --- S2: Bar Replay cutoff respect ---
    boxes_live = st["boxes"]
    page.evaluate("enterReplay(200)")
    page.wait_for_timeout(800)
    st2 = stats()
    ok("replay slice candles=201", page.evaluate("state.candles.length") == 201)
    ok("replay me boxes kam (future sessions nahi)", 0 < st2["boxes"] < boxes_live, f"{st2['boxes']} vs live {boxes_live}")
    page.evaluate("exitReplay(false)")
    page.wait_for_timeout(900)
    st3 = stats()
    ok("live wapas: boxes wapas badhe", st3["boxes"] >= boxes_live, f"{st3['boxes']} vs {boxes_live}")

    # --- S3: gear opens custom FX panel ---
    page.evaluate("document.querySelector('.ind-lrow[data-indkey=\"sessions\"] [data-act=\"gear\"]').click()")
    page.wait_for_timeout(600)
    ok("ind settings modal open", page.evaluate("document.querySelector('#indSettingsModal').classList.contains('open')"))
    ok("modal title Sessions (Section 64)", page.evaluate("document.querySelector('#indSetTitle').textContent") == "Sessions")
    tzcount = page.evaluate("document.querySelectorAll('[data-fxg=\"tzOff\"] option').length")
    ok("timezone options 47 (GMT-11..GMT+12 half-hour)", tzcount == 47, str(tzcount))
    names = page.evaluate("[...document.querySelectorAll('[data-fxk=\"name\"]')].map(e => e.value)")
    ok("session names defaults order", names == ["London", "New York", "Tokyo", "Sydney"], str(names))
    times = page.evaluate("[...document.querySelectorAll('[data-fxk=\"from\"]')].map(e => e.value) + '/' + [...document.querySelectorAll('[data-fxk=\"to\"]')].map(e => e.value)")
    ok("session times defaults (HH:MM)", times == "08:00,13:00,00:00,20:00/17:00,22:00,09:00,05:00", str(times))
    cols = page.evaluate("[...document.querySelectorAll('[data-fxk=\"color\"]')].map(e => e.value.toLowerCase())")
    ok("session colors defaults", cols == ["#66d9ef", "#fd971f", "#ae81ff", "#fb71a3"], str(cols))
    ok("hist default 10, Sydney off, London on", page.evaluate("document.querySelector('[data-fxg=\"hist\"]').value") == "10" and page.evaluate("document.querySelector('[data-fxs=\"3\"][data-fxk=\"on\"]').checked") == False and page.evaluate("document.querySelector('[data-fxs=\"0\"][data-fxk=\"on\"]').checked") == True)
    page.screenshot(path="/tmp/s63_settings.png")
    page.evaluate("document.querySelector('#indSetBody').scrollTop = 700")
    page.wait_for_timeout(300)
    page.screenshot(path="/tmp/s63_settings2.png")

    # --- S4: history change live + persist ---
    set_val('[data-fxg="hist"]', "2")
    st4 = stats()
    ok("hist=2 par boxes <= 8 (4 sessions x 2)", 0 < st4["boxes"] <= 8, str(st4))
    ok("localStorage me hist=2 save", page.evaluate("JSON.parse(localStorage.getItem('tv_fxsessions_v1')).hist") == 2)

    # --- S5: Sydney enable, fib, targets, styles ---
    set_chk('[data-fxs="3"][data-fxk="on"]', True)
    st5 = stats()
    ok("Sydney ON par instances me Sydney", "Sydney" in st5["instances"], str(st5["instances"]))
    page.select_option('[data-fxs="0"][data-fxk="fibOn"]', "1"); page.wait_for_timeout(400)
    ok("London fib ON -> fibs > 0", stats()["fibs"] > 0, str(stats()))
    page.click('.indset-tab[data-indtab="style"]'); page.wait_for_timeout(400)
    set_chk('[data-fxg="showTargets"]', True)
    ok("targets ON -> targets > 0", stats()["targets"] > 0, str(stats()))
    page.select_option('[data-fxg="style"]', "hamburger"); page.wait_for_timeout(500)
    ok("hamburger style par boxes bane rahe", stats()["boxes"] > 0, str(stats()))
    page.select_option('[data-fxg="style"]', "background"); page.wait_for_timeout(500)
    ok("background style par boxes bane rahe", stats()["boxes"] > 0, str(stats()))
    page.select_option('[data-fxg="style"]', "sandwich"); page.wait_for_timeout(500)
    ok("sandwich style par boxes bane rahe", stats()["boxes"] > 0, str(stats()))
    page.select_option('[data-fxg="style"]', "box"); page.wait_for_timeout(500)
    page.click('.indset-tab[data-indtab="inputs"]'); page.wait_for_timeout(400)
    set_val('[data-fxg="tzOff"]', "330")  # GMT+5:30
    page.wait_for_timeout(300)
    ok("timezone GMT+5:30 save", page.evaluate("JSON.parse(localStorage.getItem('tv_fxsessions_v1')).tzOff") == 330)
    set_val('[data-fxg="tzOff"]', "0")
    page.evaluate("document.querySelector('#indSettingsModal [data-close]').click()")
    page.wait_for_timeout(400)

    # --- S6: eye hide/show ---
    page.evaluate("document.querySelector('.ind-lrow[data-indkey=\"sessions\"] [data-act=\"eye\"]').click()")
    page.wait_for_timeout(500)
    ok("eye hide -> boxes 0", stats()["boxes"] == 0, str(stats()))
    page.evaluate("document.querySelector('.ind-lrow[data-indkey=\"sessions\"] [data-act=\"eye\"]').click()")
    page.wait_for_timeout(500)
    ok("eye show -> boxes wapas", stats()["boxes"] > 0, str(stats()))

    # --- S7: persistence after reload ---
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1000)
    ok("reload par sessions ON persisted", page.evaluate("settings.sessions") == True and stats()["boxes"] > 0, str(stats()))
    ok("reload par cfg persisted (hist=2, Sydney on)", page.evaluate("(() => { const c = JSON.parse(localStorage.getItem('tv_fxsessions_v1')); return c.hist === 2 && c.sessions[3].on === true; })()") == True)

    # --- S8: trash remove + re-enable ---
    page.evaluate("document.querySelector('.ind-lrow[data-indkey=\"sessions\"] [data-act=\"trash\"]').click()")
    page.wait_for_timeout(500)
    ok("trash -> row gayab + sessions false", page.evaluate("!!document.querySelector('.ind-lrow[data-indkey=\"sessions\"]')") == False and page.evaluate("settings.sessions") == False)
    page.evaluate("document.querySelector('#sessionsBtn').click()")
    page.wait_for_timeout(600)
    ok("dobara enable -> row + boxes wapas", page.evaluate("!!document.querySelector('.ind-lrow[data-indkey=\"sessions\"]')") == True and stats()["boxes"] > 0, str(stats()))
    page.screenshot(path="/tmp/s63_final.png")

    errs = [e for e in errs if "favicon" not in e.lower()]
    ok("no page errors", len(errs) == 0, str(errs[:4]))

    fails = [n for n, c in results if not c]
    print(f"\nTOTAL FAILS: {len(fails)}  ({len(results)} checks) {fails if fails else '' }")
    b.close()
