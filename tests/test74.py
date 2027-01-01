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
    page.on("dialog", lambda d: d.accept("TEST"))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1500)

    def ev(js): return page.evaluate(js)
    def w(ms): page.wait_for_timeout(ms)
    def noerr(tag):
        ok(f"no pageerror ({tag})", len([e for e in errs if "favicon" not in e.lower()]) == 0, str(errs[:2]))

    # --- CRITICAL FIX: ATR toggle (pehle 's is not defined') ---
    ev("document.querySelector('#indBtn').click()"); w(400)
    ev("document.querySelector('.ind-chk[data-ind=\"atr\"]').click()"); w(700)
    ok("ATR ON: atrSeries61 bana (s is not defined fix)", ev("typeof atrSeries61 !== 'undefined' && atrSeries61 != null") == True)
    ok("ATR ON: legend row + value text", ev("!!document.querySelector('.ind-lrow[data-indkey=\"atr\"]')") and len(ev("indValueText('atr')") or "") > 0,
       str(ev("indValueText('atr')")))
    ev("document.querySelector('.ind-chk[data-ind=\"atr\"]').click()"); w(500)
    for k in ["sma20", "ema200", "supertrend", "bb", "rsi", "macd", "stoch"]:
        ev(f"document.querySelector('.ind-chk[data-ind=\"{k}\"]').click()"); w(380)
        ev(f"document.querySelector('.ind-chk[data-ind=\"{k}\"]').click()"); w(300)
    noerr("saare indicator toggles")

    # --- TV shortcuts: Alt+H/V/T/F drawing tools ---
    for key, mode in [("Alt+h", "hline"), ("Alt+v", "vline"), ("Alt+t", "trend"), ("Alt+f", "fib")]:
        page.keyboard.press(key); w(350)
        ok(f"{key} -> {mode} tool", ev("state.drawMode") == mode, str(ev("state.drawMode")))
        page.keyboard.press("Escape"); w(300)
    ok("Esc ke baad cursor mode", ev("state.drawMode") == "cursor")

    # --- ? help modal + button ---
    page.keyboard.press("?"); w(400)
    ok("? se shortcuts modal khula", ev("document.querySelector('#scHelpModal').classList.contains('open')"))
    txt = ev("document.querySelector('#scHelpModal').innerText")
    ok("modal me Alt+H/F aur Ctrl+K listed", "Alt + H" in txt and "Ctrl/Cmd + K" in txt)
    page.keyboard.press("Escape"); w(400)
    ok("Esc se modal band", not ev("document.querySelector('#scHelpModal').classList.contains('open')"))
    page.locator("#scHelpBtn").click(); w(400)
    ok("topbar ? button se modal khula", ev("document.querySelector('#scHelpModal').classList.contains('open')"))
    page.locator("#scHelpModal [data-close]").click(); w(400)
    ok("Done se modal band", not ev("document.querySelector('#scHelpModal').classList.contains('open')"))

    # --- Indicators search filter ---
    ev("""() => { const p = document.getElementById('indPanel'); if (getComputedStyle(p).display === 'none' || p.offsetHeight === 0) document.querySelector('#indBtn').click(); }"""); w(500)
    page.locator("#indSearchInput").fill("sma"); w(450)
    vis = ev("[...document.querySelectorAll('#indPanel .ind-row')].filter(r => r.style.display !== 'none').length")
    tot = ev("document.querySelectorAll('#indPanel .ind-row').length")
    ok("indicator search 'sma' filter", 0 < vis < tot, f"vis={vis}/{tot}")
    ev("document.getElementById('indSearchInput').value = ''; document.getElementById('indSearchInput').dispatchEvent(new Event('input', {bubbles: true}))"); w(400)
    vis2 = ev("[...document.querySelectorAll('#indPanel .ind-row')].filter(r => r.style.display !== 'none').length")
    ok("search clear par sab wapas", vis2 == tot, f"{vis2}/{tot}")
    ev("document.querySelector('#indBtn').click()"); w(300)  # panel band

    # --- removeAllIndicators covers Shahid + Sessions ---
    ev("document.querySelector('#shahidBtn').click()"); w(500)
    ev("document.querySelector('.ind-chk[data-ind=\"sma20\"]').click()"); w(450)
    ok("pre: shahid+sma20 ON", ev("!!settings.shahid") and ev("!!state.indicators.sma20"))
    ev("removeAllIndicators()"); w(600)
    ok("removeAll: shahid OFF", ev("!!settings.shahid") == False)
    ok("removeAll: sessions OFF + sma20 OFF", ev("!!settings.sessions") == False and ev("!!state.indicators.sma20") == False)
    ev("document.querySelector('#sessionsBtn').click()"); w(400)  # FX wapas ON (default state restore)

    # --- Context menu: right-click -> Copy price/Add alert/Add line maujood + addline kaam ---
    box = page.locator("#chart").bounding_box()
    page.keyboard.press("Escape"); w(300)
    page.mouse.click(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.4, button="right"); w(600)
    menu_open = ev("document.getElementById('chartCtxMenu').classList.contains('open')")
    menu_txt = ev("document.getElementById('chartCtxMenu').innerText")
    ok("right-click context menu khula", menu_open)
    ok("menu me Copy price + Add alert + Add horizontal line", "Copy price" in menu_txt and "Add alert" in menu_txt and "Add horizontal line" in menu_txt)
    n0 = ev("drawings.length")
    ev("document.querySelector('#chartCtxMenu [data-act=\"addline\"]').click()"); w(500)
    n1 = ev("drawings.length")
    ok("ctx Add horizontal line se line bani", n1 == n0 + 1, f"{n0}->{n1}")
    ev("drawings.length = 0; saveDrawings(); drawDrawings();")

    # --- Bar Replay sahi flow: menu -> Bar -> chart pick -> play/pause/step -> exit ---
    page.locator("#replayBtn").click(); w(500)
    page.locator('.rsm-item[data-start="bar"]').click(); w(400)
    page.mouse.click(box["x"] + box["width"] * 0.45, box["y"] + box["height"] * 0.45); w(1000)
    ok("replay pick ke baad replay.on", ev("replay.on") == True, str(ev("replay.on")))
    page.keyboard.press("Shift+ArrowDown"); w(600)
    ok("Shift+↓ se replay play", ev("replay.playing") == True, str(ev("replay.playing")))
    page.keyboard.press(" "); w(500)
    ok("Space se pause", ev("replay.playing") == False)
    idx0 = ev("replay.idx")
    page.keyboard.press("ArrowRight"); w(600)
    idx1 = ev("replay.idx")
    ok("ArrowRight se 1 bar step aage", idx1 == idx0 + 1, f"{idx0}->{idx1}")
    page.locator("#replayBtn").click(); w(600)
    ok("replayBtn se exit (replay.on false)", ev("replay.on") == False)

    # --- Watchlist add (evaluate Enter, real handler) ---
    ev("""() => { const i = document.getElementById('wlInput'); i.value = 'SOLUSDT'; i.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true})); }""")
    w(700)
    ok("watchlist add: input clear (addToWatchlist chala)", ev("document.getElementById('wlInput').value") == "")

    noerr("poora §74 flow")
    b.close()

fails = [r for r in results if not r[1]]
print(f"TOTAL FAILS: {len(fails)}  ({len(results)} checks)")
