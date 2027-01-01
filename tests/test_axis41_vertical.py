from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1400, "height": 850})
    pg.goto("http://127.0.0.1:8000/")
    pg.wait_for_function("state.candles.length > 50 && !document.querySelector('#loader').classList.contains('show')", timeout=90000)
    pg.wait_for_timeout(1000)
    def st():
        return pg.evaluate("""() => { const el=document.querySelector('#axisCd'); const c=state.candles[state.candles.length-1];
          return {d:getComputedStyle(el).display, y:mainSeries.priceToCoordinate(c.close), h:chart.paneSize().height}; }""")
    print("before", st())
    ax = pg.evaluate("document.querySelector('#chartWrap').clientWidth - 30")
    pg.mouse.move(ax, 250)
    for i in range(14):
        pg.mouse.wheel(0, -900)
        pg.wait_for_timeout(120)
        s = st()
        print(i, s)
        if s["d"] == "none":
            break
    pg.screenshot(path="/tmp/axis_cd_vertical.png")
    print("final", st())
    b.close()
