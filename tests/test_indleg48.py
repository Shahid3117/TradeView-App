from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8000/"
fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra else ""), flush=True)
    if not cond: fails.append(name)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1400, "height": 850})
    pg = ctx.new_page()
    page_errors = []
    pg.on("pageerror", lambda e: page_errors.append(str(e)) if "WebSocket" not in str(e) and "favicon" not in str(e) else None)
    pg.goto(URL)
    pg.wait_for_function("state.candles.length > 100 && !document.querySelector('#loader').classList.contains('show')", timeout=90000)
    pg.wait_for_timeout(1200)

    # --- Setup: sma20, sma50, rsi ON; ICT + Sessions ON (volume default ON) ---
    for k in ["sma20", "sma50", "rsi"]:
        pg.evaluate(f"document.querySelector('.ind-chk[data-ind=\"{k}\"]').click()")
        pg.wait_for_timeout(450)
    pg.evaluate("document.querySelector('#ictBtn').click()"); pg.wait_for_timeout(400)
    pg.evaluate("if (!settings.sessions) document.querySelector('#sessionsBtn').click()"); pg.wait_for_timeout(600)

    def rows():
        return pg.evaluate("""() => [...document.querySelectorAll('#indLegend .ind-lrow')].map(r => ({
          key: r.dataset.indkey,
          title: r.querySelector('.ind-ltitle').textContent.trim(),
          params: (r.querySelector('.ind-lparams') || {textContent:''}).textContent.trim(),
          val: (r.querySelector('.ind-lval') || {textContent:''}).textContent.trim(),
          hidden: r.classList.contains('hidden-ind'),
          btns: [...r.querySelectorAll('.ind-lacts button')].map(x => x.dataset.act)
        }))""")
    def close_modal(mid):
        pg.click(f'#{mid} [data-close="{mid}"]'); pg.wait_for_timeout(350)

    r0 = rows()
    titles = [r["title"] for r in r0]
    print("ROWS", titles, flush=True)
    check("rows for all active indicators", [r["key"] for r in r0] == ["volume","sma20","sma50","rsi","ict","sessions"], str([r["key"] for r in r0]))
    sma20 = next(r for r in r0 if r["key"]=="sma20"); rsi = next(r for r in r0 if r["key"]=="rsi")
    ict = next(r for r in r0 if r["key"]=="ict"); ses = next(r for r in r0 if r["key"]=="sessions")
    check("sma20 params=20 + numeric value", sma20["params"]=="20" and len(sma20["val"])>0, str(sma20))
    check("rsi params=14 + value", rsi["params"]=="14" and len(rsi["val"])>0, str(rsi))
    check("ict params text", "FVG" in ict["params"], ict["params"])
    check("sessions params FX summary (Section 63)", "London" in ses["params"] and "hist 10" in ses["params"], ses["params"])
    check("4 action buttons per row", sma20["btns"]==["eye","gear","trash","more"], str(sma20["btns"]))
    pos = pg.evaluate("""() => { const a = document.querySelector('#legend').getBoundingClientRect();
      const bEl = document.querySelector('#indLegend'); const b = bEl.getBoundingClientRect();
      return {legendTop:a.top, legendLeft:a.left, indTop:b.top, indLeft:b.left, indVisible: b.height>0}; }""")
    check("indLegend directly below OHLC legend", pos["indVisible"] and pos["indTop"] >= pos["legendTop"] and abs(pos["indLeft"]-pos["legendLeft"])<30, str(pos))
    # hover reveals actions
    pg.hover('.ind-lrow[data-indkey="sma20"]'); pg.wait_for_timeout(400)
    op = pg.evaluate("getComputedStyle(document.querySelector('.ind-lrow[data-indkey=\"sma20\"] .ind-lacts')).opacity")
    check("hover reveals action icons", op == "1", f"opacity={op}")
    pg.screenshot(path="/tmp/indleg_main.png")

    # --- Eye hide sma20 (series removed, row dim, persisted) ---
    n_ser0 = pg.evaluate("indicatorSeries.length")
    pg.click('.ind-lrow[data-indkey="sma20"] [data-act="eye"]'); pg.wait_for_timeout(700)
    n_ser1 = pg.evaluate("indicatorSeries.length")
    hid = pg.evaluate("JSON.parse(localStorage.getItem('tv_ind_style')||'{}').sma20.hidden")
    r1 = next(r for r in rows() if r["key"]=="sma20")
    check("eye hide removes series + dims row + persists", n_ser1 < n_ser0 and r1["hidden"] and hid == True, f"series {n_ser0}->{n_ser1} hiddenLs={hid}")
    pg.click('.ind-lrow[data-indkey="sma20"] [data-act="eye"]'); pg.wait_for_timeout(700)
    check("eye show restores series", pg.evaluate("indicatorSeries.length") == n_ser0)

    # --- Title click -> settings modal; Inputs length 20 -> 30 ---
    pg.click('.ind-lrow[data-indkey="sma20"] .ind-ltitle'); pg.wait_for_timeout(500)
    sm = pg.evaluate("""() => ({open: document.querySelector('#indSettingsModal').classList.contains('open'),
      title: document.querySelector('#indSetTitle').textContent,
      len: (document.querySelector('[data-param=\"length\"]')||{}).value})""")
    check("title click opens settings modal", sm["open"] and "SMA 20" in sm["title"] and sm["len"]=="20", str(sm))
    pg.screenshot(path="/tmp/indleg_settings.png")
    pg.fill('[data-param="length"]', "30"); pg.keyboard.press("Tab"); pg.wait_for_timeout(700)
    st30 = pg.evaluate("JSON.parse(localStorage.getItem('tv_ind_style')||'{}').sma20.params.length")
    check("length param saved=30", st30 == 30, str(st30))
    close_modal("indSettingsModal")
    r2 = next(r for r in rows() if r["key"]=="sma20")
    check("legend params text updates to 30", r2["params"]=="30", r2["params"])

    # --- Persistence across reload ---
    pg.reload()
    pg.wait_for_function("state.candles.length > 100 && !document.querySelector('#loader').classList.contains('show')", timeout=90000)
    pg.wait_for_timeout(1200)
    r3 = rows()
    sma20r = next((r for r in r3 if r["key"]=="sma20"), None)
    check("reload: rows + length30 persist", sma20r is not None and sma20r["params"]=="30", str(sma20r))

    # --- Style tab: color + width, then Reset defaults ---
    pg.mouse.move(700, 300); pg.wait_for_timeout(350)  # Section 62: pane buttons hover par dikhte hain
    pg.click('.ind-lrow[data-indkey="sma20"] [data-act="gear"]'); pg.wait_for_timeout(450)
    pg.click('[data-indtab="style"]'); pg.wait_for_timeout(350)
    pg.evaluate("""() => { const c = document.querySelector('[data-style=\"color\"]');
      c.value = '#ff0000'; c.dispatchEvent(new Event('change', {bubbles:true})); }""")
    pg.wait_for_timeout(600)
    pg.select_option('[data-style="width"]', "3"); pg.wait_for_timeout(600)
    sty = pg.evaluate("({c: indCol('sma20','#2962ff'), w: indWid('sma20',1)})")
    check("style color+width applied+persisted", sty["c"]=="#ff0000" and sty["w"]==3, str(sty))
    pg.click("#indSetReset"); pg.wait_for_timeout(600)
    check("reset defaults clears style", pg.evaluate("JSON.parse(localStorage.getItem('tv_ind_style')||'{}').sma20") is None)
    # --- Visibility tab ---
    pg.click('[data-indtab="vis"]'); pg.wait_for_timeout(350)
    pg.uncheck('[data-vis="show"]'); pg.wait_for_timeout(600)
    check("visibility tab hide works", pg.evaluate("indHidden('sma20')") == True)
    pg.check('[data-vis="show"]'); pg.wait_for_timeout(600)
    check("visibility tab show works", pg.evaluate("indHidden('sma20')") == False)
    close_modal("indSettingsModal")

    # --- Trash RSI + Ctrl+Z restore ---
    pg.evaluate("histPast = [];")  # drawings undo stack empty -> Ctrl+Z should restore indicator
    pg.mouse.move(700, 300); pg.wait_for_timeout(350)  # Section 62
    pg.click('.ind-lrow[data-indkey="rsi"] [data-act="trash"]'); pg.wait_for_timeout(700)
    tr = pg.evaluate("({on: !!state.indicators.rsi, chk: document.querySelector('.ind-chk[data-ind=\"rsi\"]').checked})")
    check("trash removes RSI + unchecks panel", tr["on"]==False and tr["chk"]==False, str(tr))
    check("rsi row gone", all(r["key"]!="rsi" for r in rows()))
    pg.keyboard.press("Control+z"); pg.wait_for_timeout(700)
    check("Ctrl+Z restores RSI", pg.evaluate("!!state.indicators.rsi") == True and any(r["key"]=="rsi" for r in rows()))

    # --- More menu: move up/down + reset ---
    pg.evaluate("indStyle.sma50 = {color:'#00ff00'}; saveIndStyle(); refreshIndicators();")
    pg.hover('.ind-lrow[data-indkey="sma50"]'); pg.wait_for_timeout(300)
    order0 = [r["key"] for r in rows()]
    pg.click('.ind-lrow[data-indkey="sma50"] [data-act="more"]'); pg.wait_for_timeout(450)
    check("more menu opens", pg.evaluate("document.querySelector('#indMoreMenu').classList.contains('open')"))
    pg.click('#indMoreMenu [data-more="up"]'); pg.wait_for_timeout(450)
    order1 = [r["key"] for r in rows()]
    check("move up swaps legend order", order1.index("sma50") == order0.index("sma50")-1, f"{order0} -> {order1}")
    pg.click('.ind-lrow[data-indkey="sma50"] [data-act="more"]'); pg.wait_for_timeout(400)
    pg.click('#indMoreMenu [data-more="down"]'); pg.wait_for_timeout(450)
    order2 = [r["key"] for r in rows()]
    check("move down restores order", order2 == order0, str(order2))
    pg.click('.ind-lrow[data-indkey="sma50"] [data-act="more"]'); pg.wait_for_timeout(400)
    pg.click('#indMoreMenu [data-more="reset"]'); pg.wait_for_timeout(550)
    check("more-menu reset clears style", pg.evaluate("JSON.parse(localStorage.getItem('tv_ind_style')||'{}').sma50") is None)

    # --- Collapse chevron ---
    pg.click('.ind-lchev'); pg.wait_for_timeout(400)
    col = pg.evaluate("""() => ({cls: document.querySelector('#indLegend').classList.contains('collapsed'),
      ls: localStorage.getItem('tv_ind_legend_collapsed'),
      rowsDisp: getComputedStyle(document.querySelector('#indLegend .ind-lrows')).display,
      chevVisible: !!document.querySelector('#indLegend .ind-lchev')})""")
    check("chevron collapses rows + persists", col["cls"] and col["ls"]=="1" and col["rowsDisp"]=="none" and col["chevVisible"], str(col))
    pg.click('.ind-lchev'); pg.wait_for_timeout(400)
    check("chevron expands again", pg.evaluate("document.querySelector('#indLegend').classList.contains('collapsed')") == False)

    # --- Volume eye hide (buildAll path) ---
    pg.click('.ind-lrow[data-indkey="volume"] [data-act="eye"]'); pg.wait_for_timeout(800)
    check("volume hide removes series", pg.evaluate("volumeSeries == null") == True)
    pg.click('.ind-lrow[data-indkey="volume"] [data-act="eye"]'); pg.wait_for_timeout(800)
    check("volume show restores series", pg.evaluate("volumeSeries != null") == True)

    # --- ICT eye hide flag + Sessions param edit ---
    pg.click('.ind-lrow[data-indkey="ict"] [data-act="eye"]'); pg.wait_for_timeout(400)
    check("ict hidden flag + row dim", pg.evaluate("indHidden('ict')") == True and next(r for r in rows() if r["key"]=="ict")["hidden"])
    pg.click('.ind-lrow[data-indkey="ict"] [data-act="eye"]'); pg.wait_for_timeout(400)
    pg.click('.ind-lrow[data-indkey="sessions"] [data-act="gear"]'); pg.wait_for_timeout(450)
    pg.fill('[data-fxg="hist"]', "6"); pg.keyboard.press("Tab"); pg.wait_for_timeout(600)
    check("fx hist param=6 (Section 63)", pg.evaluate("fxSessionsCfg().hist") == 6)
    close_modal("indSettingsModal")
    check("sessions params text shows hist 6", "hist 6" in next(r for r in rows() if r["key"]=="sessions")["params"])
    pg.evaluate("localStorage.removeItem('tv_fxsessions_v1'); fxCfgCache = null; drawDrawings(); renderIndLegend();")

    # --- No-pan safety: drag starting on a legend row ---
    sp0 = pg.evaluate("chart.timeScale().scrollPosition()")
    nd0 = pg.evaluate("drawings.length")
    box = pg.evaluate("(() => { const r = document.querySelector('.ind-lrow[data-indkey=\"sma20\"]').getBoundingClientRect(); return {x: r.left + r.width/2, y: r.top + r.height/2}; })()")
    pg.mouse.move(box["x"], box["y"]); pg.mouse.down(); pg.wait_for_timeout(120)
    pg.mouse.move(box["x"] + 130, box["y"] + 35, steps=8); pg.wait_for_timeout(180); pg.mouse.up(); pg.wait_for_timeout(400)
    sp1 = pg.evaluate("chart.timeScale().scrollPosition()")
    modal_open = pg.evaluate("document.querySelector('#indSettingsModal').classList.contains('open')")
    check("drag on legend row: no pan, no draw, no modal", abs(sp1-sp0) < 0.01 and pg.evaluate("drawings.length")==nd0 and not modal_open, f"scroll {sp0}->{sp1} modal={modal_open}")

    check("no page errors", len(page_errors) == 0, str(page_errors[:3]))
    print(f"TOTAL FAILS: {len(fails)} {fails}")
    b.close()
