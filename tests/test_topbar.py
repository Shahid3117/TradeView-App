from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    def _onerr(e):
        errs.append(f"{e} :: {(getattr(e, 'stack', '') or '')[:500]}")
        print("PAGEERROR>>>", errs[-1][:300])
    page.on("pageerror", _onerr)
    page.goto("http://127.0.0.1:8000/", wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(800)

    # --- 1. bar dimensions + dark theme + dividers ---
    h = page.evaluate("document.querySelector('#topbar').getBoundingClientRect().height")
    ok("header height 42-46px", 42 <= h <= 46, str(h))
    bg = page.evaluate("getComputedStyle(document.querySelector('#topbar')).backgroundColor")
    ok("header dark bg #131722", bg == "rgb(19, 23, 34)", bg)
    divs = page.evaluate("[...document.querySelectorAll('#topbar .vdiv')].length")
    ok("vertical dividers present", divs >= 3, str(divs))
    divbg = page.evaluate("getComputedStyle(document.querySelector('#topbar .vdiv')).backgroundColor")
    ok("divider color #2a2e39", divbg == "rgb(42, 46, 57)", divbg)
    row_ok = page.evaluate("""(() => { const ctr = el => { const r = el.getBoundingClientRect(); return r.top + r.height / 2; }; const a = ctr(document.querySelector('[data-tf="15m"]')); const b2 = ctr(document.querySelector('#replayBtn')); const c = ctr(document.querySelector('#layoutBtn')); return Math.abs(a - b2) < 3 && Math.abs(a - c) < 3; })()""")
    ok("single row (groups aligned)", row_ok)
    ok("undo/redo disabled initially", page.evaluate("document.querySelector('#undoBtn').disabled") and page.evaluate("document.querySelector('#redoBtn').disabled"))

    # --- 2. symbol pill + compare ---
    ok("pill shows symbol", page.evaluate("document.querySelector('#searchInput').value.length") > 0, page.evaluate("document.querySelector('#searchInput').value"))
    page.click("#symPill")
    page.wait_for_timeout(400)
    ok("pill click opens Symbol Search", page.evaluate("document.querySelector('#symSearchModal').classList.contains('open')"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    page.click("#compareBtn")
    page.wait_for_timeout(400)
    ok("+ compare button opens Symbol Search", page.evaluate("document.querySelector('#symSearchModal').classList.contains('open')"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)

    # --- 3. TF strip labels + active pill ---
    labels = page.evaluate("[...document.querySelectorAll('#tfTop .tf-btn')].map(b => b.textContent.trim())")
    ok("TF labels D/W/M", labels == ["1m","3m","5m","15m","30m","45m","1h","2h","3h","4h","D","W","M"], str(labels))
    page.click('#tfTop [data-tf="45m"]')
    page.wait_for_function("() => state.tf === '45m' && !document.querySelector('#loader').classList.contains('show')", timeout=60000)
    page.wait_for_timeout(500)
    act = page.evaluate("""(() => { const b = document.querySelector('#tfTop [data-tf="45m"]'); const cs = getComputedStyle(b); return {cls: b.classList.contains('active'), bg: cs.backgroundColor, col: cs.color}; })()""")
    ok("45m active pill (gray bg, white text)", act["cls"] and act["bg"] == "rgb(54, 60, 78)" and act["col"] == "rgb(255, 255, 255)", str(act))

    # --- 4. TF more menu 3M aggregation ---
    page.evaluate("pickSymbol('AAPL')")
    page.wait_for_function("() => state.symbol === 'AAPL' && state.candles.length > 50 && !document.querySelector('#loader').classList.contains('show')", timeout=60000)
    page.wait_for_timeout(700)
    page.click("#tfMoreBtn")
    page.wait_for_timeout(350)
    ok("TF more menu opens", page.evaluate("document.querySelector('#tfMoreMenu').classList.contains('open')"))
    page.click('#tfMoreMenu [data-tf="3M"]')
    page.wait_for_function("() => state.tf === '3M' && state.candles.length > 5 && !document.querySelector('#loader').classList.contains('show')", timeout=60000)
    page.wait_for_timeout(600)
    gap = page.evaluate("(() => { const c = state.candles; return c.length > 1 ? (c[c.length-1].time - c[c.length-2].time) : 0; })()")
    ok("3M aggregated (~quarterly gaps)", 60 * 86400 < gap < 130 * 86400, f"gap_days={gap/86400:.0f} bars={page.evaluate('state.candles.length')}")
    ok("3M menu item active + menu closed", page.evaluate("document.querySelector('#tfMoreMenu [data-tf=\"3M\"]').classList.contains('active')") and not page.evaluate("document.querySelector('#tfMoreMenu').classList.contains('open')"))
    page.click('#tfTop [data-tf="15m"]')
    page.wait_for_function("() => state.tf === '15m' && !document.querySelector('#loader').classList.contains('show')", timeout=60000)
    page.wait_for_timeout(500)

    # --- 5. chart type select ---
    page.select_option("#chartTypeSel", "ha")
    page.wait_for_timeout(500)
    ok("Heikin Ashi switch", page.evaluate("state.chartType") == "ha")
    page.select_option("#chartTypeSel", "candles")
    page.wait_for_timeout(400)
    ok("back to Candles", page.evaluate("state.chartType") == "candles")

    # --- 6. Indicators panel fixed (clipping regression) + ICT inside ---
    page.click("#indBtn")
    page.wait_for_timeout(400)
    ok("indicators panel open", page.evaluate("document.querySelector('#indPanel').classList.contains('open')"))
    hit = page.evaluate("""(() => { const chk = document.querySelector('#indPanel [data-ind="rsi"]'); const r = chk.getBoundingClientRect(); const el = document.elementFromPoint(r.x + r.width/2, r.y + r.height/2); return document.querySelector('#indPanel').contains(el); })()""")
    ok("panel rows clickable (no clip)", hit)
    page.click("#ictBtn")
    page.wait_for_timeout(300)
    ok("ICT toggle inside panel works", page.evaluate("settings.ict") == True and page.evaluate("document.querySelector('#ictBtn').classList.contains('active')"))
    page.click("#ictBtn")
    page.wait_for_timeout(250)
    ok("ICT off again", page.evaluate("settings.ict") == False)
    page.mouse.click(60, 24)
    page.wait_for_timeout(300)
    ok("panel closes on outside click", not page.evaluate("document.querySelector('#indPanel').classList.contains('open')"))

    # --- 7. Alert modal ---
    page.click("#alertBtn")
    page.wait_for_timeout(350)
    ok("Alert modal opens", page.evaluate("document.querySelector('#alertModal').classList.contains('open')"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)

    # --- 8. Replay menu + active state ---
    page.click("#replayBtn")
    page.wait_for_function("() => document.querySelector('#replayStartMenu').classList.contains('open')", timeout=6000)
    ok("Replay opens start menu (no direct enter)", page.evaluate("document.querySelector('#replayStartMenu').classList.contains('open')") and page.evaluate("replay.on") == False)
    menu_txt = page.evaluate("document.querySelector('#replayStartMenu').innerText")
    ok("start menu items", all(s in menu_txt for s in ["Bar", "Date", "First available", "Random"]), menu_txt.replace(chr(10), " | ")[:120])
    page.evaluate("[...document.querySelectorAll('#replayStartMenu *')].find(e => e.textContent.trim() === 'Bar')?.click()")
    page.wait_for_timeout(400)
    box = page.evaluate("(() => { const r = document.querySelector('#chart').getBoundingClientRect(); return {x:r.x, y:r.y, w:r.width, h:r.height}; })()")
    page.mouse.click(box["x"] + box["w"] * 0.62, box["y"] + box["h"] * 0.5)
    page.wait_for_timeout(600)
    ok("replay ON + button active", page.evaluate("replay.on") == True and page.evaluate("document.querySelector('#replayBtn').classList.contains('active')"))
    page.click("#replayBtn")
    page.wait_for_timeout(500)
    ok("replay OFF + active removed", page.evaluate("replay.on") == False and not page.evaluate("document.querySelector('#replayBtn').classList.contains('active')"))

    # --- 9. Layout dropdown: save/load/rename/create/delete ---
    saved_tf = page.evaluate("state.tf")
    page.click("#layoutBtn")
    page.wait_for_timeout(400)
    ok("layout menu opens", page.evaluate("document.querySelector('#layoutMenu').classList.contains('open')"))
    ok("current name Untitled initially", page.evaluate("document.querySelector('#layoutCurName').textContent.trim()") == "Untitled layout")
    page.fill("#lmNameInp", "My Layout 1")
    page.click("#lmSaveBtn")
    page.wait_for_timeout(400)
    ok("layout saved + name shown", page.evaluate("!!(JSON.parse(localStorage.getItem('tv_layouts') || '{}')['My Layout 1'])") and page.evaluate("document.querySelector('#layoutCurName').textContent.trim()") == "My Layout 1")
    ok("menu lists saved layout", page.evaluate("[...document.querySelectorAll('#lmList .lm-load')].some(b => b.textContent === 'My Layout 1')"))
    page.click('#tfTop [data-tf="4h"]')
    page.wait_for_function("() => state.tf === '4h' && !document.querySelector('#loader').classList.contains('show')", timeout=60000)
    page.wait_for_timeout(500)
    page.evaluate("closeLayoutMenu()")
    page.click("#layoutBtn")  # reopen deterministically
    page.wait_for_function("() => document.querySelector('#layoutMenu').classList.contains('open')", timeout=6000)
    page.wait_for_timeout(300)
    page.click("#lmList .lm-load")
    page.wait_for_function(f"() => state.tf === '{saved_tf}' && !document.querySelector('#loader').classList.contains('show')", timeout=60000)
    page.wait_for_timeout(600)
    ok("layout load restores TF", page.evaluate("state.tf") == saved_tf)
    # rename
    page.click("#layoutBtn"); page.wait_for_timeout(300)
    page.click("#lmList .lm-ren"); page.wait_for_timeout(250)
    ok("rename fills input + button rename", page.evaluate("document.querySelector('#lmNameInp').value") == "My Layout 1" and page.evaluate("document.querySelector('#lmSaveBtn').textContent.trim()") == "Rename")
    page.fill("#lmNameInp", "Renamed Layout")
    page.click("#lmSaveBtn"); page.wait_for_timeout(350)
    layouts_now = page.evaluate("Object.keys(JSON.parse(localStorage.getItem('tv_layouts') || '{}'))")
    ok("rename works", "Renamed Layout" in layouts_now and "My Layout 1" not in layouts_now, str(layouts_now))
    ok("current name follows rename", page.evaluate("document.querySelector('#layoutCurName').textContent.trim()") == "Renamed Layout")
    # create new
    page.click("#lmNewBtn"); page.wait_for_timeout(300)
    ok("create new resets to Untitled", page.evaluate("document.querySelector('#layoutCurName').textContent.trim()") == "Untitled layout" and page.evaluate("document.querySelector('#lmNameInp').value") == "")
    # delete
    page.click("#lmList .lm-del"); page.wait_for_timeout(350)
    layouts_now = page.evaluate("Object.keys(JSON.parse(localStorage.getItem('tv_layouts') || '{}'))")
    ok("delete works", layouts_now == [], str(layouts_now))
    page.mouse.click(60, 24); page.wait_for_timeout(250)
    ok("layout menu closes outside", not page.evaluate("document.querySelector('#layoutMenu').classList.contains('open')"))

    # --- 10. gear regression + camera menu text + trade + fullscreen btn ---
    page.click("#settingsBtn")
    page.wait_for_timeout(350)
    ok("gear opens Chart Settings (regression)", page.evaluate("document.querySelector('#settingsModal').classList.contains('open')"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    page.click("#shotBtn")
    page.wait_for_timeout(350)
    shot_items = page.evaluate("[...document.querySelectorAll('#shotMenu .ctx-item')].map(i => i.textContent.trim())")
    ok("camera menu Download PNG", shot_items == ["Download PNG", "Copy image to clipboard"], str(shot_items))
    page.keyboard.press("Escape"); page.wait_for_timeout(250)
    page.click("#fsBtn")
    try:
        page.wait_for_function("() => !!document.fullscreenElement", timeout=8000)
        fs = True
    except Exception:
        fs = False
    ok("fullscreen btn works", fs)
    if fs:
        page.evaluate("document.exitFullscreen()")
        page.wait_for_function("() => !document.fullscreenElement", timeout=8000)
        page.wait_for_timeout(400)
    page.screenshot(path="/tmp/topbar_clip.png", clip={"x": 0, "y": 0, "width": 1400, "height": 56})
    page.screenshot(path="/tmp/topbar_full.png")
    page.click("#tradeBtn")
    page.wait_for_timeout(600)
    ok("Trade opens paper panel", page.evaluate("document.querySelector('#btPanel').classList.contains('open')") and page.evaluate("document.querySelector('[data-bttab=\"paper\"]').classList.contains('active')"))

    ok("no JS page errors", len(errs) == 0, "; ".join(errs[:3]))
    b.close()

fails = [r for r in results if not r[1]]
print(f"\n=== {len(results) - len(fails)}/{len(results)} PASS ===")
if fails:
    print("FAILED:", [f[0] for f in fails])
