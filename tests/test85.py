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
    page.wait_for_timeout(1400)
    def ev(js, arg=None): return page.evaluate(js, arg)
    def w(ms): page.wait_for_timeout(ms)
    def noerr(tag):
        ok(f"no pageerror ({tag})", len([e for e in errs if "favicon" not in e.lower()]) == 0, str(errs[:2]))

    # ---------- 61-63,70: Replay loop / jump / progress / ArrowLeft ----------
    ev("enterReplay(Math.min(150, state.candles.length - 1))")
    w(800)
    ok("replay on + bar dikha", ev("replay.on") and ev("document.getElementById('replayBar').classList.contains('open')"))
    prog = ev("document.getElementById('replayProg85').textContent")
    ok("progress chip me Bar x/y dikha", "Bar " in prog, prog)

    # loop ON (UI button)
    ev("document.getElementById('replayLoop85').click()")
    w(300)
    ok("loop toggle ON save hua", ev("localStorage.getItem('tv_replay_loop')") == "1")
    ev("replayGoTo(state.allCandles.length - 2)")
    w(300)
    ev("document.getElementById('replayPlay').click()")
    w(1800)
    idx_after = ev("replay.idx")
    n_all = ev("state.allCandles.length")
    ok("loop: end se wapas start par ghuma (idx chota)", idx_after < n_all // 2, f"idx={idx_after}/{n_all}")
    ev("stopReplayPlay()"); w(200)

    # date jump
    ev("""() => { const c = state.allCandles[100]; const d = new Date(c.time * 1000);
        const p = n => String(n).padStart(2, '0');
        const el = document.getElementById('replayJump85');
        el.value = `${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`;
        el.dispatchEvent(new Event('change', {bubbles: true})); }""")
    w(700)
    jidx = ev("replay.idx")
    ok("date-jump bar 100 ke paas gaya", abs(jidx - 100) <= 1, f"idx={jidx}")

    # ArrowLeft step-back
    ev("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowLeft', bubbles: true, cancelable: true}))")
    w(500)
    ok("ArrowLeft: ek bar peeche gaya", ev("replay.idx") == jidx - 1, f"{jidx}->{ev('replay.idx')}")
    ev("exitReplay(false)"); w(600)
    ok("replay exit ho gaya", not ev("replay.on"))

    # ---------- 64-66: backtest extras + persist + CSV ----------
    ev("document.getElementById('btToggleBtn').click()"); w(600)
    ev("document.querySelector('[data-bttab=\"tester\"]').click()"); w(400)
    ev("document.getElementById('btRun').click()")
    try:
        page.wait_for_function("() => document.querySelectorAll('#btExtra85 .kpi').length >= 6", timeout=90000)
        extras_ok = True
    except Exception:
        extras_ok = False
    ok("extra stats aaye (Avg Win/Loss, consec, Long/Short %)", extras_ok and "Avg Win" in ev("document.getElementById('btExtra85').innerHTML"))
    ok("last result localStorage me save hua", ev("!!localStorage.getItem('tv_bt_last85')"))
    n_trades = ev("document.querySelectorAll('#btTradesBody tr').length")
    try:
        with page.expect_download(timeout=15000) as dl:
            ev("document.getElementById('btCsv85').click()")
        path = "/tmp/bt_trades_test.csv"
        dl.value.save_as(path)
        lines = open(path, encoding="utf-8", errors="ignore").read().strip().splitlines()
        ok("CSV download hua (header+trades)", len(lines) >= 2, f"lines={len(lines)}")
    except Exception as e:
        ok("CSV download hua", False, str(e)[:120])

    # reload -> purana result restore (bina run kiye)
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    w(1500)
    restored = ev("document.getElementById('btStats').innerHTML.includes('kpi')")
    ok("reload par purana backtest result restore", restored)
    ok("restore: extra stats bhi aaye", "Avg Win" in ev("document.getElementById('btExtra85').innerHTML"))

    # ---------- 67-69: paper close-all / chip / auto ----------
    ev("document.getElementById('btToggleBtn').click()"); w(500)
    ev("document.querySelector('[data-bttab=\"paper\"]').click()"); w(500)
    ev("""() => { const q = document.getElementById('paperQty'); q.value = '0.001';
        paper.positions.length = 0; paper.closed.length = 0; savePaper(); renderPaper(); }""")
    w(300)
    ev("document.getElementById('paperBuy').click()"); w(600)
    ev("document.getElementById('paperBuy').click()"); w(600)
    npos = ev("paper.positions.length")
    ok("paper: 2 positions banin", npos == 2, f"n={npos}")
    w(3500)
    chip_txt = ev("document.getElementById('paperChip85').textContent")
    chip_vis = ev("document.getElementById('paperChip85').style.display !== 'none'")
    ok("P/L chip dikha", chip_vis and "Paper" in chip_txt, chip_txt)
    ev("""() => { document.getElementById('btToggleBtn').click();
        document.querySelector('[data-bttab=\"tester\"]').click(); }""")
    w(500)
    ev("document.getElementById('paperChip85').click()"); w(700)
    paper_open = ev("document.getElementById('btPaperView').style.display !== 'none'")
    ok("chip click: paper tab khul gaya", paper_open)
    ev("document.getElementById('paperCloseAll85').click()"); w(600)
    ok("close-all: sab band, closed me gaye", ev("paper.positions.length") == 0 and ev("paper.closed.length") >= 2,
       f"closed={ev('paper.closed.length')}")

    # auto-strategy: rsiCalc stub karke signal force
    ev("""() => { window.__rsiOrig85 = rsiCalc;
        rsiCalc = (closes) => { const a = new Array(closes.length).fill(50); a[closes.length-1] = window.__rsiVal85; return a; };
        window.__rsiVal85 = 25; }""")
    w(200)
    ev("""() => { const s = document.getElementById('paperAutoRule85'); s.value = 'rsi';
        s.dispatchEvent(new Event('change', {bubbles: true})); }""")
    w(300)
    ok("auto ON save hua", ev("localStorage.getItem('tv_paper_auto')") == "rsi")
    try:
        page.wait_for_function("() => paper.positions.length >= 1", timeout=15000)
        auto_buy = True
    except Exception:
        auto_buy = False
    ok("auto RSI≤30: paper buy ho gaya", auto_buy, f"pos={ev('paper.positions.length')}")
    ev("""() => { window.__rsiVal85 = 80;
        const cs = state.candles; cs[cs.length-1].time += (TF_SECONDS[state.tf] || 900); }""")
    try:
        page.wait_for_function("() => paper.positions.length === 0", timeout=15000)
        auto_sell = True
    except Exception:
        auto_sell = False
    ok("auto RSI≥70: position band ho gayi", auto_sell)
    ev("""() => { rsiCalc = window.__rsiOrig85;
        const s = document.getElementById('paperAutoRule85'); s.value = 'off';
        s.dispatchEvent(new Event('change', {bubbles: true})); }""")
    w(300)

    ok("regression: 50 indicators + 44 drawings", ev("document.querySelectorAll('[data-ind]').length") == 50 and ev("Object.keys(DRAW_LABELS).length") == 44)
    noerr("poora §85 flow")
    b.close()

fails = [r for r in results if not r[1]]
print(f"TOTAL FAILS: {len(fails)}  ({len(results)} checks)")
