import time
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8000/"
fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra else ""), flush=True)
    if not cond: fails.append(name)

def drawX_ok(pg, rs):
    return pg.evaluate("(t) => drawX(t) != null", rs["maxT"])

def drag(pg, x1, y1, x2, y2, steps=14):
    pg.mouse.move(x1, y1); pg.mouse.down(); pg.wait_for_timeout(150)
    pg.mouse.move(x2, y2, steps=steps); pg.wait_for_timeout(200); pg.mouse.up(); pg.wait_for_timeout(400)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1400, "height": 850})
    page_errors = []
    pg.on("pageerror", lambda e: page_errors.append(str(e)) if "WebSocket" not in str(e) and "favicon" not in str(e) else None)
    pg.goto(URL)
    pg.wait_for_function("state.candles.length > 100 && !document.querySelector('#loader').classList.contains('show')", timeout=90000)
    pg.wait_for_timeout(800)

    def wait_stable():
        last = None; stable = 0
        for _ in range(24):
            v = pg.evaluate("barSpacingPx()")
            if v and abs(v - (last or -1)) < 0.01:
                stable += 1
                if stable >= 2: break
            else:
                stable = 0
            last = v; pg.wait_for_timeout(300)
        pg.wait_for_timeout(300)
    wait_stable()

    rect0 = pg.evaluate("(() => { const r = container.getBoundingClientRect(); return [r.left, r.top]; })()")
    def C(gx, gy): return (rect0[0] + gx, rect0[1] + gy)

    def last_info():
        return pg.evaluate("""() => { const ts = chart.timeScale(); const cs = state.candles;
          const last = cs[cs.length - 1];
          return {lastTime: last.time, lastClose: last.close, lastX: ts.timeToCoordinate(last.time),
                  paneW: ts.width(), bs: barSpacingPx(), n: cs.length}; }""")

    def rstate(idx=0):
        return pg.evaluate("""(i) => { const d = drawings[i]; if (!d) return null;
          return {type: d.type, p1: d.p1, p2: d.p2, endTime: d.endTime != null ? d.endTime : null,
                  maxT: Math.max(d.p1 ? d.p1.time : 0, d.p2 ? d.p2.time : 0),
                  x1: d.p1 ? drawX(d.p1.time) : null, x2: d.p2 ? drawX(d.p2.time) : null,
                  y1: d.p1 ? mainSeries.priceToCoordinate(d.p1.price) : null,
                  y2: d.p2 ? mainSeries.priceToCoordinate(d.p2.price) : null}; }""", idx)

    info = last_info()
    iv = pg.evaluate("barIntervalSec()")
    print("INFO", info, "interval", iv, flush=True)

    # ---- 1) Rect creation: 2nd click in future whitespace ----
    pg.evaluate("chart.timeScale().scrollToPosition(chart.timeScale().scrollPosition() + 40, false);")
    pg.wait_for_timeout(600)
    wait_stable()
    info = last_info()
    n = info["n"]
    p1t, p1price = pg.evaluate(f"[state.candles[{n-50}].time, state.candles[{n-50}].close]")
    c1 = pg.evaluate("""([t, pr]) => { const r = container.getBoundingClientRect();
      return [r.left + drawX(t), r.top + mainSeries.priceToCoordinate(pr)]; }""", [p1t, p1price])
    pg.evaluate("setMode('rect')")
    pg.mouse.click(c1[0], c1[1]); pg.wait_for_timeout(300)
    # fresh future target right before 2nd click
    info = last_info()
    fut = pg.evaluate("""(pr) => { const ts = chart.timeScale(); const cs = state.candles;
      const lx = ts.timeToCoordinate(cs[cs.length - 1].time); const r = container.getBoundingClientRect();
      return [r.left + lx + 80, r.top + mainSeries.priceToCoordinate(pr) - 110]; }""", p1price)
    pg.mouse.click(fut[0], fut[1]); pg.wait_for_timeout(600)
    nd = pg.evaluate("drawings.length")
    rs = rstate(0)
    check("rect created, 2nd point in future", nd == 1 and rs and rs["type"] == "rect" and rs["p2"]["time"] > info["lastTime"] and rs["p1"]["time"] < info["lastTime"],
          f"rs={rs} lastTime={info['lastTime']}")
    check("drawX future non-null in pane", rs and rs["x2"] is not None and rs["x2"] > info["lastX"] and rs["x2"] <= info["paneW"] + 2,
          f"x2={rs and rs['x2']} lastX={info['lastX']} paneW={info['paneW']}")
    check("future click x round-trip", rs and abs(rs["x2"] - (fut[0] - rect0[0])) < info["bs"] * 1.5,
          f"x2={rs and rs['x2']} futPane={fut[0]-rect0[0]} bs={info['bs']}")

    # ---- 2) Right-mid handle: hit index, cursors, drag right (time only) ----
    pg.evaluate("setMode('cursor'); selectedDrawing = drawings[0]; showDrawProps(); drawDrawings();")
    pg.wait_for_timeout(300)
    rs = rstate(0)
    rightIdx = 0 if rs["p1"]["time"] > rs["p2"]["time"] else 1
    rx = rs["x1"] if rightIdx == 0 else rs["x2"]
    yMid = (rs["y1"] + rs["y2"]) / 2
    hit = pg.evaluate("""([cx, cy]) => { const r = container.getBoundingClientRect();
      return handleHit({clientX: r.left + cx, clientY: r.top + cy}); }""", [rx, yMid])
    check("right-mid handleHit == 2", hit == 2, f"hit={hit} rx={rx} yMid={yMid}")
    pg.mouse.move(*C(rx, yMid)); pg.wait_for_timeout(400)
    cur = pg.evaluate("container.style.cursor")
    check("right-mid hover cursor ew-resize", cur == "ew-resize", f"cursor={cur!r}")
    topRightY = rs["y1"] if rightIdx == 0 else rs["y2"]
    pg.mouse.move(*C(rx, topRightY)); pg.wait_for_timeout(400)
    cur2 = pg.evaluate("container.style.cursor")
    check("top-right corner cursor nesw-resize", cur2 == "nesw-resize", f"cursor={cur2!r}")
    before = rstate(0)
    pg.screenshot(path="/tmp/rect_future.png")
    info = last_info()
    drag(pg, *C(rx, yMid), *C(info["paneW"] - 20, yMid))
    after = rstate(0)
    rBefore = before["p1"] if rightIdx == 0 else before["p2"]
    rAfter = after["p1"] if rightIdx == 0 else after["p2"]
    oBefore = before["p2"] if rightIdx == 0 else before["p1"]
    oAfter = after["p2"] if rightIdx == 0 else after["p1"]
    check("right-mid drag extends into future (time only)", rAfter["time"] > rBefore["time"] + 3 * iv and rAfter["time"] > info["lastTime"] and abs(rAfter["price"] - rBefore["price"]) < 1e-9,
          f"{rBefore['time']}->{rAfter['time']} last={info['lastTime']}")
    check("right-mid drag leaves other point untouched", oAfter["time"] == oBefore["time"] and abs(oAfter["price"] - oBefore["price"]) < 1e-9)

    # ---- 3) Corner handle drag right ----
    pg.evaluate("selectedDrawing = drawings[0]; drawDrawings();")
    rs = rstate(0)
    ci = 0 if rs["p1"]["time"] > rs["p2"]["time"] else 1
    cx_ = rs["x1"] if ci == 0 else rs["x2"]; cy_ = rs["y1"] if ci == 0 else rs["y2"]
    cBefore = dict(rs["p1"] if ci == 0 else rs["p2"]); oBefore = dict(rs["p2"] if ci == 0 else rs["p1"])
    pg.mouse.move(*C(cx_, cy_)); pg.mouse.down(); pg.wait_for_timeout(150)
    pg.mouse.move(*C(cx_ + 70, cy_ - 25), steps=12); pg.wait_for_timeout(200); pg.mouse.up(); pg.wait_for_timeout(400)
    rs = rstate(0)
    cAfter = rs["p1"] if ci == 0 else rs["p2"]; oAfter = rs["p2"] if ci == 0 else rs["p1"]
    check("corner drag right into future", cAfter["time"] > cBefore["time"] and cAfter["time"] > info["lastTime"] and
          oAfter["time"] == oBefore["time"] and abs(oAfter["price"] - oBefore["price"]) < 1e-9,
          f"{cBefore['time']}->{cAfter['time']}")

    # ---- 4) Whole-box body drag across into future ----
    pg.evaluate("selectedDrawing = drawings[0]; drawDrawings();")
    rs = rstate(0)
    mx_ = (rs["x1"] + rs["x2"]) / 2; my_ = (rs["y1"] + rs["y2"]) / 2
    b1t, b2t, b1p, b2p = rs["p1"]["time"], rs["p2"]["time"], rs["p1"]["price"], rs["p2"]["price"]
    pg.evaluate("selectedDrawing = null; drawDrawings();")
    pg.wait_for_timeout(250)
    sB = pg.evaluate("chart.timeScale().scrollPosition()")
    drag(pg, *C(mx_, my_), *C(mx_ + 110, my_))
    sA = pg.evaluate("chart.timeScale().scrollPosition()")
    rs = rstate(0)
    d1 = rs["p1"]["time"] - b1t; d2 = rs["p2"]["time"] - b2t
    check("§52 body drag pans chart, rect glued (points unchanged)", d1 == 0 and d2 == 0 and abs(sA-sB) > 0.5 and
          abs(rs["p1"]["price"] - b1p) < 1e-9 and abs(rs["p2"]["price"] - b2p) < 1e-9,
          f"d1={d1} d2={d2} scroll {sB}->{sA}")
    endBeforeReload = rs["maxT"]
    pg.screenshot(path="/tmp/rect_body.png")

    # ---- 5) Persistence across reload ----
    pg.reload()
    pg.wait_for_function("state.candles.length > 100 && !document.querySelector('#loader').classList.contains('show')", timeout=90000)
    pg.wait_for_timeout(800); wait_stable()
    info2 = last_info()
    rs = rstate(0)
    check("future endTime persisted after reload", rs and rs["maxT"] == endBeforeReload and rs["maxT"] > info2["lastTime"],
          f"maxT={rs and rs['maxT']} last={info2['lastTime']}")

    # ---- 6) Timeframe switch keeps future end ----
    pg.click('[data-tf="5m"]')
    pg.wait_for_function("state.tf === '5m' && state.candles.length > 50", timeout=60000)
    pg.wait_for_timeout(1500); wait_stable()
    info5 = last_info()
    rs = rstate(0)
    check("future end intact after TF switch to 5m", rs and rs["maxT"] == endBeforeReload and rs["maxT"] > info5["lastTime"] and drawX_ok(pg, rs),
          f"maxT={rs and rs['maxT']} last5m={info5['lastTime']}")
    pg.screenshot(path="/tmp/rect_future_5m.png")
    pg.click('[data-tf="15m"]')
    pg.wait_for_function("state.tf === '15m' && state.candles.length > 100", timeout=60000)
    pg.wait_for_timeout(1500); wait_stable()

    # ---- 7) Undo/Redo of a fresh body drag ----
    pg.evaluate("setMode('cursor'); selectedDrawing = drawings.find(d => d.type === 'rect'); drawDrawings();")
    pg.evaluate("""() => { const d = drawings.find(x => x.type === 'rect');
      const cs = state.candles, lastI = cs.length - 1;
      const futBars = Math.max(0, Math.round((d.p2.time - cs[lastI].time) / barIntervalSec()));
      const i1 = idxAtTime(d.p1.time);
      chart.timeScale().setVisibleLogicalRange({from: Math.min(i1,lastI)-15, to: lastI + futBars + 15}); }""")
    pg.wait_for_timeout(800); wait_stable()
    rs = rstate(0)
    mx_ = rs["x2"]; my_ = (rs["y1"] + rs["y2"]) / 2
    preUndo = rs["maxT"]
    dbg = pg.evaluate("""([x,y]) => { const r = container.getBoundingClientRect();
      const d = drawings[0];
      return {hh: handleHit({clientX: r.left + x, clientY: r.top + y}), x2now: drawX(d.p2.time),
              y1now: mainSeries.priceToCoordinate(d.p1.price), y2now: mainSeries.priceToCoordinate(d.p2.price),
              sel: selectedDrawing && selectedDrawing.type, mode: state.drawMode, paneW: chart.timeScale().width(), tf: state.tf}; }""", [mx_, my_])
    print("STEP7 DBG pre-drag", dbg, "target", mx_, my_, flush=True)
    pg.mouse.move(*C(mx_, my_)); pg.mouse.down(); pg.wait_for_timeout(200)
    print("STEP7 DBG after down", pg.evaluate("({ds: dragState, flag: isDraggingDrawing})"), flush=True)
    pg.mouse.move(*C(mx_ + 80, my_), steps=14); pg.wait_for_timeout(250)
    print("STEP7 DBG after move", pg.evaluate("({ds: dragState, flag: isDraggingDrawing, p2: {...drawings[0].p2}})"), flush=True)
    pg.mouse.up(); pg.wait_for_timeout(400)
    postDrag = rstate(0)["maxT"]
    pg.keyboard.press("Control+z"); pg.wait_for_timeout(500)
    undoT = rstate(0)["maxT"]
    pg.keyboard.press("Control+y"); pg.wait_for_timeout(500)
    redoT = rstate(0)["maxT"]
    check("Undo/Redo keeps future endTime exact", postDrag > preUndo and undoT == preUndo and redoT == postDrag,
          f"pre={preUndo} post={postDrag} undo={undoT} redo={redoT}")

    # ---- 8) Long position width handle into future (pixel-based clicks, hamesha on-screen) ----
    pg.evaluate("drawings = []; saveDrawings(); selectedDrawing = null; resetChartView();")
    pg.wait_for_timeout(800); wait_stable()
    info = last_info()
    iv = pg.evaluate("barIntervalSec()")
    n = info["n"]
    base = pg.evaluate("""(i) => { const c = state.candles[i]; const r = container.getBoundingClientRect();
      return [r.left + drawX(c.time), r.top + mainSeries.priceToCoordinate(c.close)]; }""", n - 60)
    pg.evaluate("setMode('long')")
    for (px, py) in [(base[0], base[1]), (base[0] + 120, base[1] - 80), (base[0] + 240, base[1] + 40)]:
        pg.mouse.click(px, py); pg.wait_for_timeout(300)
    pg.wait_for_timeout(600)
    g = pg.evaluate("""() => { const d = drawings[0]; if (!d) return null; const gg = posGeom(d); const lv = posLevels(d);
      return gg ? {xR: gg.xR, yMid: (Math.min(gg.yE, gg.yS, gg.yT) + Math.max(gg.yE, gg.yS, gg.yT)) / 2, endTime: lv.endTime} : null; }""")
    check("long created for width test", g is not None, f"g={g}")
    pg.evaluate(f"chart.timeScale().setVisibleLogicalRange({{from: {n-200}, to: {n+60}}})")
    pg.wait_for_timeout(500)
    g = pg.evaluate("""() => { const d = drawings[0]; const gg = posGeom(d);
      return {xR: gg.xR, yMid: (Math.min(gg.yE, gg.yS, gg.yT) + Math.max(gg.yE, gg.yS, gg.yT)) / 2}; }""")
    pg.evaluate("setMode('cursor'); selectedDrawing = null; drawDrawings();")
    pg.wait_for_timeout(300)
    info = last_info()
    drag(pg, *C(g["xR"], g["yMid"]), *C(info["paneW"] - 20, g["yMid"]))
    lv = pg.evaluate("""() => { const d = drawings[0]; const l = posLevels(d);
      return {endTime: l.endTime, xR: posGeom(d) ? posGeom(d).xR : null}; }""")
    info = last_info()
    check("pos width drag into future", lv["endTime"] > info["lastTime"] and lv["xR"] is not None,
          f"end={lv['endTime']} last={info['lastTime']} xR={lv['xR']}")
    pg.screenshot(path="/tmp/pos_future.png")

    # ---- 9) Unit checks + regressions ----
    info = last_info(); iv = pg.evaluate("barIntervalSec()")
    u = pg.evaluate("""() => { const ts = chart.timeScale(); const cs = state.candles;
      const last = cs[cs.length - 1]; const lx = ts.timeToCoordinate(last.time); const bs = barSpacingPx();
      const t = xToTimeSafe(lx + 5 * bs);
      const locked = magnetMode; magnetMode = 2;
      const sn = snapTP({time: last.time + 10 * barIntervalSec(), price: last.close + 50});
      magnetMode = locked;
      return {t, expect: last.time + 5 * barIntervalSec(), snTime: sn.time,
              axisNull: xToTimeSafe(ts.width() + 30)}; }""")
    check("xToTimeSafe == last + 5 intervals", u["t"] == u["expect"], f"{u}")
    check("strong magnet does not snap future time to last candle", u["snTime"] == info["lastTime"] + 10 * iv, f"sn={u['snTime']}")
    check("axis area still ignored", u["axisNull"] is None, f"{u['axisNull']}")
    pg.evaluate("drawings = []; saveDrawings(); setMode('trend');")
    cc = pg.evaluate("""() => state.candles.slice(-40).map(c => { const r = container.getBoundingClientRect();
      return [r.left + drawX(c.time), r.top + mainSeries.priceToCoordinate(c.close)]; })""")
    pg.mouse.click(cc[5][0], cc[5][1]); pg.wait_for_timeout(250)
    pg.mouse.click(cc[25][0], cc[25][1]); pg.wait_for_timeout(400)
    ntr = pg.evaluate("drawings.filter(d => d.type === 'trend').length")
    check("trend regression works", ntr == 1)
    badge = pg.evaluate("document.querySelector('#axisCd') ? getComputedStyle(document.querySelector('#axisCd')).display : 'none'")
    check("axis countdown badge still visible (S41)", badge == "block", badge)
    check("no page errors", len(page_errors) == 0, str(page_errors[:3]))

    print(f"TOTAL FAILS: {len(fails)} {fails}")
    b.close()
