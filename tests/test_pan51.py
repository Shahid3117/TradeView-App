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

    def scroll():
        return pg.evaluate("chart.timeScale().scrollPosition()")
    def xy(t, pr):
        return pg.evaluate("""([t, pr]) => { const r = container.getBoundingClientRect();
          return [r.left + drawX(t), r.top + mainSeries.priceToCoordinate(pr)]; }""", [t, pr])
    def drag(x1, y1, x2, y2):
        pg.mouse.move(x1, y1); pg.mouse.down(); pg.wait_for_timeout(130)
        pg.mouse.move(x2, y2, steps=10); pg.wait_for_timeout(200)
        pg.mouse.up(); pg.wait_for_timeout(450)
    def cont():
        return pg.evaluate("(() => { const r = container.getBoundingClientRect(); return [r.left, r.top]; })()")

    n = pg.evaluate("state.candles.length")
    c1 = pg.evaluate(f"state.candles[{n-60}]"); c2 = pg.evaluate(f"state.candles[{n-25}]")

    # Draw trendline
    pg.evaluate("setMode('trend')")
    a = xy(c1["time"], c1["close"]); pg.mouse.click(a[0], a[1]); pg.wait_for_timeout(250)
    bb = xy(c2["time"], c2["close"]*1.01); pg.mouse.click(bb[0], bb[1]); pg.wait_for_timeout(500)
    pg.evaluate("setMode('cursor')")

    # 1) Drag ON trendline horizontally: chart must NOT pan; drawing moves alone
    mid = pg.evaluate("""() => { const d = drawings[0]; const r = container.getBoundingClientRect();
      const x1 = r.left + drawX(d.p1.time), y1 = r.top + mainSeries.priceToCoordinate(d.p1.price);
      const x2 = r.left + drawX(d.p2.time), y2 = r.top + mainSeries.priceToCoordinate(d.p2.price);
      return [(x1+x2)/2, (y1+y2)/2]; }""")
    s0 = scroll(); t0 = pg.evaluate("drawings[0].p1.time"); pr0 = pg.evaluate("drawings[0].p1.price")
    drag(mid[0], mid[1], mid[0]+90, mid[1]+18)
    s1 = scroll(); t1 = pg.evaluate("drawings[0].p1.time"); pr1 = pg.evaluate("drawings[0].p1.price")
    check("§52 line body drag: CHART pans", abs(s1-s0) > 0.5, f"scroll {s0}->{s1}")
    check("§52 line body drag: drawing glued (unchanged)", t1 == t0 and abs(pr1-pr0) < 0.001, f"time {t0}->{t1} price {pr0:.1f}->{pr1:.1f}")

    # 2) Pan from EMPTY area: chart pans, drawing stays glued (p1 unchanged, dx=0)
    r = cont()
    s2 = scroll()
    drag(r[0]+140, r[1]+80, r[0]+320, r[1]+105)
    s3 = scroll()
    al = pg.evaluate("drawX(drawings[0].p1.time) - chart.timeScale().timeToCoordinate(drawings[0].p1.time)")
    check("empty-area drag pans chart", abs(s3-s2) > 0.5, f"{s2}->{s3}")
    check("drawing glued after pan (dx=0, p1 same)", abs(al) < 0.01 and pg.evaluate("drawings[0].p1.time") == t1)
    pg.screenshot(path="/tmp/pan51_after.png")

    # 3) Handle drag: select line first (handles dikhenge), phir p1 handle drag down
    pg.evaluate(f"chart.timeScale().setVisibleLogicalRange({{from: {n-230}, to: {n+8}}})")
    pg.wait_for_timeout(700)
    mid = pg.evaluate("""() => { const d = drawings[0]; const r = container.getBoundingClientRect();
      const x1 = r.left + drawX(d.p1.time), y1 = r.top + mainSeries.priceToCoordinate(d.p1.price);
      const x2 = r.left + drawX(d.p2.time), y2 = r.top + mainSeries.priceToCoordinate(d.p2.price);
      return [(x1+x2)/2, (y1+y2)/2]; }""")
    pg.evaluate("selectedDrawing = null; drawDrawings();")  # floatBar chhupao taaki click line par lage
    pg.wait_for_timeout(300)
    pg.mouse.click(mid[0], mid[1]); pg.wait_for_timeout(500)
    check("line selected for handle test", pg.evaluate("!!selectedDrawing && selectedDrawing.type === 'trend' && selectedDrawing.p1.time === drawings[0].p1.time"), pg.evaluate("selectedDrawing ? selectedDrawing.type : 'null'"))
    hend = pg.evaluate("""() => { const d = drawings[0]; const r = container.getBoundingClientRect();
      return [r.left + drawX(d.p1.time), r.top + mainSeries.priceToCoordinate(d.p1.price)]; }""")
    s4 = scroll(); p1_0 = pg.evaluate("drawings[0].p1.price")
    drag(hend[0], hend[1], hend[0], hend[1]+45)
    s5 = scroll(); p1_1 = pg.evaluate("drawings[0].p1.price")
    check("handle drag: chart stays + endpoint moves", abs(s5-s4) < 0.01 and p1_1 < p1_0 - 1, f"scroll {s4}->{s5}, p1 {p1_0:.1f}->{p1_1:.1f}")

    # 4) Rect body drag: chart stays (pehle view fit karke rect visible banao)
    pg.evaluate(f"chart.timeScale().setVisibleLogicalRange({{from: {n-230}, to: {n+8}}})")
    pg.wait_for_timeout(700)
    pg.evaluate("setMode('rect')")
    ra = xy(c1["time"], c1["close"]); pg.mouse.click(ra[0], ra[1]); pg.wait_for_timeout(250)
    rb2 = xy(c2["time"], c2["close"]*1.008); pg.mouse.click(rb2[0], rb2[1]); pg.wait_for_timeout(500)
    pg.evaluate("setMode('cursor')")
    rc = pq = pg.evaluate("""() => { const d = drawings.filter(x => x.type === 'rect').pop(); const r = container.getBoundingClientRect();
      return [r.left + drawX(d.p1.time) + 30, r.top + (mainSeries.priceToCoordinate(d.p1.price) + mainSeries.priceToCoordinate(d.p2.price)) / 2]; }""")
    s6 = scroll()
    rp0 = pg.evaluate("JSON.stringify(drawings.filter(x => x.type === 'rect').pop().p1)")
    drag(rc[0], rc[1], rc[0]+60, rc[1]+15)
    s7 = scroll()
    rp1 = pg.evaluate("JSON.stringify(drawings.filter(x => x.type === 'rect').pop().p1)")
    check("§52 rect body drag: chart pans + rect glued", abs(s7-s6) > 0.5 and rp0 == rp1, f"{s6}->{s7} samePt={rp0==rp1}")

    # 5) Brush stroke: chart stays during stroke
    pg.evaluate("setMode('brush')")
    s8 = scroll()
    bx, by = r[0]+300, r[1]+300
    pg.mouse.move(bx, by); pg.mouse.down(); pg.wait_for_timeout(120)
    pg.mouse.move(bx+90, by+20, steps=8); pg.wait_for_timeout(150); pg.mouse.up(); pg.wait_for_timeout(450)
    s9 = scroll()
    has_brush = pg.evaluate("drawings.some(d => d.type === 'brush')")
    check("brush stroke: chart stays + stroke saved", abs(s9-s8) < 0.01 and has_brush, f"{s8}->{s9}")

    # 6) Mouseup OUTSIDE chart (topbar): pan must be restored afterwards
    pg.evaluate(f"chart.timeScale().setVisibleLogicalRange({{from: {n-200}, to: {n+40}}}); selectedDrawing = drawings[0]; drawDrawings();")
    pg.wait_for_timeout(700)
    mid2 = pg.evaluate("""() => { const d = drawings[0]; const r = container.getBoundingClientRect();
      return [r.left + drawX(d.p1.time), r.top + mainSeries.priceToCoordinate(d.p1.price)]; }""")
    pg.mouse.move(mid2[0], mid2[1]); pg.mouse.down(); pg.wait_for_timeout(120)
    pg.mouse.move(mid2[0]+40, mid2[1]+10, steps=6); pg.wait_for_timeout(150)
    pg.mouse.move(700, 25); pg.mouse.up(); pg.wait_for_timeout(500)   # release over topbar
    s10 = scroll()
    drag(r[0]+140, r[1]+80, r[0]+300, r[1]+95)
    s11 = scroll()
    check("release outside chart: pan restored (empty drag pans again)", abs(s11-s10) > 0.5, f"{s10}->{s11}")

    # 7) Wheel zoom still works after all drags (mouseWheel restored)
    vr0 = pg.evaluate("(() => { const v = chart.timeScale().getVisibleLogicalRange(); return v.to - v.from; })()")
    pg.mouse.move(r[0]+500, r[1]+300); pg.mouse.wheel(0, -500); pg.wait_for_timeout(700)
    vr1 = pg.evaluate("(() => { const v = chart.timeScale().getVisibleLogicalRange(); return v.to - v.from; })()")
    check("wheel zoom works after drags", abs(vr1-vr0) > 1, f"{vr0:.1f} -> {vr1:.1f}")
    al2 = pg.evaluate("Math.abs(drawX(drawings[0].p1.time) - chart.timeScale().timeToCoordinate(drawings[0].p1.time))")
    check("drawing still glued after zoom", al2 < 0.01, f"dx={al2}")

    check("no page errors", len(page_errors) == 0, str(page_errors[:3]))
    print(f"TOTAL FAILS: {len(fails)} {fails}")
    b.close()
