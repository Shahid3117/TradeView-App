from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8000/"
ops = 0
fails = []
def chk(name, cond, extra=""):
    global ops
    if not cond:
        fails.append((name, extra))
        print("FAIL", name, extra)

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("dialog", lambda d: d.accept("1"))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1500)
    def ev(js, arg=None): return page.evaluate(js, arg)
    def w(ms): page.wait_for_timeout(ms)

    # session anchors snapshot helper
    def anchors():
        return ev("""() => { const m = o => Object.values(o || {}).map(s => [s.name, s.startTime, s.endTime, s.high, s.low]).sort((a, b) => (a[0] + a[1]) < (b[0] + b[1]) ? -1 : 1);
          return JSON.stringify({fx: m(window.__fxStats), sh: m(window.__shStats)}); }""")

    ev("settings.shahid = true; saveSettings(); syncShahidBtn(); buildAll(true)")
    w(800)
    A15 = anchors()
    print("15m anchors captured")

    # 1) Indicator toggles: saare ON/OFF x3 rounds
    ev("document.querySelector('#indBtn').click()"); w(400)
    keys = ev("[...document.querySelectorAll('.ind-chk')].map(c => c.dataset.ind)")
    print("indicators:", keys)
    for rnd in range(3):
        for k in keys:
            ev(f"document.querySelector('.ind-chk[data-ind=\"{k}\"]').click()"); ops += 1; w(120)
        w(500)
        # legend values sab ke liye bane?
        bad = ev("""(ks) => ks.filter(k => { try { return !indValueText(k); } catch(e) { return true; } })""", keys)
        chk(f"round{rnd}: saare legend values bane", len(bad) == 0, str(bad))
        for k in keys:
            ev(f"document.querySelector('.ind-chk[data-ind=\"{k}\"]').click()"); ops += 1; w(80)
        w(500)
    ev("document.querySelector('#indBtn').click()"); w(300)  # panel band (agar open hai)

    # 2) TF cycles x5: 15m -> 1h -> 4h -> 15m, anchors har wapsi par byte-identical
    for rnd in range(5):
        for tf in ["1h", "4h", "15m"]:
            page.locator(f'[data-tf="{tf}"]').first.click(); ops += 1
            page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
            w(700)
            chk(f"TF {tf} candles load (round {rnd})", ev("state.candles.length") > 50, str(ev("state.tf")))
        a = anchors()
        chk(f"round {rnd}: 15m anchors wapas byte-identical", a == A15, f"{a[:120]} vs {A15[:120]}")
    print("TF cycles done, ops =", ops)

    # 3) Pan/zoom/resize loops x15 (1h par), anchors stuck
    page.locator('[data-tf="1h"]').first.click(); page.wait_for_function("() => state.candles && state.candles.length > 200", timeout=60000); w(900)
    A1h = anchors()
    box = page.locator("#chart").bounding_box()
    cx, cy = box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.45
    for i in range(15):
        page.mouse.move(cx, cy); page.mouse.wheel(0, -600 if i % 2 else 600); ops += 1; w(130)
        page.mouse.down(); page.mouse.move(cx - 160, cy + 30, steps=6); page.mouse.up(); ops += 1; w(130)
        if i % 3 == 0:
            page.set_viewport_size({"width": 1150, "height": 800}); w(250)
            page.set_viewport_size({"width": 1400, "height": 900}); w(250); ops += 1
        chk(f"pan/zoom round {i}: anchors stuck", anchors() == A1h)
    print("pan/zoom/resize done, ops =", ops)

    # 4) Settings modal har legend key ke liye open/close x2
    page.keyboard.press("Escape"); w(300)
    ev("document.querySelector('.ind-chk[data-ind=\"sma20\"]').click()"); w(400)
    ev("document.querySelector('.ind-chk[data-ind=\"rsi\"]').click()"); w(400)
    for k in ["sma20", "rsi"]:
        for rep in range(2):
            r = ev(f"() => {{ const el = document.querySelector('.ind-lrow[data-indkey=\"{k}\"] [data-act=\"gear\"]'); if (!el) return false; el.click(); return true; }}")
            ops += 1; w(450)
            chk(f"settings modal {k} rep{rep} khula", ev("document.getElementById('indSettingsModal').classList.contains('open')") == True)
            page.keyboard.press("Escape"); w(350); ops += 1
    # 5) Drawing tools activate x2 each (click chart center), undo
    for mode in ["trend", "hline", "vline", "rect", "fib", "text", "long", "short"]:
        for rep in range(2):
            ev(f"setMode('{mode}')"); ops += 1; w(200)
            page.mouse.click(cx, cy); ops += 1; w(220)
            if mode == "text":
                page.keyboard.type("TEST"); w(150)
                ev("const tp = document.getElementById('textPop'); const b = tp && tp.querySelector('button'); if (b) b.click();"); w(250)
            page.keyboard.press("Escape"); w(200); ops += 1
    ev("drawings.length = 0; saveDrawings(); drawDrawings();")
    # 6) Sessions/Shahid toggles x6
    for i in range(6):
        ev("document.querySelector('#sessionsBtn').click()"); ops += 1; w(350)
        ev("document.querySelector('#shahidBtn').click()"); ops += 1; w(350)
    ev("document.querySelector('#sessionsBtn').click()"); w(350)  # wapas ON default
    ev("document.querySelector('#shahidBtn').click()"); w(350)

    real_errs = [e for e in errs if "favicon" not in e.lower()]
    chk("koi pageerror nahi (poora stress)", len(real_errs) == 0, str(real_errs[:3]))
    print(f"STRESS OPS: {ops} | pageerrors: {len(real_errs)} | fails: {len(fails)}")
    for f in fails: print("  FAIL:", f)
    b.close()
