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
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(900)

    def stats():
        return page.evaluate("window.__fxStats || {boxes:0,plots:0,candles:0,instances:[]}")
    def open_fx(tab="style"):
        page.evaluate("document.querySelector('.ind-lrow[data-indkey=\"sessions\"] [data-act=\"gear\"]').click()")
        page.wait_for_timeout(600)
        if tab:
            page.click(f'.indset-tab[data-indtab="{tab}"]'); page.wait_for_timeout(500)
    def close_modal():
        page.evaluate("document.querySelector('#indSettingsModal [data-close]').click()")
        page.wait_for_timeout(400)
    def set_chk(sel, val):
        page.evaluate("""([s, v]) => { const el = document.querySelector(s); el.checked = v; el.dispatchEvent(new Event('change', {bubbles: true})); }""", [sel, val])
        page.wait_for_timeout(450)

    page.evaluate("if (!settings.sessions) document.querySelector('#sessionsBtn').click()")
    page.wait_for_timeout(800)
    ok("ON + boxes/plots > 0 (dono series)", stats()["boxes"] > 0 and stats()["plots"] > 0, str(stats()))
    page.screenshot(path="/tmp/s67_chart.png")

    # --- Style tab plots area detailing ---
    open_fx("style")
    d = page.evaluate("""() => ({barColor: document.querySelector('[data-fxbar]').checked, plotCandle: document.querySelector('[data-fxpc]').checked,
      sessN: document.querySelectorAll('[data-fxsess]').length, crossN: document.querySelectorAll('[data-fxcross]').length,
      sess0label: document.querySelector('[data-fxsess="0"]').closest('.fx64-srow').textContent.trim().slice(0, 12),
      cross0label: document.querySelector('[data-fxcross="0"]').closest('.fx64-srow').textContent.trim().slice(0, 16),
      tri0: document.querySelector('[data-fxtri="0"]').textContent, tri1: document.querySelector('[data-fxtri="1"]').textContent})""")
    ok("Bar Color + PlotCandle defaults ON", d["barColor"]==True and d["plotCandle"]==True, str(d))
    ok("Sess rows 8 + Cross rows 8", d["sessN"]==8 and d["crossN"]==8, str(d))
    ok("labels Sess1_high / Cross sess1_high + △/▽", d["sess0label"].startswith("Sess1_high") and d["cross0label"].startswith("Cross sess1_high") and d["tri0"]=="△" and d["tri1"]=="▽", str(d))
    page.evaluate("document.querySelector('#indSetBody').scrollTop = 1100")
    page.wait_for_timeout(400)
    page.screenshot(path="/tmp/s67_style.png")

    # --- Sess plot controls ---
    page.select_option('[data-fxsessstyle="0"]', "dashed"); page.wait_for_timeout(400)
    ok("Sess1_high style dashed save", page.evaluate("fxSessionsCfg().plots.sess[0].style") == "dashed")
    page.select_option('[data-fxsesswid="0"]', "3"); page.wait_for_timeout(400)
    ok("Sess1_high width 3 save", page.evaluate("fxSessionsCfg().plots.sess[0].wid") == 3)
    page.evaluate("document.querySelector('[data-fxsessmode=\"0\"]').click()")
    page.wait_for_timeout(450)
    ok("% button -> percent mode + on class", page.evaluate("fxSessionsCfg().plots.sess[0].mode") == "percent" and page.evaluate("document.querySelector('[data-fxsessmode=\"0\"]').classList.contains('on')") == True)
    page.evaluate("document.querySelector('[data-fxsessmode=\"0\"]').click()")
    page.wait_for_timeout(400)
    ok("% button dobara -> absolute", page.evaluate("fxSessionsCfg().plots.sess[0].mode") == "absolute")

    # --- Cross tri toggle ---
    page.evaluate("document.querySelector('[data-fxtri=\"1\"]').click()")
    page.wait_for_timeout(450)
    ok("tri toggle sess1_low ▽->△ + save", page.evaluate("fxSessionsCfg().plots.cross[1].tri") == False and page.evaluate("document.querySelector('[data-fxtri=\"1\"]').textContent") == "△")
    page.select_option('[data-fxcrossmode="1"]', "percent"); page.wait_for_timeout(400)
    ok("Cross mode percent save", page.evaluate("fxSessionsCfg().plots.cross[1].mode") == "percent")

    # --- Bar Color gate ---
    set_chk('[data-fxbar]', False)
    ok("Bar Color OFF save", page.evaluate("fxSessionsCfg().plots.barColor") == False)
    set_chk('[data-fxbar]', True)

    # --- PlotCandle gate (candleOn pehle ON) ---
    set_chk('[data-fxg="candleOn"]', True)
    ok("candleOn ON -> candles > 0", stats()["candles"] > 0, str(stats()))
    set_chk('[data-fxpc]', False)
    ok("PlotCandle OFF -> candles 0", stats()["candles"] == 0, str(stats()))
    set_chk('[data-fxpc]', True)
    ok("PlotCandle ON -> candles wapas", stats()["candles"] > 0, str(stats()))
    close_modal()

    # --- Migration: purane (Section 66) array plots -> object plots ---
    page.evaluate("""() => { const c = fxSessionsCfg(); c.plots = [{on:false, style:'cross', mode:'percent'}, {on:true, style:'line', mode:'absolute'}]; localStorage.setItem('tv_fxsessions_v1', JSON.stringify(c)); }""")
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1000)
    ok("migration: array plots -> sess/cross object", page.evaluate("(() => { const p = fxSessionsCfg().plots; return p && !Array.isArray(p) && p.sess.length === 8 && p.cross.length === 8 && p.cross[0].on === false && p.sess[0].on === false && p.sess[1].on === true && p.cross[1].on === false; })()") == True)

    # --- Reset defaults ---
    open_fx("style")
    page.click("#indSetReset"); page.wait_for_timeout(600)
    ok("reset par plots defaults (sess solid/1, cross tri)", page.evaluate("(() => { const p = fxSessionsCfg().plots; return p.barColor === true && p.sess[0].style === 'solid' && p.sess[0].wid === 1 && p.cross[0].tri === true; })()") == True)
    close_modal()

    errs = [e for e in errs if "favicon" not in e.lower()]
    ok("no page errors", len(errs) == 0, str(errs[:4]))

    fails = [n for n, c in results if not c]
    print(f"\nTOTAL FAILS: {len(fails)}  ({len(results)} checks) {fails if fails else ''}")
    b.close()
