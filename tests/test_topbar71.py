from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

BASE = "http://127.0.0.1:8000/"
with sync_playwright() as p:
    b = p.chromium.launch()

    # ---------- Desktop chhota window (800px): wheel + drag ----------
    page = b.new_page(viewport={"width": 800, "height": 600})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1200)
    info = page.evaluate("""() => { const t = document.getElementById('topbar');
      return {sw: t.scrollWidth, cw: t.clientWidth, sl: t.scrollLeft, drags: t.classList.contains('tb-drags')}; }""")
    print(" 800px topbar:", info)
    ok("chhote screen par topbar overflow karta hai", info["sw"] > info["cw"] + 100, str(info))
    ok("grab cursor class lagi (scrollable)", info["drags"] == True)

    page.mouse.move(400, 22)
    page.mouse.wheel(0, 600); page.wait_for_timeout(500)
    sl1 = page.evaluate("document.getElementById('topbar').scrollLeft")
    ok("mouse wheel se topbar sideways scroll", sl1 > 300, f"sl={sl1}")
    page.mouse.wheel(0, -600); page.wait_for_timeout(400)
    sl2 = page.evaluate("document.getElementById('topbar').scrollLeft")
    ok("wheel upar se wapas scroll", sl2 < sl1, f"sl2={sl2}")

    # drag-to-scroll (empty/far-right start point se)
    page.evaluate("document.getElementById('topbar').scrollLeft = 0")
    page.wait_for_timeout(300)
    page.mouse.move(700, 22); page.mouse.down()
    page.mouse.move(350, 22, steps=12); page.mouse.up()
    page.wait_for_timeout(500)
    sl3 = page.evaluate("document.getElementById('topbar').scrollLeft")
    ok("mouse pakad kar drag se scroll", sl3 > 200, f"sl={sl3}")

    # drag TF button par se shuru ho to click suppress (TF na badle)
    page.evaluate("document.getElementById('topbar').scrollLeft = 0")
    page.wait_for_timeout(300)
    tf0 = page.evaluate("state.tf")
    bb = page.locator('[data-tf="30m"]').bounding_box()
    print(" 30m btn box:", bb, "tf0:", tf0)
    page.mouse.move(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
    page.mouse.down(); page.mouse.move(bb["x"] - 180, bb["y"] + bb["height"] / 2, steps=12); page.mouse.up()
    page.wait_for_timeout(500)
    tf1 = page.evaluate("state.tf")
    sl4 = page.evaluate("document.getElementById('topbar').scrollLeft")
    ok("button se drag: scroll hua, TF nahi badla (click suppress)", sl4 > 100 and tf1 == tf0, f"sl={sl4} tf {tf0}->{tf1}")

    # normal click abhi bhi kaam karta hai (TF change)
    page.locator('[data-tf="30m"]').click(); page.wait_for_timeout(900)
    ok("normal click se TF change (30m)", page.evaluate("state.tf") == "30m")
    page.locator('[data-tf="15m"]').click(); page.wait_for_timeout(900)
    ok("TF wapas 15m", page.evaluate("state.tf") == "15m")

    # Indicators dropdown abhi bhi khulta hai (fixed menu, scroll se unaffected)
    page.locator("#indBtn").click(); page.wait_for_timeout(600)
    vis = page.evaluate("""() => { const el = document.getElementById('indPanel'); const r = el.getBoundingClientRect();
      return {disp: getComputedStyle(el).display, h: Math.round(r.height)}; }""")
    print(" indPanel:", vis)
    ok("Indicators dropdown khula (scroll ke baad bhi)", vis["disp"] != "none" and vis["h"] > 50, str(vis))
    page.screenshot(path="/tmp/s71_topbar800.png")
    page.close()

    # ---------- Mobile touch swipe (CDP) ----------
    ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                        user_agent="Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36")
    page = ctx.new_page()
    terrs = []
    page.on("pageerror", lambda e: terrs.append(str(e)))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1200)
    ok("mobile par topbar overflow", page.evaluate("document.getElementById('topbar').scrollWidth > document.getElementById('topbar').clientWidth + 100"))
    cdp = ctx.new_cdp_session(page)
    def touch(typ, x, y):
        cdp.send("Input.dispatchTouchEvent", {"type": typ, "touchPoints": [{"x": x, "y": y, "id": 1}] if typ != "touchEnd" else []})
    touch("touchStart", 350, 22)
    for x in range(330, 90, -24):
        touch("touchMove", x, 22); page.wait_for_timeout(40)
    touch("touchEnd", 100, 22)
    page.wait_for_timeout(700)
    slm = page.evaluate("document.getElementById('topbar').scrollLeft")
    ok("mobile touch swipe se topbar scroll", slm > 80, f"sl={slm}")
    page.screenshot(path="/tmp/s71_topbar_mobile.png")
    page.close()

    errs = [e for e in (errs + terrs) if "favicon" not in e.lower()]
    ok("no page errors", len(errs) == 0, str(errs[:3]))
    b.close()

fails = [r for r in results if not r[1]]
print(f"TOTAL FAILS: {len(fails)}  ({len(results)} checks)")
