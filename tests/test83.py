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
    page.wait_for_timeout(1200)
    def ev(js, arg=None): return page.evaluate(js, arg)
    def w(ms): page.wait_for_timeout(ms)
    def noerr(tag):
        ok(f"no pageerror ({tag})", len([e for e in errs if "favicon" not in e.lower()]) == 0, str(errs[:2]))
    def loglen():
        return ev("JSON.parse(localStorage.getItem('tv_alert_log') || '[]').length")
    def close_px():
        return ev("state.candles[state.candles.length-1].close")

    # ---------- Price alert (UI) ----------
    ev("document.getElementById('alertBtn').click()")
    w(400)
    cp = close_px()
    ev("""(cp) => { document.getElementById('alertPriceInput').value = cp * 1.01;
        document.getElementById('alertCondSel').value = 'above';
        document.getElementById('alertAddBtn').click(); }""", cp)
    w(500)
    a1 = ev("alerts.length === 1 && (alerts[0].kind || 'price') === 'price'")
    ok("UI se price alert bana", a1, str(ev("alerts[0]")))
    # door-% list me dikha?
    dist = ev("document.getElementById('alertsList').innerHTML.includes('% door')")
    ok("list me door-% dikha", dist)
    # abhi trigger nahi hona chahiye
    ev("(cp) => checkAlerts(cp)", cp); w(300)
    ok("price door hai to alert nahi baja", ev("alerts.length") == 1)

    # ---------- Repeat alert ----------
    ev("""(cp) => { alerts.length = 0; saveAlerts();
        alerts.push({symbol: state.symbol, kind: 'price', cond: 'below', price: cp * 0.99, repeat: true});
        saveAlerts(); }""", cp)
    w(300)
    l0 = loglen()
    ev("(cp) => checkAlerts(cp * 0.98)", cp); w(400)
    ok("repeat: pehli baar baja + alert bacha raha", ev("alerts.length") == 1 and loglen() == l0 + 1,
       f"log {l0}->{loglen()}")
    ev("(cp) => checkAlerts(cp * 0.97)", cp); w(300)
    ok("repeat: same side par dobara nahi baja (spam-proof)", loglen() == l0 + 1)
    ev("(cp) => checkAlerts(cp * 1.00)", cp); w(300)
    ev("(cp) => checkAlerts(cp * 0.98)", cp); w(400)
    ok("repeat: wapas side badla to dobara baja", loglen() == l0 + 2, f"log={loglen()}")

    # ---------- RSI standalone alert ----------
    ev("""() => { alerts.length = 0; saveAlerts();
        alerts.push({symbol: state.symbol, kind: 'rsi', op: 'above', val: 5}); saveAlerts(); }""")
    w(300); l1 = loglen()
    ev("(cp) => checkAlerts(cp)", cp); w(400)
    ok("RSI alert baja (one-shot gaya) + log me RSI", ev("alerts.length") == 0 and loglen() == l1 + 1
       and "RSI" in ev("alertLog83[0].msg"), ev("alertLog83[0] && alertLog83[0].msg"))

    # ---------- % move alert ----------
    ev("""() => { alerts.push({symbol: state.symbol, kind: 'pct', pct: 0.01, mins: 1440}); saveAlerts(); }""")
    w(300); l2 = loglen()
    ev("(cp) => checkAlerts(cp)", cp); w(400)
    ok("% move alert baja + log", loglen() == l2 + 1 and "Move" in ev("alertLog83[0].msg"), ev("alertLog83[0].msg"))

    # ---------- Multi-condition AND (UI objects) ----------
    ev("""(cp) => { alerts.push({symbol: state.symbol, kind: 'price', cond: 'above', price: cp * 1.05,
        cond2: {kind: 'rsi', op: 'below', val: 1}, logic: 'and'}); saveAlerts(); }""", cp)
    w(300); l3 = loglen()
    ev("(cp) => checkAlerts(cp)", cp); w(300)
    ok("multi AND: dono false to nahi baja", ev("alerts.length") == 1 and loglen() == l3)
    ev("""(cp) => { const a = alerts[0]; a.price = cp * 0.99; a.cond2.val = 99; }""", cp)
    ev("(cp) => checkAlerts(cp)", cp); w(400)
    ok("multi AND: dono true hue to baja", ev("alerts.length") == 0 and loglen() == l3 + 1)

    # ---------- Drawing alert (UI) ----------
    ev("""() => { const cs = state.candles;
        drawings.push({type: 'hline', p1: {time: cs[100].time, price: cs[100].close}, uid: 'testline1', hidden: false});
        saveDrawings(); }""")
    w(300)
    ev("document.getElementById('alertBtn').click()"); w(400)
    ev("""() => { const k = document.getElementById('alertKind83'); k.value = 'drawing';
        k.dispatchEvent(new Event('change', {bubbles: true})); }""")
    w(400)
    opts = ev("document.querySelectorAll('#alertDrawSel83 option').length")
    ok("drawing select me line drawing aayi", opts >= 1, f"opts={opts}")
    ev("document.getElementById('alertAddBtn').click()"); w(500)
    da = ev("alerts.find(a => a.kind === 'drawing')")
    ok("drawing alert bana (uid ke saath)", da is not None and da.get("uid") == "testline1", str(da))
    lp = ev("drawingPrice83(drawings[drawings.length-1])")
    ev("(lp) => checkAlerts(lp * 0.99)", lp); w(300)
    l4 = loglen()
    ev("(lp) => checkAlerts(lp * 1.01)", lp); w(400)
    ok("drawing line cross par alert baja", loglen() == l4 + 1 and "Drawing line" in ev("alertLog83[0].msg"), ev("alertLog83[0].msg"))
    # line move = alert move
    newp = ev("""() => { const d = drawings.find(x => x.uid === 'testline1'); d.p1.price = d.p1.price * 0.5; saveDrawings();
        return drawingPrice83(d); }""")
    ok("drawingPrice83 nayi line price deta hai", abs(newp - lp * 0.5) < 1e-6, f"{lp}->{newp}")

    # ---------- Expiry prune ----------
    ev("""() => { alerts.push({symbol: state.symbol, kind: 'price', cond: 'above', price: 1, expiresAt: Date.now() - 1000});
        saveAlerts(); }""")
    w(200)
    ev("(cp) => checkAlerts(cp)", close_px()); w(300)
    ok("expire alert prune ho gaya", ev("!alerts.some(a => a.expiresAt && a.expiresAt < Date.now())"))

    # ---------- Sound + notification settings ----------
    ev("document.getElementById('alertBtn').click()"); w(300)
    ev("""() => { const s = document.getElementById('alertSoundSel83'); s.value = 'chime';
        s.dispatchEvent(new Event('change', {bubbles: true}));
        const n = document.getElementById('alertNotif83'); n.checked = false;
        n.dispatchEvent(new Event('change', {bubbles: true})); }""")
    w(300)
    ok("sound=chime + notif=off save hue",
       ev("localStorage.getItem('tv_alert_sound')") == "chime" and ev("localStorage.getItem('tv_alert_notif')") == "0")
    ev("document.getElementById('alertTest83').click()"); w(500)
    ok("test sound button crash-free", True)

    # ---------- History UI + clear ----------
    ev("renderAlertsList()"); w(300)
    hist = ev("document.getElementById('alertsList').innerHTML.includes('Alert History')")
    ok("list me Alert History section hai", hist)
    ev("document.querySelector('[data-allogclear]').click()"); w(300)
    ok("history clear ho gayi", loglen() == 0)

    kinds = ev("[...document.querySelectorAll('#alertKind83 option')].map(o => o.value)")
    ok("modal me 4 alert types", kinds == ["price", "rsi", "pct", "drawing"], str(kinds))
    opts17 = ev("[...document.querySelectorAll('#chartTypeSel option')].length")
    ok("regression: 17 chart types", opts17 == 17, str(opts17))

    noerr("poora §83 flow")
    b.close()

fails = [r for r in results if not r[1]]
print(f"TOTAL FAILS: {len(fails)}  ({len(results)} checks)")
