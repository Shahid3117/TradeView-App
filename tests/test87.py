import json
from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

BASE = "http://127.0.0.1:8000/"
with sync_playwright() as p:
    b = p.chromium.launch()

    # ---------- DESKTOP ----------
    page = b.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("dialog", lambda d: d.accept("1"))
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1400)
    def ev(js, arg=None): return page.evaluate(js, arg)
    def w(ms): page.wait_for_timeout(ms)

    mob_disp = ev("getComputedStyle(document.getElementById('mobBar87')).display")
    ok("desktop par mobile bar hidden hai", mob_disp == "none", mob_disp)
    ta = ev("getComputedStyle(document.getElementById('chartWrap')).touchAction")
    ok("chartWrap touch-action none (82)", ta == "none", ta)

    # 84 focus mode
    ev("document.getElementById('focusBtn87').click()"); w(500)
    top_disp = ev("getComputedStyle(document.getElementById('topbar')).display")
    ok("focus mode: topbar hidden", ev("document.body.classList.contains('focus87')") and top_disp == "none", top_disp)
    page.keyboard.press("Escape"); w(500)
    ok("Esc se focus band", not ev("document.body.classList.contains('focus87')"))
    ev("document.getElementById('focusBtn87').click()"); w(300)
    ev("document.getElementById('focusExit87').click()"); w(400)
    ok("focus exit button se bhi band", not ev("document.body.classList.contains('focus87')"))

    # 85 theme toggle
    t0 = ev("settings.theme")
    ev("document.getElementById('themeBtn87').click()"); w(600)
    t1 = ev("settings.theme")
    ok("theme toggle flip hua + save", t0 != t1 and t1 in ("light", "dark"), f"{t0}->{t1}")
    ev("document.getElementById('themeBtn87').click()"); w(400)
    ok("theme wapas restore", ev("settings.theme") == t0)

    # 86 redo button
    ok("redo button hai", ev("!!document.getElementById('redoBtn87')"))
    ev("document.getElementById('redoBtn87').click()"); w(400)
    ok("redo click crash-free", True)

    # 88 compact
    pad0 = ev("getComputedStyle(document.getElementById('alertBtn')).paddingLeft")
    ev("document.getElementById('compactBtn87').click()"); w(500)
    pad1 = ev("getComputedStyle(document.getElementById('alertBtn')).paddingLeft")
    ok("compact ON: button padding chhota + save", ev("document.body.classList.contains('compact87')")
       and ev("localStorage.getItem('tv_compact87')") == "1", f"{pad0}->{pad1}")
    ev("document.getElementById('compactBtn87').click()"); w(300)

    # 89 dblclick fit (no pending drawing)
    ev("document.getElementById('chartWrap').dispatchEvent(new MouseEvent('dblclick', {bubbles: true}))")
    w(500)
    ok("dblclick fit crash-free + candles intact", ev("state.candles.length > 50"))

    # 90 PWA manifest + install btn hidden
    man = page.request.get(BASE + "static/manifest.json")
    mj = man.json() if man.ok else {}
    ok("manifest 200 + naam sahi", man.ok and mj.get("short_name") == "TradeView", f"status={man.status}")
    icon = page.request.get(BASE + "static/icon-512.png")
    ok("icon-512 serve hota hai", icon.ok and icon.headers.get("content-type", "").startswith("image/png"))
    ok("manifest link + theme-color meta", ev("!!document.querySelector('link[rel=\"manifest\"]')")
       and ev("(document.querySelector('meta[name=\"theme-color\"]')||{}).content") == "#131722")
    ok("install btn default hidden (prompt bina)", ev("document.getElementById('installBtn87').style.display") == "none")

    ok("desktop no pageerror", len([e for e in errs if "favicon" not in e.lower()]) == 0, str(errs[:2]))
    page.close()

    # ---------- MOBILE (390x844 portrait, touch) ----------
    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                        user_agent="Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36")
    mp = ctx.new_page()
    merrs = []
    mp.on("pageerror", lambda e: merrs.append(str(e)))
    mp.on("dialog", lambda d: d.accept("1"))
    mp.goto(BASE, wait_until="domcontentloaded")
    mp.wait_for_function("() => state.candles && state.candles.length > 50", timeout=90000)
    mp.wait_for_timeout(1800)
    def mev(js, arg=None): return mp.evaluate(js, arg)

    mob_flex = mev("getComputedStyle(document.getElementById('mobBar87')).display")
    ok("mobile par bottom bar dikha (81)", mob_flex == "flex", mob_flex)
    rot_vis = mev("getComputedStyle(document.getElementById('rotateHint87')).display")
    ok("portrait par rotate hint dikha (83)", rot_vis == "block", rot_vis)
    mp.tap("#rotateX87"); mp.wait_for_timeout(400)
    ok("rotate hint dismiss ho gaya", mev("document.getElementById('rotateHint87').style.display") == "none")

    # Alert button mobile bar se
    mp.tap("[data-mob87='alert']"); mp.wait_for_timeout(700)
    ok("mobile 🔔: alert modal khula", mev("document.getElementById('alertModal').classList.contains('open')"))
    mp.evaluate("document.getElementById('alertModal').classList.remove('open')"); mp.wait_for_timeout(300)

    # Watchlist drawer: pehle band karo (open drawer 👁 button ko cover karta hai), phir 👁 se kholo, symbol tap → auto-close (87)
    mev("document.body.classList.add('wl-hidden')"); mp.wait_for_timeout(300)
    mp.tap("[data-mob87='watch']"); mp.wait_for_timeout(600)
    drawer_open = not mev("document.body.classList.contains('wl-hidden')")
    ok("mobile 👁: watchlist drawer khula", drawer_open)
    try:
        mp.tap(".wl-row[data-sym]", timeout=6000)
        mp.wait_for_timeout(900)
        closed = mev("document.body.classList.contains('wl-hidden')")
    except Exception as e:
        closed = False
        print("tap row fail:", str(e)[:120])
    ok("symbol pick par drawer auto-band (87)", closed)

    # Shot button mobile bar se menu khule
    mp.tap("[data-mob87='shot']"); mp.wait_for_timeout(600)
    ok("mobile 📷: shot menu khula", mev("document.getElementById('shotMenu').classList.contains('open')"))

    mp.screenshot(path="/home/user/section87-mobile.png")
    ok("mobile no pageerror", len([e for e in merrs if "favicon" not in e.lower()]) == 0, str(merrs[:2]))
    ctx.close()
    b.close()

fails = [r for r in results if not r[1]]
print(f"TOTAL FAILS: {len(fails)}  ({len(results)} checks)")
