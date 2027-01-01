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
    pg.wait_for_timeout(1000)

    # 1) Icon definitions: TV-style structure + spec attrs
    u = pg.evaluate("""() => {
      const grab = html => { const div = document.createElement('div'); div.innerHTML = html; return div.firstElementChild; };
      const L = grab(TOOL_ICONS.long), S = grab(TOOL_ICONS.short);
      const info = svg => ({vb: svg.getAttribute('viewBox'), stroke: svg.getAttribute('stroke'),
        sw: svg.getAttribute('stroke-width'), fill: svg.getAttribute('fill'),
        circles: svg.querySelectorAll('circle').length,
        lines: svg.querySelectorAll('path').length,
        text: svg.querySelector('text') ? svg.querySelector('text').textContent : null,
        textFill: svg.querySelector('text') ? svg.querySelector('text').getAttribute('fill') : null,
        innerSW: [...svg.querySelectorAll('path,circle')].map(e => e.getAttribute('stroke-width'))});
      return {L: info(L), S: info(S)};
    }""")
    print("ICONS", u, flush=True)
    check("long icon spec (vb/stroke/circles/L)", u["L"]["vb"] == "0 0 24 24" and u["L"]["stroke"] == "currentColor" and u["L"]["fill"] == "none" and u["L"]["circles"] == 2 and u["L"]["text"] == "L" and u["L"]["textFill"] == "currentColor", str(u["L"]))
    check("short icon spec (vb/stroke/circles/S)", u["S"]["vb"] == "0 0 24 24" and u["S"]["stroke"] == "currentColor" and u["S"]["circles"] == 2 and u["S"]["text"] == "S", str(u["S"]))
    check("icons stroke-width 1.6 on shapes", all(v == "1.6" for v in u["L"]["innerSW"]) and all(v == "1.6" for v in u["S"]["innerSW"]), f"{u['L']['innerSW']} {u['S']['innerSW']}")

    # 2) Toolbar slot shows new L icon (predict group default tool = long)
    slot = pg.evaluate("""() => { const w = document.querySelector('.dbtn-wrap[data-group="predict"] .dbtn-slot') || document.querySelector('[data-group="predict"] button');
      return w ? w.innerHTML : 'none'; }""")
    check("toolbar predict slot has new L icon", ">L</text>" in slot and "currentColor" in slot, slot[:80])

    # 3) Open Forecasting flyout + screenshot
    pg.hover('[data-groupbtn="predict"]')
    pg.wait_for_timeout(800)
    fly = pg.evaluate("""() => { const f = document.querySelector('[data-fly="predict"]');
      if (!f) return 'none';
      const items = [...f.querySelectorAll('.fly-item')].map(i => i.textContent.trim());
      return {cls: f.className, items}; }""")
    print("FLYOUT", fly, flush=True)
    vis = pg.evaluate("""() => { const f = document.querySelector('[data-fly="predict"]');
      return f ? getComputedStyle(f).visibility + '/' + getComputedStyle(f).opacity : 'none'; }""")
    items = fly["items"] if isinstance(fly, dict) else []
    check("flyout has Long/Short Position rows", any("Long Position" in t for t in items) and any("Short Position" in t for t in items), str(items))
    pg.screenshot(path="/tmp/icons_flyout.png", clip={"x": 0, "y": 0, "width": 340, "height": 850})

    # 4) Active state inherits via currentColor: select Long tool, stroke must equal color
    pg.evaluate("document.querySelector('.fly-item[data-tool=\"long\"]').click();")
    pg.wait_for_timeout(500)
    act = pg.evaluate("""() => {
      const w = document.querySelector('.dbtn-wrap[data-group="predict"]');
      const svg = w.querySelector('svg');
      if (!svg) return null;
      const cs = getComputedStyle(svg);
      const circ = svg.querySelector('circle');
      return {color: cs.color, stroke: cs.stroke, circStroke: circ ? getComputedStyle(circ).stroke : null,
              mode: state.drawMode};
    }""")
    print("ACTIVE", act, flush=True)
    check("active Long: mode=long", act and act["mode"] == "long", str(act))
    check("stroke inherits currentColor (active)", act and act["stroke"] == act["color"] and act["circStroke"] == act["color"], str(act))
    pg.screenshot(path="/tmp/icons_active.png", clip={"x": 0, "y": 0, "width": 340, "height": 850})

    # 5) Favorite bar reuses the same new icon
    pg.hover('[data-groupbtn="predict"]')
    pg.wait_for_timeout(700)
    pg.evaluate("document.querySelector('.fly-item[data-tool=\"long\"] .fav-star').click();")
    pg.wait_for_timeout(600)
    fav = pg.evaluate("""() => { const bar = document.querySelector('#favBar');
      if (!bar) return 'none';
      const btn = bar.querySelector('[data-favtool="long"]');
      return btn ? btn.innerHTML : 'missing'; }""")
    check("favorite bar shows same new L icon", ">L</text>" in fav and "currentColor" in fav, fav[:80])
    pg.screenshot(path="/tmp/icons_fav.png", clip={"x": 0, "y": 0, "width": 420, "height": 850})

    # 6) Long Position tool still fully works after icon swap (create 3-click)
    pg.evaluate("setMode('cursor');")
    info = pg.evaluate("""() => { const cs = state.candles; const n = cs.length;
      return {pts: [cs[n-60], cs[n-45], cs[n-30]].map(c => c.close),
              times: [cs[n-60].time, cs[n-45].time, cs[n-30].time]}; }""")
    pg.evaluate("setMode('long')")
    for (t, pr) in zip(info["times"], info["pts"]):
        xy = pg.evaluate("""([t, pr]) => { const r = container.getBoundingClientRect();
          return [r.left + drawX(t), r.top + mainSeries.priceToCoordinate(pr)]; }""", [t, pr])
        pg.mouse.click(xy[0], xy[1]); pg.wait_for_timeout(250)
    pg.wait_for_timeout(500)
    nd = pg.evaluate("drawings.filter(d => d.type === 'long').length")
    check("long tool still creates after icon swap", nd == 1, f"longs={nd}")

    check("no page errors", len(page_errors) == 0, str(page_errors[:3]))
    print(f"TOTAL FAILS: {len(fails)} {fails}")
    b.close()
