from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900})
    page_errors = []
    page.on("pageerror", lambda e: page_errors.append(str(e)))
    page.goto("http://127.0.0.1:8000/", wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(600)

    def rows():
        return page.evaluate("document.querySelectorAll('#srModalList .sr-row[data-s]').length")
    def close_modal_keyboard():
        page.keyboard.press("Escape")
        page.wait_for_timeout(250)

    # --- 1. click top search -> modal opens, input focused, ALL symbols shown ---
    page.click("#searchInput")
    page.wait_for_timeout(400)
    ok("modal opens on top-input click", page.evaluate("document.querySelector('#symSearchModal').classList.contains('open')"))
    ok("modal input auto-focused", page.evaluate("document.activeElement.id") == "srModalInput")
    n_all = rows()
    n_universe = page.evaluate("UNIVERSE.length")
    ok("empty search shows ALL symbols", n_all == n_universe, f"(rows={n_all}, UNIVERSE={n_universe})")
    tabs = page.evaluate("[...document.querySelectorAll('#srTabs .sr-tab')].map(t => t.textContent)")
    ok("tabs = All + 3 brokers", tabs == ["All", "OANDA", "FOREX.com", "FXCM"], str(tabs))
    first_row = page.evaluate("document.querySelector('#srModalList .sr-row[data-s]').dataset.s")
    ok("first row is first UNIVERSE symbol", first_row == "BTCUSDT", first_row)

    # --- 2. filter "oanda" ---
    page.keyboard.type("oanda")
    page.wait_for_timeout(250)
    r = page.evaluate("[...document.querySelectorAll('#srModalList .sr-row[data-s]')].map(x => x.dataset.s)")
    ok("filter 'oanda' -> only OANDA:XAUUSD", r == ["OANDA:XAUUSD"], str(r))
    rowtxt = page.evaluate("document.querySelector('#srModalList .sr-row[data-s]').innerText")
    ok("row shows desc + range tag + badge", ("Gold Spot / U.S. Dollar" in rowtxt) and ("2010–2026" in rowtxt) and ("OANDA" in rowtxt), rowtxt.replace("\n", " | "))

    # --- 3. filter "gold" ---
    page.evaluate("document.querySelector('#srModalInput').value = ''; document.querySelector('#srModalInput').dispatchEvent(new Event('input', {bubbles: true}))")
    page.keyboard.type("gold")
    page.wait_for_timeout(250)
    r = page.evaluate("[...document.querySelectorAll('#srModalList .sr-row[data-s]')].map(x => x.dataset.s)")
    ok("filter 'gold' -> gold family rows", len(r) >= 7 and "OANDA:XAUUSD" in r and "GC=F" in r, str(r))

    # --- 4. no results state ---
    page.evaluate("document.querySelector('#srModalInput').value = 'xyzqq'; document.querySelector('#srModalInput').dispatchEvent(new Event('input', {bubbles: true}))")
    page.wait_for_timeout(250)
    empty_txt = page.evaluate("document.querySelector('#srModalList .sr-empty') ? document.querySelector('#srModalList .sr-empty').textContent : ''")
    ok("no-match message shown", "No symbols found matching your search" in empty_txt, empty_txt)

    # --- 5. broker tab FOREX.com ---
    page.evaluate("document.querySelector('#srModalInput').value = ''; document.querySelector('#srModalInput').dispatchEvent(new Event('input', {bubbles: true}))")
    page.click('#srTabs .sr-tab[data-broker="FOREXCOM"]')
    page.wait_for_timeout(250)
    r = page.evaluate("[...document.querySelectorAll('#srModalList .sr-row[data-s]')].map(x => x.dataset.s)")
    ok("FOREX.com tab -> only FOREXCOM:XAUUSD", r == ["FOREXCOM:XAUUSD"], str(r))
    badge = page.evaluate("document.querySelector('#srModalList .sr-badge').textContent")
    ok("badge shows FOREX.com", badge == "FOREX.com", badge)
    page.click('#srTabs .sr-tab[data-broker="all"]')
    page.wait_for_timeout(200)
    ok("All tab restores full list", rows() == n_universe)

    # --- 6. keyboard nav + Enter loads ETHUSDT ---
    page.keyboard.press("ArrowDown"); page.wait_for_timeout(120)
    page.keyboard.press("ArrowDown"); page.wait_for_timeout(120)
    page.keyboard.press("ArrowUp"); page.wait_for_timeout(120)
    sel = page.evaluate("document.querySelector('#srModalList .sr-row.sel').dataset.s")
    ok("arrow nav: sel = ETHUSDT (0->2->1)", sel == "ETHUSDT", sel)
    page.keyboard.press("Enter")
    page.wait_for_function("() => state.symbol === 'ETHUSDT' && state.candles && state.candles.length > 50", timeout=30000)
    page.wait_for_timeout(300)
    ok("Enter loads chart, modal closed", not page.evaluate("document.querySelector('#symSearchModal').classList.contains('open')"))
    ok("top input synced", page.evaluate("document.querySelector('#searchInput').value") == "ETH/USDT")
    ok("watermark synced", page.evaluate("document.querySelector('#watermark').textContent") == "ETH/USDT")
    ok("legend symbol synced", "ETH/USDT" in page.evaluate("document.querySelector('#legend .sym').textContent"))

    # --- 7. typing in modal does NOT trigger chart shortcuts (tf key '5' ignored) ---
    tf_before = page.evaluate("state.tf")
    page.click("#searchInput")
    page.wait_for_timeout(350)
    page.keyboard.press("5")
    page.wait_for_timeout(200)
    ok("typing '5' in modal input does not change timeframe", page.evaluate("state.tf") == tf_before)

    # --- 8. Escape closes ---
    close_modal_keyboard()
    ok("Escape closes modal", not page.evaluate("document.querySelector('#symSearchModal').classList.contains('open')"))

    # --- 9. Ctrl+K opens, backdrop click closes ---
    page.keyboard.press("Control+k")
    page.wait_for_timeout(350)
    ok("Ctrl+K opens modal", page.evaluate("document.querySelector('#symSearchModal').classList.contains('open')"))
    page.mouse.click(12, 12)
    page.wait_for_timeout(300)
    ok("backdrop click closes modal", not page.evaluate("document.querySelector('#symSearchModal').classList.contains('open')"))

    # --- 10. row click loads FOREXCOM gold + labels correct ---
    page.click("#searchInput")
    page.wait_for_timeout(350)
    page.click('#srModalList .sr-row[data-s="FOREXCOM:XAUUSD"]')
    page.wait_for_function("() => state.symbol === 'FOREXCOM:XAUUSD' && state.candles && state.candles.length > 50", timeout=30000)
    page.wait_for_timeout(400)
    ok("row click loads FOREXCOM:XAUUSD", page.evaluate("state.symbol") == "FOREXCOM:XAUUSD")
    ok("modal closed after row click", not page.evaluate("document.querySelector('#symSearchModal').classList.contains('open')"))
    sym_exch = page.evaluate("document.querySelector('#symExch').textContent")
    ok("topbar exchange shows FOREX.com (no BINANCE/Tether)", "FOREX.com" in sym_exch, sym_exch)
    legend_txt = page.evaluate("document.querySelector('#legend').innerText")
    ok("legend shows FOREX.com, no Tether junk", ("FOREX.com" in legend_txt) and ("Tether" not in legend_txt), legend_txt.split("\n")[0])

    # --- 11. '/' shortcut opens (chart focused) ---
    page.mouse.click(700, 450)  # chart par click -> focus body
    page.wait_for_timeout(200)
    page.keyboard.press("/")
    page.wait_for_timeout(350)
    ok("'/' opens modal when chart focused", page.evaluate("document.querySelector('#symSearchModal').classList.contains('open')"))

    # --- screenshot (visual) ---
    page.keyboard.type("xau")
    page.wait_for_timeout(300)
    page.screenshot(path="/tmp/search_modal.png")
    close_modal_keyboard()

    ok("no JS page errors", len(page_errors) == 0, "; ".join(page_errors[:3]))
    b.close()

fails = [r for r in results if not r[1]]
print(f"\n=== {len(results) - len(fails)}/{len(results)} PASS ===")
if fails:
    print("FAILED:", [f[0] for f in fails])
