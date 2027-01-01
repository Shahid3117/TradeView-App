import re
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8000/"
fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra else ""), flush=True)
    if not cond: fails.append(name)

def badge_state(pg):
    return pg.evaluate("""() => {
      const el = document.querySelector('#axisCd');
      const cs = state.candles, c = cs[cs.length-1];
      const sec = TF_SECONDS[state.tf];
      const y = mainSeries.priceToCoordinate(c.close);
      const pane = chart.paneSize();
      const m = /translate3d\\((\\d+(?:\\.\\d+)?)px,\\s*(\\d+(?:\\.\\d+)?)px/.exec(el.style.transform || '');
      return {
        display: getComputedStyle(el).display, text: el.textContent, bg: getComputedStyle(el).backgroundColor,
        datasetBg: el.dataset.bg, x: m ? +m[1] : null, top: m ? +m[2] : null,
        w: el.offsetWidth, paneW: pane.width, paneH: pane.height, y: y,
        right: el.parentElement.clientWidth,
        expectUp: c.close >= c.open, palUp: pal().up, palDown: pal().down,
        left: (c.time + sec) - Math.floor(Date.now()/1000), sec: sec,
        legendCd: (document.querySelector('#cdTimer') || {}).textContent || '',
      };
    }""")

def rgb(hexcol):
    h = hexcol.lstrip('#')
    return f"rgb({int(h[0:2],16)}, {int(h[2:4],16)}, {int(h[4:6],16)})"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1400, "height": 850})
    page_errors = []
    pg.on("pageerror", lambda e: page_errors.append(str(e)))
    pg.goto(URL)
    pg.wait_for_function("state && state.candles && state.candles.length > 50 && !document.querySelector('#loader').classList.contains('show')", timeout=90000)
    pg.wait_for_timeout(1200)
    s = badge_state(pg)
    print("BADGE:", s)
    check("badge visible on load", s["display"] == "block" and bool(re.fullmatch(r"\d{2}:\d{2}", s["text"])), s["text"])
    exp_bg = rgb(s["palUp"] if s["expectUp"] else s["palDown"])
    check("badge color = candle direction", s["bg"] == exp_bg, f"{s['bg']} vs {exp_bg} up={s['expectUp']}")
    check("badge Y below price label", s["y"] is not None and abs(s["top"] - (s["y"] + 11)) < 2.5, f"top={s['top']} y={s['y']}")
    check("badge X at right axis start", abs(s["x"] - s["paneW"]) < 2 and abs((s["x"] + s["w"]) - s["right"]) < 3, f"x={s['x']} paneW={s['paneW']} w={s['w']} right={s['right']}")
    # countdown text approx expected (allow 3s timing drift)
    mm, ss = map(int, s["text"].split(":"))
    got = mm * 60 + ss
    check("countdown seconds correct", abs(got - s["left"]) <= 3, f"got={got} left={s['left']}")
    check("legend timer untouched", "⏳" in s["legendCd"], s["legendCd"])
    pg.screenshot(path="/tmp/axis_cd.png")
    # horizontal scroll: badge stays aligned
    pg.evaluate("chart.timeScale().scrollToPosition(30, false)")
    pg.wait_for_timeout(500)
    s2 = badge_state(pg)
    check("after h-scroll still aligned", s2["display"] == "block" and abs(s2["top"] - (s2["y"] + 11)) < 2.5)
    pg.evaluate("chart.timeScale().scrollToRealTime()")
    # vertical out-of-range: purane bars visible karo (autoScale unhi par fit hoga,
    # last close unki price range se bahar -> y negative -> badge hide)
    pg.evaluate("chart.timeScale().setVisibleLogicalRange({from:0, to:70})")
    pg.wait_for_timeout(800)
    s3 = badge_state(pg)
    check("hidden when price out of vertical range", s3["display"] == "none", s3["display"])
    pg.evaluate("resetChartView()")
    pg.wait_for_timeout(800)
    s4 = badge_state(pg)
    check("visible again after reset view", s4["display"] == "block", s4["display"])
    # replay hide
    pg.evaluate("""() => { const cs = state.allCandles && state.allCandles.length ? state.allCandles : state.candles;
      enterReplay(Math.floor(cs.length*0.6), {keepData:true}); }""")
    pg.wait_for_timeout(800)
    s5 = badge_state(pg)
    check("hidden in Bar Replay", s5["display"] == "none" and pg.evaluate("replay.on") == True)
    pg.screenshot(path="/tmp/axis_cd_replay.png")
    pg.evaluate("exitReplay(true)")
    pg.wait_for_function("state.candles.length > 50 && !replay.on", timeout=120000)
    pg.wait_for_timeout(1000)
    s6 = badge_state(pg)
    check("visible again after exit replay", s6["display"] == "block", s6["display"])
    # 1h format HH:MM:SS
    pg.click('[data-tf="1h"]')
    pg.wait_for_function("state.tf === '1h' && state.candles.length > 50 && !document.querySelector('#loader').classList.contains('show')", timeout=120000)
    pg.wait_for_timeout(800)
    s7 = badge_state(pg)
    check("1h format H:MM:SS", bool(re.fullmatch(r"\d+:\d{2}:\d{2}", s7["text"])), s7["text"])
    # 1d format DD:HH
    pg.click('[data-tf="1d"]')
    pg.wait_for_function("state.tf === '1d' && state.candles.length > 10 && !document.querySelector('#loader').classList.contains('show')", timeout=120000)
    pg.wait_for_timeout(800)
    s8 = badge_state(pg)
    check("1d format DD:HH", s8["display"] == "block" and bool(re.fullmatch(r"\d+:\d{2}", s8["text"])), f"{s8['display']} {s8['text']}")
    # resize keeps alignment
    pg.set_viewport_size({"width": 1050, "height": 700})
    pg.wait_for_timeout(800)
    s9 = badge_state(pg)
    check("after resize aligned right", s9["display"] == "block" and abs((s9["x"] + s9["w"]) - s9["right"]) < 3, f"x={s9['x']} w={s9['w']} right={s9['right']}")
    pg.screenshot(path="/tmp/axis_cd_daily.png")
    check("no page errors", not page_errors, "; ".join(page_errors[:3]))
    print("TOTAL FAILS:", len(fails), fails)
    b.close()
