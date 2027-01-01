import time
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8000/"
fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra else ""), flush=True)
    if not cond: fails.append(name)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1400, "height": 850})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.goto(URL)
    pg.wait_for_function("state && state.candles && state.candles.length > 50", timeout=90000)
    pg.wait_for_timeout(1200)
    tf0 = pg.evaluate("state.tf")
    check("initial load", bool(tf0), f"tf={tf0}")
    # focus chart (cursor mode canvas click, harmless)
    pg.mouse.click(900, 350)
    pg.wait_for_timeout(300)
    # 1) digit opens popup prefilled, cursor at end
    pg.keyboard.press("5")
    pg.wait_for_timeout(400)
    check("digit 5 opens popup", pg.evaluate("document.querySelector('#ciModal.open') !== null"))
    v = pg.input_value("#ciInput")
    ae = pg.evaluate("document.activeElement && document.activeElement.id")
    sel = pg.evaluate("document.querySelector('#ciInput').selectionStart")
    check("prefill 5 + focused + cursor end", v == "5" and ae == "ciInput" and sel == 1, f"v={v} ae={ae} sel={sel}")
    # 2) type 0 -> 50, helper label
    pg.keyboard.type("0")
    pg.wait_for_timeout(250)
    v = pg.input_value("#ciInput"); help_txt = pg.text_content("#ciHelp")
    check("50 + helper label", v == "50" and "50 minutes" in help_txt and "50m" in help_txt, f"v={v} help={help_txt}")
    # 3) Enter applies custom 50m
    pg.keyboard.press("Enter")
    pg.wait_for_function("state.tf === '50m' && state.candles.length > 50", timeout=120000)
    pg.wait_for_timeout(1500)
    closed = pg.evaluate("document.querySelector('#ciModal.open') === null")
    src = pg.text_content("#srcLabel")
    active_btns = pg.evaluate("document.querySelectorAll('.tf-btn.active').length")
    n50 = pg.evaluate("state.candles.length")
    check("Enter -> 50m applied, popup closed", closed and "50m" in src, f"src={src} n={n50}")
    check("no preset button active on custom", active_btns == 0, f"active={active_btns}")
    pg.screenshot(path="/tmp/ci_50m.png")
    # 4) invalid 0 -> inline warning, popup stays, chart intact
    pg.keyboard.press("0")
    pg.wait_for_timeout(400)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(400)
    warn_vis = pg.evaluate("document.querySelector('#ciModal.open') !== null && document.querySelector('#ciWarn').classList.contains('show')")
    warn_txt = pg.text_content("#ciWarn")
    tf_now = pg.evaluate("state.tf"); n_now = pg.evaluate("state.candles.length")
    check("invalid 0 warning, tf/chart intact", warn_vis and tf_now == "50m" and n_now == n50, f"warn={warn_txt} tf={tf_now} n={n_now}")
    pg.screenshot(path="/tmp/ci_invalid.png")
    # 5) Escape closes (from input)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    check("Escape closes popup", pg.evaluate("document.querySelector('#ciModal.open') === null"))
    # 6) outside click closes
    pg.keyboard.press("9")
    pg.wait_for_timeout(400)
    opened9 = pg.evaluate("document.querySelector('#ciModal.open') !== null") and pg.input_value("#ciInput") == "9"
    pg.mouse.click(120, 120)
    pg.wait_for_timeout(400)
    check("outside click closes", opened9 and pg.evaluate("document.querySelector('#ciModal.open') === null"))
    # 7) guard: Symbol Search open -> digit types in search, popup NOT open
    pg.keyboard.press("Control+k")
    pg.wait_for_timeout(600)
    sr_open = pg.evaluate("document.querySelector('#symSearchModal.open') !== null")
    pg.keyboard.type("5")
    pg.wait_for_timeout(300)
    ci_closed = pg.evaluate("document.querySelector('#ciModal.open') === null")
    check("guard Symbol Search", sr_open and ci_closed)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    # 8) preset via popup: 15 -> button highlight
    pg.keyboard.press("1")
    pg.wait_for_timeout(300)
    pg.keyboard.type("5")
    pg.wait_for_timeout(200)
    pg.keyboard.press("Enter")
    pg.wait_for_function("state.tf === '15m'", timeout=120000)
    pg.wait_for_timeout(800)
    btn_active = pg.evaluate("document.querySelector('[data-tf=\"15m\"]').classList.contains('active')")
    check("preset 15m via popup + highlight", btn_active)
    # 9) suffix 90m
    pg.keyboard.press("9")
    pg.wait_for_timeout(300)
    pg.keyboard.press("Control+a"); pg.keyboard.type("90m")
    pg.wait_for_timeout(200)
    h90 = pg.text_content("#ciHelp")
    pg.keyboard.press("Enter")
    pg.wait_for_function("state.tf === '90m' && state.candles.length > 20", timeout=120000)
    pg.wait_for_timeout(800)
    check("90m suffix", "90 minutes" in h90, f"help={h90}")
    # 10) 7m quick
    pg.keyboard.press("7")
    pg.wait_for_timeout(300)
    pg.keyboard.type("m")
    pg.wait_for_timeout(200)
    pg.keyboard.press("Enter")
    pg.wait_for_function("state.tf === '7m' && state.candles.length > 50", timeout=120000)
    pg.wait_for_timeout(800)
    check("7m applied", pg.evaluate("state.tf") == "7m")
    # 11) replay preservation: enter replay at idx, switch to 50m via popup
    res = pg.evaluate("""() => {
      const cs = state.allCandles && state.allCandles.length ? state.allCandles : state.candles;
      const i = Math.floor(cs.length * 0.6);
      enterReplay(i, {keepData:true});
      return {on: replay.on, t: state.allCandles[replay.idx].time, tf: state.tf};
    }""")
    anchor = res["t"]
    pg.wait_for_timeout(600)
    pg.mouse.click(900, 350)  # focus chart again (replay bar buttons may hold focus)
    pg.keyboard.press("5")
    pg.wait_for_timeout(400)
    pg.keyboard.type("0")
    pg.keyboard.press("Enter")
    pg.wait_for_function("state.tf === '50m' && replay.on", timeout=180000)
    pg.wait_for_timeout(1500)
    rep = pg.evaluate("({on: replay.on, t: state.allCandles[replay.idx].time, tf: state.tf, barVisible: !!document.querySelector('#replayBar')})")
    in_bucket = anchor <= rep["t"] < anchor + 3000
    check("replay preserved on custom switch", rep["on"] and in_bucket, f"anchor={anchor} rep={rep}")
    pg.screenshot(path="/tmp/ci_replay50m.png")
    # 12) reload persistence of custom tf
    pg.reload()
    pg.wait_for_function("state && state.candles && state.candles.length > 50", timeout=120000)
    pg.wait_for_timeout(1000)
    check("reload restores 50m", pg.evaluate("state.tf") == "50m", pg.evaluate("state.tf"))
    # 13) shortcut regressions smoke
    pg.mouse.click(900, 350)
    pg.keyboard.press("Alt+r"); pg.wait_for_timeout(300)
    pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(300)
    pg.keyboard.press("Delete"); pg.wait_for_timeout(300)
    pg.keyboard.press("Control+z"); pg.wait_for_timeout(300)
    errs2 = [e for e in errs if "favicon" not in e.lower()]
    check("no JS errors", len(errs2) == 0, "; ".join(errs2[:4]))
    print("TOTAL FAILS:", len(fails), fails)
    b.close()
