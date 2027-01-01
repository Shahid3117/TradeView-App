import json
from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

with open("/tmp/backup_test88.json", "w") as f:
    json.dump({"app": "TradeView", "version": 1, "exportedAt": "2026-01-01T00:00:00.000Z",
               "keys": {"tv_profile_name": "Restore Test", "tv_watchlist": json.dumps(["BTCUSDT"])}}, f)

BASE = "http://127.0.0.1:8000/"
with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    def on_dialog(d):
        m = d.message or ""
        if "capital" in m:
            d.accept("5000")
        elif "Purana PIN" in m:
            d.accept("2580")
        else:
            d.accept("1")
    page.on("dialog", on_dialog)
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(1400)
    def ev(js, arg=None): return page.evaluate(js, arg)
    def w(ms): page.wait_for_timeout(ms)
    def noerr(tag):
        ok(f"no pageerror ({tag})", len([e for e in errs if "favicon" not in e.lower()]) == 0, str(errs[:2]))

    # ---------- 96+100: backup modal + profile ----------
    ev("document.getElementById('backupBtn88').click()"); w(600)
    ok("backup modal khula", ev("document.getElementById('backupModal88').classList.contains('open')"))
    ev("""() => { document.getElementById('profName88').value = 'Shahid Trader';
        document.getElementById('profSave88').click(); }""")
    w(500)
    ok("profile naam save + chip ST dikha", ev("localStorage.getItem('tv_profile_name')") == "Shahid Trader"
       and "ST" in ev("document.getElementById('profileChip88').textContent")
       and ev("document.getElementById('profileChip88').style.display") == "")

    # ---------- 93+95: backup download ----------
    try:
        with page.expect_download(timeout=15000) as dl:
            ev("document.getElementById('backupNew88').click()")
        path = "/tmp/backup_dl_test.json"
        dl.value.save_as(path)
        data = json.load(open(path))
        keys = data.get("keys", {})
        ok("backup file: keys hain, PIN nahi", isinstance(keys, dict) and len(keys) > 5 and "tv_pin_hash" not in keys,
           f"keys={len(keys)} file={dl.value.suggested_filename}")
    except Exception as e:
        ok("backup download", False, str(e)[:140])
    w(400)
    ok("last-backup info dikha", "Aakhri backup" in ev("document.getElementById('backupInfo88').textContent"))

    # ---------- 97: chart CSV ----------
    try:
        with page.expect_download(timeout=15000) as dl:
            ev("document.getElementById('chartCsv88').click()")
        path = "/tmp/chart_csv_test.csv"
        dl.value.save_as(path)
        lines = open(path, encoding="utf-8", errors="ignore").read().strip().splitlines()
        ok("chart CSV: header + candles", len(lines) > 50 and lines[0].startswith("time,open"), f"lines={len(lines)}")
    except Exception as e:
        ok("chart CSV download", False, str(e)[:140])

    # ---------- 98: drawings export ----------
    ev("""() => { const cs = state.candles;
        drawings.push({type:'hline', p1:{time: cs[100].time, price: cs[100].close}, hidden:false});
        saveDrawings(); }""")
    w(300)
    ev("document.getElementById('backupModal88').classList.remove('open')"); w(300)
    try:
        with page.expect_download(timeout=15000) as dl:
            ev("document.getElementById('backupBtn88').click()"); w(400)
            ev("document.getElementById('drawExport88').click()")
        path = "/tmp/drawings_test.json"
        dl.value.save_as(path)
        dj = json.load(open(path))
        ok("drawings export: symbol + drawings sahi", dj.get("symbol") == ev("state.symbol") and len(dj.get("drawings", [])) >= 1)
    except Exception as e:
        ok("drawings export", False, str(e)[:140])
    ev("document.getElementById('backupModal88').classList.remove('open')"); w(300)

    # ---------- 91+92: paper CSV + custom capital ----------
    ev("document.getElementById('btToggleBtn').click()"); w(500)
    ev("document.querySelector('[data-bttab=\"paper\"]').click()"); w(500)
    ev("""() => { document.getElementById('paperQty').value = '0.001';
        paper.positions.length = 0; paper.closed.length = 0; savePaper(); renderPaper(); }""")
    w(300)
    ev("document.getElementById('paperBuy').click()"); w(600)
    ev("document.getElementById('paperClose').click()"); w(600)
    ok("paper trade band hui (closed=1)", ev("paper.closed.length") == 1)
    try:
        with page.expect_download(timeout=15000) as dl:
            ev("document.getElementById('paperCsv88').click()")
        path = "/tmp/paper_csv_test.csv"
        dl.value.save_as(path)
        lines = open(path, encoding="utf-8", errors="ignore").read().strip().splitlines()
        ok("paper CSV: header + trade row", len(lines) >= 2 and "PnL" in lines[0], f"lines={len(lines)}")
    except Exception as e:
        ok("paper CSV download", False, str(e)[:140])
    ev("document.getElementById('paperBuy').click()"); w(500)
    ev("document.getElementById('paperReset').click()"); w(800)
    ok("custom capital reset: cash 5000 + positions saaf", ev("paper.cash") == 5000 and ev("paper.positions.length") == 0,
       f"cash={ev('paper.cash')}")
    ev("document.getElementById('btPanel').classList.remove('open')"); w(300)

    # ---------- 99: WL refresh button ----------
    ok("WL refresh button hai", ev("!!document.getElementById('wlRefresh88')"))
    ev("document.getElementById('wlRefresh88').click()"); w(600)

    # ---------- 94: restore ----------
    ev("document.getElementById('backupBtn88').click()"); w(500)
    page.set_input_files("#backupFile88", "/tmp/backup_test88.json")
    w(900)
    btn_txt = ev("document.getElementById('backupRestoreBtn88').textContent")
    ok("restore: file mili, arm-lable aaya", "Restore lagao" in btn_txt, btn_txt)
    ev("document.getElementById('backupRestoreBtn88').click()"); w(400)
    ev("document.getElementById('backupRestoreBtn88').click()"); w(500)
    try:
        page.wait_for_function("() => localStorage.getItem('tv_profile_name') === 'Restore Test'", timeout=25000)
        restored = True
    except Exception:
        restored = False
    ok("restore apply: naam badal gaya (reload ke baad)", restored)
    page.wait_for_timeout(1500)
    ok("restore ke baad chip RT dikha", "RT" in ev("document.getElementById('profileChip88').textContent"),
       ev("document.getElementById('profileChip88').textContent"))

    # ---------- 100: PIN lock (aakhir me) ----------
    ev("document.getElementById('backupBtn88').click()"); w(500)
    ev("""() => { document.getElementById('pinNew88').value = '2580';
        document.getElementById('pinSet88').click(); }""")
    w(500)
    ok("PIN set ho gaya (hash save)", bool(ev("localStorage.getItem('tv_pin_hash')")))
    ev("document.getElementById('pinLockNow88').click()"); w(600)
    ok("lock overlay dikha", ev("document.getElementById('lock88').style.display") == "flex")
    ev("""() => { document.getElementById('lockPin88').value = '0000';
        document.getElementById('lockGo88').click(); }""")
    w(500)
    ok("galat PIN: lock raha", ev("document.getElementById('lock88').style.display") == "flex")
    ev("""() => { document.getElementById('lockPin88').value = '2580';
        document.getElementById('lockGo88').click(); }""")
    w(500)
    ok("sahi PIN: unlock ho gaya", ev("document.getElementById('lock88').style.display") == "none")
    # PIN badlo (purana prompt) -> 1357
    ev("document.getElementById('backupBtn88').click()"); w(400)
    ev("""() => { document.getElementById('pinNew88').value = '1357';
        document.getElementById('pinSet88').click(); }""")
    w(600)
    ev("document.getElementById('pinLockNow88').click()"); w(500)
    ev("""() => { document.getElementById('lockPin88').value = '1357';
        document.getElementById('lockGo88').click(); }""")
    w(500)
    ok("PIN badal gaya (naya 1357 chalta hai)", ev("document.getElementById('lock88').style.display") == "none")
    # reload par auto-lock
    page.reload(wait_until="domcontentloaded")
    page.wait_for_timeout(2500)
    auto_locked = ev("document.getElementById('lock88').style.display") == "flex"
    ok("reload par auto-lock aaya", auto_locked)
    ev("""() => { document.getElementById('lockPin88').value = '1357';
        document.getElementById('lockGo88').click(); }""")
    w(500)
    ok("auto-lock unlock hua", ev("document.getElementById('lock88').style.display") == "none")

    ok("regression: 50 indicators", ev("document.querySelectorAll('[data-ind]').length") == 50)
    noerr("poora §88 flow")
    b.close()

fails = [r for r in results if not r[1]]
print(f"TOTAL FAILS: {len(fails)}  ({len(results)} checks)")
