from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)) if "WebSocket" not in str(e) else None)
    page.goto("http://127.0.0.1:8000/", wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(800)

    def menu_info():
        return page.evaluate("""() => {
          const m = document.querySelector('#replayStartMenu');
          const r = m.getBoundingClientRect();
          const at = r.width > 10 ? document.elementFromPoint(r.x + r.width/2, r.y + r.height/2) : null;
          return {w:r.width, h:r.height, x:r.x, y:r.y, inView: r.x>=0 && r.y>=0 && r.right<=innerWidth+2 && r.bottom<=innerHeight+2,
                  hitInside: !!(at && m.contains(at)), open: m.classList.contains('open')};
        }""")
    def click_replay_btn():
        bb = page.evaluate("(() => { const r = document.querySelector('#replayBtn').getBoundingClientRect(); return {x:r.x+r.width/2, y:r.y+r.height/2}; })()")
        page.mouse.click(bb["x"], bb["y"]); page.wait_for_timeout(600)

    click_replay_btn()
    mi = menu_info(); print("menu#1:", mi)
    ok("Replay click -> menu VISIBLE (size>0)", mi["open"] and mi["w"] > 200 and mi["h"] > 100, str(mi))
    ok("menu inside viewport + clickable point", mi["inView"] and mi["hitInside"])
    page.screenshot(path="/tmp/replay_fixed_menu.png")

    # Bar item -> click chart -> replay on
    page.click('[data-start="bar"]'); page.wait_for_timeout(400)
    box = page.evaluate("(() => { const r = document.querySelector('#chart').getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; })()")
    page.mouse.click(box["x"] + box["w"]*0.45, box["y"] + box["h"]*0.5)
    page.wait_for_timeout(1000)
    st = page.evaluate("(() => ({on: replay.on, idx: replay.idx}))()")
    print("after Bar+chart click:", st)
    ok("replay ON after Bar pick", st["on"] == True)
    page.screenshot(path="/tmp/replay_fixed_on.png")

    i0 = st["idx"]
    page.keyboard.press("Space"); page.wait_for_timeout(600)
    st2 = page.evaluate("(() => ({on: replay.on, idx: replay.idx}))()")
    print("after Space:", st2)
    ok("Space steps forward", st2["on"] and st2["idx"] != i0)

    # exit replay, then open menu AGAIN (bar hidden again -> regression check)
    page.evaluate("document.querySelector('#replayExit').click()")
    page.wait_for_timeout(700)
    ok("replay OFF after Live/exit", page.evaluate("replay.on") == False)
    click_replay_btn()
    mi2 = menu_info(); print("menu#2 (after exit):", mi2)
    ok("menu visible AGAIN after exit+reclick", mi2["open"] and mi2["w"] > 200 and mi2["h"] > 100, str(mi2))
    page.screenshot(path="/tmp/replay_fixed_menu2.png")

    # Date... item -> modal visible
    page.click('[data-start="date"]'); page.wait_for_timeout(700)
    dm = page.evaluate("""() => {
      const out = {};
      for (const sel of ['#dateModal', '#replayJumpPop']) {
        const el = document.querySelector(sel);
        if (el) { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el);
          out[sel] = {w:r.width, h:r.height, disp:cs.display, vis:cs.visibility, cls:el.className}; }
      }
      return out;
    }""")
    print("date modal info:", dm)
    vis = any(v["w"] > 100 and v["disp"] != "none" and v["vis"] != "hidden" for v in dm.values())
    ok("Date... opens a visible modal", vis, str(dm))
    page.screenshot(path="/tmp/replay_fixed_date.png")
    page.keyboard.press("Escape"); page.wait_for_timeout(400)

    ok("no JS page errors (excl. sandbox ws)", len(errs) == 0, "; ".join(errs[:4]))
    b.close()

fails = [r for r in results if not r[1]]
print(f"\n=== {len(results)-len(fails)}/{len(results)} PASS ===")
if fails: print("FAILED:", [f[0] for f in fails])
