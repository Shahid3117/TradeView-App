from playwright.sync_api import sync_playwright

URL = "https://tradeview-app-2.onrender.com/"
results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append("CONSOLE:" + m.text) if m.type == "error" else None)
    page.goto(URL, wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=120000)
    page.wait_for_timeout(1000)

    btn = page.evaluate("(() => { const el = document.querySelector('#replayBtn'); if(!el) return null; const r = el.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height,text:el.innerText}; })()")
    print("replayBtn:", btn)
    ok("replay button exists", btn is not None)

    page.mouse.click(btn["x"] + btn["w"]/2, btn["y"] + btn["h"]/2)
    page.wait_for_timeout(700)
    page.screenshot(path="/tmp/replay_menu.png")
    menu = page.evaluate("""() => {
      const m = document.querySelector('#replayStartMenu');
      if (!m) return {exists:false};
      const r = m.getBoundingClientRect(); const cs = getComputedStyle(m);
      const items = [...m.querySelectorAll('[id],button,.ctx-item,.menu-item')].map(e => e.id || e.innerText.trim().slice(0,30)).filter(Boolean).slice(0,12);
      return {exists:true, display:cs.display, visibility:cs.visibility, x:r.x, y:r.y, w:r.width, h:r.height,
              inViewport: r.x>=0 && r.y>=0 && r.right<=innerWidth+2 && r.bottom<=innerHeight+2,
              text: m.innerText.trim().slice(0,200), items};
    }""")
    print("menu after 1 click:", menu)
    ok("start menu opened after Replay click", menu.get("exists") and menu.get("display") != "none" and menu.get("w",0) > 50)
    ok("menu inside viewport", menu.get("inViewport") == True)

    # click "Select Bar" item
    clicked = page.evaluate("""() => {
      const m = document.querySelector('#replayStartMenu');
      const cand = m.querySelector('#replaySelectBar') || [...m.querySelectorAll('*')].find(e => /select bar/i.test(e.innerText||'') && e.children.length < 3);
      if (!cand) return false; cand.click(); return true;
    }""")
    page.wait_for_timeout(500)
    print("select-bar item clicked:", clicked)
    # now click a candle on the chart
    box = page.evaluate("(() => { const r = document.querySelector('#chart').getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; })()")
    page.mouse.click(box["x"] + box["w"]*0.45, box["y"] + box["h"]*0.5)
    page.wait_for_timeout(1000)
    page.screenshot(path="/tmp/replay_on.png")
    st = page.evaluate("(() => ({on: replay.on, idx: replay.idx ?? replay.cur ?? null, len: state.candles.length}))()")
    print("after chart click, replay state:", st)
    ok("replay started after Select Bar + chart click", st.get("on") == True)

    # step forward with Space
    i0 = st.get("idx")
    page.keyboard.press("Space")
    page.wait_for_timeout(600)
    st2 = page.evaluate("(() => ({on: replay.on, idx: replay.idx ?? replay.cur ?? null}))()")
    print("after Space:", st2)
    ok("Space steps replay forward", st.get("on") and st2.get("idx") != i0)

    ok("no JS errors", len(errs) == 0, "; ".join(errs[:5]))
    b.close()

fails = [r for r in results if not r[1]]
print(f"\n=== {len(results)-len(fails)}/{len(results)} PASS ===")
if fails: print("FAILED:", [f[0] for f in fails])
