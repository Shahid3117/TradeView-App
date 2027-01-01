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

    # --- Spec timeframes: 15m 30m 1h 4h D W M ---
    for tf in ["15m", "30m", "1h", "4h", "1d", "1w", "1M"]:
        page.click(f'[data-tf="{tf}"]')
        try:
            page.wait_for_function(f"() => state.tf === '{tf}' && state.candles && state.candles.length > 3 && !document.querySelector('#loader').classList.contains('show')", timeout=45000)
            n = page.evaluate("state.candles.length")
            ok(f"TF {tf} loads", n > 3, f"bars={n}")
        except Exception as e:
            ok(f"TF {tf} loads", False, str(e)[:100])
    page.click('[data-tf="15m"]')
    page.wait_for_function("() => state.tf === '15m' && !document.querySelector('#loader').classList.contains('show')", timeout=45000)
    page.wait_for_timeout(600)

    # --- Indicators panel: required set present ---
    page.click("#indBtn"); page.wait_for_timeout(500)
    panel_text = page.evaluate("document.querySelector('#indPanel').innerText")
    for label in ["EMA 20", "EMA 50", "EMA 100", "EMA 200", "SMA 20", "SMA 50", "SMA 200", "RSI", "MACD", "Bollinger"]:
        ok(f"panel has {label}", label in panel_text)

    # --- Tick new + required indicators ---
    page.evaluate("""() => {
      for (const k of ['ema100','sma200','ema20','sma20','rsi','macd','bb']) {
        const c = document.querySelector(`[data-ind="${k}"]`);
        if (c && !c.checked) c.click();
      }
    }""")
    page.wait_for_timeout(1200)
    flags = page.evaluate("(() => ({ema100: !!state.indicators.ema100, sma200: !!state.indicators.sma200, rsi: !!state.indicators.rsi, macd: !!state.indicators.macd, bb: !!state.indicators.bb}))()")
    print("flags:", flags)
    ok("EMA100+SMA200+RSI+MACD+BB ON", all(flags.values()))
    page.screenshot(path="/tmp/gold_ind.png")

    # --- OHLC legend on crosshair hover ---
    box = page.evaluate("(() => { const r = document.querySelector('#chart').getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; })()")
    page.mouse.move(box["x"] + box["w"]*0.55, box["y"] + box["h"]*0.45)
    page.wait_for_timeout(600)
    legend = page.evaluate("document.querySelector('#legend') ? document.querySelector('#legend').innerText : ''")
    print("legend:", legend.replace(chr(10), " | ")[:160])
    ok("OHLC legend shows O/H/L/C", all(s in legend for s in ["O", "H", "L", "C"]), legend[:80])

    # zoom sanity: wheel over chart should not error and chart stays
    page.mouse.move(box["x"] + box["w"]*0.5, box["y"] + box["h"]*0.5)
    page.mouse.wheel(0, -600); page.wait_for_timeout(700)
    ok("wheel zoom no crash", page.evaluate("state.candles.length") > 50)

    ok("no JS page errors (excl. sandbox ws)", len(errs) == 0, "; ".join(errs[:4]))
    b.close()

fails = [r for r in results if not r[1]]
print(f"\n=== {len(results)-len(fails)}/{len(results)} PASS ===")
if fails: print("FAILED:", [f[0] for f in fails])
