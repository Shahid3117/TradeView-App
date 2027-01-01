from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond), extra))
    print(("PASS" if cond else "FAIL"), name, extra)

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900})
    page_errors = []
    console_errors = []
    page.on("pageerror", lambda e: page_errors.append(str(e)))
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
    page.goto("http://127.0.0.1:8000/", wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(800)

    # --- toolbar DOM built ---
    n_items = page.evaluate("document.querySelectorAll('.fly-item[data-tool]').length")
    ok("flyout items >= 30", n_items >= 30, f"(got {n_items})")
    n_dic = page.evaluate("document.querySelectorAll('.dic svg, .dic .stk').length")
    ok("group main icons injected >= 8", n_dic >= 8, f"(got {n_dic})")
    ok("sticker button shows emoji", page.evaluate("!!document.querySelector('[data-group=\"icons\"] .dic .stk')"))

    box = page.evaluate("(() => { const r = document.querySelector('#chart').getBoundingClientRect(); return {x:r.x, y:r.y, w:r.width, h:r.height}; })()")
    def click(fx, fy, wait=160):
        page.mouse.click(box["x"] + box["w"] * fx, box["y"] + box["h"] * fy)
        page.wait_for_timeout(wait)

    # --- trend flyout + Ray activation ---
    page.evaluate("document.querySelector('[data-group=\"trend\"] .arr').click()")
    page.wait_for_timeout(250)
    ok("trend flyout opens on arrow click", page.evaluate("document.querySelector('[data-fly=\"trend\"]').classList.contains('open')"))
    page.evaluate("document.querySelector('[data-fly=\"trend\"] .fly-item[data-tool=\"ray\"]').click()")
    page.wait_for_timeout(200)
    ok("ray mode active after flyout pick", page.evaluate("state.drawMode") == "ray")
    ok("trend fly-item checkmark on ray", page.evaluate("document.querySelector('[data-fly=\"trend\"] .fly-item[data-tool=\"ray\"]').classList.contains('sel')"))

    # --- create ray with 2 clicks ---
    before = page.evaluate("drawings.length")
    click(0.35, 0.60)
    page.mouse.move(box["x"] + box["w"] * 0.55, box["y"] + box["h"] * 0.40)
    page.wait_for_timeout(200)
    click(0.55, 0.40)
    ok("ray created via 2 clicks", page.evaluate("drawings.length") == before + 1 and page.evaluate("drawings[drawings.length-1].type") == "ray")
    ok("mode resets to cursor after drawing (stay OFF)", page.evaluate("state.drawMode") == "cursor")

    # --- eraser deletes the ray ---
    page.evaluate("activateGroupTool('cursor', 'eraser')")
    page.wait_for_timeout(150)
    ok("eraser mode active", page.evaluate("state.drawMode") == "eraser")
    click(0.45, 0.50)
    ok("eraser deleted ray on click", page.evaluate("drawings.length") == before)
    page.evaluate("setMode('cursor')")

    # --- cursor styles ---
    page.evaluate("activateGroupTool('cursor', 'dot')")
    page.wait_for_timeout(150)
    ok("dot cursor: class on chart", page.evaluate("document.querySelector('#chart').classList.contains('cur-dot')"))
    page.evaluate("activateGroupTool('cursor', 'arrow')")
    page.wait_for_timeout(150)
    ok("arrow cursor: class on chart", page.evaluate("document.querySelector('#chart').classList.contains('cur-arrow')"))
    page.evaluate("activateGroupTool('cursor', 'cross')")
    page.wait_for_timeout(150)
    ok("cross cursor: classes removed", page.evaluate("!document.querySelector('#chart').className.includes('cur-')"))

    # --- brush freehand drag ---
    page.evaluate("setMode('brush')")
    page.mouse.move(box["x"] + box["w"] * 0.35, box["y"] + box["h"] * 0.55)
    page.mouse.down()
    for fx, fy in [(0.40, 0.52), (0.46, 0.56), (0.52, 0.50), (0.58, 0.54)]:
        page.mouse.move(box["x"] + box["w"] * fx, box["y"] + box["h"] * fy)
        page.wait_for_timeout(90)
    page.mouse.up()
    page.wait_for_timeout(250)
    ok("brush created via drag", page.evaluate("drawings[drawings.length-1].type") == "brush" and page.evaluate("drawings[drawings.length-1].pts.length") >= 2)

    # --- path: clicks + dblclick finish ---
    page.evaluate("setMode('path')")
    click(0.35, 0.65); click(0.45, 0.55); click(0.55, 0.62)
    page.mouse.dblclick(box["x"] + box["w"] * 0.62, box["y"] + box["h"] * 0.52)
    page.wait_for_timeout(300)
    ok("path created via clicks+dblclick", page.evaluate("drawings[drawings.length-1].type") == "path" and page.evaluate("drawings[drawings.length-1].pts.length") >= 3)

    # --- icon sticker placement ---
    page.evaluate("stickerEmoji = '🔥'; setMode('icon')")
    click(0.50, 0.45)
    ok("icon sticker placed", page.evaluate("drawings[drawings.length-1].type") == "icon" and page.evaluate("drawings[drawings.length-1].emoji") == "🔥")

    # --- measure: temporary, dismisses on next click, does NOT save ---
    n_before_measure = page.evaluate("drawings.length")
    page.evaluate("setMode('measure')")
    page.mouse.move(box["x"] + box["w"] * 0.40, box["y"] + box["h"] * 0.60)
    page.mouse.down()
    page.mouse.move(box["x"] + box["w"] * 0.60, box["y"] + box["h"] * 0.42)
    page.wait_for_timeout(120)
    page.mouse.up()
    page.wait_for_timeout(200)
    ok("measure shown after drag", page.evaluate("measureShown != null"))
    ok("measure did NOT save a drawing", page.evaluate("drawings.length") == n_before_measure)
    click(0.30, 0.30)
    ok("measure dismissed on next chart click", page.evaluate("measureShown == null"))

    # --- fib group: pitchfork via 3 clicks ---
    page.evaluate("activateGroupTool('fib', 'fork')")
    click(0.50, 0.38); click(0.58, 0.62); click(0.66, 0.40)
    ok("pitchfork created (3 clicks)", page.evaluate("drawings[drawings.length-1].type") == "fork")

    # --- patterns group: xabcd via 5 clicks ---
    page.evaluate("activateGroupTool('patterns', 'xabcd')")
    for fx, fy in [(0.40, 0.62), (0.46, 0.50), (0.50, 0.56), (0.56, 0.44), (0.62, 0.52)]:
        click(fx, fy, wait=120)
    ok("xabcd created (5 clicks)", page.evaluate("drawings[drawings.length-1].type") == "xabcd" and page.evaluate("drawings[drawings.length-1].pts.length") == 5)

    # --- render ALL remaining new types (direct push + drawDrawings must not throw) ---
    render_res = page.evaluate("""() => {
      try {
        const cs = state.candles, n = cs.length;
        const mid = cs[Math.floor(n * 0.5)].close;
        const P2 = (a, pr) => ({time: cs[Math.floor(n * a)].time, price: pr});
        const PP = a => ({time: cs[Math.floor(n * a)].time, price: cs[Math.floor(n * a)].close});
        const tests = [
          {type:"infoline", p1:P2(0.55, mid*0.98), p2:P2(0.65, mid*1.02)},
          {type:"extline", p1:P2(0.55, mid*1.03), p2:P2(0.68, mid*0.97)},
          {type:"hray", p1:P2(0.60, mid*1.01)},
          {type:"fibext", p1:P2(0.55, mid*0.98), p2:P2(0.63, mid*1.02)},
          {type:"xabcd", pts:[PP(0.55),PP(0.59),PP(0.62),PP(0.66),PP(0.70)]},
          {type:"hs", pts:[P2(0.55,mid*0.99),P2(0.58,mid*1.03),P2(0.61,mid*0.995),P2(0.65,mid*1.05),P2(0.68,mid*0.995),P2(0.71,mid*1.02)]},
          {type:"elliott", pts:[PP(0.55),PP(0.58),PP(0.61),PP(0.64),PP(0.68)]},
          {type:"pricerange", p1:P2(0.60, mid*0.98), p2:P2(0.70, mid*1.02)},
          {type:"daterange", p1:P2(0.60, mid), p2:P2(0.72, mid)},
          {type:"circle", p1:P2(0.60, mid*0.97), p2:P2(0.70, mid*1.03), text:"OB"},
          {type:"triangle", p1:P2(0.60, mid*1.03), p2:P2(0.65, mid*0.98), p3:P2(0.70, mid*1.02), text:"FVG"},
          {type:"highlighter", pts:[PP(0.55),PP(0.60),PP(0.66),PP(0.70)]},
          {type:"note", p1:P2(0.62, mid*1.02), text:"BOS yahan"},
          {type:"callout", p1:P2(0.62, mid*0.98), text:"Liquidity grab"},
          {type:"pricelabel", p1:P2(0.62, mid*1.015)},
          {type:"icon", p1:P2(0.62, mid*1.03), emoji:"🎯"},
        ];
        const base = drawings.length;
        tests.forEach(d => drawings.push(d));
        drawDrawings();
        // selection handles path for every type
        tests.forEach(d => { selectedDrawing = d; drawDrawings(); });
        selectedDrawing = null;
        return "OK pushed=" + (drawings.length - base);
      } catch(e) { return "ERR: " + e.message; }
    }""")
    ok("all new types render without error", str(render_res).startswith("OK"), str(render_res))

    # --- persistence roundtrip: save + reload from localStorage ---
    page.evaluate("saveDrawings()")
    saved = page.evaluate("JSON.parse(localStorage.getItem('tv_drawings_' + state.symbol) || '[]').length")
    ok("drawings persisted to localStorage", saved >= 10, f"(saved={saved})")

    # --- trash flyout opens ---
    page.evaluate("document.querySelector('[data-group=\"trash\"] .arr').click()")
    page.wait_for_timeout(250)
    ok("trash flyout opens", page.evaluate("document.querySelector('[data-fly=\"trash\"]').classList.contains('open')"))

    # --- screenshot with a flyout open (visual check) ---
    page.evaluate("document.querySelector('[data-group=\"trend\"] .arr').click()")
    page.wait_for_timeout(300)
    page.screenshot(path="/tmp/toolbar_flyout.png")
    page.evaluate("closeAllFlyouts()")
    page.wait_for_timeout(200)
    page.screenshot(path="/tmp/toolbar_main.png")

    ok("no JS page errors", len(page_errors) == 0, "; ".join(page_errors[:3]))
    if console_errors:
        print("CONSOLE ERRORS (review):", console_errors[:6])

    b.close()

fails = [r for r in results if not r[1]]
print(f"\n=== {len(results) - len(fails)}/{len(results)} PASS ===")
if fails:
    print("FAILED:", [f[0] for f in fails])
