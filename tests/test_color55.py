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
    pg.evaluate("localStorage.removeItem('tv_recent_colors')")

    def pop_state():
        return pg.evaluate("""() => { const p = document.querySelector('#tvColorPop55');
          return p ? {hidden: p.hidden, cells: p.querySelectorAll('.tv-color-grid .tv-color-cell').length,
                     recents: [...p.querySelectorAll('.tv-color-recent')].map(b => b.dataset.hex),
                     opVisible: getComputedStyle(p.querySelector('.tv-color-opacityrow')).display !== 'none',
                     opMax: p.querySelector('.tv-color-oprange').max,
                     opVal: p.querySelector('.tv-color-oprange').value,
                     sel: (p.querySelector('.tv-color-cell.sel')||{}).dataset?.hex || null} : null; }""")
    def click_swatch(inp_id):
        pg.evaluate(f"document.querySelector('#{inp_id}').previousElementSibling.click()")
        pg.wait_for_timeout(350)

    # ---- Chart Settings: all cs colors enhanced, palette opens, pick applies ----
    pg.evaluate("openChartSettings()")
    pg.wait_for_timeout(600)
    enh = pg.evaluate("""() => ({
      enhanced: document.querySelectorAll('#settingsModal input[type=color][data-tv-enhanced="1"]').length,
      swatches: document.querySelectorAll('#settingsModal .tv-color-swatch').length})""")
    check("CS modal: saare color inputs par swatch buttons", enh["enhanced"] >= 10 and enh["swatches"] >= 10, str(enh))
    click_swatch("csUpBody")
    st = pop_state()
    check("palette popup khula, 80 colors, opacity row hidden (no pair)", st and not st["hidden"] and st["cells"] == 80 and st["opVisible"] == False, str(st))
    pg.screenshot(path="/tmp/color55_cs.png")
    pg.evaluate("document.querySelector('.tv-color-grid .tv-color-cell[data-hex=\"#f23645\"]').click()")
    pg.wait_for_timeout(350)
    v = pg.evaluate("({v: document.querySelector('#csUpBody').value, hex: document.querySelector('#csUpBodyHex').textContent, popHidden: document.querySelector('#tvColorPop55').hidden})")
    check("palette pick #f23645 -> input value + hex label + popup band", v["v"] == "#f23645" and v["hex"] == "#F23645" and v["popHidden"] == True, str(v))
    # reopen: recent + selected ring
    click_swatch("csUpBody")
    st = pop_state()
    check("recent me picked color + selected ring sahi", "#f23645" in st["recents"] and st["sel"] == "#f23645", str(st))
    pg.evaluate("document.querySelector('.tv-color-recent[data-hex=\"#f23645\"]').click()")
    pg.wait_for_timeout(300)
    v2 = pg.evaluate("document.querySelector('#csUpBody').value")
    check("recent click applies color", v2 == "#f23645", str(v2))
    # custom "+" path (native input simulated)
    click_swatch("csUpBody")
    pg.evaluate("""() => { const c = document.querySelector('#tvColorCustom55'); c.value = '#123456';
      c.dispatchEvent(new Event('input', {bubbles: true})); }""")
    pg.wait_for_timeout(250)
    v3 = pg.evaluate("document.querySelector('#csUpBody').value")
    check("custom input live-apply", v3 == "#123456", str(v3))
    pg.evaluate("document.querySelector('#tvColorCustom55').dispatchEvent(new Event('change', {bubbles: true}))")
    pg.wait_for_timeout(300)
    st = pop_state()
    rec = pg.evaluate("JSON.parse(localStorage.getItem('tv_recent_colors')||'[]')")
    check("custom change -> popup band + recent me add", st["hidden"] == True and "#123456" in rec, f"{st} rec={rec}")
    # Esc close
    click_swatch("csUpBody")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
    check("Escape se popup band", pg.evaluate("document.querySelector('#tvColorPop55').hidden") == True, "")
    # outside click close: reopen, click modal title area (outside popup/swatch)
    click_swatch("csUpBody")
    pg.evaluate("document.querySelector('#settingsModal .modal').dispatchEvent(new PointerEvent('pointerdown', {bubbles: true}))")
    pg.wait_for_timeout(250)
    check("outside pointerdown se popup band", pg.evaluate("document.querySelector('#tvColorPop55').hidden") == True, "")
    pg.evaluate("cancelChartSettings()")
    pg.wait_for_timeout(400)

    # ---- Grid opacity pair (CS modal, max 100) ----
    pg.evaluate("openChartSettings()"); pg.wait_for_timeout(500)
    click_swatch("csGridVertColor")
    st = pop_state()
    check("grid color: opacity row visible max=100", st["opVisible"] == True and st["opMax"] == "100", str(st))
    pg.evaluate("""() => { const r = document.querySelector('#tvColorPop55 .tv-color-oprange'); r.value = '40';
      r.dispatchEvent(new Event('input', {bubbles: true})); }""")
    pg.wait_for_timeout(300)
    gv = pg.evaluate("({v: settings.cs.gridVertOpacity, col: chart.options().grid.vertLines.color})")
    check("opacity slider -> cs key + chart alpha (Section 62 virtual range)", gv["v"] == 40 and "0.4" in (gv["col"] or ""), str(gv))
    pg.evaluate("document.querySelector('#tvColorPop55 .tv-color-pct').value = '65'; document.querySelector('#tvColorPop55 .tv-color-pct').dispatchEvent(new Event('change', {bubbles: true}))")
    pg.wait_for_timeout(300)
    gv2 = pg.evaluate("settings.cs.gridVertOpacity")
    check("opacity % box -> cs key (Section 62)", gv2 == 65, str(gv2))
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    pg.evaluate("cancelChartSettings()"); pg.wait_for_timeout(400)

    # ---- Pos modal: fill color + opacity (max 85) + checker swatch ----
    pg.evaluate("""() => { drawings = []; saveDrawings();
      const cs = state.candles; const n = cs.length;
      const d = {type:'long', posV:2, p1:{time:cs[n-60].time, price:cs[n-60].close},
        p2:{time:cs[n-55].time, price:cs[n-60].close + 300}, p3:{time:cs[n-55].time, price:cs[n-60].close - 300}, rr:1};
      drawings.push(d); selectedDrawing = d; saveDrawings(); }""")
    pg.wait_for_timeout(300)
    pg.evaluate("openPosModal(drawings[0])"); pg.wait_for_timeout(600)
    penh = pg.evaluate("document.querySelector('#posTpColor').dataset.tvEnhanced")
    check("pos modal: tpColor enhanced", penh == "1", str(penh))
    click_swatch("posTpColor")
    st = pop_state()
    check("pos fill: opacity row visible max=85", st["opVisible"] == True and st["opMax"] == "85", str(st))
    pg.screenshot(path="/tmp/color55_pos.png")
    pg.evaluate("""() => { const r = document.querySelector('#tvColorPop55 .tv-color-oprange'); r.value = '50';
      r.dispatchEvent(new Event('input', {bubbles: true})); }""")
    pg.wait_for_timeout(300)
    pv = pg.evaluate("""() => ({v: document.querySelector('#posTpOpacity').value,
      lab: document.querySelector('#posTpOpacityVal').textContent,
      checker: document.querySelector('#posTpColor').previousElementSibling.classList.contains('checker')})""")
    check("pos opacity 50 -> range+label+checker swatch", pv["v"] == "50" and pv["lab"] == "50%" and pv["checker"] == True, str(pv))
    pg.evaluate("document.querySelector('.tv-color-grid .tv-color-cell[data-hex=\"#089981\"]').click()")
    pg.wait_for_timeout(300)
    pv2 = pg.evaluate("document.querySelector('#posTpColor').value")
    check("pos palette pick applies", pv2 == "#089981", str(pv2))
    pg.evaluate("cancelPosModal()"); pg.wait_for_timeout(400)

    # ---- Draw props panel (dpColorInput) ----
    pg.evaluate("""() => { const cs = state.candles; const n = cs.length;
      const d = {type:'trend', p1:{time:cs[n-80].time, price:cs[n-80].close}, p2:{time:cs[n-30].time, price:cs[n-30].close + 200}, color:'#2962ff'};
      drawings.push(d); selectedDrawing = d; showDrawProps(); drawDrawings(); }""")
    pg.wait_for_timeout(400)
    dpe = pg.evaluate("""() => { const inp = document.querySelector('#dpColorInput');
      return {enh: inp.dataset.tvEnhanced, prevCls: inp.previousElementSibling.className}; }""")
    check("draw props: dpColorInput enhanced with dp swatch", dpe["enh"] == "1" and "tv-color-swatch" in dpe["prevCls"] and "dp" in dpe["prevCls"], str(dpe))
    click_swatch("dpColorInput")
    pg.evaluate("document.querySelector('.tv-color-grid .tv-color-cell[data-hex=\"#ff9800\"]').click()")
    pg.wait_for_timeout(350)
    dc = pg.evaluate("drawings[drawings.length-1].color")
    check("dp palette pick -> drawing color apply", dc == "#ff9800", str(dc))

    # ---- Dynamic inputs (MutationObserver): temp color input + indicator modal ----
    pg.evaluate("""() => { const div = document.createElement('div'); div.id = 'dynColorTest';
      div.innerHTML = '<input type=\\"color\\" id=\\"dynColor1\\" value=\\"#abcdef\\">'; document.body.appendChild(div); }""")
    pg.wait_for_timeout(500)
    dyn = pg.evaluate("""() => { const inp = document.querySelector('#dynColor1');
      return {enh: inp.dataset.tvEnhanced, prev: inp.previousElementSibling.className}; }""")
    check("dynamic color input auto-enhanced (observer)", dyn["enh"] == "1" and "tv-color-swatch" in dyn["prev"], str(dyn))
    pg.evaluate("document.querySelector('#dynColorTest').remove()")
    pg.evaluate("try { openIndSettings('sma20'); } catch(e) {}"); pg.wait_for_timeout(700)
    ind = pg.evaluate("""() => { const m = document.querySelector('#indSettingsModal');
      const cols = m.querySelectorAll('input[type=color]');
      return {open: m.classList.contains('open'), total: cols.length,
              enhanced: [...cols].filter(c => c.dataset.tvEnhanced === '1').length}; }""")
    check("indicator modal color inputs enhanced", ind["open"] and (ind["total"] == 0 or ind["enhanced"] == ind["total"]), str(ind))
    pg.evaluate("document.querySelector('#indSettingsModal').classList.remove('open')")

    check("no page errors", len(page_errors) == 0, str(page_errors[:3]))
    print(f"TOTAL FAILS: {len(fails)} {fails}")
    b.close()
