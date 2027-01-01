from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

bell_answer = {"text": ""}
BASE = "http://127.0.0.1:8000/"
with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    def on_dialog(d):
        m = d.message or ""
        if "quick alert" in m:
            d.accept(bell_answer["text"])
        else:
            d.accept("1")
    page.on("dialog", on_dialog)
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(2500)
    def ev(js, arg=None): return page.evaluate(js, arg)
    def w(ms): page.wait_for_timeout(ms)
    def noerr(tag):
        ok(f"no pageerror ({tag})", len([e for e in errs if "favicon" not in e.lower()]) == 0, str(errs[:2]))

    # 71+72 chips & countdown
    chips = ev("document.getElementById('mktChips86').textContent")
    ok("market chips: 24x7 + NSE + sessions", "24×7" in chips and "NSE" in chips and "London" in chips, chips.strip()[:90])
    cd = ev("document.getElementById('sessCount86').textContent")
    import re
    ok("session countdown HH:MM:SS dikha", bool(re.search(r"\d{2}:\d{2}:\d{2}", cd)), cd)

    # 73+74 info modal + gauge
    ev("document.getElementById('infoBtn86').click()"); w(700)
    ok("info modal khula (exchange row hai)", ev("document.getElementById('infoModal86').classList.contains('open')")
       and "Exchange" in ev("document.getElementById('infoBody86').textContent"))
    marker = ev("""() => { const g = document.getElementById('infoGauge86');
        const m = g.querySelector('div'); if (!m) return null;
        const left = parseFloat(m.style.left); return (left >= 0 && left <= 100) ? left : null; }""")
    ok("range gauge marker 0-100% par hai", marker is not None, f"left={marker}")
    gtxt = ev("document.getElementById('infoGaugeTxt86').textContent")
    ok("gauge text me % position hai", "%" in gtxt, gtxt)

    # 75 correlation
    cur = ev("state.symbol")
    other = "ETHUSDT" if cur == "BTCUSDT" else "BTCUSDT"
    ev("(o) => { document.getElementById('corrSym86').value = o; }", other)
    ev("document.getElementById('corrBtn86').click()")
    try:
        page.wait_for_function("() => /r =/.test(document.getElementById('corrOut86').textContent)", timeout=40000)
        corr_ok = True
    except Exception:
        corr_ok = False
    ok("correlation calculate hua (r = ...)", corr_ok, ev("document.getElementById('corrOut86').textContent")[:120])
    ev("document.getElementById('infoModal86').classList.remove('open')"); w(300)

    # 76 ticker tape
    ev("document.getElementById('tapeBtn86').click()"); w(2500)
    tape_on = ev("document.getElementById('tape86').classList.contains('on')")
    tape_html = ev("document.getElementById('tapeTrack86').innerHTML")
    ok("tape ON + symbols/chg% aaye", tape_on and "%" in tape_html and "BTC" in tape_html, tape_html[:100])

    # 80 WL mini range bar + 78 bell present
    ev("renderWatchlist()"); w(500)
    bell_n = ev("document.querySelectorAll('[data-bell86]').length")
    ok("watchlist har row par 🔔 hai", bell_n >= 5, f"n={bell_n}")
    bar_ok = ev("document.getElementById('wlRows').innerHTML.includes('24h low-high')")
    ok("WL row me 24h range mini-bar hai", bar_ok)

    # 78 bell: pair ±1% (khaali answer)
    other_sym = ev("(() => watchlist.find(s => s !== state.symbol))()")
    watch_before = ev("state.symbol")
    bell_answer["text"] = ""
    ev("(s) => document.querySelector(`[data-bell86=\"${s}\"]`).click()", other_sym)
    w(700)
    pair = ev("(s) => alerts.filter(a => a.symbol === s && a.kind === 'price').length", other_sym)
    ok("bell khaali = ±1% pair alerts bane + chart nahi khula", pair == 2 and ev("state.symbol") == watch_before,
       f"pair={pair} sym={other_sym}")
    # 78 bell: single price
    tick = ev("(s) => tickData[s] && tickData[s].price", other_sym)
    if tick:
        bell_answer["text"] = str(round(tick * 1.02, 2))
        ev("(s) => document.querySelector(`[data-bell86=\"${s}\"]`).click()", other_sym)
        w(700)
        third = ev("(s) => alerts.filter(a => a.symbol === s).length", other_sym)
        ok("bell number = single alert (upar wali taraf)", third == 3, f"n={third}")
    else:
        ok("bell number = single alert", False, "tickData nahi mila")

    # 77 multi-symbol alert fires from ticker stream
    # pair ke below alert (cur*0.99) ko trigger-zone me daal do: price ko tick*1.05 kardo (cond below)
    ev("""(s) => { const t = tickData[s]; if (!t) return;
        const belows = alerts.filter(a => a.symbol === s && a.cond === 'below');
        if (belows.length) belows[0].price = t.price * 1.05; saveAlerts(); }""", other_sym)
    w(300)
    try:
        page.wait_for_function("(s) => !alerts.some(a => a.symbol === s && a.cond === 'below')", arg=other_sym, timeout=15000)
        fired_ok = True
    except Exception:
        fired_ok = False
    ok("dusre symbol ka alert ticker se baja (chart yahan hai phir bhi)", fired_ok)

    # 79 drawings ke saath PNG
    ev("""() => { const cs = state.candles;
        drawings.push({type:'hline', p1:{time: cs[100].time, price: cs[100].close}, hidden:false});
        saveDrawings(); drawDrawings(); }""")
    w(600)
    try:
        with page.expect_download(timeout=20000) as dl:
            ev("document.getElementById('shotBtn').click()"); w(500)
            ev("document.querySelector('[data-shot=\"drawings\"]').click()")
        path = "/tmp/shot_draw_test.png"
        dl.value.save_as(path)
        sig = open(path, "rb").read(4)
        ok("drawings PNG download hua (PNG signature)", sig == b"\x89PNG", f"file={dl.value.suggested_filename}")
    except Exception as e:
        ok("drawings PNG download hua", False, str(e)[:140])

    page.screenshot(path="/home/user/section86-tape.png")
    ok("regression: 50 indicators", ev("document.querySelectorAll('[data-ind]').length") == 50)
    noerr("poora §86 flow")
    b.close()

fails = [r for r in results if not r[1]]
print(f"TOTAL FAILS: {len(fails)}  ({len(results)} checks)")
