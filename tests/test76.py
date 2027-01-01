from playwright.sync_api import sync_playwright
import re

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

    # 1) Sync button + modal
    page.locator("#syncBtn").click(); w(500)
    ok("syncBtn se modal khula", ev("document.getElementById('syncModal').classList.contains('open')"))

    # 2) Key generate
    page.locator("#syncGenBtn").click(); w(500)
    kval = ev("document.getElementById('syncKeyInput').value")
    ok("key generate: TRADE-XXXX-XXXX format", bool(re.match(r"^TRADE-[A-Z0-9]{4}-[A-Z0-9]{4}$", kval or "")), str(kval))
    ok("key localStorage me saved", ev("localStorage.getItem('tv_sync_key')") == kval)

    # 3) Marker set + Sync now → server par
    ev("localStorage.setItem('tv_m2_marker', 'hello76')")
    page.locator("#syncPushBtn").click(); w(1200)
    st = ev("document.getElementById('syncStatusLine').textContent")
    ok("push ke baad status 'save ho gaya'", "save ho gaya" in st, st)
    pulled = ev("""async () => { const r = await fetch('/api/sync/pull?key=' + encodeURIComponent(localStorage.getItem('tv_sync_key'))); const j = await r.json(); return j; }""")
    ok("server pull: marker mila", pulled.get("ok") and pulled.get("state", {}).get("tv_m2_marker") == "hello76", str(pulled)[:120])
    ok("payload me tv_sync_key EXCLUDE hai", "tv_sync_key" not in pulled.get("state", {}))
    ok("payload me tv_cache_last EXCLUDE hai", "tv_cache_last" not in pulled.get("state", {}))
    ok("tv_sync_last server par gaya (timestamp)", ev("!!localStorage.getItem('tv_sync_last')"))

    # 4) Local marker delete → pull (2-step) → reload par wapas
    ev("localStorage.removeItem('tv_m2_marker')")
    ok("marker locally delete", ev("localStorage.getItem('tv_m2_marker')") is None)
    page.locator("#syncPullBtn").click(); w(400)
    btn_txt = ev("document.getElementById('syncPullBtn').textContent")
    ok("pull pehli click par arm (confirm text)", "Pakka" in btn_txt, btn_txt)
    page.locator("#syncPullBtn").click()
    page.wait_for_function("() => localStorage.getItem('tv_m2_marker') === 'hello76'", timeout=20000)
    page.wait_for_timeout(1200)
    ok("pull+reload ke baad marker wapas (cloud restore)", ev("localStorage.getItem('tv_m2_marker')") == "hello76")

    # 5) Auto-sync: ON karo, marker2 set, server par ~20s me aana chahiye
    page.locator("#syncBtn").click(); w(400)
    page.locator("#syncAutoChk").click(); w(400)
    ok("auto-sync ON persisted", ev("localStorage.getItem('tv_sync_auto')") == "1")
    ev("localStorage.setItem('tv_m2_auto', 'yes42')")
    found = False
    for _ in range(12):
        w(2000)
        r = ev("""async () => { const r = await fetch('/api/sync/pull?key=' + encodeURIComponent(localStorage.getItem('tv_sync_key'))); const j = await r.json(); return j.state && j.state.tv_m2_auto; }""")
        if r == "yes42":
            found = True
            break
    ok("auto-sync: change khud cloud par gaya (<=24s)", found, str(r))
    ev("localStorage.setItem('tv_sync_auto', '0')")  # cleanup test ke baad

    # 6) Wrong key safety: local data untouched
    ev("localStorage.setItem('tv_m2_keep', 'keepme')")
    ev("document.getElementById('syncModal').classList.remove('open')"); w(300)
    page.locator("#syncBtn").click(); w(400)
    ev("const i = document.getElementById('syncKeyInput'); i.value = 'WRONGKEY99'; i.dispatchEvent(new Event('change', {bubbles:true}))")
    w(300)
    page.locator("#syncPullBtn").click(); w(350)
    page.locator("#syncPullBtn").click(); w(1200)
    st2 = ev("document.getElementById('syncStatusLine').textContent")
    ok("wrong key: status fail dikha", "fail" in st2, st2)
    ok("wrong key: local marker untouched", ev("localStorage.getItem('tv_m2_keep')") == "keepme")
    ok("wrong key: koi reload nahi (marker abhi bhi hai)", ev("localStorage.getItem('tv_m2_marker')") == "hello76")

    # 7) Existing features intact (regression-lite)
    opts = ev("[...document.querySelectorAll('#chartTypeSel option')].length")
    ok("regression-lite: 17 chart types abhi bhi", opts == 17, str(opts))
    ok("regression-lite: candles loaded", ev("state.candles.length") > 50)

    noerr("poora M2 flow")
    b.close()

fails = [r for r in results if not r[1]]
print(f"TOTAL FAILS: {len(fails)}  ({len(results)} checks)")
