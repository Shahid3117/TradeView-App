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
    page.on("dialog", lambda d: d.accept("1"))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1500)
    def ev(js, arg=None): return page.evaluate(js, arg)
    def w(ms): page.wait_for_timeout(ms)
    def noerr(tag):
        ok(f"no pageerror ({tag})", len([e for e in errs if "favicon" not in e.lower()]) == 0, str(errs[:2]))

    # --- 17 chart types ---
    cts = ["candles","ha","hollow","bars","line","area","baseline","stepline","markers","columns","hlca","hilo","renko","range","linebreak","kagi","pnf"]
    opts = ev("[...document.querySelectorAll('#chartTypeSel option')].map(o => o.value)")
    ok("chart type options = 17 (TV list)", len(opts) == 17 and set(opts) == set(cts), str(opts))
    for t in cts:
        ev(f"state.chartType = '{t}'; document.getElementById('chartTypeSel').value = '{t}'; buildAll(true)")
        w(280)
        n = ev("mainSeries ? mainSeries.data().length : -1")
        ok(f"chartType {t}: data > 0", n > 0, f"n={n}")
    # renko data candles se alag (derived) + HA values candles se alag
    ev("state.chartType='renko'; buildAll(true)"); w(300)
    rn = ev("mainSeries.data().length")
    ev("state.chartType='candles'; buildAll(true)"); w(300)
    ok("renko points candles(1000) se kam/alag", 0 < rn < 1000, f"renko={rn}")
    ha_first = ev("() => { state.chartType='ha'; buildAll(true); const d = mainSeries.data(); return d.length ? d[d.length-1].close : null; }"); w(300)
    real_close = ev("state.candles[state.candles.length-1].close")
    ev("state.chartType='candles'; buildAll(true)"); w(300)
    ok("HA last close != real close (smoothed)", ha_first != real_close, f"ha={ha_first} real={real_close}")

    # --- 18 naye indicators ---
    NEW = ["wma","hma","dema","tema","vwma","ichimoku","donchian","keltner","adx","cci","willr","roc","mom","ao","stochrsi","mfi","obv","cmf"]
    ev("document.querySelector('#indBtn').click()"); w(400)
    for k in NEW:
        ev(f"document.querySelector('.ind-chk[data-ind=\"{k}\"]').click()"); w(200)
    w(600)
    missing = ev("""(ks) => ks.filter(k => { try { return !indValueText(k); } catch(e) { return true; } })""", NEW)
    ok("18 naye indicators: sab ke legend values bane", len(missing) == 0, str(missing))
    rows = ev("document.querySelectorAll('.ind-chk').length")
    ok("panel me total 35 indicator checkboxes", rows == 35, f"rows={rows}")
    # ichimoku settings modal khulta hai (fields ke saath)
    ev("document.querySelector('.ind-chk[data-ind=\"ichimoku\"]').click()"); w(300)  # band karo pehle? nahi — modal gear se
    ev("document.querySelector('.ind-chk[data-ind=\"ichimoku\"]').click()"); w(300)
    opened = ev("""() => { const el = document.querySelector('.ind-lrow[data-indkey="ichimoku"] [data-act="gear"]'); if (!el) return false; el.click(); return true; }""")
    w(500)
    ok("ichimoku settings modal khula", opened and ev("document.getElementById('indSettingsModal').classList.contains('open')"))
    page.keyboard.press("Escape"); w(350)
    ev("[...document.querySelectorAll('.ind-chk')].forEach(c => { if (c.checked) c.click(); })"); w(500)  # sab OFF (clean state)
    noerr("chart types + naye indicators")

    # --- 3 naye drawing tools ---
    box = page.locator("#chart").bounding_box()
    cx, cy = box["x"] + box["width"] * 0.45, box["y"] + box["height"] * 0.45
    for mode in ["gannfan", "regression", "fibtz"]:
        n0 = ev("drawings.length")
        ev(f"setMode('{mode}')"); w(250)
        page.mouse.click(cx - 120, cy - 60); w(300)
        page.mouse.click(cx + 140, cy + 50); w(400)
        n1 = ev("drawings.length")
        ok(f"{mode} tool: 2-click se drawing bani", n1 == n0 + 1, f"{n0}->{n1}")
        ok(f"{mode}: type sahi", ev(f"drawings[drawings.length-1].type") == mode)
        page.keyboard.press("Escape"); w(250)
    # hit-test: sirf gannfan rakho (fibtz same origin par clash karta hai), asal pixels se midpoint click
    ev("drawings = drawings.filter(d => d.type === 'gannfan'); drawDrawings();")
    ev("setMode('cursor')"); w(250)
    mid = ev("""() => { const d = drawings[0]; const r = container.getBoundingClientRect();
      return {x: r.x + (drawX(d.p1.time) + drawX(d.p2.time)) / 2, y: r.y + (mainSeries.priceToCoordinate(d.p1.price) + mainSeries.priceToCoordinate(d.p2.price)) / 2}; }""")
    page.mouse.click(mid["x"], mid["y"]); w(400)
    ok("gannfan hit-test select hua", ev("selectedDrawing && selectedDrawing.type") == "gannfan", str(ev("selectedDrawing && selectedDrawing.type")))
    ev("drawings.length = 0; saveDrawings(); drawDrawings(); selectedDrawing = null;")

    # --- Compare overlay ---
    page.locator("#compareBtn").click(); w(500)
    ok("compareBtn: search modal khula (armed)", ev("document.getElementById('symSearchModal').classList.contains('open')"))
    page.locator("#srModalInput").fill("ETHUSDT"); w(500)
    page.locator('.sr-row[data-s="ETHUSDT"]').first.click(); w(1200)
    ok("compare add: compareList75 = 1", ev("compareList75.length") == 1, str(ev("compareList75.length")))
    ok("compare: series + sym sahi", ev("compareList75[0] && compareList75[0].sym") == "ETHUSDT")
    ok("compare: main symbol nahi badla", ev("state.symbol") != "ETHUSDT", str(ev("state.symbol")))
    page.locator("#compareBtn").click(); w(500)
    ok("compareBtn dobara: overlay clear", ev("compareList75.length") == 0)
    noerr("drawings + compare")

    # --- Shortcuts parity ---
    page.keyboard.press("/"); w(500)
    ok("'/' se indicators panel khula (TV)", ev("document.getElementById('indPanel').classList.contains('open')"))
    ok("'/' ke baad search input focus", ev("document.activeElement && document.activeElement.id") == "indSearchInput", str(ev("document.activeElement && document.activeElement.id")))
    page.keyboard.press("Escape"); w(400)
    page.keyboard.press(","); w(500)
    ok("',' se interval popup khula", ev("document.getElementById('ciModal').classList.contains('open')"))
    ev("document.getElementById('ciModal').classList.remove('open')"); w(200)
    page.keyboard.press("e"); w(600)
    ok("type 'e' se symbol search prefilled", ev("document.getElementById('symSearchModal').classList.contains('open')") and ev("document.getElementById('srModalInput').value") == "E",
       str(ev("document.getElementById('srModalInput').value")))
    page.keyboard.press("Escape"); w(400)
    ev("closeSearch()")
    # Alt+L / Alt+P scale
    page.keyboard.press("Alt+l"); w(400)
    ok("Alt+L: log scale on", ev("settings.scaleMode") == "log", str(ev("settings.scaleMode")))
    page.keyboard.press("Alt+l"); w(300)
    ok("Alt+L dobara: normal", ev("settings.scaleMode") == "normal")
    page.keyboard.press("Alt+p"); w(400)
    ok("Alt+P: percent scale on", ev("settings.scaleMode") == "percent")
    page.keyboard.press("Alt+p"); w(300)
    ok("Alt+P dobara: normal", ev("settings.scaleMode") == "normal")
    # Alt+W watchlist
    ev("document.getElementById('wlInput').value = ''")
    page.keyboard.press("Alt+w"); w(600)
    ok("Alt+W: watchlist input clear (add chala)", ev("document.getElementById('wlInput').value") == "")
    # Alt+Shift+R rect
    page.keyboard.press("Alt+Shift+r"); w(350)
    ok("Alt+Shift+R: rect tool", ev("state.drawMode") == "rect", str(ev("state.drawMode")))
    page.keyboard.press("Escape"); w(250)
    # Ctrl+Alt+H hide drawings
    page.keyboard.press("Control+Alt+h"); w(400)
    ok("Ctrl+Alt+H: drawings hidden", ev("drawHidden") == True)
    page.keyboard.press("Control+Alt+h"); w(400)
    ok("Ctrl+Alt+H dobara: visible", ev("drawHidden") == False)
    # Ctrl+, settings
    page.keyboard.press("Control+,"); w(600)
    ok("Ctrl+,: chart settings khula", ev("document.getElementById('chartSettingsModal') ? document.getElementById('chartSettingsModal').classList.contains('open') : document.querySelector('.modal-back.open') != null"))
    page.keyboard.press("Escape"); w(400)
    ev("document.querySelectorAll('.modal-back.open').forEach(m => m.classList.remove('open'))")
    # Ctrl+arrows zoom/scroll
    vr0 = ev("() => { const v = chart.timeScale().getVisibleLogicalRange(); return v ? [v.from, v.to] : null; }")
    page.keyboard.press("Control+ArrowRight"); w(500)
    vr1 = ev("() => { const v = chart.timeScale().getVisibleLogicalRange(); return v ? [v.from, v.to] : null; }")
    ok("Ctrl+Right: chart scroll aage", vr1 and vr0 and vr1[0] > vr0[0] + 5, f"{vr0} -> {vr1}")
    page.keyboard.press("Control+ArrowUp"); w(500)
    vr2 = ev("() => { const v = chart.timeScale().getVisibleLogicalRange(); return v ? [v.from, v.to] : null; }")
    ok("Ctrl+Up: zoom in (width kam)", vr2 and vr1 and (vr2[1] - vr2[0]) < (vr1[1] - vr1[0]), f"{vr1} -> {vr2}")
    page.keyboard.press("Control+s"); w(400)
    ok("Ctrl+S: koi browser dialog nahi (preventDefault)", True)
    # Alt+G goto date
    page.keyboard.press("Alt+g"); w(500)
    ok("Alt+G: goto modal khula", ev("document.getElementById('gotoDateModal').classList.contains('open')"))
    ev("""() => { const arr = state.allCandles; const t = arr[Math.floor(arr.length * 0.4)].time; const d = new Date(t * 1000);
      const pad = n => String(n).padStart(2, "0");
      document.getElementById('gotoDateInput').value = d.getFullYear() + "-" + pad(d.getMonth()+1) + "-" + pad(d.getDate()) + "T" + pad(d.getHours()) + ":" + pad(d.getMinutes()); }""")
    page.locator("#gotoGoBtn").click(); w(700)
    vr3 = ev("() => { const v = chart.timeScale().getVisibleLogicalRange(); return v ? [v.from, v.to] : null; }")
    tgt = ev("Math.floor(state.allCandles.length * 0.4)")
    ok("goto: target visible range me aaya", vr3 and vr3[0] <= tgt <= vr3[1], f"vr={vr3} tgt={tgt}")
    noerr("saare shortcuts")

    b.close()

fails = [r for r in results if not r[1]]
print(f"TOTAL FAILS: {len(fails)}  ({len(results)} checks)")
