import re
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8000/"
fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra else ""), flush=True)
    if not cond: fails.append(name)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1400, "height": 850}, permissions=["clipboard-read", "clipboard-write"])
    pg = ctx.new_page()
    page_errors = []
    pg.on("pageerror", lambda e: page_errors.append(str(e)) if "WebSocket" not in str(e) and "favicon" not in str(e) else None)
    pg.goto(URL)
    pg.wait_for_function("state.candles.length > 100 && !document.querySelector('#loader').classList.contains('show')", timeout=90000)
    pg.wait_for_timeout(1200)

    def chart_xy(px, py):
        r = pg.evaluate("(() => { const r = container.getBoundingClientRect(); return [r.left, r.top]; })()")
        return (r[0] + px, r[1] + py)

    def open_menu_at_price(price):
        y = pg.evaluate("(pr) => mainSeries.priceToCoordinate(pr)", price)
        lx = pg.evaluate("chart.timeScale().timeToCoordinate(state.candles[state.candles.length - 30].time)")
        pg.evaluate("setMode('cursor')")
        pg.mouse.click(*chart_xy(lx, y), button="right")
        pg.wait_for_timeout(500)
        _op = pg.evaluate("document.querySelector('#chartCtxMenu').classList.contains('open')")
        if not _op:
            _pt = chart_xy(lx, y)
            _el = pg.evaluate("([x, y]) => { const el = document.elementFromPoint(x, y); return el ? ((el.id || el.className || el.tagName) + ' | ' + (el.textContent || '').slice(0, 40)) : null; }", list(_pt))
            print(f"DBG menu NOT open price={price:.2f} lx={lx} y={y} elemAtPoint={_el!r}", flush=True)

    def menu_items():
        return pg.evaluate("""() => { const m = document.querySelector('#chartCtxMenu');
          return {open: m.classList.contains('open'),
                  rect: (() => { const r = m.getBoundingClientRect(); return {right: r.right, bottom: r.bottom, left: r.left, top: r.top}; })(),
                  items: [...m.querySelectorAll(':scope > .ctx-item')].map(i => i.textContent.trim())}; }""")

    def click_item(act):
        pg.click(f'#chartCtxMenu [data-act="{act}"]')
        pg.wait_for_timeout(450)

    # Setup: 2 drawings + SMA20 on
    cs = pg.evaluate("[state.candles[state.candles.length-70].time, state.candles[state.candles.length-70].close, state.candles[state.candles.length-45].time, state.candles[state.candles.length-45].close, state.candles[state.candles.length-30].time, state.candles[state.candles.length-30].close]")
    rb = pg.evaluate("(() => { const r = container.getBoundingClientRect(); return [r.left, r.top]; })()")
    def click_tp(t, pr):
        xy = pg.evaluate("""([t, pr]) => { const r = container.getBoundingClientRect();
          return [r.left + drawX(t), r.top + mainSeries.priceToCoordinate(pr)]; }""", [t, pr])
        pg.mouse.click(xy[0], xy[1]); pg.wait_for_timeout(280)
    pg.evaluate("setMode('trend')")
    click_tp(cs[0], cs[1]); click_tp(cs[2], cs[3] * 1.01)
    pg.evaluate("setMode('rect')")
    click_tp(cs[2], cs[3]); click_tp(cs[4], cs[5] * 0.99)
    pg.evaluate("document.querySelector('.ind-chk[data-ind=\"sma20\"]').click(); document.querySelector('.ind-chk[data-ind=\"sma50\"]').click();")
    pg.wait_for_timeout(800)
    # template save needs sma50 OFF later -> turn sma50 back off now, remember state
    pg.evaluate("document.querySelector('.ind-chk[data-ind=\"sma50\"]').click();")
    pg.wait_for_timeout(500)
    last_close = pg.evaluate("state.candles[state.candles.length-1].close")
    ind_n = pg.evaluate("ctxIndicatorCount()")
    sym_txt = pg.evaluate("displaySymbol(state.symbol)")
    print("SETUP lastClose", last_close, "indCount", ind_n, "sym", sym_txt, flush=True)

    # ---- 1) Menu structure ----
    open_menu_at_price(last_close * 1.005)
    mi = menu_items()
    print("MENU", mi["items"], flush=True)
    items = mi["items"]
    def has(txt): return any(txt in t for t in items)
    check("menu open + Reset first w/ Alt+R", mi["open"] and items[0].startswith("Reset chart view") and "Alt + R" in items[0], str(items[:1]))
    check("Copy price <price> inline", any(re.match(r"Copy price [\d,]+\.?\d*$", t.strip()) for t in items), str([t for t in items if "Copy" in t]))
    check("Paste w/ Ctrl+V hint", has("Paste") and any("Ctrl + V" in t for t in items if "Paste" in t))
    check("Add alert on SYM at P...", has(f"Add alert on {sym_txt} at") and has("Alt + A"))
    check("Sell limit row", has(f"Sell 1 {sym_txt} @") and has("limit") and has("Alt + Shift + S"))
    check("Buy stop row", has(f"Buy 1 {sym_txt} @") and has("stop"))
    check("Add order row w/ Shift+T", has(f"Add order on {sym_txt} at") and has("Shift + T"))
    check("Lock vertical cursor line row", has("Lock vertical cursor line by time"))
    check("Table/Object/Template rows", has("Table view") and has("Object tree") and has("Chart template"))
    check("Remove N drawings dynamic", has("Remove 2 drawings"), str([t for t in items if "Remove" in t]))
    check("Remove M indicators dynamic", has(f"Remove {ind_n} indicator"), str([t for t in items if "Remove" in t]))
    check("Settings... last", items[-1].startswith("⚙") or items[-1].startswith("Settings"), items[-1] if items else "none")
    mr = mi["rect"]
    pg.screenshot(path="/tmp/ctx_main.png", clip={"x": max(0, mr["left"] - 10), "y": max(0, mr["top"] - 10), "width": 420, "height": 620})

    # ---- 2) Copy price -> clipboard/toast ----
    click_item("copyprice")
    toast_txt = pg.evaluate("document.querySelector('#toasts').textContent")
    clip = ""
    try:
        clip = pg.evaluate("navigator.clipboard.readText()")
    except Exception:
        clip = ""
    ctxp = pg.evaluate("ctxPrice")
    _ok = ("copy ho gaya" in toast_txt) or (bool(clip) and abs(float(clip.replace(",", "")) - ctxp) < 1)
    check("copy price works (clipboard or toast)", _ok, f"toast={toast_txt!r} clip={clip!r} ctx={ctxp}")

    # ---- 3) Paste drawing ----
    pg.evaluate("clipboardDrawing = JSON.parse(JSON.stringify(drawings.find(d => d.type === 'rect')));")
    n0 = pg.evaluate("drawings.length")
    open_menu_at_price(last_close)
    click_item("paste")
    check("paste adds drawing", pg.evaluate("drawings.length") == n0 + 1, f"{n0} -> {pg.evaluate('drawings.length')}")

    # ---- 4) Reset view ----
    pg.evaluate("chart.timeScale().setVisibleLogicalRange({from: 800, to: 830});")
    pg.wait_for_timeout(500)
    span0 = pg.evaluate("(() => { const v = chart.timeScale().getVisibleLogicalRange(); return v.to - v.from; })()")
    _y = pg.evaluate("mainSeries.priceToCoordinate(state.candles[815].close)")
    _x = pg.evaluate("chart.timeScale().timeToCoordinate(state.candles[815].time)")
    pg.mouse.click(*chart_xy(_x, _y), button="right"); pg.wait_for_timeout(500)
    click_item("reset")
    pg.wait_for_timeout(600)
    span1 = pg.evaluate("(() => { const v = chart.timeScale().getVisibleLogicalRange(); return v.to - v.from; })()")
    check("reset chart view widens range", span1 > span0 * 1.5, f"{span0:.0f} -> {span1:.0f}")

    # ---- 5) Add alert modal prefilled ----
    target = last_close * 1.01
    open_menu_at_price(target)
    click_item("addalert")
    av = pg.evaluate("""() => ({open: document.querySelector('#alertModal').classList.contains('open'),
      val: parseFloat(document.querySelector('#alertPriceInput').value),
      cond: document.querySelector('#alertCondSel').value})""")
    ctxp = pg.evaluate("ctxPrice")
    check("alert modal prefilled at ctx price", av["open"] and abs(av["val"] - ctxp) < target * 0.002 and av["cond"] == "above", str(av))
    pg.click('#alertModal [data-close="alertModal"]'); pg.wait_for_timeout(300)

    # ---- 6) Sell limit pending + Buy stop pending + Add order modal ----
    pg.evaluate("paper.cash += 900000; savePaper();")
    open_menu_at_price(last_close * 1.01)
    click_item("selllimit")
    ctxp = pg.evaluate("ctxPrice")
    o1 = pg.evaluate("paper.orders[paper.orders.length - 1]")
    check("sell limit pending order", o1 and o1["side"] == -1 and o1["type"] == "limit" and abs(o1["price"] - ctxp) < last_close * 0.002, str(o1))
    open_menu_at_price(last_close * 1.02)
    click_item("buystop")
    o2 = pg.evaluate("paper.orders[paper.orders.length - 1]")
    check("buy stop pending order", o2 and o2["side"] == 1 and o2["type"] == "stop", str(o2))
    open_menu_at_price(last_close * 1.03)
    click_item("addorder")
    ctxp = pg.evaluate("ctxPrice")
    om = pg.evaluate("""() => ({open: document.querySelector('#orderModal').classList.contains('open'),
      price: parseFloat(document.querySelector('#orderPriceInput').value),
      side: document.querySelector('#orderSideSel').value, type: document.querySelector('#orderTypeSel').value})""")
    check("add order modal prefilled", om["open"] and abs(om["price"] - ctxp) < last_close * 0.002 and om["side"] == "-1" and om["type"] == "limit", str(om))
    pg.evaluate("""() => { document.querySelector('#orderSideSel').value = '1';
      document.querySelector('#orderTypeSel').value = 'stop';
      document.querySelector('#orderQtyInput').value = '2'; }""")
    pg.click("#orderPlaceBtn"); pg.wait_for_timeout(450)
    o3 = pg.evaluate("paper.orders[paper.orders.length - 1]")
    check("order modal places buy stop qty2", o3 and o3["side"] == 1 and o3["qty"] == 2 and o3["type"] == "stop", str(o3))

    # ---- 7) Orders fill when crossed (simulated tick via checkPaperOrders) ----
    pg.evaluate("(pr) => checkPaperOrders(pr)", last_close * 1.05)
    pg.wait_for_timeout(500)
    pos = pg.evaluate("paper.positions.map(p => ({side: p.side, qty: p.qty}))")
    _tot = sum(q["qty"] for q in pos if q["side"] == 1)
    check("orders filled: short flipped, longs open (qty 1+2)", len(pos) == 2 and _tot == 3 and all(q["side"] == 1 for q in pos), str(pos))
    pg.evaluate("paper = {cash:100000, positions:[], closed:[], equityHist:[], orders:[]}; savePaper(); renderPaper();")

    # ---- 8) Lock vertical cursor line toggle + render ----
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    open_menu_at_price(last_close * 0.99)
    click_item("lockcursor")
    lk = pg.evaluate("({t: cursorLockTime, ls: localStorage.getItem('tv_cursorlock')})")
    check("cursor line locked at snapped bar time", lk["t"] is not None and lk["ls"] == str(lk["t"]), str(lk))
    pg.screenshot(path="/tmp/ctx_lockline.png")
    open_menu_at_price(last_close)
    mi2 = menu_items()
    check("menu shows ✓ active lock state", any("✓" in t and "Lock vertical" in t for t in mi2["items"]), str([t for t in mi2["items"] if "Lock vertical" in t]))
    click_item("lockcursor")
    check("cursor line unlocked", pg.evaluate("cursorLockTime") is None and pg.evaluate("localStorage.getItem('tv_cursorlock')") is None)

    # ---- 9) Table view ----
    open_menu_at_price(last_close)
    click_item("tableview")
    tw = pg.evaluate("""() => { const m = document.querySelector('#tableViewModal');
      return {open: m.classList.contains('open'),
              rows: document.querySelectorAll('#tableViewBody tr').length,
              sub: document.querySelector('#tableViewSub').textContent,
              first: (document.querySelector('#tableViewBody tr') || {}).textContent || ''}; }""")
    check("table view opens with visible bars", tw["open"] and tw["rows"] > 10 and "bars visible" in tw["sub"], str(tw)[:200])
    pg.click('#tableViewModal [data-close="tableViewModal"]'); pg.wait_for_timeout(300)

    # ---- 10) Object tree ----
    open_menu_at_price(last_close)
    click_item("objtree")
    ot = pg.evaluate("""() => { const el = document.querySelector('#sideObjects');
      return {disp: el.style.display, active: document.querySelector('[data-sidetab="objects"]').classList.contains('active')}; }""")
    check("object tree tab activated", ot["disp"] != "none" and ot["active"], str(ot))

    # ---- 11) Chart template submenu: save + apply ----
    pg.evaluate("document.querySelector('.ind-chk[data-ind=\"sma50\"]').click();")  # sma50 ON (template ke baad state badlega)
    pg.wait_for_timeout(500)
    open_menu_at_price(last_close)
    pg.hover('#chartCtxMenu [data-act="charttpl"]'); pg.wait_for_timeout(500)
    sub_vis = pg.evaluate("getComputedStyle(document.querySelector('#ctxTplSub')).display")
    check("template submenu shows on hover", sub_vis == "block", sub_vis)
    pg.fill("#ctxTplName", "MyTpl")
    pg.click("[data-tplsave]"); pg.wait_for_timeout(450)
    tpl = pg.evaluate("JSON.parse(localStorage.getItem('tv_chart_templates') || '[]')")
    check("chart template saved", len(tpl) == 1 and tpl[0]["name"] == "MyTpl" and tpl[0]["indicators"]["sma50"] == True, str(tpl)[:160])
    # sma20 was ON at save? (sma20 on, sma50 on now) -> template has sma50 true; turn sma50 OFF then apply restores ON
    pg.evaluate("document.querySelector('.ind-chk[data-ind=\"sma50\"]').click(); closeCtxMenu();")
    pg.wait_for_timeout(500)
    check("sma50 off before apply", pg.evaluate("state.indicators.sma50") == False)
    open_menu_at_price(last_close)
    pg.hover('#chartCtxMenu [data-act="charttpl"]'); pg.wait_for_timeout(450)
    pg.click('[data-tplapply="0"]'); pg.wait_for_timeout(800)
    check("template apply restores indicators", pg.evaluate("state.indicators.sma50") == True)

    # ---- 12) Remove drawings (dynamic count) + Undo ----
    nDraw = pg.evaluate("drawings.length")
    open_menu_at_price(last_close)
    mi3 = menu_items()
    check("remove label shows live count", any(f"Remove {nDraw} drawings" == t.strip() for t in mi3["items"]), str([t for t in mi3["items"] if "Remove" in t]))
    click_item("removedraw")
    check("drawings removed", pg.evaluate("drawings.length") == 0)
    pg.keyboard.press("Control+z"); pg.wait_for_timeout(500)
    check("Ctrl+Z undo restores drawings", pg.evaluate("drawings.length") == nDraw)

    # ---- 13) Remove indicators ----
    ind_n2 = pg.evaluate("ctxIndicatorCount()")
    open_menu_at_price(last_close)
    click_item("removeind")
    check("indicators removed (count 0)", pg.evaluate("ctxIndicatorCount()") == 0, f"was {ind_n2}")
    pg.evaluate("document.querySelector('.ind-chk[data-ind=\"sma20\"]').click();")
    pg.wait_for_timeout(400)

    # ---- 14) Settings... opens chart settings ----
    open_menu_at_price(last_close)
    click_item("settings")
    check("settings modal opens", pg.evaluate("document.querySelector('#settingsModal').classList.contains('open')"))
    pg.evaluate("document.querySelector('#settingsModal').classList.remove('open');")

    # ---- 15) Clamp bottom-right ----
    pg.evaluate("setMode('cursor')")
    _cr = pg.evaluate("(() => { const r = container.getBoundingClientRect(); return {right: r.right, bottom: r.bottom}; })()")
    pg.mouse.click(_cr["right"] - 170, _cr["bottom"] - 20, button="right"); pg.wait_for_timeout(500)
    mi4 = menu_items()
    check("menu clamped in viewport (BR corner)", mi4["open"] and mi4["rect"]["right"] <= 1400 and mi4["rect"]["bottom"] <= 850, str(mi4["rect"]))
    pg.screenshot(path="/tmp/ctx_clamp.png", clip={"x": 900, "y": 250, "width": 500, "height": 600})

    # ---- 16) Close behaviors: Escape, outside click, no-pan on menu drag ----
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    check("Escape closes menu", not pg.evaluate("document.querySelector('#chartCtxMenu').classList.contains('open')"))
    open_menu_at_price(last_close)
    pg.mouse.click(200, 200); pg.wait_for_timeout(350)
    check("outside click closes menu", not pg.evaluate("document.querySelector('#chartCtxMenu').classList.contains('open')"))
    open_menu_at_price(last_close)
    sp0 = pg.evaluate("chart.timeScale().scrollPosition()")
    nd0 = pg.evaluate("drawings.length")
    mr2 = pg.evaluate("(() => { const r = document.querySelector('#chartCtxMenu').getBoundingClientRect(); return [r.left + 60, r.top + 30]; })()")
    pg.mouse.move(*mr2); pg.mouse.down(); pg.wait_for_timeout(120)
    pg.mouse.move(mr2[0] + 90, mr2[1] + 50, steps=8); pg.wait_for_timeout(150); pg.mouse.up(); pg.wait_for_timeout(350)
    sp1 = pg.evaluate("chart.timeScale().scrollPosition()")
    check("menu mousedown/drag does not pan chart or add drawings", abs(sp1 - sp0) < 0.01 and pg.evaluate("drawings.length") == nd0, f"scroll {sp0}->{sp1}")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(250)

    # ---- 17) Global shortcuts Alt+A / Shift+T / Alt+Shift+S ----
    pg.evaluate("document.activeElement && document.activeElement.blur(); setMode('cursor');")
    pg.keyboard.press("Alt+a"); pg.wait_for_timeout(450)
    check("Alt+A opens alert modal", pg.evaluate("document.querySelector('#alertModal').classList.contains('open')"))
    pg.click('#alertModal [data-close="alertModal"]'); pg.wait_for_timeout(300)
    pg.keyboard.press("Shift+t"); pg.wait_for_timeout(450)
    check("Shift+T opens order modal", pg.evaluate("document.querySelector('#orderModal').classList.contains('open')"))
    pg.click('#orderModal [data-close="orderModal"]'); pg.wait_for_timeout(300)
    pg.keyboard.press("Alt+Shift+s"); pg.wait_for_timeout(500)
    poss = pg.evaluate("paper.positions.map(p => p.side)")
    check("Alt+Shift+S sell fills at market (last price)", -1 in poss, str(poss))
    pg.evaluate("paper = {cash:100000, positions:[], closed:[], equityHist:[], orders:[]}; savePaper(); renderPaper();")

    check("no page errors", len(page_errors) == 0, str(page_errors[:3]))
    print(f"TOTAL FAILS: {len(fails)} {fails}")
    b.close()
