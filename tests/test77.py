from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

BASE = "http://127.0.0.1:8000/"
with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("dialog", lambda d: d.accept("1"))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1300)
    def ev(js, arg=None): return page.evaluate(js, arg)
    def w(ms): page.wait_for_timeout(ms)
    def rows_count(): return page.locator("#scrTbody tr[data-sym]").count()
    def pct_of(i):
        txt = page.locator("#scrTbody tr[data-sym]").nth(i).locator("td").nth(2).inner_text()
        return float(txt.replace("%", "").replace("+", "").strip())
    def noerr(tag):
        ok(f"no pageerror ({tag})", len([e for e in errs if "favicon" not in e.lower()]) == 0, str(errs[:2]))

    # 1) Button + modal
    ok("screenerBtn topbar par hai", page.locator("#screenerBtn").count() == 1)
    page.locator("#screenerBtn").click()
    page.wait_for_selector("#scrTbody tr[data-sym]", timeout=60000)
    ok("modal khula + rows aaye (>=25)", ev("document.getElementById('screenerModal').classList.contains('open')") and rows_count() >= 25, f"rows={rows_count()}")

    # 2) Rows me BTCUSDT + watchlist symbol (XAUUSD ya NIFTY) present
    syms = page.locator("#scrTbody tr[data-sym]").evaluate_all("els => els.map(e => e.dataset.sym)")
    ok("BTCUSDT row hai", "BTCUSDT" in syms)
    ok("ETHUSDT row hai", "ETHUSDT" in syms)
    ok("koi stablecoin pair nahi (USDCUSDT/USDAUSDT excluded)", not any(s in syms for s in ("USDCUSDT", "USD1USDT", "FDUSDUSDT")))
    ok("watchlist rows bhi merge hui (koi WATCHLIST symbol)", any(s in syms for s in ("XAUUSD", "GC=F", "^NSEI", "RELIANCE.NS", "AAPL")), str(syms)[:140])

    # 3) Default sort = changePct desc
    ok("default sort: pehle 2 rows ke % desc order me", pct_of(0) >= pct_of(1), f"{pct_of(0)} >= {pct_of(1)}")

    # 4) Header click -> sort flip (asc)
    page.locator('#scrHeadRow th[data-k="changePct"]').click(); w(500)
    ok("header click par sort ulta (asc)", pct_of(0) <= pct_of(1), f"{pct_of(0)} <= {pct_of(1)}")
    page.locator('#scrHeadRow th[data-k="changePct"]').click(); w(500)
    ok("dobara click par desc wapas", pct_of(0) >= pct_of(1))

    # 5) Filter: sirf gainers
    page.locator("#scrFilter").select_option("gainers"); w(500)
    n = rows_count()
    allpos = all(pct_of(i) > 0 for i in range(min(n, 8)))
    ok("filter Gainers: saare % positive", n >= 1 and allpos, f"rows={n}")

    # 6) Filter: oversold/overbought RSI logic (rows count >=0, jo bhi ho RSI range me)
    page.locator("#scrFilter").select_option("overbought"); w(500)
    n2 = rows_count()
    rsi_ok = True
    for i in range(min(n2, 6)):
        t = page.locator("#scrTbody tr[data-sym]").nth(i).locator("td").nth(4).inner_text().strip()
        if t != "—" and float(t) < 70: rsi_ok = False
    ok("filter Overbought: RSI sab >=70 ya —", rsi_ok, f"rows={n2}")

    # 7) Search BTC
    page.locator("#scrFilter").select_option("all"); w(300)
    page.locator("#scrSearch").fill("BTC"); w(500)
    ss = page.locator("#scrTbody tr[data-sym]").evaluate_all("els => els.map(e => e.dataset.sym)")
    ok("search BTC: saari rows BTC wali", len(ss) >= 1 and all("BTC" in s for s in ss), str(ss))
    page.locator("#scrSearch").fill(""); w(400)
    ok("search clear par rows wapas", rows_count() >= 25)

    # 8) Row click -> chart switch (ETHUSDT)
    page.locator('#scrTbody tr[data-sym="ETHUSDT"]').first.click()
    w(600)
    ok("row click par modal band", not ev("document.getElementById('screenerModal').classList.contains('open')"))
    page.wait_for_function("() => state.symbol === 'ETHUSDT'", timeout=20000)
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    ok("chart ETHUSDT par switch ho gaya", ev("state.symbol") == "ETHUSDT")

    # 9) Dobara kholo + Refresh
    page.locator("#screenerBtn").click()
    page.wait_for_selector("#scrTbody tr[data-sym]", timeout=60000)
    page.locator("#scrRefreshBtn").click()
    page.wait_for_function("() => document.getElementById('scrStatusLine').textContent.includes('load ho gaye')", timeout=60000)
    page.wait_for_function("() => document.querySelectorAll('#scrTbody tr[data-sym]').length >= 25", timeout=60000)
    upd = ev("document.getElementById('scrUpdated').textContent")
    ok("refresh ke baad rows + updated line", "symbols" in upd, upd)
    st = ev("document.getElementById('scrStatusLine').textContent")
    ok("status line 'load ho gaye'", "load ho gaye" in st, st)

    # 10) Regression-lite
    opts = ev("[...document.querySelectorAll('#chartTypeSel option')].length")
    ok("regression-lite: 17 chart types abhi bhi", opts == 17, str(opts))
    ok("regression-lite: syncBtn abhi bhi hai", page.locator("#syncBtn").count() == 1)
    ok("regression-lite: candles loaded", ev("state.candles.length") > 50)

    noerr("poora M3 flow")
    b.close()

fails = [r for r in results if not r[1]]
print(f"TOTAL FAILS: {len(fails)}  ({len(results)} checks)")
