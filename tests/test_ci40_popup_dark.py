from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1400, "height": 850})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("http://127.0.0.1:8000/")
    pg.wait_for_function("state && state.candles && state.candles.length > 50 && !document.querySelector('#loader').classList.contains('show')", timeout=90000)
    pg.mouse.click(900, 350)
    pg.keyboard.press("5")
    pg.wait_for_timeout(500)
    bg = pg.evaluate("getComputedStyle(document.querySelector('#ciCard')).backgroundColor")
    print("ciCard bg:", bg)
    assert "23, 27, 38" in bg  # #171b26
    pg.screenshot(path="/tmp/ci_popup_dark.png")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.querySelector('#ciModal.open') === null")
    assert not errs
    print("POPUP DARK PASS, pageerrors:", errs)
    b.close()
