import json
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
    pg.wait_for_timeout(1000)
    last = None; stable = 0
    for _ in range(24):
        v = pg.evaluate("barSpacingPx()")
        if v and abs(v - (last or -1)) < 0.01:
            stable += 1
            if stable >= 2: break
        else: stable = 0
        last = v; pg.wait_for_timeout(300)
    pg.wait_for_timeout(300)
    rect0 = pg.evaluate("(() => { const r = container.getBoundingClientRect(); return [r.left, r.top]; })()")
    def C(gx, gy): return (rect0[0] + gx, rect0[1] + gy)

    base = pg.evaluate("""() => {
      drawings = []; selectedDrawing = null; saveDrawings();
      const cs = state.candles; const n = cs.length;
      const eC = cs[n - 80], iv = barIntervalSec();
      const yE = mainSeries.priceToCoordinate(eC.close);
      const d = {type:'long', posV:2,
        p1:{time:eC.time, price:eC.close},
        p2:{time:cs[n-70].time, price: mainSeries.coordinateToPrice(yE - 120)},
        p3:{time:cs[n-70].time, price: mainSeries.coordinateToPrice(yE + 120)},
        endTime: eC.time + 20 * iv, rr:1, accountSize:10000, riskMode:'percent', riskValue:1};
      drawings.push(d); selectedDrawing = d; saveDrawings(); drawDrawings();
      window.__probeD = d; window.__segs54 = [];
      const oM = dctx.moveTo, oL = dctx.lineTo;
      let cur = null;
      dctx.moveTo = function(x,y) { cur = [x,y]; return oM.call(this,x,y); };
      dctx.lineTo = function(x,y) { if (cur) window.__segs54.push([cur[0],cur[1],x,y]); cur = [x,y]; return oL.call(this,x,y); };
      drawDrawings();
      return {idx: idxAtTime(eC.time)};
    }""")
    pg.wait_for_timeout(500)

    def capture():
        return pg.evaluate("""() => { const d = window.__probeD; const lv = posLevels(d); const g = posGeom(d);
          return {state: JSON.parse(JSON.stringify({p1:d.p1,p2:d.p2,p3:d.p3,endTime:d.endTime})),
                  dev: {startTime: lv.startTime, endTime: lv.endTime, entryPrice: lv.entry, stopPrice: lv.sl, targetPrice: lv.tp},
                  g: {xL:g.xL,xR:g.xR,yE:g.yE,yT:g.yT,yS:g.yS},
                  scroll: chart.timeScale().scrollPosition(), flag: isDraggingDrawing}; }""")
    def sample():
        return pg.evaluate("""() => { const d = window.__probeD; const g = posGeom(d);
          const segs = window.__segs54.filter(s => Math.abs(s[3]-s[1]) < 0.01 && Math.abs(s[2]-s[0]) > 3);
          const last = segs[segs.length-1] || null;
          return {last, strict:{xL:g.xL,xR:g.xR,yE:g.yE},
                  scroll: chart.timeScale().scrollPosition(), flag: isDraggingDrawing}; }""")
    def segdiff(s):
        if not s["last"]: return (None, None, None)
        return (min(s["last"][0], s["last"][2]) - s["strict"]["xL"],
                max(s["last"][0], s["last"][2]) - s["strict"]["xR"],
                s["last"][1] - s["strict"]["yE"])
    def reset_view():
        pg.evaluate(f"chart.timeScale().setVisibleLogicalRange({{from: {base['idx'] - 130}, to: {base['idx'] + 40}}});")
        pg.wait_for_timeout(700)

    c0 = capture()
    print("DEV CHECK baseline:", json.dumps(c0["dev"]), flush=True)
    check("baseline: strict xL/xR + flag false", c0["flag"] == False, f"flag={c0['flag']}")
    s_ = sample(); dxL, dxR, dy = segdiff(s_)
    check("baseline: entry seg == strict snapshot", dxL is not None and abs(dxL) <= 1 and abs(dxR) <= 1 and abs(dy) <= 1, f"dxL={dxL} dxR={dxR} dy={dy}")

    # ---- (1) Pan from EMPTY area: chart pans, drawing state/dev-values identical, flag false ----
    g = c0["g"]; sx, sy = g["xL"] - 170, g["yE"]
    zone = pg.evaluate("""([x,y]) => { const d = window.__probeD; const r = container.getBoundingClientRect();
      return posZoneAt(d, {clientX: r.left + x, clientY: r.top + y}); }""", [sx, sy])
    check("panEmpty precondition: start point not on pos box", zone is None, f"zone={zone}")
    pg.mouse.move(*C(sx, sy)); pg.mouse.down(); pg.wait_for_timeout(100)
    pg.mouse.move(*C(sx + 150, sy + 25), steps=12)
    s_in = sample(); c_in = capture()
    dxL, dxR, dy = segdiff(s_in)
    check("panEmpty during: isDraggingDrawing false", s_in["flag"] == False and c_in["flag"] == False, f"flag={s_in['flag']}")
    check("panEmpty during: seg == strict (same-frame sync)", dxL is not None and abs(dxL) <= 2.5 and abs(dxR) <= 2.5 and abs(dy) <= 1, f"dxL={dxL} dxR={dxR} dy={dy}")
    pg.mouse.up(); pg.wait_for_timeout(400)
    c1 = capture()
    print("DEV CHECK after panEmpty:", json.dumps(c1["dev"]), flush=True)
    check("panEmpty: chart actually panned", abs(c1["scroll"] - c0["scroll"]) > 1, f"{c0['scroll']:.2f}->{c1['scroll']:.2f}")
    check("panEmpty: state + dev values IDENTICAL", c1["state"] == c0["state"] and c1["dev"] == c0["dev"], "")

    # ---- (2) Pan from BOX BODY: chart pans (Section 52), drawing anchored, flag false ----
    reset_view(); c2a = capture()
    g = c2a["g"]; bx, by = (g["xL"] + g["xR"]) / 2, (g["yE"] + g["yT"]) / 2
    zone = pg.evaluate("""([x,y]) => { const d = window.__probeD; const r = container.getBoundingClientRect();
      return posZoneAt(d, {clientX: r.left + x, clientY: r.top + y}); }""", [bx, by])
    check("panBody precondition: start on body zone", zone == "body", f"zone={zone}")
    pg.mouse.move(*C(bx, by)); pg.mouse.down(); pg.wait_for_timeout(100)
    pg.mouse.move(*C(bx + 140, by + 20), steps=12)
    s_in = sample()
    check("panBody during: isDraggingDrawing false (body=pan, no translate)", s_in["flag"] == False, f"flag={s_in['flag']}")
    pg.mouse.up(); pg.wait_for_timeout(400)
    c2 = capture()
    print("DEV CHECK after panBody:", json.dumps(c2["dev"]), flush=True)
    check("panBody: chart panned", abs(c2["scroll"] - c2a["scroll"]) > 1, f"{c2a['scroll']:.2f}->{c2['scroll']:.2f}")
    check("panBody: state + dev values IDENTICAL (anchored)", c2["state"] == c2a["state"] and c2["dev"] == c2a["dev"], "")
    s_ = sample(); dxL, dxR, dy = segdiff(s_)
    check("panBody: seg == strict after pan", dxL is not None and abs(dxL) <= 1 and abs(dxR) <= 1, f"dxL={dxL} dxR={dxR}")

    # ---- (3) Phantom point (p2.time outside box): drag there must PAN chart, never move drawing ----
    reset_view()
    pg.evaluate("""() => { const d = window.__probeD;
      d.endTime = d.p1.time + 5 * barIntervalSec();
      selectedDrawing = d; saveDrawings(); drawDrawings(); }""")
    pg.wait_for_timeout(400)
    c3a = capture()
    ph = pg.evaluate("""() => { const d = window.__probeD; const g = posGeom(d); const r = container.getBoundingClientRect();
      const xP = drawX(d.p2.time);
      return {xP, yT: g.yT, xR: g.xR, zone: posZoneAt(d, {clientX: r.left + xP, clientY: r.top + g.yT}),
              hh: handleHit({clientX: r.left + xP, clientY: r.top + g.yT})}; }""")
    check("phantom precondition: stored p2 outside box, no zone/handle", ph["zone"] is None and ph["hh"] == -1 and ph["xP"] > ph["xR"] + 15, str(ph))
    pg.mouse.move(*C(ph["xP"], ph["yT"])); pg.mouse.down(); pg.wait_for_timeout(100)
    pg.mouse.move(*C(ph["xP"] + 80, ph["yT"] - 30), steps=12)
    s_in = sample()
    check("phantom during: isDraggingDrawing false", s_in["flag"] == False, f"flag={s_in['flag']}")
    pg.mouse.up(); pg.wait_for_timeout(400)
    c3 = capture()
    print("DEV CHECK after phantom drag:", json.dumps(c3["dev"]), flush=True)
    check("phantom: chart panned instead of moving drawing", abs(c3["scroll"] - c3a["scroll"]) > 1, f"{c3a['scroll']:.2f}->{c3['scroll']:.2f}")
    check("phantom: state + dev values IDENTICAL (no drift)", c3["state"] == c3a["state"] and c3["dev"] == c3a["dev"], "")

    # ---- (4) Real handle drag still works + flag lifecycle ----
    reset_view(); c4a = capture()
    g = c4a["g"]
    pg.mouse.move(*C(g["xL"], g["yT"])); pg.mouse.down(); pg.wait_for_timeout(120)
    pg.mouse.move(*C(g["xL"], g["yT"] - 35), steps=8)
    s_in = sample(); c_in = capture()
    check("handle drag: isDraggingDrawing true while down", s_in["flag"] == True, f"flag={s_in['flag']}")
    pg.mouse.up(); pg.wait_for_timeout(400)
    c4 = capture()
    check("handle drag: TP price changed (adjust works)", c4["dev"]["targetPrice"] != c4a["dev"]["targetPrice"], f"{c4a['dev']['targetPrice']}->{c4['dev']['targetPrice']}")
    check("handle drag: chart did NOT pan + flag cleared", abs(c4["scroll"] - c4a["scroll"]) < 0.01 and c4["flag"] == False, f"scroll {c4a['scroll']:.2f}->{c4['scroll']:.2f} flag={c4['flag']}")

    # ---- (5) Wheel zoom: sync + state identical ----
    c5a = capture(); g = c5a["g"]
    pg.mouse.move(*C(min(g["xL"] + 80, 900), g["yE"]))
    pg.mouse.wheel(0, -1400); pg.wait_for_timeout(200)
    pg.mouse.wheel(0, -1400); pg.wait_for_timeout(350)
    c5 = capture(); s_ = sample(); dxL, dxR, dy = segdiff(s_)
    print("DEV CHECK after wheel:", json.dumps(c5["dev"]), flush=True)
    check("wheel: state + dev IDENTICAL", c5["state"] == c5a["state"] and c5["dev"] == c5a["dev"], "")
    check("wheel: seg == strict posTimeX/priceToCoordinate", dxL is not None and abs(dxL) <= 1.5 and abs(dxR) <= 1.5 and abs(dy) <= 1, f"dxL={dxL} dxR={dxR} dy={dy}")

    # ---- (6) posTimeX fallbacks: between-bars interpolation + future/past extrapolation ----
    fb = pg.evaluate("""() => { const cs = state.candles; const n = cs.length; const iv = barIntervalSec(); const bs = barSpacingPx();
      const tA = cs[n-50].time, tB = cs[n-49].time, tMid = tA + Math.round((tB - tA) / 2);
      const xa = posTimeX(tA), xb = posTimeX(tB), xm = posTimeX(tMid);
      const xLast = posTimeX(cs[n-1].time), xFut = posTimeX(cs[n-1].time + 12 * iv);
      const xFirst = posTimeX(cs[0].time), xPast = posTimeX(cs[0].time - 5 * iv);
      return {xa, xb, xm, xLast, xFut, xFirst, xPast, bs,
              nativeMid: (() => { try { return chart.timeScale().timeToCoordinate(tMid); } catch(e) { return null; } })()}; }""")
    print("FALLBACK", fb, flush=True)
    check("between-bars: posTimeX interpolates proportionally", fb["xa"] is not None and fb["xm"] is not None and fb["xa"] < fb["xm"] < fb["xb"] and abs(fb["xm"] - (fb["xa"] + fb["xb"]) / 2) < 0.6, str(fb))
    check("future whitespace: extrapolation finite & proportional", fb["xFut"] is not None and fb["xFut"] > fb["xLast"] and abs(fb["xFut"] - fb["xLast"] - 12 * fb["bs"]) < fb["bs"] * 0.6, str(fb))
    check("past whitespace: extrapolation finite & proportional", fb["xPast"] is not None and fb["xPast"] < fb["xFirst"] and abs(fb["xFirst"] - fb["xPast"] - 5 * fb["bs"]) < fb["bs"] * 0.6, str(fb))

    # ---- (7) TF change: state identical + strict ----
    cur_tf = pg.evaluate("state.tf"); other_tf = "5m" if cur_tf != "5m" else "15m"
    c7a = capture()
    pg.click(f'[data-tf="{other_tf}"]')
    pg.wait_for_function(f"state.tf === '{other_tf}' && state.candles.length > 50", timeout=60000)
    pg.wait_for_timeout(1500)
    c7 = capture()
    print("DEV CHECK after TF:", json.dumps(c7["dev"]), flush=True)
    check("TF change: state + dev IDENTICAL", c7["state"] == c7a["state"] and c7["dev"] == c7a["dev"], f"{cur_tf}->{other_tf}")
    strict = pg.evaluate("""() => { const d = window.__probeD; const g = posGeom(d);
      return {dxL: Math.abs(g.xL - posTimeX(d.p1.time)), dxR: Math.abs(g.xR - posTimeX(d.endTime)), w: g.xR - g.xL}; }""")
    check("TF change: xL/xR == posTimeX strict, width>0", strict["dxL"] < 0.01 and strict["dxR"] < 0.01 and strict["w"] > 0.5, str(strict))
    pg.screenshot(path="/tmp/pos54_tf.png")

    check("no page errors", len(page_errors) == 0, str(page_errors[:3]))
    print(f"TOTAL FAILS: {len(fails)} {fails}")
    b.close()
