from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1400, "height": 900}, permissions=["clipboard-read", "clipboard-write"])
    page = ctx.new_page()
    page_errors = []
    page.on("pageerror", lambda e: page_errors.append(str(e)))
    page.goto("http://127.0.0.1:8000/", wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(700)

    box = page.evaluate("(() => { const r = document.querySelector('#chart').getBoundingClientRect(); return {x:r.x, y:r.y, w:r.width, h:r.height}; })()")
    def at(fx, fy):
        return (box["x"] + box["w"] * fx, box["y"] + box["h"] * fy)
    def rclick(fx, fy, wait=300):
        x, y = at(fx, fy)
        page.mouse.click(x, y, button="right")
        page.wait_for_timeout(wait)
    def menu_open():
        return page.evaluate("document.querySelector('#chartCtxMenu').classList.contains('open')")
    def item_texts():
        return page.evaluate("[...document.querySelectorAll('#chartCtxMenu .ctx-item')].map(i => i.textContent.trim())")

    ok("menu hidden initially", not menu_open())

    # --- 1. right-click empty chart -> full price-aware menu ---
    rclick(0.45, 0.45)
    ok("menu opens on right-click", menu_open())
    items = item_texts()
    joined = " | ".join(items)
    ok("core items present", all(s in joined for s in ["Reset chart view", "Copy price", "Add horizontal line", "Add alert", "Lock all drawings", "Remove drawings", "Settings"]), joined[:160])
    ok("no object section on empty area", not any(i.startswith(("Clone", "Delete")) for i in items), str(items[:2]))
    ok("price hint numeric in Copy price", page.evaluate("document.querySelector('#chartCtxMenu [data-act=\"copyprice\"] .hint').textContent.replace(/[^0-9.]/g, '').length") > 0)

    # --- 2. Add horizontal line at price ---
    page.click('#chartCtxMenu [data-act="addline"]')
    page.wait_for_timeout(300)
    ok("menu closed after item click", not menu_open())
    ok("hline created at price", page.evaluate("drawings.some(d => d.type === 'hline')"))
    ok("hline selected (floatbar open)", page.evaluate("selectedDrawing && selectedDrawing.type") == "hline" and page.evaluate("document.querySelector('#floatBar').classList.contains('open')"))

    # --- 3. Copy price -> clipboard + toast ---
    rclick(0.45, 0.45)
    hint = page.evaluate("document.querySelector('#chartCtxMenu [data-act=\"copyprice\"] .hint').textContent")
    page.click('#chartCtxMenu [data-act="copyprice"]')
    page.wait_for_timeout(400)
    copied = ""
    try:
        copied = page.evaluate("navigator.clipboard.readText()")
    except Exception as e:
        copied = f"<read failed: {e}>"
    toast_txt = page.evaluate("document.querySelector('#toasts').innerText")
    ok("clipboard has price", copied.replace(".", "").replace(",", "").isdigit() and len(copied) > 2, repr(copied))
    ok("toast confirmation", "copy ho gaya" in toast_txt, toast_txt[:80])

    # --- 4. Add alert prefilled ---
    exp_price = page.evaluate("""(() => { const r = document.querySelector('#chart').getBoundingClientRect(); return mainSeries.coordinateToPrice(r.height * 0.45); })()""")
    rclick(0.45, 0.45)
    page.click('#chartCtxMenu [data-act="addalert"]')
    page.wait_for_timeout(350)
    ok("alert modal opens", page.evaluate("document.querySelector('#alertModal').classList.contains('open')"))
    got = page.evaluate("parseFloat(document.querySelector('#alertPriceInput').value)")
    ok("alert price prefilled ~clicked price", got is not None and abs(got - exp_price) < max(1.0, abs(exp_price) * 0.02), f"got={got} exp={exp_price:.2f}")
    page.keyboard.press("Escape")
    page.wait_for_timeout(250)
    ok("Escape closes alert modal", not page.evaluate("document.querySelector('#alertModal').classList.contains('open')"))

    # --- 5. edge flip: right-click bottom-right corner of chart ---
    cx_c, cy_c = at(0.99, 0.97)
    page.mouse.click(cx_c, cy_c, button="right")
    page.wait_for_timeout(350)
    bb = page.evaluate("(() => { const r = document.querySelector('#chartCtxMenu').getBoundingClientRect(); return {x: r.x, y: r.y, w: r.width, h: r.height}; })()")
    ok("menu flips inside viewport at corner", menu_open() and bb["x"] + bb["w"] <= 1400 and bb["y"] + bb["h"] <= 900 and bb["x"] >= 0 and bb["y"] >= 0 and bb["x"] < cx_c, f"cursor=({cx_c:.0f},{cy_c:.0f}) bb={bb}")
    page.mouse.wheel(0, -400)
    page.wait_for_timeout(250)
    ok("wheel over chart closes menu", not menu_open())

    # --- 6. object context: trendline -> Clone/Lock/Delete ---
    page.evaluate("setMode('trend')")
    x1, y1 = at(0.35, 0.62); x2, y2 = at(0.55, 0.42)
    page.mouse.click(x1, y1); page.wait_for_timeout(140); page.mouse.click(x2, y2); page.wait_for_timeout(300)
    mid = page.evaluate("""(() => { const d = drawings.find(x => x.type === 'trend'); const r = document.querySelector('#chart').getBoundingClientRect(); return {x: r.x + (drawX(d.p1.time) + drawX(d.p2.time)) / 2, y: r.y + (mainSeries.priceToCoordinate(d.p1.price) + mainSeries.priceToCoordinate(d.p2.price)) / 2}; })()""")
    page.mouse.click(mid["x"], mid["y"], button="right")
    page.wait_for_timeout(350)
    items = item_texts()
    ok("object menu has Clone/Lock/Delete", any(i.startswith("Clone") for i in items) and any(i.startswith("Lock") for i in items) and any(i.startswith("Delete") for i in items), " | ".join(items[:3]))
    ok("object hint shows type name", "Trendline" in items[0], items[0] if items else "")
    page.screenshot(path="/tmp/ctxmenu_object.png")
    page.click('#chartCtxMenu [data-act="lockobj"]')
    page.wait_for_timeout(250)
    ok("context Lock locks that object", page.evaluate("drawings.find(d => d.type === 'trend').locked") == True)
    # right-click again -> now shows Unlock
    page.mouse.click(mid["x"], mid["y"], button="right")
    page.wait_for_timeout(300)
    items = item_texts()
    ok("context now shows Unlock", any(i.startswith("Unlock") for i in items))
    page.click('#chartCtxMenu [data-act="delobj"]')
    page.wait_for_timeout(300)
    ok("context Delete removes object", page.evaluate("drawings.some(d => d.type === 'trend')") == False)

    # --- 7. Lock all / Unlock all via menu ---
    rclick(0.45, 0.45)
    page.click('#chartCtxMenu [data-act="lockall"]')
    page.wait_for_timeout(250)
    ok("lockall -> drawLock true + toolbar btn active", page.evaluate("drawLock") == True and page.evaluate("document.querySelector('#lockBtn').classList.contains('active')"))
    rclick(0.45, 0.45)
    it = item_texts()
    ok("menu now shows Unlock all drawings", any(i.startswith("Unlock all") for i in it))
    page.click('#chartCtxMenu [data-act="lockall"]')
    page.wait_for_timeout(250)
    ok("unlockall works", page.evaluate("drawLock") == False)

    # --- 8. Settings... opens settings modal ---
    rclick(0.45, 0.45)
    page.click('#chartCtxMenu [data-act="settings"]')
    page.wait_for_timeout(350)
    ok("Settings opens settingsModal", page.evaluate("document.querySelector('#settingsModal').classList.contains('open')"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(250)

    # --- 9. Reset chart view ---
    page.mouse.move(*at(0.5, 0.5))
    page.mouse.wheel(0, -900)
    page.wait_for_timeout(300)
    rclick(0.45, 0.45)
    page.click('#chartCtxMenu [data-act="reset"]')
    page.wait_for_timeout(400)
    vr = page.evaluate("(() => { const v = chart.timeScale().getVisibleLogicalRange(); return {to: v.to, n: state.candles.length}; })()")
    ok("reset view returns to latest bars", vr["to"] > vr["n"] - 15, str(vr))

    # --- 10. left-click outside closes ---
    rclick(0.45, 0.45)
    ok("menu reopened", menu_open())
    x, y = at(0.30, 0.30)
    page.mouse.click(x, y)
    page.wait_for_timeout(250)
    ok("left-click outside closes menu", not menu_open())

    # --- 11. Remove drawings via menu ---
    page.evaluate("setMode('rect')")
    x1, y1 = at(0.55, 0.50); x2, y2 = at(0.68, 0.68)
    page.mouse.click(x1, y1); page.wait_for_timeout(140); page.mouse.click(x2, y2); page.wait_for_timeout(300)
    n_before = page.evaluate("drawings.length")
    rclick(0.30, 0.25)
    page.click('#chartCtxMenu [data-act="removedraw"]')
    page.wait_for_timeout(350)
    ok("Remove drawings clears all (+undoable)", n_before > 0 and page.evaluate("drawings.length") == 0)
    page.keyboard.press("Control+z")
    page.wait_for_timeout(300)
    ok("Ctrl+Z undo restores drawings", page.evaluate("drawings.length") == n_before)

    # --- 12. regression: right-click in drawing mode still cancels (no menu) ---
    page.evaluate("setMode('rect')")
    x1, y1 = at(0.40, 0.55)
    page.mouse.click(x1, y1); page.wait_for_timeout(200)
    x2, y2 = at(0.50, 0.50)
    page.mouse.click(x2, y2, button="right")
    page.wait_for_timeout(300)
    ok("drawing-mode right-click cancels, menu stays closed", not menu_open() and page.evaluate("state.drawMode") == "cursor" and page.evaluate("pendingPts.length") == 0)

    ok("no JS page errors", len(page_errors) == 0, "; ".join(page_errors[:3]))
    b.close()

fails = [r for r in results if not r[1]]
print(f"\n=== {len(results) - len(fails)}/{len(results)} PASS ===")
if fails:
    print("FAILED:", [f[0] for f in fails])
