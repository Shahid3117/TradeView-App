from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

BASE = "http://127.0.0.1:8000/"
with sync_playwright() as p:
    b = p.chromium.launch()

    # ---------- Desktop mouse ----------
    page = b.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1200)
    ok("shuru me koi drawing nahi", page.evaluate("drawings.length") == 0)
    bb = page.locator("#chartWrap").bounding_box()
    page.mouse.move(bb["x"] + bb["width"] - 32, bb["y"] + bb["height"] * 0.42)
    page.wait_for_timeout(500)
    btn = page.evaluate("""() => { const pb = document.getElementById('plusBtn61'); const r = pb.getBoundingClientRect();
      const w = document.getElementById('chartWrap').getBoundingClientRect();
      return {disp: getComputedStyle(pb).display, txt: pb.textContent, bw: Math.round(r.width), bh: Math.round(r.height), rightGap: Math.round(w.right - r.right)}; }""")
    print("  btn:", btn)
    ok("plus button dikha, text sirf +", btn["disp"] != "none" and btn["txt"] == "+", str(btn))
    ok("plus button chhota (<=24px)", btn["bw"] <= 24 and btn["bh"] <= 24, str(btn))
    ok("plus button price labels se alag (rightGap>=40)", btn["rightGap"] >= 40, str(btn))

    # price labels (bilkul right edge) par click -> line NAHI banegi
    page.mouse.click(bb["x"] + bb["width"] - 5, bb["y"] + bb["height"] * 0.42)
    page.wait_for_timeout(600)
    ok("price label par click se line nahi bani", page.evaluate("drawings.length") == 0)
    bb = page.locator("#chartWrap").bounding_box()  # label click se layout badal sakta hai, fresh box lo

    # synthetic detail=0 click (tap jaisa) -> line nahi
    page.mouse.move(bb["x"] + bb["width"] - 32, bb["y"] + bb["height"] * 0.42)
    page.wait_for_timeout(400)
    page.evaluate("document.getElementById('plusBtn61').dispatchEvent(new MouseEvent('click', {detail: 0, bubbles: true}))")
    page.wait_for_timeout(400)
    ok("synthetic/tap click se line nahi bani", page.evaluate("drawings.length") == 0)

    # jaan-bujh kar chhote + par mouse click -> exactly 1 hline
    c = page.evaluate("() => { const r = document.getElementById('plusBtn61').getBoundingClientRect(); return {x: r.left + r.width/2, y: r.top + r.height/2}; }")
    page.mouse.click(c["x"], c["y"]); page.wait_for_timeout(600)
    n = page.evaluate("drawings.length"); types = page.evaluate("drawings.map(d=>d.type).join(',')")
    ok(" asli mouse click (+) se 1 hline bani", n == 1 and types == "hline", f"n={n} {types}")
    page.screenshot(path="/tmp/s69_desktop_plus.png")
    page.close()

    # ---------- Touch ----------
    ctx = b.new_context(viewport={"width": 412, "height": 915}, has_touch=True, is_mobile=True,
                        user_agent="Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36")
    page = ctx.new_page()
    terrs = []
    page.on("pageerror", lambda e: terrs.append(str(e)))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1200)
    bb = page.locator("#chartWrap").bounding_box()
    for frac in (0.35, 0.5, 0.65):
        page.touchscreen.tap(bb["x"] + bb["width"] - 14, bb["y"] + bb["height"] * frac)
        page.wait_for_timeout(450)
    n = page.evaluate("drawings.length")
    ok("touch: price par 3 tap se koi line nahi", n == 0, f"n={n}")
    vis = page.evaluate("getComputedStyle(document.getElementById('plusBtn61')).display")
    ok("touch par plus button kabhi nahi dikha", vis == "none", vis)
    page.close()

    errs = [e for e in (errs + terrs) if "favicon" not in e.lower()]
    ok("no page errors", len(errs) == 0, str(errs[:3]))
    b.close()

fails = [r for r in results if not r[1]]
print(f"TOTAL FAILS: {len(fails)}  ({len(results)} checks)")
