from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8000/"
fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra else ""), flush=True)
    if not cond: fails.append(name)

with sync_playwright() as p:
    b = p.chromium.launch()

    # ---------- Migration check (fresh context, stored defaultRR=2) ----------
    ctx0 = b.new_context(viewport={"width": 1400, "height": 850})
    pg0 = ctx0.new_page()
    pg0.goto(URL)
    pg0.wait_for_function("state.candles.length > 50", timeout=90000)
    pg0.evaluate("""() => { localStorage.setItem("tv_pos_defaults", JSON.stringify({defaultRR: 2, accountSize: 5000}));
      localStorage.removeItem("tv_pos_rr1"); }""")
    mig = pg0.evaluate("""() => { const d = posDefaults();
      return {rr: d.defaultRR, acc: d.accountSize,
              stored: JSON.parse(localStorage.getItem("tv_pos_defaults")).defaultRR,
              flag: localStorage.getItem("tv_pos_rr1")}; }""")
    check("migration: stored RR 2 -> 1, other defaults kept", mig["rr"] == 1 and mig["acc"] == 5000 and mig["stored"] == 1 and mig["flag"] == "1", str(mig))
    ctx0.close()

    # ---------- Main flow ----------
    ctx = b.new_context(viewport={"width": 1400, "height": 850})
    pg = ctx.new_page()
    page_errors = []
    pg.on("pageerror", lambda e: page_errors.append(str(e)) if "WebSocket" not in str(e) and "favicon" not in str(e) else None)
    pg.goto(URL)
    pg.wait_for_function("state.candles.length > 100 && !document.querySelector('#loader').classList.contains('show')", timeout=90000)
    pg.wait_for_timeout(1200)
    check("BASE defaultRR is 1", pg.evaluate("posDefaults().defaultRR") == 1)

    def click_at_time_price(t, price):
        xy = pg.evaluate("""([t, pr]) => { const r = container.getBoundingClientRect();
          return [r.left + drawX(t), r.top + mainSeries.priceToCoordinate(pr)]; }""", [t, price])
        pg.mouse.click(xy[0], xy[1]); pg.wait_for_timeout(320)

    def last_pos():
        return pg.evaluate("""() => { const ds = drawings.filter(d => d.type === 'long' || d.type === 'short');
          const d = ds[ds.length - 1]; if (!d) return null;
          const lv = posLevels(d);
          return {type: d.type, entry: d.p1.price, tp: d.p2.price, sl: d.p3.price,
                  rr: lv ? lv.rr : null, drr: d.rr}; }""")
    def approx(a, bb, tol_ratio=0.002):
        return abs(a - bb) <= max(abs(bb) * tol_ratio, 1e-9)

    cs = pg.evaluate("[state.candles[state.candles.length-40].time, state.candles[state.candles.length-40].close, state.candles[state.candles.length-18].time, state.candles[state.candles.length-18].close]")
    tE, pE = cs[0], cs[1]
    tT = cs[2]

    # --- LONG 3-click: stop click deliberately close (would be ~1:10 risk:reward) ---
    pg.evaluate("setMode('long')"); pg.wait_for_timeout(250)
    click_at_time_price(tE, pE)
    click_at_time_price(tT, pE * 1.01)
    click_at_time_price(tT, pE * 0.999)   # galat/close stop click
    pg.wait_for_timeout(700)
    L = last_pos()
    exp_sl = pE - (pE * 1.01 - pE)
    check("long created", L is not None and L["type"] == "long", str(L))
    check("long SL auto-mirrored to 1:1", approx(L["sl"], exp_sl, 0.003), f"sl={L['sl']:.2f} expected={exp_sl:.2f} entry={L['entry']:.2f} tp={L['tp']:.2f}")
    check("long RR badge = 1", approx(L["rr"], 1.0, 0.01), str(L["rr"]))
    pg.screenshot(path="/tmp/pos50_long.png")

    # --- Adjust after placement: drag stop zone down -> SL price ghate, RR < 1 ---
    sl_before = L["sl"]
    xy = pg.evaluate("""() => { const d = drawings.filter(x => x.type === 'long').pop();
      const g = posGeom(d); const r = container.getBoundingClientRect();
      return [r.left + g.xL + 40, r.top + g.yS]; }""")
    pg.mouse.move(xy[0], xy[1]); pg.mouse.down(); pg.wait_for_timeout(150)
    pg.mouse.move(xy[0], xy[1] + 36, steps=8); pg.wait_for_timeout(200); pg.mouse.up(); pg.wait_for_timeout(500)
    L2 = last_pos()
    check("SL zone drag adjusts after 1:1 placement", L2["sl"] < sl_before and L2["rr"] < 1, f"sl {sl_before:.2f} -> {L2['sl']:.2f}, rr={L2['rr']:.3f}")
    try:
        pg.keyboard.press("Control+z"); pg.wait_for_timeout(500)
    except Exception:
        pass

    # --- SHORT 3-click: stop click far above (would be tiny RR) ---
    pg.evaluate("setMode('short')"); pg.wait_for_timeout(250)
    click_at_time_price(tE, pE)
    click_at_time_price(tT, pE * 0.99)
    click_at_time_price(tT, pE * 1.002)
    pg.wait_for_timeout(700)
    S = last_pos()
    exp_sl_s = pE + (pE - pE * 0.99)
    check("short SL auto-mirrored to 1:1", S is not None and S["type"] == "short" and approx(S["sl"], exp_sl_s, 0.003), f"sl={S['sl']:.2f} expected={exp_sl_s:.2f}")
    check("short RR = 1", approx(S["rr"], 1.0, 0.01), str(S["rr"]))
    pg.screenshot(path="/tmp/pos50_short.png")

    # --- Early finish (1 click + Enter) -> symmetric 1:1 ---
    pg.evaluate("drawings = drawings.filter(d => d.type !== 'long' && d.type !== 'short'); saveDrawings(); setMode('long')")
    pg.wait_for_timeout(250)
    click_at_time_price(tE, pE)
    pg.keyboard.press("Enter"); pg.wait_for_timeout(700)
    E1 = last_pos()
    check("early-finish 1-click is 1:1", E1 is not None and approx(E1["rr"], 1.0, 0.01)
          and approx(abs(E1["tp"] - E1["entry"]), abs(E1["entry"] - E1["sl"]), 0.01), str(E1))

    # --- Stored defaultRR respected (2 -> SL at half TP distance) ---
    pg.evaluate("""() => { localStorage.setItem("tv_pos_defaults", JSON.stringify({defaultRR: 2})); }""")
    pg.evaluate("setMode('long')"); pg.wait_for_timeout(250)
    click_at_time_price(tE, pE)
    click_at_time_price(tT, pE * 1.01)
    click_at_time_price(tT, pE * 0.999)
    pg.wait_for_timeout(700)
    R2 = last_pos()
    check("stored defaultRR=2 respected (flag ke baad)", R2 is not None and approx(R2["rr"], 2.0, 0.01), str(R2))
    pg.evaluate("localStorage.removeItem('tv_pos_defaults')")

    check("no page errors", len(page_errors) == 0, str(page_errors[:3]))
    print(f"TOTAL FAILS: {len(fails)} {fails}")
    b.close()
