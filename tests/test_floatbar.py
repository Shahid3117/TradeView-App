from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900})
    page_errors = []
    page.on("pageerror", lambda e: page_errors.append(str(e)))
    page.goto("http://127.0.0.1:8000/", wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(700)

    box = page.evaluate("(() => { const r = document.querySelector('#chart').getBoundingClientRect(); return {x:r.x, y:r.y, w:r.width, h:r.height}; })()")
    def click(fx, fy, wait=160):
        page.mouse.click(box["x"] + box["w"] * fx, box["y"] + box["h"] * fy)
        page.wait_for_timeout(wait)
    def px_of(expr):
        # expr evaluates to a drawing point {time, price} inside page; returns client coords
        return page.evaluate("""(src) => {
          const p = eval(src);
          const r = document.querySelector('#chart').getBoundingClientRect();
          return {x: r.x + drawX(p.time), y: r.y + mainSeries.priceToCoordinate(p.price)};
        }""", expr)

    ok("floatbar hidden initially", not page.evaluate("document.querySelector('#floatBar').classList.contains('open')"))

    # --- create trendline -> floatbar opens ---
    page.evaluate("setMode('trend')")
    click(0.35, 0.60); click(0.55, 0.40)
    page.wait_for_timeout(300)
    ok("trendline created + selected", page.evaluate("drawings[drawings.length-1].type") == "trend" and page.evaluate("selectedDrawing && selectedDrawing.type") == "trend")
    ok("floatbar open after creation", page.evaluate("document.querySelector('#floatBar').classList.contains('open')"))
    ok("8 swatches built", page.evaluate("document.querySelectorAll('#fbSwatches .fb-sw').length") == 8)
    ok("fill controls hidden for trendline", page.evaluate("document.querySelector('#fbFillBtn').style.display") == "none" and page.evaluate("document.querySelector('#fbOpacityWrap').style.display") == "none")
    bb = page.evaluate("(() => { const r = document.querySelector('#floatBar').getBoundingClientRect(); const c = document.querySelector('#chart').getBoundingClientRect(); return {cx: r.x + r.width/2, ccx: c.x + c.width/2, top: r.y - c.y}; })()")
    ok("floatbar default near top-center", abs(bb["cx"] - bb["ccx"]) < 80 and bb["top"] < 80, str(bb))

    # --- width / style / swatch / custom color ---
    page.select_option("#fbWidthSel", "3")
    page.wait_for_timeout(200)
    ok("width 3 applied + saved", page.evaluate("selectedDrawing.width") == 3 and page.evaluate("JSON.parse(localStorage.getItem('tv_drawings_' + state.symbol))[0].width") == 3)
    page.select_option("#fbStyleSel", "dashed")
    page.wait_for_timeout(200)
    ok("style dashed applied", page.evaluate("selectedDrawing.style") == "dashed")
    page.click('#fbSwatches .fb-sw[data-c="#ef5350"]')
    page.wait_for_timeout(200)
    ok("swatch red applied + sel ring", page.evaluate("selectedDrawing.color") == "#ef5350" and page.evaluate("document.querySelector('#fbSwatches .fb-sw[data-c=\"#ef5350\"]').classList.contains('sel')"))
    page.evaluate("""() => { const el = document.querySelector('#fbColorInput'); el.value = '#00c853'; el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); }""")
    page.wait_for_timeout(200)
    ok("custom line color applied", page.evaluate("selectedDrawing.color") == "#00c853")

    # --- rectangle: fill color + opacity + settings text ---
    page.evaluate("setMode('rect')")
    click(0.60, 0.48); click(0.72, 0.66)
    page.wait_for_timeout(300)
    ok("rect created + selected", page.evaluate("selectedDrawing && selectedDrawing.type") == "rect")
    ok("fill controls visible for rect", page.evaluate("document.querySelector('#fbFillBtn').style.display") != "none" and page.evaluate("document.querySelector('#fbOpacityWrap').style.display") == "flex")
    page.evaluate("""() => { const el = document.querySelector('#fbOpacity'); el.value = '40'; el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); }""")
    page.wait_for_timeout(200)
    ok("opacity 40% applied", abs(page.evaluate("selectedDrawing.fillOpacity") - 0.4) < 0.001 and page.evaluate("document.querySelector('#fbOpacityVal').textContent") == "40%")
    page.evaluate("""() => { const el = document.querySelector('#fbFillInput'); el.value = '#ff9800'; el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); }""")
    page.wait_for_timeout(200)
    ok("fill color applied", page.evaluate("selectedDrawing.fillColor") == "#ff9800")
    page.click("#fbSettingsBtn")
    page.wait_for_timeout(350)
    ok("settings modal opens", page.evaluate("document.querySelector('#drawSettingsModal').classList.contains('open')"))
    ok("text row visible for rect", page.evaluate("document.querySelector('#dpTextRow').style.display") != "none")
    page.fill("#dpTextInput", "1H OB")
    page.wait_for_timeout(250)
    ok("rect text set via settings", page.evaluate("selectedDrawing.text") == "1H OB")
    page.screenshot(path="/tmp/floatbar_settings.png")
    page.click("#dsDone")
    page.wait_for_timeout(300)
    ok("Done closes modal, still selected", not page.evaluate("document.querySelector('#drawSettingsModal').classList.contains('open')") and page.evaluate("!!selectedDrawing") and page.evaluate("document.querySelector('#floatBar').classList.contains('open')"))

    # --- fib: settings levels + per-drawing lock + drag blocked ---
    page.evaluate("setMode('fib')")
    click(0.40, 0.62); click(0.52, 0.46)
    page.wait_for_timeout(300)
    page.click("#fbSettingsBtn")
    page.wait_for_timeout(300)
    ok("fib levels row visible in settings", page.evaluate("document.querySelector('#dpLevelsRow').style.display") != "none")
    page.select_option("#dpFibPreset", "ict")
    page.wait_for_timeout(200)
    ok("ICT preset applied", page.evaluate("JSON.stringify(selectedDrawing.levels)") == "[0,0.5,0.618,0.786,1]")
    page.click("#dpClose")  # x = close modal only
    page.wait_for_timeout(300)
    ok("panel X closes modal but keeps selection", not page.evaluate("document.querySelector('#drawSettingsModal').classList.contains('open')") and page.evaluate("!!selectedDrawing"))

    page.click("#fbLockBtn")
    page.wait_for_timeout(250)
    ok("per-drawing lock ON", page.evaluate("selectedDrawing.locked") == True and page.evaluate("document.querySelector('#fbLockBtn').classList.contains('active')"))
    p1_before = page.evaluate("JSON.stringify(selectedDrawing.p1)")
    pt = px_of("drawingPoints(selectedDrawing)[0]")
    page.mouse.move(pt["x"], pt["y"])
    page.mouse.down()
    page.mouse.move(pt["x"] + 90, pt["y"] + 60)
    page.wait_for_timeout(200)
    page.mouse.up()
    page.wait_for_timeout(250)
    ok("locked drawing does NOT move on drag", page.evaluate("JSON.stringify(selectedDrawing.p1)") == p1_before)
    # unlock
    page.click("#fbLockBtn")
    page.wait_for_timeout(200)
    ok("unlock works", page.evaluate("selectedDrawing.locked") == False)

    # --- duplicate ---
    n_before = page.evaluate("drawings.length")
    t_before = page.evaluate("selectedDrawing.p1.time")
    page.click("#fbDupBtn")
    page.wait_for_timeout(300)
    ok("duplicate created + selected", page.evaluate("drawings.length") == n_before + 1 and page.evaluate("selectedDrawing.type") == "fib")
    ok("duplicate offset from original", page.evaluate("selectedDrawing.p1.time") != t_before)

    # --- grip drag moves floatbar + persists position ---
    before_box = page.evaluate("(() => { const r = document.querySelector('#floatBar').getBoundingClientRect(); return {x: r.x, y: r.y}; })()")
    grip = page.evaluate("(() => { const r = document.querySelector('#fbGrip').getBoundingClientRect(); return {x: r.x + r.width/2, y: r.y + r.height/2}; })()")
    page.mouse.move(grip["x"], grip["y"])
    page.mouse.down()
    page.mouse.move(grip["x"] + 130, grip["y"] + 95)
    page.wait_for_timeout(150)
    page.mouse.up()
    page.wait_for_timeout(300)
    after_box = page.evaluate("(() => { const r = document.querySelector('#floatBar').getBoundingClientRect(); return {x: r.x, y: r.y}; })()")
    moved = abs(after_box["x"] - before_box["x"]) + abs(after_box["y"] - before_box["y"])
    ok("grip drag moves floatbar", moved > 100, f"moved={moved:.0f}px")
    ok("position persisted", page.evaluate("!!localStorage.getItem('tv_floatpos')"))

    # --- TF switch persistence (trendline width/style/color + timestamps) ---
    trend_before = page.evaluate("JSON.stringify(drawings.find(d => d.type === 'trend'))")
    page.evaluate("loadSymbol(state.symbol, '1h')")
    page.wait_for_function("() => state.tf === '1h' && state.candles && state.candles.length > 50 && drawings.some(d => d.type === 'trend')", timeout=30000)
    page.wait_for_timeout(600)
    trend_after = page.evaluate("JSON.stringify(drawings.find(d => d.type === 'trend'))")
    ok("drawing persists across TF switch (width/style/color/time unchanged)", trend_before == trend_after, trend_after[:110])

    # --- re-select trendline -> floatbar syncs width 3 (points 1h view ke bahar ho sakte hain, isliye evaluate-select) ---
    page.evaluate("selectedDrawing = drawings.find(d => d.type === 'trend'); showDrawProps();")
    page.wait_for_timeout(300)
    ok("re-select trendline reopens floatbar synced (width=3)", page.evaluate("selectedDrawing && selectedDrawing.type") == "trend" and page.evaluate("document.querySelector('#fbWidthSel').value") == "3" and page.evaluate("document.querySelector('#floatBar').classList.contains('open')"))

    # --- Escape deselects + hides ---
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    ok("Escape deselects + hides floatbar", page.evaluate("selectedDrawing") is None and not page.evaluate("document.querySelector('#floatBar').classList.contains('open')"))

    # --- delete via floatbar trash ---
    page.evaluate("selectedDrawing = drawings.find(d => d.type === 'trend'); showDrawProps();")
    page.wait_for_timeout(250)
    n_before = page.evaluate("drawings.length")
    page.screenshot(path="/tmp/floatbar_main.png")
    page.click("#fbDelBtn")
    page.wait_for_timeout(300)
    ok("trash deletes drawing + hides bar", page.evaluate("drawings.length") == n_before - 1 and not page.evaluate("document.querySelector('#floatBar').classList.contains('open')"))

    ok("no JS page errors", len(page_errors) == 0, "; ".join(page_errors[:3]))
    b.close()

fails = [r for r in results if not r[1]]
print(f"\n=== {len(results) - len(fails)}/{len(results)} PASS ===")
if fails:
    print("FAILED:", [f[0] for f in fails])
