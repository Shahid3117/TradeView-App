import re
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

    # ---- JS-created long drawing with STORED endTime (20 bars wide) ----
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
      const g = posGeom(d);
      return {n, iv, tf: state.tf, idx: idxAtTime(eC.time),
              state: JSON.parse(JSON.stringify({p1:d.p1,p2:d.p2,p3:d.p3,endTime:d.endTime})),
              xL:g.xL, xR:g.xR, w:g.xR-g.xL};
    }""")
    pg.wait_for_timeout(500)
    s0 = base["state"]
    def geom_js(extra=""):
        return pg.evaluate(f"""() => {{ const d = drawings.find(x => x.type==='long'); const g = posGeom(d); const lv = posLevels(d);
          return {{g, lv, st: JSON.parse(JSON.stringify({{p1:d.p1,p2:d.p2,p3:d.p3,endTime:d.endTime}})),
                   xStartStrict: posTimeX(d.p1.time), xEndStrict: posTimeX(d.endTime), {extra} }}; }}""")

    g0 = geom_js()
    check("baseline: xL==posTimeX(startTime) strict", abs(g0["g"]["xL"] - g0["xStartStrict"]) < 0.01, f"{g0['g']['xL']} vs {g0['xStartStrict']}")
    check("baseline: xR==posTimeX(endTime) strict", abs(g0["g"]["xR"] - g0["xEndStrict"]) < 0.01, f"{g0['g']['xR']} vs {g0['xEndStrict']}")
    check("baseline: startTime/endTime exposed", g0["g"]["startTime"] == s0["p1"]["time"] and g0["g"]["endTime"] == s0["endTime"] and g0["lv"]["startTime"] == s0["p1"]["time"], "")

    # ---- Zoom OUT wide: true width shrinks proportionally, NO 40px clamp, state exact ----
    pg.evaluate(f"chart.timeScale().setVisibleLogicalRange({{from: 0, to: {base['n'] + 600}}});")
    pg.wait_for_timeout(900)
    gz = geom_js()
    wz = gz["g"]["xR"] - gz["g"]["xL"]
    check("zoom-out: state times/prices EXACT unchanged", gz["st"] == s0, f"{gz['st']} vs {s0}")
    check("zoom-out: width shrinks (market anchored)", 0 < wz < g0["g"]["xR"] - g0["g"]["xL"], f"{g0['g']['xR']-g0['g']['xL']:.1f} -> {wz:.2f}")
    check("zoom-out: xR still == posTimeX(endTime) (no pixel clamp)", abs(gz["g"]["xR"] - gz["xEndStrict"]) < 0.01 and abs(gz["g"]["xL"] - gz["xStartStrict"]) < 0.01,
          f"xR={gz['g']['xR']:.2f} strict={gz['xEndStrict']:.2f} w={wz:.2f}")
    check("zoom-out: endTime NOT collapsed into startTime", gz["st"]["endTime"] > gz["st"]["p1"]["time"] and wz > 0.5, f"w={wz:.2f}")
    # hit spacing: hitXR = max(xR, xL+36)
    zones = pg.evaluate("""() => { const d = drawings.find(x => x.type==='long'); const g = posGeom(d);
      const r = container.getBoundingClientRect();
      const hitXR = Math.max(g.xR, g.xL + 36);
      const ev = (x,y) => ({clientX: r.left + x, clientY: r.top + y});
      const yMin = Math.min(g.yE,g.yS,g.yT), yMax = Math.max(g.yE,g.yS,g.yT);
      return {hitXR, xR: g.xR,
        tp: posZoneAt(d, ev(hitXR, g.yT)),
        sl: posZoneAt(d, ev(hitXR, g.yS)),
        width: posZoneAt(d, ev(hitXR, (yMin+yMax)/2)),
        body: posZoneAt(d, ev((g.xL+hitXR)/2, (g.yE+g.yT)/2))}; }""")
    check("zoom-out: right handles grabbable at min hit spacing (tp)", zones["tp"] == "tp", str(zones))
    check("zoom-out: width handle at hitXR", zones["width"] == "width", str(zones))
    check("zoom-out: body zone intact", zones["body"] == "body", str(zones))
    # compact mini mode kicks in when zoomed out (no full pills)
    recz = pg.evaluate("""() => {
      window.__rec = [];
      const old = dctx.fillText;
      dctx.fillText = function(t, ...a) { window.__rec.push([String(t), a[0], a[1], dctx.textAlign, dctx.font]); return old.call(this, t, ...a); };
      drawDrawings(); dctx.fillText = old;
      const badges = window.__rec.filter(t => /^(Target|Stop|Open PnL|Risk\\/reward|Qty:|R:R|1:|T |S )/.test(t[0]));
      const ps = chart.paneSize();
      return {badges, paneW: ps.width, paneH: ps.height};
    }""")
    ztexts = [t[0] for t in recz["badges"]]
    check("zoom-out: compact mode (no Open PnL/Amount pills)", not any("Open PnL:" in t or "Amount:" in t for t in ztexts), str(ztexts))
    check("zoom-out: mini R:R / zone labels present", any(re.match(r"^(R:R|1:|Target:|Stop:|T |S )", t) for t in ztexts), str(ztexts))
    pg.screenshot(path="/tmp/pos53_zoomout.png")

    # ---- Labels clamped + non-overlapping near top-right corner ----
    pg.evaluate(f"""() => {{ const d = drawings.find(x => x.type==='long');
      chart.timeScale().setVisibleLogicalRange({{from: {base['idx'] - 35}, to: {base['idx'] + 25}}}); }}""")
    pg.wait_for_timeout(800)
    for _ in range(3):
        moved = pg.evaluate("""() => { const d = drawings.find(x => x.type==='long'); const ts = chart.timeScale();
          const ps = chart.paneSize(); const g = posGeom(d); const bs = barSpacingPx();
          if (!bs) return 0;
          const shift = Math.round((g.xL - (ps.width - 190)) / bs);
          if (!shift) return 0;
          const vr = ts.getVisibleLogicalRange();
          ts.setVisibleLogicalRange({from: vr.from + shift, to: vr.to + shift});
          return shift; }""")
        pg.wait_for_timeout(350)
        if not moved: break
    pg.wait_for_timeout(400)
    rec = pg.evaluate("""() => {
      const d = drawings.find(x => x.type==='long');
      d.p2.price = mainSeries.coordinateToPrice(20);
      d.p3.price = mainSeries.coordinateToPrice(430);
      saveDrawings();
      const g0 = posGeom(d);
      window.__rects = []; window.__texts = [];
      const oRR = dctx.roundRect, oFT = dctx.fillText;
      if (oRR) dctx.roundRect = function(x,y,w2,h2,r) { window.__rects.push([x,y,w2,h2]); return oRR.call(this,x,y,w2,h2,r); };
      dctx.fillText = function(t,x,y) { window.__texts.push([String(t),x,y,dctx.textAlign,dctx.font]); return oFT.call(this,t,x,y); };
      drawDrawings();
      dctx.fillText = oFT; if (oRR) dctx.roundRect = oRR;
      const pills = window.__rects.filter(r => r[3] >= 15 && r[3] <= 60 && r[2] > 60);
      const badges = window.__texts.filter(t => /^(Target|Stop|Open PnL|Risk\\/reward|Qty:|R:R)/.test(t[0]));
      const widths = {};
      dctx.save();
      badges.forEach(t => { widths[t[0]] = (dctx.font = t[4], dctx.measureText(t[0]).width); });
      dctx.restore();
      return {pills, badges, widths, paneW: chart.paneSize().width, paneH: chart.paneSize().height,
              g: {xL:g0.xL, xR:g0.xR, yT:g0.yT, yE:g0.yE, yS:g0.yS, boxW: g0.xR-g0.xL}};
    }""")
    print("CORNER", rec["g"], "PILLS", rec["pills"], "BADGES", rec["badges"], flush=True)
    check("corner setup: box near right + TP near top", rec["g"]["boxW"] > 190 and rec["g"]["yT"] <= 26 and rec["g"]["xR"] > rec["paneW"] - 60, str(rec["g"]))
    check("pills drawn (top/bottom/centre)", len(rec["pills"]) >= 3, str(rec["pills"]))
    in_pane = all(r[0] >= -0.01 and r[1] >= -0.01 and r[0] + r[2] <= rec["paneW"] + 0.5 and r[1] + r[3] <= rec["paneH"] + 0.5 for r in rec["pills"][:3])
    check("pills clamped INSIDE pane (no off-screen clip)", in_pane, str(rec["pills"][:3]))
    def overlap(a, b):
        return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]
    noov = not any(overlap(rec["pills"][i], rec["pills"][j]) for i in range(min(3, len(rec["pills"]))) for j in range(i + 1, min(3, len(rec["pills"]))))
    check("pills do NOT overlap each other", noov, str(rec["pills"][:3]))
    check("top pill clamped left+top inside pane (x < xL, y at PAD)", len(rec["pills"]) >= 1 and rec["pills"][0][0] < rec["g"]["xL"] - 5 and rec["pills"][0][1] <= 7, f"pill={rec['pills'][:1]} xL={rec['g']['xL']:.0f} yT={rec['g']['yT']:.0f}")
    txt_ok = True; txt_info = []
    for (t, x, y, align, font) in rec["badges"]:
        tw = rec["widths"].get(t, 0)
        if align == "center":
            ok = (x - tw / 2 >= -0.5) and (x + tw / 2 <= rec["paneW"] + 0.5)
        else:
            ok = (x >= -0.5) and (x + tw <= rec["paneW"] + 0.5)
        ok = ok and (-0.5 <= y <= rec["paneH"] + 0.5)
        txt_ok = txt_ok and ok
        txt_info.append((t[:18], round(x), align, round(tw)))
    check("all badge texts inside pane horizontally", txt_ok and len(rec["badges"]) >= 4, str(txt_info))
    pg.screenshot(path="/tmp/pos53_corner.png")

    # ---- Entry/TP/SL lines aligned to snapshot (no floating strokes) ----
    segs = pg.evaluate("""() => {
      const d = drawings.find(x => x.type==='long'); const g = posGeom(d);
      window.__segs = []; window.__srects = [];
      let cur = null;
      const oM = dctx.moveTo, oL = dctx.lineTo, oSR = dctx.strokeRect;
      dctx.moveTo = function(x,y) { cur = [x,y]; return oM.call(this,x,y); };
      dctx.lineTo = function(x,y) { if (cur) window.__segs.push([cur[0],cur[1],x,y]); cur = [x,y]; return oL.call(this,x,y); };
      dctx.strokeRect = function(x,y,w2,h2) { window.__srects.push([x,y,w2,h2]); return oSR.call(this,x,y,w2,h2); };
      drawDrawings();
      dctx.moveTo = oM; dctx.lineTo = oL; dctx.strokeRect = oSR;
      return {segs: window.__segs, srects: window.__srects, g: {xL:g.xL,xR:g.xR,yE:g.yE,yS:g.yS,yT:g.yT}};
    }""")
    g = segs["g"]
    def approx(a, b, tol=0.6): return abs(a - b) <= tol
    entry_seg = [s for s in segs["segs"] if approx(s[1], s[3], 0.01) and approx(s[1], g["yE"]) and approx(min(s[0], s[2]), g["xL"]) and approx(max(s[0], s[2]), g["xR"])]
    check("entry line segment == (xL,yE)-(xR,yE) exact snapshot", len(entry_seg) >= 1, f"g={g} segs={segs['segs'][:6]}")
    tp_rect = [r for r in segs["srects"] if approx(r[0], g["xL"]) and approx(r[2], g["xR"] - g["xL"]) and approx(r[1], min(g["yE"], g["yT"]))]
    sl_rect = [r for r in segs["srects"] if approx(r[0], g["xL"]) and approx(r[2], g["xR"] - g["xL"]) and approx(r[1], min(g["yE"], g["yS"]))]
    check("TP/SL border rects span exact xL..xR at snapshot y", len(tp_rect) >= 1 and len(sl_rect) >= 1, f"srects={segs['srects']}")
    floating = [s for s in segs["segs"] if abs(s[3] - s[1]) < 0.01 and abs(s[2] - s[0]) > 30 and min(g["yE"], g["yS"], g["yT"]) - 1 <= s[1] <= max(g["yE"], g["yS"], g["yT"]) + 1
                and not (approx(min(s[0], s[2]), g["xL"], 1) and approx(max(s[0], s[2]), g["xR"], 1))]
    check("no detached floating horizontal strokes in box y-span", len(floating) == 0, str(floating[:4]))

    # ---- Real wheel zoom: redraw stays in sync, state invariant ----
    pg.evaluate(f"chart.timeScale().setVisibleLogicalRange({{from: {base['idx'] - 120}, to: {base['idx'] + 60}}});")
    pg.wait_for_timeout(800)
    gw1 = geom_js()
    wpos = C(min(gw1["g"]["xL"] + 90, 900), gw1["g"]["yE"])
    pg.mouse.move(*wpos)
    pg.mouse.wheel(0, -1500)
    pg.wait_for_timeout(180)
    pg.mouse.wheel(0, -1500)
    pg.wait_for_timeout(250)
    gw2 = geom_js()
    check("wheel zoom: state exact unchanged", gw2["st"] == gw1["st"], "")
    check("wheel zoom: geometry follows posTimeX immediately after", abs(gw2["g"]["xR"] - gw2["xEndStrict"]) < 0.6 and abs(gw2["g"]["xL"] - gw2["xStartStrict"]) < 0.6,
          f"xR={gw2['g']['xR']:.1f} strict={gw2['xEndStrict']:.1f} w {gw1['g']['xR']-gw1['g']['xL']:.0f}->{gw2['g']['xR']-gw2['g']['xL']:.0f}")
    check("RAF redraw helper present", pg.evaluate("typeof scheduleDrawingsRedraw === 'function'") == True, "")
    pg.screenshot(path="/tmp/pos53_wheel.png")

    # ---- TF change: strict interpolation on new candle grid, state unchanged ----
    cur_tf = pg.evaluate("state.tf")
    other_tf = "5m" if cur_tf != "5m" else "15m"
    before_tf = geom_js()
    pg.click(f'[data-tf="{other_tf}"]')
    pg.wait_for_function(f"state.tf === '{other_tf}' && state.candles.length > 50", timeout=60000)
    pg.wait_for_timeout(1500); wait_stable()
    gt = geom_js()
    check("TF change: state times/prices EXACT unchanged", gt["st"] == before_tf["st"], f"tf {cur_tf}->{other_tf}")
    check("TF change: xL/xR == posTimeX strict interpolation", abs(gt["g"]["xL"] - gt["xStartStrict"]) < 0.01 and abs(gt["g"]["xR"] - gt["xEndStrict"]) < 0.01,
          f"xL={gt['g']['xL']:.1f}/{gt['xStartStrict']:.1f} xR={gt['g']['xR']:.1f}/{gt['xEndStrict']:.1f}")
    check("TF change: width > 0 (no collapse)", gt["g"]["xR"] - gt["g"]["xL"] > 0.5, f"w={gt['g']['xR']-gt['g']['xL']:.2f}")
    pg.screenshot(path="/tmp/pos53_tf.png")

    # ---- UI creation seeds endTime (market anchored, visible default width) ----
    pg.evaluate("drawings = []; saveDrawings(); selectedDrawing = null;")
    pg.evaluate("chart.timeScale().scrollToPosition(chart.timeScale().scrollPosition() + 40, false);")
    pg.wait_for_timeout(600)
    info = pg.evaluate("""() => { const cs = state.candles; const n = cs.length;
      const eC = cs[n - 80]; const y = mainSeries.priceToCoordinate(eC.close);
      return {eT: eC.time, eP: eC.close, iv: barIntervalSec(),
              above: mainSeries.coordinateToPrice(y - 120), below: mainSeries.coordinateToPrice(y + 120)}; }""")
    pg.evaluate("setMode('long')")
    for (t, pr) in [(info["eT"], info["eP"]), (info["eT"], info["above"]), (info["eT"], info["below"])]:
        xy = pg.evaluate("""([t, pr]) => { const r = container.getBoundingClientRect();
          return [r.left + drawX(t), r.top + mainSeries.priceToCoordinate(pr)]; }""", [t, pr])
        pg.mouse.click(xy[0], xy[1]); pg.wait_for_timeout(300)
    pg.wait_for_timeout(600)
    created = pg.evaluate("""() => { const d = drawings.find(x => x.type==='long'); if (!d) return null;
      const g = posGeom(d), lv = posLevels(d);
      return {endTime: d.endTime, lvEnd: lv.endTime, maxPt: Math.max(d.p1.time, d.p2.time, d.p3.time),
              start: d.p1.time, w: g.xR - g.xL}; }""")
    check("UI creation: endTime stored & > start (same-bar clicks seeded)", bool(created) and created["endTime"] is not None and created["endTime"] > created["start"] and created["lvEnd"] == created["endTime"], str(created))
    check("UI creation: visible default width at creation zoom (~210px)", bool(created) and created["w"] > 140, str(created))

    check("no page errors", len(page_errors) == 0, str(page_errors[:3]))
    print(f"TOTAL FAILS: {len(fails)} {fails}")
    b.close()
