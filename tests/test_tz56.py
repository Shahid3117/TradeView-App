import re
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8000/"
fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra else ""), flush=True)
    if not cond: fails.append(name)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1400, "height": 850})
    page_errors = []
    pg.on("pageerror", lambda e: page_errors.append(str(e)) if "WebSocket" not in str(e) and "favicon" not in str(e) else None)
    pg.goto(URL)
    pg.wait_for_function("state.candles.length > 100 && !document.querySelector('#loader').classList.contains('show')", timeout=90000)
    pg.wait_for_timeout(2500)  # idle populate ke liye

    opts = pg.evaluate("""() => { const sel = document.querySelector('#csTzSel');
      return [...sel.options].map(o => ({v: o.value, t: o.textContent})); }""")
    vals = [o["v"] for o in opts]
    check("options count >= 400 (poori duniya)", len(opts) >= 400, f"count={len(opts)}")
    check("pehla option UTC", opts[0]["v"] == "UTC" and opts[0]["t"] == "UTC", str(opts[0]))
    must = ["Asia/Kolkata","Asia/Kathmandu","Pacific/Kiritimati","Pacific/Apia","Pacific/Chatham",
            "America/New_York","Europe/London","Australia/Sydney","Asia/Tokyo","Pacific/Auckland",
            "America/Los_Angeles","Asia/Karachi","America/Sao_Paulo","Africa/Cairo","Etc/GMT+12",
            "Asia/Tehran","America/St_Johns","Australia/Euclidean","Asia/Pyongyang","Pacific/Norfolk"]
    missing = [m for m in must if m not in vals]
    # Australia/Euclidean kuch builds me nahi hota — optional rakho
    missing = [m for m in missing if m != "Australia/Euclidean"]
    check("must-have zones present", len(missing) == 0, f"missing={missing}")
    byv = {o["v"]: o["t"] for o in opts}
    check("label Kolkata exact", byv.get("Asia/Kolkata") == "(UTC+5:30) Kolkata", str(byv.get("Asia/Kolkata")))
    check("label Kathmandu +5:45", byv.get("Asia/Kathmandu","").startswith("(UTC+5:45)"), str(byv.get("Asia/Kathmandu")))
    check("label Kiritimati +14", byv.get("Pacific/Kiritimati","").startswith("(UTC+14)"), str(byv.get("Pacific/Kiritimati")))
    check("label New York winter -5", byv.get("America/New_York","").startswith("(UTC-5)"), str(byv.get("America/New_York")))
    def offmin(t):
        m = re.match(r"\(UTC([+-])(\d+)(?::(\d{2}))?\)", t)
        if not m: return None
        v = int(m.group(2)) * 60 + int(m.group(3) or 0)
        return -v if m.group(1) == "-" else v
    offs = [offmin(o["t"]) for o in opts[1:]]
    check("saare labels parseable (UTC± format)", all(o is not None for o in offs), f"bad={sum(1 for o in offs if o is None)}")
    check("offset ascending order", all(offs[i] <= offs[i+1] for i in range(len(offs)-1)), f"first={offs[:3]} last={offs[-3:]}")
    check("range extremes -12..+14", offs[0] <= -720 and offs[-1] >= 840, f"{offs[0]}..{offs[-1]}")

    # ---- Select Kathmandu: chartTz + topbar label ----
    pg.evaluate("openChartSettings()"); pg.wait_for_timeout(700)
    pg.select_option("#csTzSel", "Asia/Kathmandu"); pg.wait_for_timeout(600)
    st = pg.evaluate("({tz: chartTz, short: tzShortLabel(), stored: localStorage.getItem('tv_tz')})")
    check("select Kathmandu -> chartTz + short label Kathmandu", st["tz"] == "Asia/Kathmandu" and st["short"] == "Kathmandu" and st["stored"] == "Asia/Kathmandu", str(st))
    pg.wait_for_timeout(1300)
    lbl = pg.evaluate("document.querySelector('#tzBtnLabel').textContent")
    check("topbar label Kathmandu dikhta hai", lbl == "Kathmandu", str(lbl))
    pg.screenshot(path="/tmp/tz56_settings.png")

    # ---- Cancel restore (snapshot UTC tha) + OK commit ----
    pg.evaluate("cancelChartSettings()"); pg.wait_for_timeout(400)
    stc = pg.evaluate("({tz: chartTz, stored: localStorage.getItem('tv_tz')})")
    check("Cancel par snapshot (UTC) restore", stc["tz"] == "UTC" and stc["stored"] == "UTC", str(stc))
    pg.evaluate("openChartSettings()"); pg.wait_for_timeout(600)
    pg.select_option("#csTzSel", "Asia/Kathmandu"); pg.wait_for_timeout(500)
    mid = pg.evaluate("chartTz")
    pg.click("#csOk"); pg.wait_for_timeout(600)
    back = pg.evaluate("({tz: chartTz, stored: localStorage.getItem('tv_tz')})")
    check("preview Kathmandu -> OK commit persist", mid == "Asia/Kathmandu" and back["tz"] == "Asia/Kathmandu" and back["stored"] == "Asia/Kathmandu", f"mid={mid} back={back}")

    # ---- Persistence: stored zone reload par reset nahi hoga ----
    pg.evaluate("localStorage.setItem('tv_tz', 'Pacific/Apia')")
    pg.reload()
    pg.wait_for_function("state.candles.length > 100 && !document.querySelector('#loader').classList.contains('show')", timeout=90000)
    pg.wait_for_timeout(2500)
    st2 = pg.evaluate("({tz: chartTz, short: tzShortLabel()})")
    check("reload par Pacific/Apia preserved (UTC reset nahi)", st2["tz"] == "Pacific/Apia" and st2["short"] == "Apia", str(st2))
    pg.evaluate("openChartSettings()"); pg.wait_for_timeout(600)
    selv = pg.evaluate("document.querySelector('#csTzSel').value")
    check("settings select Apia dikhata hai", selv == "Pacific/Apia", str(selv))
    pg.evaluate("cancelChartSettings()"); pg.wait_for_timeout(300)

    # ---- Topbar quick preset ab bhi kaam kare ----
    pg.click("#tzBtn"); pg.wait_for_timeout(400)
    pg.click('#tzMenu [data-tz="Asia/Kolkata"]'); pg.wait_for_timeout(600)
    st3 = pg.evaluate("({tz: chartTz, short: tzShortLabel()})")
    check("topbar IST preset kaam karta hai", st3["tz"] == "Asia/Kolkata" and st3["short"] == "IST", str(st3))

    check("no page errors", len(page_errors) == 0, str(page_errors[:3]))
    print(f"TOTAL FAILS: {len(fails)} {fails}")
    b.close()
