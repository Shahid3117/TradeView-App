from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

BASE = "http://127.0.0.1:8000/"
with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("dialog", lambda d: d.accept("1"))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1400)
    def ev(js, arg=None): return page.evaluate(js, arg)
    def w(ms): page.wait_for_timeout(ms)
    def noerr(tag):
        ok(f"no pageerror ({tag})", len([e for e in errs if "favicon" not in e.lower()]) == 0, str(errs[:2]))

    # labels/toolname/colors sab 11 ke
    all11 = ev("""() => { const ids = ["gannbox","gannsq","fibspiral","fibwedge","fibarcs","speedres","elltri","abcd","harmg","harmb","harmc"];
        return ids.every(id => DRAW_LABELS[id] && TOOL_NAME[id] && DEF_COLORS[id]); }""")
    ok("11 naye tools: LABELS + TOOL_NAME + COLOR sab hai", all11)

    bb = page.locator("#chart").bounding_box()
    def chart_click(fx, fy):
        page.mouse.click(bb["x"] + bb["width"] * fx, bb["y"] + bb["height"] * fy)
        w(350)

    # UI create: Speed Resistance (trend flyout)
    ev("document.querySelector('[data-tool=\"speedres\"]').click()")
    w(400)
    chart_click(0.30, 0.38); chart_click(0.62, 0.58)
    w(700)
    has_sr = ev("drawings.some(d => d.type === 'speedres')")
    ok("UI se Speed Resistance bana (2 clicks)", has_sr)
    page.keyboard.press("Escape"); w(300)

    # UI create: ABCD (patterns flyout, 4 clicks)
    ev("document.querySelector('[data-tool=\"abcd\"]').click()")
    w(400)
    chart_click(0.32, 0.55); chart_click(0.48, 0.30); chart_click(0.62, 0.48); chart_click(0.78, 0.26)
    w(800)
    abcd = ev("""() => { const d = drawings.find(x => x.type === 'abcd');
        return d ? (d.pts ? d.pts.length : 0) : 0; }""")
    ok("UI se ABCD bana (4 points)", abcd == 4, f"pts={abcd}")
    page.keyboard.press("Escape"); w(300)

    # Programmatic baaki 9 tools (render crash-free proof)
    ev("""() => { const cs = state.candles; const P = (i, off) => ({time: cs[i].time, price: cs[i].close * (1 + off)});
        const add2 = (type, i1, o1, i2, o2) => drawings.push({type, p1: P(i1, o1), p2: P(i2, o2), hidden: false});
        add2('gannbox', 25, 0.02, 130, -0.015);
        add2('gannsq', 40, 0.025, 150, -0.02);
        add2('fibspiral', 30, 0.01, 170, 0.03);
        add2('fibwedge', 35, -0.01, 160, 0.02);
        add2('fibarcs', 45, 0.015, 155, -0.01);
        const addN = (type, list) => drawings.push({type, pts: list.map(([i, o]) => P(i, o)), hidden: false});
        addN('elltri', [[30, 0.02], [58, -0.012], [84, 0.011], [108, -0.004], [140, 0.006]]);
        addN('harmg', [[20, 0], [48, 0.03], [68, 0.008], [88, 0.022], [112, 0.0]]);
        addN('harmb', [[120, -0.02], [148, 0.012], [166, -0.006], [184, 0.008], [205, -0.011]]);
        addN('harmc', [[215, 0.015], [240, -0.018], [258, -0.002], [276, -0.012], [298, 0.004]]);
    }""")
    page.mouse.move(bb["x"] + bb["width"] * 0.5, bb["y"] + bb["height"] * 0.5, steps=5)
    w(1200)
    types = ev("drawings.map(d => d.type)")
    need = ["gannbox", "gannsq", "fibspiral", "fibwedge", "fibarcs", "elltri", "harmg", "harmb", "harmc"]
    ok("programmatic 9 tools drawings me hain", all(t in types for t in need), str(types))
    page.screenshot(path="/home/user/section82-drawings.png")

    # Magnet strength: Shift+click magnetBtn
    before_mode = ev("localStorage.getItem('tv_magnet')")
    ev("""() => { const b = document.getElementById('magnetBtn');
        b.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, shiftKey: true})); }""")
    w(500)
    ms = ev("localStorage.getItem('tv_magnet_str')")
    after_mode = ev("localStorage.getItem('tv_magnet')")
    ok("magnet strength save hua + mode nahi badla (Shift alag kaam)",
       ms in ("0.08", "0.18", "0.3", "0.45") and after_mode == before_mode, f"str={ms} mode {before_mode}->{after_mode}")
    ok("magnetWeakFactor82() saved value deta hai", abs(ev("magnetWeakFactor82()") - float(ms)) < 0.001)

    opts = ev("[...document.querySelectorAll('#chartTypeSel option')].length")
    ok("regression-lite: 17 chart types", opts == 17, str(opts))

    noerr("poora §82 flow")
    b.close()

fails = [r for r in results if not r[1]]
print(f"TOTAL FAILS: {len(fails)}  ({len(results)} checks)")
