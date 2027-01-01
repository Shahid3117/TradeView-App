import time
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8000/"
fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra else ""), flush=True)
    if not cond: fails.append(name)

def client_xy(pg, t, p):
    return pg.evaluate("""([t,p]) => { const r = container.getBoundingClientRect();
      return [r.left + chart.timeScale().timeToCoordinate(t), r.top + mainSeries.priceToCoordinate(p)]; }""", [t, p])

def geom(pg, idx):
    return pg.evaluate("""(i) => { const d = drawings[i]; const g = posGeom(d); const lv = posLevels(d);
      return {xL:g.xL,xR:g.xR,yE:g.yE,yS:g.yS,yT:g.yT,entry:lv.entry,tp:lv.tp,sl:lv.sl,rr:lv.rr,endTime:lv.endTime,
              p1:d.p1,p2:d.p2,p3:d.p3,posV:d.posV,type:d.type}; }""", idx)

def levels(pg, idx):
    return pg.evaluate("""(i) => { const d = drawings[i]; const lv = posLevels(d);
      return {entry:lv.entry,tp:lv.tp,sl:lv.sl,rr:lv.rr,risk:lv.risk,reward:lv.reward}; }""", idx)

def drag(pg, x1, y1, x2, y2):
    pg.mouse.move(x1, y1); pg.mouse.down(); pg.wait_for_timeout(120)
    pg.mouse.move(x2, y2, steps=12); pg.wait_for_timeout(120); pg.mouse.up(); pg.wait_for_timeout(300)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1400, "height": 850})
    page_errors = []
    pg.on("pageerror", lambda e: page_errors.append(str(e)))
    pg.goto(URL)
    pg.wait_for_function("state.candles.length > 100 && !document.querySelector('#loader').classList.contains('show')", timeout=90000)
    pg.wait_for_timeout(800)
    rect = pg.evaluate("(() => { const r = container.getBoundingClientRect(); return [r.left, r.top]; })()")
    def C(gxy): return (rect[0] + gxy[0], rect[1] + gxy[1])

    # ---- 1) Long 3-click placement ----
    c = pg.evaluate("state.candles.map(c => c.time)")
    closes = pg.evaluate("state.candles.map(c => c.close)")
    n = len(c)
    i0, i1, i2 = n - 60, n - 45, n - 30
    entry, tp_c, sl_c = closes[i0], closes[i0] * 1.02, closes[i0] * 0.99
    pg.evaluate("setMode('long')")
    for (tt, pp) in [(c[i0], entry), (c[i1], tp_c), (c[i2], sl_c)]:
        x, y = client_xy(pg, tt, pp); pg.mouse.click(x, y); pg.wait_for_timeout(250)
    pg.wait_for_timeout(400)
    nd = pg.evaluate("drawings.length")
    lv = levels(pg, 0)
    check("long created 3-click", nd == 1 and lv["tp"] > lv["entry"] > lv["sl"], f"n={nd} lv={lv}")
    check("long rr approx 1 (§50 default 1:1)", abs(lv["rr"] - 1) < 0.15, lv["rr"])
    g = geom(pg, 0)
    check("long posV2 points", g["posV"] == 2 and g["p2"] and g["p3"])
    pg.screenshot(path="/tmp/pos_long.png")

    # ---- 2) Short 3-click ----
    j0 = n - 75
    entry_s = closes[j0]
    pg.evaluate("setMode('short')")
    for (tt, pp) in [(c[j0], entry_s), (c[j0 + 8], entry_s * 0.98), (c[j0 + 16], entry_s * 1.01)]:
        x, y = client_xy(pg, tt, pp); pg.mouse.click(x, y); pg.wait_for_timeout(250)
    pg.wait_for_timeout(400)
    lvS = levels(pg, 1)
    check("short created 3-click", lvS["sl"] > lvS["entry"] > lvS["tp"], f"{lvS}")

    # ---- 3) Early finish via double-click (fallback SL) ----
    k0 = n - 90
    entry_e = closes[k0]
    pg.evaluate("setMode('long')")
    x, y = client_xy(pg, c[k0], entry_e); pg.mouse.click(x, y); pg.wait_for_timeout(250)
    x, y = client_xy(pg, c[k0 + 10], entry_e * 1.03)
    pg.mouse.click(x, y); pg.wait_for_timeout(250)
    pg.mouse.dblclick(x, y); pg.wait_for_timeout(500)
    nd2 = pg.evaluate("drawings.length")
    lvE = levels(pg, 2)
    check("early-finish fallback drawing", nd2 == 3 and lvE["tp"] > lvE["entry"] > lvE["sl"] and abs(lvE["rr"] - 1) < 0.3, f"n={nd2} lv={lvE}")

    # ---- 4) Handles: cursors + pan lock + drags (use drawing 0; baaki test drawings hata do taaki overlap na ho) ----
    pg.evaluate("drawings = [drawings[0]]; saveDrawings();")
    pg.evaluate("setMode('cursor'); selectedDrawing = drawings[0]; showDrawProps(); drawDrawings();")
    pg.wait_for_timeout(300)
    g = geom(pg, 0)
    # hover TP handle -> ns-resize
    hx, hy = C((g["xR"], g["yT"]))
    pg.mouse.move(hx, hy); pg.wait_for_timeout(300)
    cur = pg.evaluate("container.style.cursor || (container.querySelector('canvas')||{}).style?.cursor || ''")
    check("TP handle cursor ns-resize", cur == "ns-resize", cur)
    # hover body -> grab
    bx, by = C(((g["xL"] + g["xR"]) / 2, (g["yE"] + g["yT"]) / 2))
    pg.mouse.move(bx, by); pg.wait_for_timeout(300)
    cur2 = pg.evaluate("container.style.cursor || ''")
    check("body cursor default (§52 pan-priority)", cur2 == "", cur2)

    e0 = levels(pg, 0)
    # TP drag up: pan disabled during, restored after
    pg.mouse.move(hx, hy); pg.mouse.down(); pg.wait_for_timeout(200)
    pan_off = pg.evaluate("chart.options().handleScroll.pressedMouseMove === false")
    pg.mouse.move(hx, hy - 60, steps=10); pg.wait_for_timeout(150); pg.mouse.up(); pg.wait_for_timeout(400)
    pan_on = pg.evaluate("chart.options().handleScroll.pressedMouseMove !== false")
    e1 = levels(pg, 0)
    check("TP drag adjusts TP only + pan lock", pan_off and pan_on and e1["tp"] > e0["tp"] and abs(e1["entry"] - e0["entry"]) < 1e-6 and abs(e1["sl"] - e0["sl"]) < 1e-6,
          f"pan_off={pan_off} pan_on={pan_on} tp {e0['tp']:.2f}->{e1['tp']:.2f}")

    # SL drag down
    g = geom(pg, 0)
    sx, sy = C((g["xR"], g["yS"]))
    drag(pg, sx, sy, sx, sy + 40)
    e2 = levels(pg, 0)
    check("SL drag adjusts SL only", e2["sl"] < e1["sl"] and abs(e2["tp"] - e1["tp"]) < 1e-6 and abs(e2["entry"] - e1["entry"]) < 1e-6,
          f"sl {e1['sl']:.2f}->{e2['sl']:.2f}")

    # Entry drag up
    g = geom(pg, 0)
    ex, ey = C((g["xL"], g["yE"]))
    drag(pg, ex, ey, ex, ey - 25)
    e3 = levels(pg, 0)
    check("Entry drag adjusts entry only", e3["entry"] > e2["entry"] and abs(e3["tp"] - e2["tp"]) < 1e-6 and abs(e3["sl"] - e2["sl"]) < 1e-6,
          f"entry {e2['entry']:.2f}->{e3['entry']:.2f}")

    # Width drag right
    g = geom(pg, 0)
    ymid = (min(g["yE"], g["yS"], g["yT"]) + max(g["yE"], g["yS"], g["yT"])) / 2
    wx, wy = C((g["xR"], ymid))
    drag(pg, wx, wy, wx + 90, wy)
    g2 = geom(pg, 0)
    check("Right-edge drag extends endTime", g2["endTime"] > g["endTime"], f"{g['endTime']}->{g2['endTime']}")

    # Body drag: all prices+times shift together
    g = geom(pg, 0)
    bx, by = C(((g["xL"] + g["xR"]) / 2, (g["yE"] + g["yT"]) / 2))
    before = levels(pg, 0)
    drag(pg, bx, by, bx + 45, by + 30)
    after = levels(pg, 0)
    check("Body drag moves whole position", abs((after["tp"] - before["tp"]) - (after["entry"] - before["entry"])) < 0.01 and abs((after["sl"] - before["sl"]) - (after["entry"] - before["entry"])) < 0.01,
          f"dEntry={after['entry']-before['entry']:.2f} dTP={after['tp']-before['tp']:.2f} dSL={after['sl']-before['sl']:.2f}")
    pg.screenshot(path="/tmp/pos_handles.png")

    # ---- 5) Position Settings modal via gear ----
    pg.evaluate("selectedDrawing = drawings[0]; showDrawProps(); drawDrawings();")
    pg.wait_for_timeout(300)
    pg.click("#fbSettingsBtn")
    pg.wait_for_timeout(500)
    modal_open = pg.evaluate("document.querySelector('#posModal.open') !== null")
    check("gear opens Position Settings", modal_open)
    pg.screenshot(path="/tmp/pos_modal.png")
    # Style edits
    pg.evaluate("""() => { const el = document.querySelector('#posTpColor'); el.value = '#123456'; el.dispatchEvent(new Event('input', {bubbles:true})); }""")
    pg.evaluate("""() => { const el = document.querySelector('#posTpOpacity'); el.value = '40'; el.dispatchEvent(new Event('input', {bubbles:true})); }""")
    pg.wait_for_timeout(300)
    # Inputs tab + calculator
    pg.click('.pos-tab[data-postab="inputs"]')
    pg.wait_for_timeout(300)
    pg.fill("#posAccountSize", "20000")
    pg.select_option("#posRiskMode", "percent")
    pg.fill("#posRiskValue", "2")
    pg.wait_for_timeout(400)
    calc_txt = pg.text_content("#posCalcSize")
    check("calculator shows Risk $400", "Risk $400" in calc_txt, calc_txt)
    # stop in pips
    pg.select_option("#posStopMode", "pips")
    pg.wait_for_timeout(300)
    cur_lv = levels(pg, 0)
    pg.fill("#posStopVal", str(round(cur_lv["entry"] * 0.005, 2)))
    pg.wait_for_timeout(400)
    # Text tab
    pg.click('.pos-tab[data-postab="text"]')
    pg.wait_for_timeout(300)
    pg.uncheck("#posShowPrices")
    pg.evaluate("""() => { const el = document.querySelector('#posFontSize'); el.value = '14'; el.dispatchEvent(new Event('input', {bubbles:true})); }""")
    pg.wait_for_timeout(300)
    pg.click("#posSaveDefaults")
    pg.wait_for_timeout(300)
    defs = pg.evaluate("JSON.parse(localStorage.getItem('tv_pos_defaults') || 'null')")
    check("Save as Defaults persisted", defs and defs["tpColor"] == "#123456" and defs["accountSize"] == 20000, str(defs)[:120])
    pg.click("#posOk")
    pg.wait_for_timeout(500)
    st = pg.evaluate("""() => { const d = drawings[0]; const lv = posLevels(d);
      return {tpColor:d.tpColor, tpOpacity:d.tpOpacity, accountSize:d.accountSize, riskValue:d.riskValue,
              riskUsd:d.riskUsd, showPrices:d.posShowPrices, fontSize:d.posFontSize, sl:lv.sl, entry:lv.entry}; }""")
    check("modal OK applied overrides", st["tpColor"] == "#123456" and abs(st["tpOpacity"] - 0.40) < 0.001 and st["accountSize"] == 20000 and st["riskUsd"] == 400 and st["showPrices"] == False and st["fontSize"] == 14, str(st))
    check("stop pips applied", abs(st["entry"] - st["sl"] - st["entry"] * 0.005) < st["entry"] * 0.001 + 1, f"risk={st['entry']-st['sl']:.2f}")

    # ---- 6) Cancel reverts ----
    pg.click("#fbSettingsBtn"); pg.wait_for_timeout(400)
    pg.evaluate("""() => { const el = document.querySelector('#posTpColor'); el.value = '#abcdef'; el.dispatchEvent(new Event('input', {bubbles:true})); }""")
    pg.wait_for_timeout(300)
    pg.click("#posCancel"); pg.wait_for_timeout(400)
    col_after_cancel = pg.evaluate("drawings[0].tpColor")
    check("Cancel reverts edits", col_after_cancel == "#123456", col_after_cancel)

    # ---- 7) Undo/Redo of modal session ----
    pg.evaluate("document.activeElement && document.activeElement.blur()")
    pg.keyboard.press("Control+z"); pg.wait_for_timeout(500)
    col_undo = pg.evaluate("(drawings.find(d=>d.type==='long')||{}).tpColor || 'none'")
    pg.keyboard.press("Control+y"); pg.wait_for_timeout(500)
    col_redo = pg.evaluate("(drawings.find(d=>d.type==='long' && d.posV>=2)||{}).tpColor || 'none'")
    check("Undo/Redo modal edits", col_undo != "#123456", f"undo={col_undo} redo={col_redo}")

    # ---- 8) Double-click opens modal ----
    pg.evaluate("posJustFinishedAt = 0; setMode('cursor'); resetChartView();")
    pg.wait_for_timeout(600)
    dbg = pg.evaluate("""() => drawings.map((d,i) => { const lv = (()=>{try{return posLevels(d)}catch(e){return null}})();
      return {i, type:d.type, posV:d.posV||0, hasP3:!!d.p3, lv: lv?1:0, xL: d.p1?drawX(d.p1.time):null, g: posGeom(d)?1:0}; })""")
    print("DEBUG drawings:", dbg)
    g = geom(pg, 0)
    dx, dy = C(((g["xL"] + g["xR"]) / 2, (g["yE"] + g["yT"]) / 2))
    pg.mouse.dblclick(dx, dy); pg.wait_for_timeout(600)
    check("double-click opens Position Settings", pg.evaluate("document.querySelector('#posModal.open') !== null"))
    pg.keyboard.press("Escape"); pg.wait_for_timeout(400)
    check("Escape closes modal", pg.evaluate("document.querySelector('#posModal.open') === null"))

    # ---- 9) Legacy migration ----
    leg = pg.evaluate("""() => {
      const cs = state.candles, n = cs.length;
      const entry = cs[n-100].close, sl = entry * 0.99;
      const d = {type:"long", p1:{time:cs[n-100].time, price:entry}, p2:{time:cs[n-95].time, price:sl}, rr:2, riskUsd:50};
      drawings.push(d); selectedDrawing = d; saveDrawings(); drawDrawings();
      const lv = posLevels(d);
      return {tp: lv.tp, expect: entry + 2*(entry-sl), posV: d.posV || 0};
    }""")
    check("legacy levels derived", abs(leg["tp"] - leg["expect"]) < 0.01, str(leg))
    pg.evaluate("openPosModal(drawings[drawings.length-1])")
    pg.wait_for_timeout(400)
    mig = pg.evaluate("""() => { const d = drawings[drawings.length-1];
      return {posV:d.posV, tp:d.p2.price, sl:d.p3.price, entry:d.p1.price}; }""")
    check("legacy migrated on modal open", mig["posV"] == 2 and mig["tp"] > mig["entry"] > mig["sl"], str(mig))
    pg.click("#posCancel"); pg.wait_for_timeout(300)

    # ---- 10) Compact labels ----
    pg.evaluate("""() => { const d = drawings[0]; d.posCompact = true; saveDrawings(); drawDrawings(); }""")
    pg.wait_for_timeout(400)
    pg.screenshot(path="/tmp/pos_compact.png")
    check("compact flag set + drawn", pg.evaluate("drawings[0].posCompact") == True)

    # ---- 11) Regressions: trend tool + digit popup ----
    pg.evaluate("setMode('trend')")
    t0 = pg.evaluate("drawings.length")
    x, y = client_xy(pg, c[n-50], closes[n-50]); pg.mouse.click(x, y); pg.wait_for_timeout(200)
    x, y = client_xy(pg, c[n-40], closes[n-40] * 1.01); pg.mouse.click(x, y); pg.wait_for_timeout(400)
    check("trend 2-click still works", pg.evaluate("drawings.length") == t0 + 1 and pg.evaluate("drawings[drawings.length-1].type") == "trend")
    pg.evaluate("setMode('cursor')")
    pg.mouse.click(*client_xy(pg, c[n-20], closes[n-20]))
    pg.keyboard.press("5"); pg.wait_for_timeout(400)
    check("digit popup still opens (Section 40)", pg.evaluate("document.querySelector('#ciModal.open') !== null"))
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)

    check("no page errors", not page_errors, "; ".join(page_errors[:3]))
    print("TOTAL FAILS:", len(fails), fails)
    b.close()
