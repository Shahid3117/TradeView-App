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
    def noerr(tag):
        ok(f"no pageerror ({tag})", len([e for e in errs if "favicon" not in e.lower()]) == 0, str(errs[:2]))

    # perpdata endpoint structure (live data sandbox se na bhi aaye to JSON sahi hona chahiye)
    pj = ev("""async () => { const r = await fetch('/api/perpdata?symbol=BTCUSDT'); return await r.json().catch(() => ({})); }""")
    ok("perpdata endpoint JSON structure sahi", isinstance(pj, dict) and "symbol" in pj and "ok" in pj, str(pj)[:100])

    # source badge LIVE for BTC
    ev("srcBadge81()")
    ok("source badge BTC = LIVE", ev("document.getElementById('srcBadge81').textContent") == "LIVE")

    # HTF EMA enable + cache fill
    ev("document.querySelector('[data-ind=\"htfema\"]').click()")
    page.wait_for_function("() => document.getElementById('indLegend').textContent.includes('HTF EMA')", timeout=15000)
    page.wait_for_function("() => Object.keys(htfCache81).length > 0", timeout=30000)
    w(800)
    ok("HTF EMA ON + 4h cache bhara", True, str(ev("Object.keys(htfCache81)")))

    # HTF RSI enable
    ev("document.querySelector('[data-ind=\"htfrsi\"]').click()")
    page.wait_for_function("() => document.getElementById('indLegend').textContent.includes('HTF RSI')", timeout=15000)
    ok("HTF RSI ON + legend", True)

    # HTF S/R lines
    ev("document.querySelector('[data-ind=\"htfsr\"]').click()")
    page.wait_for_function("() => document.getElementById('indLegend').textContent.includes('HTF S/R')", timeout=15000)
    try:
        page.wait_for_function("() => htfSrLines81.length > 0", timeout=60000)
        ok("HTF S/R daily lines bani", ev("htfSrLines81.length") > 0, f"lines={ev('htfSrLines81.length')}")
    except Exception:
        ok("HTF S/R daily lines bani", False)

    # MTF dashboard
    page.locator("#mtfBtn81").click()
    page.wait_for_function("() => document.getElementById('mtfStatus81').textContent.includes('load ho gaye')", timeout=90000)
    mtf = ev("""() => { const rows = document.querySelectorAll('#mtfTbody81 tr').length;
        const txt = document.getElementById('mtfTbody81').textContent; return {rows, hasRsi: txt.includes('RSI')}; }""")
    ok("MTF dashboard: rows + RSI cells", mtf["rows"] >= 3 and mtf["hasRsi"], str(mtf))
    ev("document.getElementById('mtfModal81').classList.remove('open')")

    # Futures modal (live data aa sakta hai ya honest fail — status line kuch to bole)
    page.locator("#perpBtn81").click()
    page.wait_for_function("""() => { const t = document.getElementById('perpStatus81').textContent;
        return t.includes('load ho gaya') || t.includes('nahi mila'); }""", timeout=45000)
    fst = ev("document.getElementById('perpStatus81').textContent")
    ok("Futures modal status line (load ya honest-fail)", "Status:" in fst, fst[:120])
    ev("document.getElementById('perpModal81').classList.remove('open')")

    # Premium chip on OKX gold perp
    ev("loadSymbol('OKX:XAUUSDT', state.tf)")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    try:
        page.wait_for_function("() => document.getElementById('premChip81').style.display !== 'none'", timeout=30000)
        oktxt = ev("document.getElementById('premChip81').textContent")
        ok("premium chip OKX gold par dikha", "Prem" in oktxt, oktxt)
    except Exception:
        ok("premium chip OKX gold par dikha", False, ev("document.getElementById('premChip81').style.display"))
    ev("loadSymbol('BTCUSDT', state.tf)")
    page.wait_for_function("() => state.symbol === 'BTCUSDT' && state.candles.length > 50", timeout=60000)

    # Favourite TF: Alt+click 1h
    ev("""() => { const b = document.querySelector('[data-tf="1h"]');
        b.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, altKey: true})); }""")
    w(600)
    fav = ev("localStorage.getItem('tv_fav_tfs') || ''")
    ok("Alt+click se 1h favourite save", "1h" in fav, fav)
    ok("favourite chip bana", page.locator("#favTf81 button").count() >= 1)
    ev("document.querySelector('#favTf81 button').click()")
    page.wait_for_function("() => state.tf === '1h'", timeout=20000)
    ok("favourite chip click -> 1h TF laga", True)
    ev("loadSymbol(state.symbol, '15m')")
    page.wait_for_function("() => state.tf === '15m' && state.candles.length > 50", timeout=60000)

    opts = ev("[...document.querySelectorAll('#chartTypeSel option')].length")
    ok("regression-lite: 17 chart types", opts == 17, str(opts))
    ok("regression-lite: 50 panel indicators", ev("document.querySelectorAll('.ind-chk[data-ind]').length") == 50)

    noerr("poora §81 flow")
    b.close()

fails = [r for r in results if not r[1]]
print(f"TOTAL FAILS: {len(fails)}  ({len(results)} checks)")
