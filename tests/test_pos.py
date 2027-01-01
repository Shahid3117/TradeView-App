from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto("http://127.0.0.1:8000/", wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(800)

    def chart_rect():
        return page.evaluate("(() => { const r = document.querySelector('#chart').getBoundingClientRect(); return {x:r.x, y:r.y, w:r.width, h:r.height}; })()")
    def at(fx, fy):
        r = chart_rect()
        return (r["x"] + r["w"] * fx, r["y"] + r["h"] * fy)
    def levels(t):
        return page.evaluate("""(t) => { const d = drawings.find(x => x.type === t); if (!d) return null; const lv = posLevels(d); return {entry: lv.entry, sl: lv.sl, tp: lv.tp, rr: lv.rr, endTime: lv.endTime, risk: lv.risk, tpPrice: d.tpPrice ?? null, storedEnd: d.endTime ?? null, p1: d.p1, p2: d.p2}; }""", t)
    def pt_client(t, kind):
        return page.evaluate("""([t, kind]) => { const d = drawings.find(x => x.type === t); const g = posGeom(d); const r = container.getBoundingClientRect(); const yMid = (Math.min(g.yE,g.yS,g.yT)+Math.max(g.yE,g.yS,g.yT))/2; const m = {tp:[g.xR,g.yT], sl:[g.xR,g.yS], entryR:[g.xR,g.yE], entryL:[g.xL,g.yE], width:[g.xR,yMid], body:[(g.xL+g.xR)/2,(g.yE+g.yT)/2], bodyLow:[g.xL+30,(g.yE+g.yS)/2]}; const q = m[kind]; return {x: r.left+q[0], y: r.top+q[1]}; }""", [t, kind])
    def drag(t, kind, dx, dy, mid_check=None):
        s = pt_client(t, kind)
        page.mouse.move(s["x"], s["y"])
        page.wait_for_timeout(120)
        page.mouse.down()
        page.mouse.move(s["x"] + dx, s["y"] + dy, steps=10)
        page.wait_for_timeout(150)
        mid = mid_check() if mid_check else None
        page.mouse.up()
        page.wait_for_timeout(350)
        return mid

    # --- create LONG ---
    page.evaluate("setMode('long')")
    x1, y1 = at(0.35, 0.52); x2, y2 = at(0.46, 0.64)
    page.mouse.click(x1, y1); page.wait_for_timeout(150); page.mouse.click(x2, y2); page.wait_for_timeout(400)
    L0 = levels("long")
    ok("long created with derived TP (1:2)", L0 and L0["tp"] > L0["entry"] > L0["sl"] and abs(L0["rr"] - 2) < 0.01, str(L0)[:130])
    page.screenshot(path="/tmp/pos_selected.png")

    # --- cursor feedback on hover ---
    s = pt_client("long", "tp")
    page.mouse.move(s["x"], s["y"]); page.wait_for_timeout(250)
    cur = page.evaluate("[...document.querySelectorAll('#chart canvas')].map(c => c.style.cursor).concat([document.querySelector('#chart').style.cursor])")
    ok("hover TP handle -> ns-resize", "ns-resize" in cur, str(cur))
    s = pt_client("long", "width")
    page.mouse.move(s["x"], s["y"]); page.wait_for_timeout(250)
    cur = page.evaluate("[...document.querySelectorAll('#chart canvas')].map(c => c.style.cursor).concat([document.querySelector('#chart').style.cursor])")
    ok("hover right edge -> ew-resize", "ew-resize" in cur, str(cur))
    s = pt_client("long", "bodyLow")
    page.mouse.move(s["x"], s["y"]); page.wait_for_timeout(250)
    cur = page.evaluate("[...document.querySelectorAll('#chart canvas')].map(c => c.style.cursor).concat([document.querySelector('#chart').style.cursor])")
    ok("hover body -> grab", "grab" in cur, str(cur))
    page.screenshot(path="/tmp/pos_hover.png")
    hx, hy = at(0.15, 0.20)
    page.mouse.move(hx, hy); page.wait_for_timeout(250)
    cur = page.evaluate("[...document.querySelectorAll('#chart canvas')].map(c => c.style.cursor).concat([document.querySelector('#chart').style.cursor])")
    ok("hover empty -> cursor reset", all(c in ("", "crosshair") for c in cur), str(cur))

    # --- TP handle drag (up = price up for long) + pan disabled + live RR ---
    exp_tp = page.evaluate("(() => { const d = drawings.find(x => x.type === 'long'); return mainSeries.coordinateToPrice(posGeom(d).yT - 60); })()")
    def mid_tp():
        pan = page.evaluate("chart.options().handleScroll.pressedMouseMove")
        lv = levels("long")
        return {"pan": pan, "rr": lv["rr"], "tp": lv["tp"]}
    mid = drag("long", "tp", 0, -60, mid_check=mid_tp)
    L1 = levels("long")
    ok("TP drag: pan disabled mid-drag", mid and mid["pan"] == False, str(mid))
    ok("TP drag: live RR changed mid-drag", mid and abs(mid["rr"] - 2) > 0.05, str(mid))
    ok("TP independent: tpPrice stored, tp matches drag target", L1["tpPrice"] is not None and abs(L1["tp"] - exp_tp) < L1["risk"] * 0.06, f"tp={L1['tp']:.2f} exp={exp_tp:.2f}")
    ok("TP drag: entry & SL unchanged", L1["entry"] == L0["entry"] and L1["sl"] == L0["sl"])
    ok("pan re-enabled after mouseup", page.evaluate("chart.options().handleScroll.pressedMouseMove") == True)

    # --- SL handle drag (down) ---
    drag("long", "sl", 0, 45)
    L2 = levels("long")
    ok("SL drag: sl decreased, TP & Entry fixed", L2["sl"] < L1["sl"] and L2["tp"] == L1["tp"] and L2["entry"] == L1["entry"], f"sl {L1['sl']:.2f}->{L2['sl']:.2f}")

    # --- Entry handle drag (left entry dot, up) ---
    drag("long", "entryL", 0, -35)
    L3 = levels("long")
    ok("Entry drag: entry moved, SL & TP prices fixed", L3["entry"] != L2["entry"] and L3["sl"] == L2["sl"] and L3["tp"] == L2["tp"], f"entry {L2['entry']:.2f}->{L3['entry']:.2f}")

    # --- Width handle drag (right) ---
    drag("long", "width", 130, 0)
    L4 = levels("long")
    ok("Width drag: endTime extended, prices fixed", L4["storedEnd"] is not None and L4["endTime"] > L3["endTime"] and L4["entry"] == L3["entry"] and L4["sl"] == L3["sl"] and L4["tp"] == L3["tp"], f"end {L3['endTime']}->{L4['endTime']}")

    # --- Whole-body drag ---
    drag("long", "body", 45, 22)
    L5 = levels("long")
    ok("Body drag: whole position shifted (deltas equal)",
       abs((L5["tp"] - L5["entry"]) - (L4["tp"] - L4["entry"])) < 0.01 and abs((L5["entry"] - L5["sl"]) - (L4["entry"] - L4["sl"])) < 0.01 and L5["p1"]["time"] > L4["p1"]["time"], f"entry {L4['entry']:.2f}->{L5['entry']:.2f}")

    # --- Guards: SL beyond entry / TP below entry / Entry beyond TP ---
    drag("long", "sl", 0, -260)
    Lg = levels("long")
    ok("guard: SL stays below Entry (long)", Lg["sl"] < Lg["entry"], f"sl={Lg['sl']:.2f} entry={Lg['entry']:.2f}")
    drag("long", "tp", 0, 320)
    Lg = levels("long")
    ok("guard: TP stays above Entry (long)", Lg["tp"] > Lg["entry"], f"tp={Lg['tp']:.2f} entry={Lg['entry']:.2f}")
    drag("long", "entryL", 0, -400)
    Lg = levels("long")
    ok("guard: Entry clamped below TP", Lg["entry"] < Lg["tp"] and Lg["entry"] > Lg["sl"], f"entry={Lg['entry']:.2f} tp={Lg['tp']:.2f} sl={Lg['sl']:.2f}")
    # expand box again first (guard clamps collapsed levels to <9px, zones overlap like TV)
    drag("long", "tp", 0, -180)
    drag("long", "sl", 0, 180)
    # width guard: drag far left of start
    drag("long", "width", -1600, 0)
    Lg = levels("long")
    tfsec = page.evaluate("TF_SECONDS[state.tf]")
    ok("guard: width min duration", Lg["endTime"] - Lg["p1"]["time"] == tfsec, f"{Lg['endTime'] - Lg['p1']['time']} vs tf={tfsec}")

    # --- Undo/redo of handle drag ---
    pre_undo = levels("long")
    page.keyboard.press("Control+z")
    page.wait_for_timeout(300)
    after_undo = levels("long")
    ok("undo width-guard drag", after_undo["endTime"] != pre_undo["endTime"], f"{pre_undo['endTime']}->{after_undo['endTime']}")
    page.keyboard.press("Control+y")
    page.wait_for_timeout(300)
    ok("redo width drag", levels("long")["endTime"] == pre_undo["endTime"])

    # --- Persistence: exact JSON across reload + TF switch ---
    before = page.evaluate("JSON.stringify(drawings.find(x => x.type === 'long'))")
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1000)
    after = page.evaluate("JSON.stringify(drawings.find(x => x.type === 'long'))")
    ok("reload: long exact (p1/p2/tpPrice/endTime)", after == before, (after or "")[:140])
    page.click('[data-tf="1h"]')
    page.wait_for_function("() => state.tf === '1h' && !document.querySelector('#loader').classList.contains('show')", timeout=60000)
    page.wait_for_timeout(700)
    after_tf = page.evaluate("JSON.stringify(drawings.find(x => x.type === 'long'))")
    ok("TF switch: long exact", after_tf == before)

    # --- SHORT ---
    page.evaluate("setMode('short')")
    x1, y1 = at(0.35, 0.45); x2, y2 = at(0.46, 0.33)
    page.mouse.click(x1, y1); page.wait_for_timeout(150); page.mouse.click(x2, y2); page.wait_for_timeout(400)
    S0 = levels("short")
    ok("short created (SL>Entry>TP)", S0 and S0["sl"] > S0["entry"] > S0["tp"], str(S0)[:120])
    drag("short", "tp", 0, 55)
    S1 = levels("short")
    ok("short TP drag down keeps TP<Entry, SL fixed", S1["tp"] < S0["tp"] and S1["sl"] == S0["sl"] and S1["entry"] == S0["entry"], f"tp {S0['tp']:.2f}->{S1['tp']:.2f}")
    drag("short", "sl", 0, -220)
    S2 = levels("short")
    ok("short guard: SL stays above Entry", S2["sl"] > S2["entry"], f"sl={S2['sl']:.2f} entry={S2['entry']:.2f}")
    page.screenshot(path="/tmp/pos_short.png")

    ok("no JS page errors", len(errs) == 0, "; ".join(errs[:3]))
    b.close()

fails = [r for r in results if not r[1]]
print(f"\n=== {len(results) - len(fails)}/{len(results)} PASS ===")
if fails:
    print("FAILED:", [f[0] for f in fails])
