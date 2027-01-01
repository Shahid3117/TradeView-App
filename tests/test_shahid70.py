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
    page.wait_for_timeout(1200)

    def stats():
        return page.evaluate("window.__shStats || {boxes:0,instances:[]}")
    def open_sh(tab=None):
        page.evaluate("openIndSettings('shahid')")
        page.wait_for_timeout(600)
        if tab:
            page.click(f'.indset-tab[data-indtab="{tab}"]'); page.wait_for_timeout(500)

    # --- Registration: menu button + defaults OFF + cfg defaults ---
    ok("menu button Shahid Session maujood", page.evaluate("!!document.querySelector('#shahidBtn')") and
       page.evaluate("document.querySelector('#shahidBtn').textContent.trim()") == "Shahid Session")
    ok("default OFF (additive, chart change nahi)", page.evaluate("!!settings.shahid") == False)
    cfg = page.evaluate("shSessionsCfg()")
    s = cfg["sessions"]
    ok("S2 default london 02:00-05:00 orange ON", s[1]["on"] and s[1]["name"] == "london" and s[1]["from"] == "0200" and s[1]["to"] == "0500" and s[1]["color"].lower() == "#fd971f", str(s[1]))
    ok("S3 default new york 07:00-10:00 purple ON", s[2]["on"] and s[2]["name"] == "new york" and s[2]["from"] == "0700" and s[2]["to"] == "1000" and s[2]["color"].lower() == "#ae81ff", str(s[2]))
    ok("S4 default london close 10:00-12:00 pink ON", s[3]["on"] and s[3]["name"] == "london close" and s[3]["from"] == "1000" and s[3]["to"] == "1200" and s[3]["color"].lower() == "#fb71a3", str(s[3]))
    ok("S1 configurable block maujood", len(s) == 4 and "from" in s[0] and "to" in s[0] and "color" in s[0], str(s[0]))
    ok("FX Market Sessions untouched (London default)", page.evaluate("fxSessionsCfg().sessions[0].name") == "London" and page.evaluate("!!settings.sessions") == True)

    # --- Enable via menu button ---
    page.evaluate("document.querySelector('#shahidBtn').click()")
    page.wait_for_timeout(800)
    ok("enable par settings.shahid true + button active", page.evaluate("!!settings.shahid") and page.evaluate("document.querySelector('#shahidBtn').classList.contains('active')"))
    ok("legend row bani (eye/gear/trash)", page.evaluate("!!document.querySelector('.ind-lrow[data-indkey=\"shahid\"] [data-act=\"eye\"]')") and
       page.evaluate("!!document.querySelector('.ind-lrow[data-indkey=\"shahid\"] [data-act=\"gear\"]')") and
       page.evaluate("!!document.querySelector('.ind-lrow[data-indkey=\"shahid\"] [data-act=\"trash\"]')"))
    st = stats()
    ok("boxes bane + teeno session instances", st["boxes"] > 0 and "london" in st["instances"] and "new york" in st["instances"] and "london close" in st["instances"], str(st)[:220])
    ok("FX boxes bhi bane rahe (dono saath)", page.evaluate("window.__fxStats && window.__fxStats.boxes") > 0)
    page.screenshot(path="/tmp/s70_chart.png")

    # --- Panel: title/footer/tabs placement ---
    open_sh("inputs")
    body = page.evaluate("document.querySelector('#indSetBody').innerText")
    ok("panel title Shahid Session", page.evaluate("document.querySelector('#indSetTitle').textContent") == "Shahid Session")
    ok("panel dark (TV jaisa)", page.evaluate("document.querySelector('#indSettingsModal').classList.contains('fx68-dark')"))
    ok("footer Ok/Defaults/Cancel + Defaults dropdown + pin + close", page.evaluate("document.querySelector('#indSetDone').textContent") == "Ok"
       and page.evaluate("document.querySelector('#indSetReset').textContent") == "Defaults"
       and page.evaluate("document.querySelector('#indSetCancel').style.display") != "none"
       and page.evaluate("document.querySelector('#indSetDefaultsSel').style.display") != "none"
       and page.evaluate("document.querySelector('#indSetPin').style.display") != "none"
       and page.evaluate("document.querySelector('#indSetCloseX').style.display") != "none")
    for sec in ["GENERAL", "SESSION", "BOX", "LABELS", "OPENING RANGE", "CANDLE", "FIBONACCI LEVELS", "INFORMATION", "ALERTS VISUALISED"]:
        ok(f"Inputs tab me section: {sec}", sec in body)
    ok("Inputs me Style-only cheezein nahi (Bar Color/PlotCandle/GRAPHIC)", "Bar Color" not in body and "PlotCandle" not in body and "GRAPHIC OBJECTS" not in body)
    ok("S2 inputs me values (london 02:00-05:00)", page.evaluate("document.querySelector('[data-shs=\"1\"][data-shk=\"name\"]').value") == "london"
       and page.evaluate("document.querySelector('[data-shs=\"1\"][data-shk=\"from\"]').value") == "02:00"
       and page.evaluate("document.querySelector('[data-shs=\"1\"][data-shk=\"to\"]').value") == "05:00")
    ok("per-session 3 color swatches (primary+2)", page.evaluate("document.querySelectorAll('[data-shs=\"1\"][data-shk=\"color\"]').length") == 1
       and page.evaluate("document.querySelectorAll('[data-shs=\"1\"][data-shk=\"borderColor\"]').length") == 1
       and page.evaluate("document.querySelectorAll('[data-shs=\"1\"][data-shk=\"bgColor\"]').length") == 1)
    page.screenshot(path="/tmp/s70_panel_inputs.png")

    page.click('.indset-tab[data-indtab="style"]'); page.wait_for_timeout(500)
    body = page.evaluate("document.querySelector('#indSetBody').innerText")
    for sec in ["Bar Color", "PlotCandle", "Sess1_high", "Sess1_low", "Sess4_high", "Sess4_low", "Cross sess1_high", "Cross sess4_low", "GRAPHIC OBJECTS", "OUTPUT VALUES", "INPUT VALUES"]:
        ok(f"Style tab me: {sec}", sec in body)
    ok("Style me Inputs sections nahi", "OPENING RANGE" not in body and "#1 SESSION" not in body)
    ok("sess plots 8 + cross plots 8 rows", page.evaluate("document.querySelectorAll('[data-shsess]').length") == 8 and page.evaluate("document.querySelectorAll('[data-shcross]').length") == 8)
    page.screenshot(path="/tmp/s70_panel_style.png")

    page.click('.indset-tab[data-indtab="vis"]'); page.wait_for_timeout(500)
    body = page.evaluate("document.querySelector('#indSetBody').innerText")
    for sec in ["Ticks", "Seconds", "Minutes", "Hours", "Days", "Weeks", "Months", "Ranges"]:
        ok(f"Visibility tab me: {sec}", sec in body)
    page.screenshot(path="/tmp/s70_panel_vis.png")

    # --- Working options ---
    page.click('.indset-tab[data-indtab="inputs"]'); page.wait_for_timeout(400)
    page.evaluate("document.querySelector('[data-shs=\"1\"][data-shk=\"on\"]').click()")  # london OFF
    page.wait_for_timeout(600)
    ok("S2 OFF par instances se london gayab", page.evaluate("shSessionsCfg().sessions[1].on") == False and "london" not in stats()["instances"] and "london close" in stats()["instances"])
    page.evaluate("document.querySelector('[data-shs=\"1\"][data-shk=\"on\"]').click()")  # wapas ON
    page.wait_for_timeout(500)
    ok("S2 wapas ON par london wapas", "london" in stats()["instances"])
    page.evaluate("""() => { const el = document.querySelector('[data-shs="2"][data-shk="name"]'); el.value = 'NYC'; el.dispatchEvent(new Event('change', {bubbles: true})); }""")
    page.wait_for_timeout(600)
    ok("session naam change live apply (NYC)", page.evaluate("shSessionsCfg().sessions[2].name") == "NYC" and "NYC" in stats()["instances"])

    page.click('.indset-tab[data-indtab="vis"]'); page.wait_for_timeout(400)
    page.evaluate("document.querySelector('[data-shvg=\"visMinOn\"]').click()")  # Hours OFF (15m TF)
    page.wait_for_timeout(600)
    ok("Visibility Minutes OFF par boxes 0 (15m TF gate)", stats()["boxes"] == 0, str(page.evaluate("({cfg: shSessionsCfg().visMinOn, gate: fxVisGate(shSessionsCfg()), boxes: window.__shStats.boxes, tf: state.tf})")))
    page.evaluate("document.querySelector('[data-shvg=\"visMinOn\"]').click()")  # wapas ON
    page.wait_for_timeout(500)
    ok("Visibility Minutes ON par boxes wapas", stats()["boxes"] > 0)

    page.click('.indset-tab[data-indtab="style"]'); page.wait_for_timeout(400)
    page.evaluate("document.querySelector('[data-shsess=\"0\"]').click()")  # Sess1_high OFF
    page.wait_for_timeout(400)
    ok("Sess plot toggle kaam karta", page.evaluate("shSessionsCfg().plots.sess[0].on") == False)
    page.evaluate("document.querySelector('[data-shsess=\"0\"]').click()")  # wapas ON
    page.evaluate("document.querySelector('[data-shsessmode=\"0\"]').click()")  # % mode
    page.wait_for_timeout(400)
    ok("Sess % mode toggle kaam karta", page.evaluate("shSessionsCfg().plots.sess[0].mode") == "percent")

    # --- Cancel snapshot (hist 10 -> 7 -> Cancel -> 10), phir Ok persist ---
    page.click('.indset-tab[data-indtab="inputs"]'); page.wait_for_timeout(400)
    page.evaluate("""() => { const el = document.querySelector('[data-shg="hist"]'); el.value = '7'; el.dispatchEvent(new Event('change', {bubbles: true})); }""")
    page.wait_for_timeout(450)
    ok("hist live change 7", page.evaluate("shSessionsCfg().hist") == 7)
    page.click("#indSetCancel"); page.wait_for_timeout(600)
    ok("Cancel par hist wapas 10 + modal band", page.evaluate("shSessionsCfg().hist") == 10 and not page.evaluate("document.querySelector('#indSettingsModal').classList.contains('open')"))
    open_sh("inputs")
    page.evaluate("""() => { const el = document.querySelector('[data-shg="hist"]'); el.value = '7'; el.dispatchEvent(new Event('change', {bubbles: true})); }""")
    page.wait_for_timeout(450)
    page.click("#indSetDone"); page.wait_for_timeout(500)
    ok("Ok par hist 7 persisted", page.evaluate("JSON.parse(localStorage.getItem('tv_shahidsessions_v1')).hist") == 7)
    # hist wapas 10 (baki tests ke liye)
    page.evaluate("() => { const c = shSessionsCfg(); c.hist = 10; shSaveCfg(c); drawDrawings(); }")
    page.wait_for_timeout(400)

    # --- Defaults dropdown reset + close X ---
    open_sh("inputs")
    page.evaluate("""() => { const el = document.querySelector('[data-shs="1"][data-shk="name"]'); el.value = 'LDN'; el.dispatchEvent(new Event('change', {bubbles: true})); }""")
    page.wait_for_timeout(450)
    page.evaluate("""() => { const el = document.querySelector('#indSetDefaultsSel'); el.value = 'default'; el.dispatchEvent(new Event('change', {bubbles: true})); }""")
    page.wait_for_timeout(600)
    ok("Defaults dropdown se reset (london wapas)", page.evaluate("shSessionsCfg().sessions[1].name") == "london" and page.evaluate("shSessionsCfg().sessions[2].name") == "new york")

    # --- Pin: backdrop click se band nahi ---
    page.click("#indSetPin"); page.wait_for_timeout(300)
    ok("pin ON class", page.evaluate("document.querySelector('#indSetPin').classList.contains('on')"))
    page.mouse.click(6, 6); page.wait_for_timeout(400)
    ok("pinned panel bahar click se khula raha", page.evaluate("document.querySelector('#indSettingsModal').classList.contains('open')"))
    page.click("#indSetPin"); page.wait_for_timeout(300)  # unpin
    page.mouse.click(6, 6); page.wait_for_timeout(400)
    ok("unpin par bahar click se band", not page.evaluate("document.querySelector('#indSettingsModal').classList.contains('open')"))

    # --- Eye hide/show ---
    page.evaluate("document.querySelector('.ind-lrow[data-indkey=\"shahid\"] [data-act=\"eye\"]').click()")
    page.wait_for_timeout(600)
    ok("eye hide: boxes 0 + row dim", stats()["boxes"] == 0 and page.evaluate("document.querySelector('.ind-lrow[data-indkey=\"shahid\"]').classList.contains('hidden-ind')"))
    page.evaluate("document.querySelector('.ind-lrow[data-indkey=\"shahid\"] [data-act=\"eye\"]').click()")
    page.wait_for_timeout(600)
    ok("eye show: boxes wapas", stats()["boxes"] > 0)

    # --- Persistence across reload ---
    open_sh("inputs")
    page.evaluate("""() => { const el = document.querySelector('[data-shs="3"][data-shk="name"]'); el.value = 'LC'; el.dispatchEvent(new Event('change', {bubbles: true})); }""")
    page.wait_for_timeout(450)
    page.click("#indSetDone"); page.wait_for_timeout(500)
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1100)
    ok("reload par bhi ON + naam LC persisted", page.evaluate("!!settings.shahid") and page.evaluate("shSessionsCfg().sessions[3].name") == "LC")
    page.evaluate("() => { const c = shSessionsCfg(); c.sessions[3].name = 'london close'; shSaveCfg(c); drawDrawings(); }")

    # --- Replay safety: candles slice karne par future instances nahi ---
    page.evaluate("""() => { state.candles = state.candles.slice(0, Math.floor(state.candles.length * 0.6)); drawDrawings(); }""")
    page.wait_for_timeout(700)
    rs = page.evaluate("""() => { const arr = (window.__shLatestInfo || []).filter(Boolean); const lastT = state.candles[state.candles.length - 1].time;
      return {n: arr.length, future: arr.filter(z => z.s0 > lastT).length, boxes: window.__shStats.boxes}; }""")
    ok("replay-safe: slice ke baad koi future instance nahi", rs["future"] == 0 and rs["n"] > 0, str(rs))
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1100)

    # --- Trash remove ---
    page.evaluate("document.querySelector('.ind-lrow[data-indkey=\"shahid\"] [data-act=\"trash\"]').click()")
    page.wait_for_timeout(700)
    ok("trash: OFF + legend row gayab + button inactive", page.evaluate("!!settings.shahid") == False
       and not page.evaluate("!!document.querySelector('.ind-lrow[data-indkey=\"shahid\"]')")
       and not page.evaluate("document.querySelector('#shahidBtn').classList.contains('active')"))

    errs = [e for e in errs if "favicon" not in e.lower()]
    ok("no page errors", len(errs) == 0, str(errs[:4]))
    b.close()

fails = [r for r in results if not r[1]]
print(f"TOTAL FAILS: {len(fails)}  ({len(results)} checks)")
