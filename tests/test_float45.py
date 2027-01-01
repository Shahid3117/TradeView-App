from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8000/"
fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra else ""), flush=True)
    if not cond: fails.append(name)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1400, "height": 850})
    page_errors = []
    pg.on("pageerror", lambda e: page_errors.append(str(e)) if "WebSocket" not in str(e) and "favicon" not in str(e) else None)
    pg.goto(URL)
    pg.wait_for_function("state.candles.length > 100 && !document.querySelector('#loader').classList.contains('show')", timeout=90000)
    pg.wait_for_timeout(1200)

    def click_at_time_price(t, pr):
        xy = pg.evaluate("""([t, pr]) => { const r = container.getBoundingClientRect();
          return [r.left + drawX(t), r.top + mainSeries.priceToCoordinate(pr)]; }""", [t, pr])
        pg.mouse.click(xy[0], xy[1]); pg.wait_for_timeout(300)

    cs = pg.evaluate("[state.candles[state.candles.length-80].time, state.candles[state.candles.length-80].close, state.candles[state.candles.length-55].time, state.candles[state.candles.length-55].close]")
    pg.evaluate("setMode('rect')")
    click_at_time_price(cs[0], cs[1])
    click_at_time_price(cs[2], cs[3] * 1.01)
    pg.wait_for_timeout(500)
    check("rect created+selected", pg.evaluate("drawings.length === 1 && selectedDrawing === drawings[0] && document.querySelector('#floatBar').classList.contains('open')"))

    # 1) Dark pill styling
    st = pg.evaluate("""() => { const cs2 = getComputedStyle(document.querySelector('#floatBar'));
      return {bg: cs2.backgroundColor, br: cs2.borderRadius}; }""")
    check("dark pill #141518 + 12px radius", st["bg"] == "rgb(20, 21, 24)" and st["br"] == "12px", str(st))

    # 2) Width dropdown 1-4px + checkmark
    pg.click("#fbWidthBtn"); pg.wait_for_timeout(400)
    rows = pg.evaluate("""() => { const p = document.querySelector('#fbPop');
      return {open: p.classList.contains('open'),
              items: [...p.querySelectorAll('[data-fbw]')].map(r => r.dataset.fbw + (r.querySelector('.ck') ? '✓' : ''))}; }""")
    print("WIDTHPOP", rows, flush=True)
    check("width popover 1-4px with 2px checked", rows["open"] and rows["items"] == ["1", "2✓", "3", "4"], str(rows))
    pg.screenshot(path="/tmp/fb_width.png", clip={"x": 0, "y": 0, "width": 900, "height": 420})
    pg.click('[data-fbw="3"]'); pg.wait_for_timeout(400)
    w = pg.evaluate("""() => ({w: selectedDrawing.width, lab: document.querySelector('#fbWidthLab').textContent,
      open: document.querySelector('#fbPop').classList.contains('open')})""")
    check("width 3px applied + label sync + pop closed", w["w"] == 3 and w["lab"] == "3px" and not w["open"], str(w))

    # 3) Line style popover
    pg.click("#fbStyleBtn"); pg.wait_for_timeout(400)
    rows = pg.evaluate("""() => [...document.querySelectorAll('#fbPop [data-fbs]')].map(r => r.dataset.fbs)""")
    check("style popover solid/dashed/dotted", rows == ["solid", "dashed", "dotted"], str(rows))
    pg.click('[data-fbs="dotted"]'); pg.wait_for_timeout(400)
    s = pg.evaluate("""() => ({style: selectedDrawing.style, prev: document.querySelector('#fbStylePrev').className})""")
    check("dotted applied + preview sync", s["style"] == "dotted" and "dotted" in s["prev"], str(s))

    # 4) Line color popover: grid + apply + underline + undo/redo
    colBefore = pg.evaluate("selectedDrawing.color || defColorOf(selectedDrawing)")
    pg.click("#fbLineColorBtn"); pg.wait_for_timeout(400)
    grid = pg.evaluate("""() => ({sw: document.querySelectorAll('#fbPop .fbpop-sw').length,
      custom: !!document.querySelector('#fbPopCustom'), op: !!document.querySelector('#fbPopOpacity')})""")
    check("color popover: 11 swatches + custom + opacity", grid["sw"] == 11 and grid["custom"] and grid["op"], str(grid))
    pg.screenshot(path="/tmp/fb_color.png", clip={"x": 0, "y": 0, "width": 1000, "height": 460})
    pg.click('[data-fbcolor="#ab47bc"]'); pg.wait_for_timeout(400)
    c1 = pg.evaluate("""() => ({color: selectedDrawing.color,
      under: getComputedStyle(document.querySelector('#fbLineUnder')).backgroundColor})""")
    check("purple applied + underline sync", c1["color"] == "#ab47bc" and c1["under"] == "rgb(171, 71, 188)", str(c1))
    pg.keyboard.press("Control+z"); pg.wait_for_timeout(400)
    pg.evaluate("selectedDrawing = drawings.find(d => d.type === 'rect'); showDrawProps();")
    pg.wait_for_timeout(200)
    c2 = pg.evaluate("selectedDrawing.color || defColorOf(selectedDrawing)")
    pg.keyboard.press("Control+y"); pg.wait_for_timeout(400)
    pg.evaluate("selectedDrawing = drawings.find(d => d.type === 'rect'); showDrawProps();")
    pg.wait_for_timeout(200)
    c3 = pg.evaluate("selectedDrawing.color || defColorOf(selectedDrawing)")
    check("Ctrl+Z/Y around color change", c2 == colBefore and c3 == "#ab47bc", f"before={colBefore} undo={c2} redo={c3}")

    # 5) Line opacity slider -> lineOpacity persisted; reset deletes field
    pg.click("#fbLineColorBtn"); pg.wait_for_timeout(400)
    pg.evaluate("""() => { const o = document.querySelector('#fbPopOpacity');
      o.value = '50'; o.dispatchEvent(new Event('input', {bubbles: true})); o.dispatchEvent(new Event('change', {bubbles: true})); }""")
    pg.wait_for_timeout(400)
    lo = pg.evaluate("""() => { const sym = state.symbol;
      const saved = JSON.parse(localStorage.getItem('tv_drawings_' + sym) || '[]');
      const d = saved.find(x => x.type === 'rect');
      return {mem: selectedDrawing.lineOpacity, saved: d ? d.lineOpacity : null}; }""")
    check("lineOpacity 0.5 live + persisted", lo["mem"] == 0.5 and lo["saved"] == 0.5, str(lo))
    pg.evaluate("""() => { const o = document.querySelector('#fbPopOpacity');
      o.value = '100'; o.dispatchEvent(new Event('input', {bubbles: true})); o.dispatchEvent(new Event('change', {bubbles: true})); }""")
    pg.wait_for_timeout(300)
    check("opacity 100 removes field", pg.evaluate("selectedDrawing.lineOpacity === undefined"))
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    check("Escape closes popover", not pg.evaluate("document.querySelector('#fbPop').classList.contains('open')"))

    # 6) Fill color + opacity (rect)
    pg.evaluate("selectedDrawing = drawings.find(d => d.type === 'rect'); showDrawProps();")
    pg.wait_for_timeout(350)
    pg.click("#fbFillColorBtn"); pg.wait_for_timeout(400)
    pg.screenshot(path="/tmp/fb_fill.png", clip={"x": 0, "y": 0, "width": 1000, "height": 460})
    pg.click('[data-fbcolor="#009688"]'); pg.wait_for_timeout(300)
    pg.evaluate("""() => { const o = document.querySelector('#fbPopOpacity');
      o.value = '40'; o.dispatchEvent(new Event('input', {bubbles: true})); o.dispatchEvent(new Event('change', {bubbles: true})); }""")
    pg.wait_for_timeout(300)
    f = pg.evaluate("({fc: selectedDrawing.fillColor, fo: selectedDrawing.fillOpacity})")
    check("fill teal + fillOpacity 0.28", f["fc"] == "#009688" and abs(f["fo"] - 0.28) < 1e-9, str(f))
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)

    # 7) Text color button
    pg.evaluate("selectedDrawing = drawings.find(d => d.type === 'rect'); selectedDrawing.text = '1H OB'; drawDrawings(); syncFloatBar();")
    pg.wait_for_timeout(300)
    vis = pg.evaluate("getComputedStyle(document.querySelector('#fbTextColorBtn')).display")
    check("text button visible for rect", vis != "none", vis)
    pg.click("#fbTextColorBtn"); pg.wait_for_timeout(350)
    pg.click('[data-fbcolor="#ef5350"]'); pg.wait_for_timeout(350)
    check("text color applies to drawing color", pg.evaluate("selectedDrawing.color") == "#ef5350")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(250)

    # 8) Template save + apply
    pg.evaluate("selectedDrawing = drawings.find(d => d.type === 'rect'); showDrawProps();")
    pg.wait_for_timeout(300)
    pg.click("#fbTemplateBtn"); pg.wait_for_timeout(400)
    pg.fill("#fbTplName", "MyStyle")
    pg.click("#fbTplSave"); pg.wait_for_timeout(400)
    tpl = pg.evaluate("JSON.parse(localStorage.getItem('tv_draw_templates') || '[]')")
    check("template saved to localStorage", len(tpl) == 1 and tpl[0]["name"] == "MyStyle" and tpl[0]["props"]["color"] == "#ef5350", str(tpl))
    pg.screenshot(path="/tmp/fb_template.png", clip={"x": 0, "y": 0, "width": 1000, "height": 500})
    pg.evaluate("selectedDrawing.color = '#ffffff'; drawDrawings();")
    pg.wait_for_timeout(200)
    pg.click('[data-fbtpl="0"]'); pg.wait_for_timeout(400)
    check("template apply restores color", pg.evaluate("selectedDrawing.color") == "#ef5350")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(250)

    # 9) Alert button adds real alert at rect p1 price
    pg.evaluate("selectedDrawing = drawings.find(d => d.type === 'rect'); showDrawProps();")
    pg.wait_for_timeout(300)
    a = pg.evaluate("""() => ({n: alerts.length, p1: selectedDrawing.p1.price, sym: state.symbol})""")
    pg.click("#fbAlertBtn"); pg.wait_for_timeout(400)
    a2 = pg.evaluate("alerts[alerts.length - 1]")
    check("alert added at drawing price", a2 and a2["price"] == a["p1"] and a2["symbol"] == a["sym"], f"{a} -> {a2}")

    # 10) Lock toggle still works
    pg.click("#fbLockBtn"); pg.wait_for_timeout(300)
    l1 = pg.evaluate("selectedDrawing.locked")
    pg.click("#fbLockBtn"); pg.wait_for_timeout(300)
    l2 = pg.evaluate("selectedDrawing.locked")
    check("lock toggle", l1 == True and l2 == False, f"{l1}/{l2}")

    # 11) More menu: front/back/clone/hide-labels
    cs2 = pg.evaluate("[state.candles[state.candles.length-40].time, state.candles[state.candles.length-40].close, state.candles[state.candles.length-25].time, state.candles[state.candles.length-25].close]")
    pg.evaluate("setMode('trend')")
    click_at_time_price(cs2[0], cs2[1]); click_at_time_price(cs2[2], cs2[3])
    pg.wait_for_timeout(400)
    pg.evaluate("selectedDrawing = drawings.find(d => d.type === 'rect'); showDrawProps(); drawDrawings();")
    pg.wait_for_timeout(300)
    idx0 = pg.evaluate("drawings.indexOf(selectedDrawing)")
    pg.click("#fbMoreBtn"); pg.wait_for_timeout(400)
    items = pg.evaluate("""() => [...document.querySelectorAll('#fbPop [data-fbmore]')].map(r => r.dataset.fbmore)""")
    check("more menu items clone/front/back/labels", items == ["clone", "front", "back", "labels"], str(items))
    pg.click('[data-fbmore="front"]'); pg.wait_for_timeout(400)
    idxF = pg.evaluate("drawings.indexOf(drawings.find(d => d.type === 'rect'))")
    check("bring to front", idxF == pg.evaluate("drawings.length - 1"), f"idx={idxF}")
    pg.click("#fbMoreBtn"); pg.wait_for_timeout(350)
    pg.click('[data-fbmore="back"]'); pg.wait_for_timeout(400)
    idxB = pg.evaluate("drawings.indexOf(drawings.find(d => d.type === 'rect'))")
    check("send to back", idxB == 0, f"idx={idxB}")
    pg.click("#fbMoreBtn"); pg.wait_for_timeout(350)
    pg.click('[data-fbmore="labels"]'); pg.wait_for_timeout(400)
    hl = pg.evaluate("drawings.find(d => d.type === 'rect').hideLabels")
    check("hide labels on", hl == True)
    pg.screenshot(path="/tmp/fb_hidelabels.png", clip={"x": 0, "y": 0, "width": 1400, "height": 850})
    pg.click('[data-fbmore="labels"]'); pg.wait_for_timeout(350)
    check("hide labels off", pg.evaluate("drawings.find(d => d.type === 'rect').hideLabels") == False)
    nBefore = pg.evaluate("drawings.length")
    pg.click('[data-fbmore="clone"]'); pg.wait_for_timeout(500)
    check("clone via more menu", pg.evaluate("drawings.length") == nBefore + 1, f"{nBefore} -> {pg.evaluate('drawings.length')}")

    # 12) Gear opens settings modal (rect) + Done closes
    pg.evaluate("selectedDrawing = drawings.find(d => d.type === 'rect'); showDrawProps();")
    pg.wait_for_timeout(300)
    pg.click("#fbSettingsBtn"); pg.wait_for_timeout(500)
    check("gear opens drawing settings modal", pg.evaluate("document.querySelector('#drawSettingsModal').classList.contains('open')"))
    pg.click("#dsDone"); pg.wait_for_timeout(300)

    # 13) Popover clamped in viewport when bar at bottom-right
    pg.evaluate("""() => { const bar = document.querySelector('#floatBar'); const wrap = document.querySelector('#chartWrap');
      bar.style.transform = 'none';
      bar.style.left = (wrap.clientWidth - 320) + 'px';
      bar.style.top = (wrap.clientHeight - 70) + 'px'; }""")
    pg.wait_for_timeout(300)
    pg.click("#fbWidthBtn"); pg.wait_for_timeout(400)
    clamp = pg.evaluate("""() => { const r = document.querySelector('#fbPop').getBoundingClientRect();
      return {top: r.top, bottom: r.bottom, right: r.right, ih: innerHeight, iw: innerWidth}; }""")
    check("popover clamped in viewport", clamp["bottom"] <= clamp["ih"] and clamp["right"] <= clamp["iw"] and clamp["top"] >= 0, str(clamp))
    pg.screenshot(path="/tmp/fb_clamp.png", clip={"x": 900, "y": 400, "width": 500, "height": 450})
    pg.keyboard.press("Escape"); pg.wait_for_timeout(250)

    # 14) Trend regression: width popover + fill button hidden
    pg.evaluate("selectedDrawing = drawings.find(d => d.type === 'trend'); showDrawProps();")
    pg.wait_for_timeout(300)
    fillVis = pg.evaluate("getComputedStyle(document.querySelector('#fbFillColorBtn')).display")
    pg.click("#fbWidthBtn"); pg.wait_for_timeout(350)
    pg.click('[data-fbw="4"]'); pg.wait_for_timeout(350)
    tw = pg.evaluate("drawings.find(d => d.type === 'trend').width")
    check("trend: fill hidden + width 4px applies", fillVis == "none" and tw == 4, f"fillVis={fillVis} w={tw}")

    # 15) Gear on Long/Short still opens Position Settings (S42 route intact)
    cs3 = pg.evaluate("[state.candles[state.candles.length-70].time, state.candles[state.candles.length-70].close, state.candles[state.candles.length-50].time, state.candles[state.candles.length-50].close, state.candles[state.candles.length-35].time, state.candles[state.candles.length-35].close]")
    pg.evaluate("setMode('long')")
    click_at_time_price(cs3[0], cs3[1]); click_at_time_price(cs3[2], cs3[3] * 1.015); click_at_time_price(cs3[4], cs3[5] * 0.99)
    pg.wait_for_timeout(600)
    created = pg.evaluate("drawings.filter(d => d.type === 'long').length")
    pg.click("#fbSettingsBtn"); pg.wait_for_timeout(600)
    posOpen = pg.evaluate("document.querySelector('#posModal').classList.contains('open')")
    check("gear on Long opens Position Settings (S42 intact)", created >= 1 and posOpen, f"longs={created} open={posOpen}")
    pg.evaluate("closePosModal(true);")
    pg.wait_for_timeout(300)

    # 16) Delete still works
    pg.evaluate("selectedDrawing = drawings.find(d => d.type === 'rect'); showDrawProps();")
    pg.wait_for_timeout(250)
    nBefore = pg.evaluate("drawings.length")
    pg.click("#fbDelBtn"); pg.wait_for_timeout(400)
    check("delete via floatbar", pg.evaluate("drawings.length") == nBefore - 1)

    check("no page errors", len(page_errors) == 0, str(page_errors[:3]))
    print(f"TOTAL FAILS: {len(fails)} {fails}")
    b.close()
