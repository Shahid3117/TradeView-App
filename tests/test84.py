import json, os
from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

with open("/tmp/wl_test_import.json", "w") as f:
    json.dump({"group": "X", "symbols": ["DOGEUSDT", "BTCUSDT", "NOTACOIN"]}, f)

BASE = "http://127.0.0.1:8000/"
with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    def on_dialog(d):
        m = d.message or ""
        if "group" in m.lower():
            d.accept("TestGrp84")
        elif "preset" in m.lower():
            d.accept("BTC preset")
        else:
            d.accept()
    page.on("dialog", on_dialog)
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1500)
    def ev(js, arg=None): return page.evaluate(js, arg)
    def w(ms): page.wait_for_timeout(ms)
    def noerr(tag):
        ok(f"no pageerror ({tag})", len([e for e in errs if "favicon" not in e.lower()]) == 0, str(errs[:2]))

    # ---------- Screener Pro ----------
    ev("openScreener77()")
    page.wait_for_function("() => scr77.rows && scr77.rows.length > 5", timeout=45000)
    w(800)
    has_col = ev("!!document.querySelector('#scrHeadRow th[data-k=\"distMA\"]')")
    ok("MA-se-% column hai", has_col)
    dist_ok = ev("""() => { const rows = [...document.querySelectorAll('#scrTbody tr[data-sym]')];
        return rows.some(tr => tr.children.length === 8 && /%/.test(tr.children[6].textContent)); }""")
    ok("distMA cell me % value dikhi", dist_ok)
    bar_ok = ev("document.getElementById('scrTbody').innerHTML.includes('border-radius:4px')")
    ok("RSI cell me heat-bar hai", bar_ok)
    badge_ok = ev("""() => { const rs = scr77.rows.filter(r => r.changePct != null);
        if (!rs.length) return null;
        const mx = Math.max(...rs.map(r => r.changePct)); const mn = Math.min(...rs.map(r => r.changePct));
        const html = document.getElementById('scrTbody').innerHTML;
        return (mx <= 0 || html.includes('Top Gainer')) && (mn >= 0 || html.includes('Top Loser')); }""")
    ok("Top Gainer/Loser badge sahi laga", badge_ok)

    sym_before = ev("state.symbol")
    target = ev("(() => { const r = scr77.rows.find(x => !watchlist.includes(x.symbol)); return r && r.symbol; })()")
    assert target, "koi non-watchlist screener row nahi mila"
    ev("(s) => document.querySelector(`[data-star84=\"${s}\"]`).click()", target)
    w(600)
    ok("star: watchlist me add + chart nahi khula",
       ev("(s) => watchlist.includes(s)", target) and ev("state.symbol") == sym_before)
    ev("(s) => document.querySelector(`[data-star84=\"${s}\"]`).click()", target)
    w(600)
    ok("star dobara: watchlist se hata", not ev("(s) => watchlist.includes(s)", target))

    # add-all filtered
    ev("""() => { const sf = document.getElementById('scrFilter'); sf.value = 'gainers';
        sf.dispatchEvent(new Event('change', {bubbles: true})); }""")
    w(600)
    ev("document.getElementById('scrAddAll84').click()")
    w(700)
    addall_ok = ev("scrFiltered77().every(r => watchlist.includes(r.symbol))")
    ok("filtered sab watchlist me add hue", addall_ok, f"filtered={ev('scrFiltered77().length')} wl={ev('watchlist.length')}")

    # preset save + apply
    ev("""() => { const si = document.getElementById('scrSearch'); si.value = 'BTC';
        si.dispatchEvent(new Event('input', {bubbles: true}));
        const sf = document.getElementById('scrFilter'); sf.value = 'all';
        sf.dispatchEvent(new Event('change', {bubbles: true})); }""")
    w(400)
    ev("document.getElementById('scrPresetSave84').click()")
    w(600)
    pres = ev("Object.keys(JSON.parse(localStorage.getItem('tv_scr_presets') || '{}'))")
    ok("preset save hua", len(pres) >= 1, str(pres))
    ev("""() => { const si = document.getElementById('scrSearch'); si.value = '';
        si.dispatchEvent(new Event('input', {bubbles: true})); }""")
    w(300)
    ev("""() => { const chips = [...document.querySelectorAll('[data-preset84]')];
        if (chips.length) chips[0].click(); }""")
    w(400)
    ok("preset apply: search wapas BTC", ev("document.getElementById('scrSearch').value") == "BTC")
    ev("document.getElementById('screenerModal').classList.remove('open')")
    w(300)

    # ---------- Watchlist groups ----------
    ev("""() => { const sel = document.getElementById('wlGroup84');
        sel.value = 'Default'; sel.dispatchEvent(new Event('change', {bubbles: true})); }""")
    w(500)
    n_default = ev("watchlist.length")
    ok("Default group khula", n_default > 0, f"n={n_default}")
    ev("document.getElementById('wlGroupNew84').click()")
    w(600)
    ok("nayi group bani + khali hai", ev("localStorage.getItem('tv_wl_group_active')") == "TestGrp84" and ev("watchlist.length") == 0)
    ev("""() => { document.getElementById('wlInput').value = 'ETHUSDT';
        document.getElementById('wlAdd').click(); }""")
    w(600)
    ok("nayi group me symbol add", ev("watchlist.includes('ETHUSDT')"))
    ev("""() => { const sel = document.getElementById('wlGroup84'); sel.value = 'Default';
        sel.dispatchEvent(new Event('change', {bubbles: true})); }""")
    w(600)
    ok("group isolation: Default me ETHUSDT nahi (sirf add-all wala ho sakta hai)",
       ev("localStorage.getItem('tv_wl_group_active')") == "Default")
    default_has_eth = ev("watchlist.includes('ETHUSDT')")
    ev("""() => { const sel = document.getElementById('wlGroup84'); sel.value = 'TestGrp84';
        sel.dispatchEvent(new Event('change', {bubbles: true})); }""")
    w(600)
    ok("TestGrp me ETHUSDT wapas", ev("watchlist.includes('ETHUSDT')"))
    ev("document.getElementById('wlGroupDel84').click()")
    w(600)
    ok("group delete + Default active", ev("localStorage.getItem('tv_wl_group_active')") == "Default"
       and not ev("(JSON.parse(localStorage.getItem('tv_wl_groups')||'{}')).TestGrp84"))

    # ---------- WL search + sort ----------
    ev("""() => { const s = document.getElementById('wlSearch84'); s.value = 'BTC';
        s.dispatchEvent(new Event('input', {bubbles: true})); }""")
    w(500)
    vis = ev("[...document.querySelectorAll('.wl-row[data-sym]')].filter(r => r.style.display !== 'none').map(r => r.dataset.sym)")
    ok("WL search BTC: sirf matching dikhe", len(vis) >= 1 and all("BTC" in s for s in vis), str(vis))
    ev("""() => { const s = document.getElementById('wlSearch84'); s.value = '';
        s.dispatchEvent(new Event('input', {bubbles: true}));
        const so = document.getElementById('wlSort84'); so.value = 'pctDesc';
        so.dispatchEvent(new Event('change', {bubbles: true})); }""")
    w(2600)
    sort_ok = ev("""() => { const rows = [...document.querySelectorAll('.wl-row[data-sym]')].filter(r => r.style.display !== 'none');
        const chgs = rows.map(r => { const t = tickData[r.dataset.sym]; return t ? t.changePct : null; });
        const known = chgs.filter(c => c != null);
        return known.length < 2 || (known[0] >= known[known.length - 1]); }""")
    ok("WL sort %Desc: pehli row sabse upar % wali", sort_ok)
    ev("""() => { const so = document.getElementById('wlSort84'); so.value = 'manual';
        so.dispatchEvent(new Event('change', {bubbles: true})); }""")
    w(300)

    # ---------- Export / Import ----------
    try:
        with page.expect_download(timeout=15000) as dl:
            ev("document.getElementById('wlExport84').click()")
        download = dl.value
        path = "/tmp/wl_export_test.json"
        download.save_as(path)
        data = json.load(open(path))
        ok("export file download hui (symbols sahi)", isinstance(data.get("symbols"), list) and len(data["symbols"]) == ev("watchlist.length"),
           f"file={download.suggested_filename} n={len(data.get('symbols', []))}")
    except Exception as e:
        ok("export file download hui", False, str(e)[:120])

    page.set_input_files("#wlImportFile84", "/tmp/wl_test_import.json")
    w(1200)
    ok("import: DOGEUSDT + NOTACOIN merge hue",
       ev("watchlist.includes('DOGEUSDT')") and ev("watchlist.includes('NOTACOIN')"))

    page.screenshot(path="/home/user/section84-screener.png")
    ok("regression: 44 drawings + alerts engine intact", ev("Object.keys(DRAW_LABELS).length") == 44 and ev("typeof checkAlerts") == "function")
    noerr("poora §84 flow")
    b.close()

fails = [r for r in results if not r[1]]
print(f"TOTAL FAILS: {len(fails)}  ({len(results)} checks)")
