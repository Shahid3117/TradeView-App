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

    def record_badges():
        return pg.evaluate("""() => {
          window.__rec = [];
          const old = dctx.fillText;
          dctx.fillText = function(t, ...a) { window.__rec.push(String(t)); return old.call(this, t, ...a); };
          drawDrawings();
          dctx.fillText = old;
          const texts = window.__rec.filter(t => /^(Target|Stop|Open PnL|Risk\/reward|Qty:|R:R)/.test(t));
          const d = drawings.find(x => x.type === 'long' || x.type === 'short');
          let exp = null;
          if (d) {
            const lv = posLevels(d), st = posSettingsOf(d), calc = posCalc(d, lv, st);
            const lc = state.candles[state.candles.length - 1].close;
            const dir = d.type === 'short' ? -1 : 1;
            exp = {type: d.type, entry: lv.entry, tp: lv.tp, sl: lv.sl, rr: lv.rr,
                   pnl: calc.units != null ? dir * (lc - lv.entry) * calc.units : null,
                   units: calc.units, riskAmt: calc.riskAmt, rewardAmt: calc.rewardAmt};
          }
          return {texts, exp};
        }""")

    def create_pos(kind):
        pg.evaluate("drawings = []; saveDrawings(); selectedDrawing = null;")
        pg.evaluate("chart.timeScale().scrollToPosition(chart.timeScale().scrollPosition() + 40, false);")
        pg.wait_for_timeout(600)
        info = pg.evaluate("""() => { const cs = state.candles; const n = cs.length;
          const entryC = cs[n - 80];
          const y = mainSeries.priceToCoordinate(entryC.close);
          return {entryT: entryC.time, entryP: entryC.close, lastT: cs[n - 1].time,
                  iv: barIntervalSec(),
                  above: mainSeries.coordinateToPrice(y - 120), below: mainSeries.coordinateToPrice(y + 120),
                  aboveS: mainSeries.coordinateToPrice(y - 55), belowS: mainSeries.coordinateToPrice(y + 55)}; }""")
        eT, eP = info["entryT"], info["entryP"]
        if kind == "long":
            seq = [(eT, eP), (info["lastT"] + 22 * info["iv"], info["above"]), (info["lastT"] + 30 * info["iv"], info["belowS"])]
        else:
            seq = [(eT, eP), (info["lastT"] + 30 * info["iv"], info["below"]), (info["lastT"] + 22 * info["iv"], info["aboveS"])]
        pg.evaluate(f"setMode('{kind}')")
        for (t, pr) in seq:
            xy = pg.evaluate("""([t, pr]) => { const r = container.getBoundingClientRect();
              return [r.left + drawX(t), r.top + mainSeries.priceToCoordinate(pr)]; }""", [t, pr])
            pg.mouse.click(xy[0], xy[1]); pg.wait_for_timeout(300)
        pg.wait_for_timeout(600)

    # ---- 1) Long pill badges (format + Open PnL math) ----
    create_pos("long")
    r = record_badges()
    print("LONG BADGES", r["texts"], "EXP", r["exp"], flush=True)
    tg = r["texts"]
    top_ok = tg and re.match(r"^Target: [\d,]+(\.\d+)? \(\d+(\.\d+)?%\) [\d,]+(\.\d+)?, Amount: [\d,]+$", tg[0])
    bot_ok = len(tg) > 1 and tg[1].startswith("Stop:") and "Amount:" in tg[1]
    pnl_txt = next((t for t in tg if t.startswith("Open PnL:")), None)
    rr_txt = next((t for t in tg if t.startswith("Risk/reward ratio:")), None)
    pnl_val = None
    if pnl_txt:
        m = re.search(r"Open PnL: (-?[\d,]+(\.\d+)?), Qty: (.+)$", pnl_txt)
        if m: pnl_val = float(m.group(1).replace(",", ""))
    check("long top badge = Target pill format", bool(top_ok), tg[0] if tg else "none")
    check("long bottom badge = Stop pill format", bool(bot_ok), tg[1] if len(tg) > 1 else "none")
    check("center pill Open PnL math exact", pnl_val is not None and r["exp"] and abs(pnl_val - r["exp"]["pnl"]) < 0.02 and ", Qty: " in pnl_txt,
          f"txt={pnl_txt} expPnl={r['exp'] and r['exp']['pnl']}")
    check("center pill Risk/reward ratio", bool(rr_txt) and r["exp"] and abs(float(rr_txt.split(": ")[1]) - r["exp"]["rr"]) < 0.011, str(rr_txt))
    pg.screenshot(path="/tmp/pos46_long.png")

    # ---- 2) Settings toggles drive badges ----
    pg.evaluate("const d = drawings.find(x => x.type === 'long'); d.posShowMoney = false; saveDrawings();")
    pg.wait_for_timeout(300)
    r2 = record_badges()
    check("showMoney off: no Amount/% in badges", not any("Amount:" in t or "(%" in t or "% " in t or "(%" in t for t in r2["texts"]) and any(t.startswith("Qty:") for t in r2["texts"]), str(r2["texts"]))
    pg.evaluate("const d = drawings.find(x => x.type === 'long'); d.posShowMoney = true; d.posCompact = true; saveDrawings();")
    pg.wait_for_timeout(300)
    cc = pg.evaluate("posSettingsOf(drawings.find(x => x.type === 'long')).compact")
    r3 = record_badges()
    check("compact: pills off, mini badge/text mode", cc == True and not any("Open PnL:" in t or "Amount:" in t for t in r3["texts"]), f"compact={cc} texts={r3['texts']}")
    pg.evaluate("const d = drawings.find(x => x.type === 'long'); d.posCompact = false; d.hideLabels = true; saveDrawings();")
    pg.wait_for_timeout(300)
    r4 = record_badges()
    check("hideLabels hides all pos badges", not any(t.startswith(("Target:", "Stop:", "Open PnL:")) for t in r4["texts"]), str(r4["texts"]))

    # ---- 3) Short pill badges swapped ----
    pg.evaluate("const d = drawings.find(x => x.type === 'long'); d.hideLabels = false; saveDrawings(); drawings = drawings.filter(x => x.type !== 'long'); saveDrawings();")
    create_pos("short")
    r5 = record_badges()
    print("SHORT BADGES", r5["texts"], flush=True)
    check("short top badge = Stop, bottom = Target", len(r5["texts"]) >= 2 and r5["texts"][0].startswith("Stop:") and r5["texts"][1].startswith("Target:"),
          str(r5["texts"][:2]))
    pg.screenshot(path="/tmp/pos46_short.png")
    pg.evaluate("drawings = []; saveDrawings();")
    create_pos("long")
    pg.wait_for_timeout(400)

    # ---- 4) Anchoring: zoom / pan / TF switch / live ticks — prices+times invariant ----
    def snap():
        return pg.evaluate("""() => { const d = drawings.find(x => x.type === 'long'); const lv = posLevels(d); const g = posGeom(d);
          return {entry: lv.entry, tp: lv.tp, sl: lv.sl, p1: {...d.p1}, p2: {...d.p2}, p3: {...d.p3},
                  xL: g.xL, x1draw: drawX(d.p1.time)}; }""")
    s0 = snap()
    idx = pg.evaluate("(t) => idxAtTime(t)", s0["p1"]["time"])
    pg.evaluate(f"chart.timeScale().setVisibleLogicalRange({{from: {idx - 130}, to: {idx - 25}}});")
    pg.wait_for_timeout(800)
    s1 = snap()
    check("zoom-in: market coords invariant", s1["entry"] == s0["entry"] and s1["tp"] == s0["tp"] and s1["sl"] == s0["sl"] and s1["p1"] == s0["p1"] and s1["p2"] == s0["p2"] and s1["p3"] == s0["p3"],
          f"xL {s0['xL']:.1f}->{s1['xL']:.1f}")
    check("zoom-in: x recomputed from time (no freeze)", abs(s1["xL"] - s1["x1draw"]) < 2 and s1["xL"] != s0["xL"], f"xL={s1['xL']} drawX={s1['x1draw']}")
    pg.evaluate("resetChartView();")
    pg.wait_for_timeout(1000); wait_stable()
    s2 = snap()
    check("reset view: coords restored", s2["entry"] == s0["entry"] and s2["p1"] == s0["p1"], f"xL {s0['xL']:.1f} vs {s2['xL']:.1f}")
    off0 = pg.evaluate("chart.timeScale().scrollPosition()")
    pg.evaluate("chart.timeScale().scrollToPosition(chart.timeScale().scrollPosition() + 12, false);")
    pg.wait_for_timeout(700)
    s3 = snap()
    check("pan rightOffset: prices/times invariant", s3["entry"] == s0["entry"] and s3["tp"] == s0["tp"] and s3["p1"] == s0["p1"] and s3["p2"] == s0["p2"])
    pg.evaluate(f"chart.timeScale().scrollToPosition({off0}, false);")
    pg.wait_for_timeout(600)
    pg.click('[data-tf="5m"]')
    pg.wait_for_function("state.tf === '5m' && state.candles.length > 50", timeout=60000)
    pg.wait_for_timeout(1200); wait_stable()
    s4 = snap()
    check("TF switch 5m: anchored, drawX valid", s4["entry"] == s0["entry"] and s4["tp"] == s0["tp"] and s4["x1draw"] is not None, f"x1={s4['x1draw']}")
    pg.click('[data-tf="15m"]')
    pg.wait_for_function("state.tf === '15m' && state.candles.length > 100", timeout=60000)
    pg.wait_for_timeout(1200); wait_stable()
    pg.wait_for_timeout(3500)
    s5 = snap()
    check("live ticks: points never drift", s5["p1"] == s0["p1"] and s5["p2"] == s0["p2"] and s5["p3"] == s0["p3"] and s5["entry"] == s0["entry"])

    # ---- 5) Lock blocks drags, still anchored ----
    pg.evaluate("selectedDrawing = drawings.find(x => x.type === 'long'); showDrawProps();")
    pg.wait_for_timeout(300)
    pg.click("#fbLockBtn"); pg.wait_for_timeout(300)
    locked = pg.evaluate("selectedDrawing.locked")
    g = pg.evaluate("""() => { const gg = posGeom(drawings.find(x => x.type === 'long'));
      return {mx: (gg.xL + gg.xR) / 2, my: gg.yE}; }""")
    pg.mouse.move(*C(g["mx"], g["my"])); pg.mouse.down(); pg.wait_for_timeout(150)
    pg.mouse.move(*C(g["mx"] + 130, g["my"] + 30), steps=10); pg.wait_for_timeout(200); pg.mouse.up(); pg.wait_for_timeout(400)
    s6 = snap()
    check("locked: drag attempt does not move drawing", locked == True and s6["p1"] == s0["p1"] and s6["p2"] == s0["p2"] and s6["p3"] == s0["p3"])
    pg.click("#fbLockBtn"); pg.wait_for_timeout(300)

    # ---- 6) Persistence + Undo ----
    pg.reload()
    pg.wait_for_function("state.candles.length > 100 && !document.querySelector('#loader').classList.contains('show')", timeout=90000)
    pg.wait_for_timeout(1000); wait_stable()
    s7 = snap()
    check("reload persistence: exact points", s7["p1"] == s0["p1"] and s7["p2"] == s0["p2"] and s7["p3"] == s0["p3"] and s7["entry"] == s0["entry"])
    pg.evaluate("setMode('cursor'); selectedDrawing = drawings.find(x => x.type === 'long'); showDrawProps(); drawDrawings();")
    pg.wait_for_timeout(300)
    g = pg.evaluate("""() => { const gg = posGeom(drawings.find(x => x.type === 'long'));
      return {xR: gg.xL, yT: gg.yT}; }""")
    tp_before = pg.evaluate("posLevels(drawings.find(x => x.type === 'long')).tp")
    pg.mouse.move(*C(g["xR"], g["yT"])); pg.mouse.down(); pg.wait_for_timeout(150)
    pg.mouse.move(*C(g["xR"], g["yT"] - 35), steps=8); pg.wait_for_timeout(200); pg.mouse.up(); pg.wait_for_timeout(400)
    tp_after = pg.evaluate("posLevels(drawings.find(x => x.type === 'long')).tp")
    pg.keyboard.press("Control+z"); pg.wait_for_timeout(500)
    tp_undo = pg.evaluate("posLevels(drawings.find(x => x.type === 'long')).tp")
    check("TP drag works + Ctrl+Z restores exact", tp_after != tp_before and abs(tp_undo - tp_before) < 1e-9, f"{tp_before}->{tp_after} undo={tp_undo}")

    check("no page errors", len(page_errors) == 0, str(page_errors[:3]))
    print(f"TOTAL FAILS: {len(fails)} {fails}")
    b.close()
