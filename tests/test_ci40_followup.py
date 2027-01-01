from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8000/"
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1400, "height": 850})
    page_errors = []
    console_errors = []
    pg.on("pageerror", lambda e: page_errors.append(str(e)))
    def on_console(m):
        if m.type == "error":
            txt = m.text
            if "WebSocket connection" in txt or "favicon" in txt.lower():
                return
            console_errors.append(txt)
    pg.on("console", on_console)
    pg.goto(URL)
    pg.wait_for_function("state && state.candles && state.candles.length > 50 && !document.querySelector('#loader').classList.contains('show')", timeout=90000)
    pg.mouse.click(900, 350)
    pg.keyboard.press("5")
    pg.wait_for_timeout(300)
    pg.keyboard.type("0")
    pg.keyboard.press("Enter")
    pg.wait_for_function("""state.tf === '50m' && state.candles.length > 50 &&
      document.querySelector('#srcLabel').textContent.includes('50m') &&
      !document.querySelector('#loader').classList.contains('show') &&
      document.querySelector('#ciModal.open') === null""", timeout=180000)
    pg.wait_for_timeout(1000)
    vals = pg.evaluate("""({tf: state.tf, n: state.candles.length, src: document.querySelector('#srcLabel').textContent,
      active: document.querySelectorAll('.tf-btn.active').length,
      diff: state.candles.length > 1 ? state.candles[1].time - state.candles[0].time : null,
      legend: document.querySelector('#legend') ? document.querySelector('#legend').textContent : ''})""")
    print("50M DONE:", vals)
    assert vals["tf"] == "50m" and vals["n"] > 50 and "50m" in vals["src"] and vals["active"] == 0 and vals["diff"] == 3000, vals
    pg.screenshot(path="/tmp/ci_50m_done.png")
    print("page_errors:", page_errors)
    print("console_errors_filtered:", console_errors)
    assert not page_errors
    assert not console_errors
    print("FOLLOWUP PASS")
    b.close()
