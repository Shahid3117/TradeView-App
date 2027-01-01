from playwright.sync_api import sync_playwright
import time

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

VAL = """() => {
  const cs = state.candles; const tfsec = TF_SECONDS[state.tf] || 60;
  let dup = 0, bad = 0, missing = 0, mis = 0, sorted = true;
  const seen = new Set();
  for (let i = 0; i < cs.length; i++) {
    const c = cs[i];
    if (seen.has(c.time)) dup++; seen.add(c.time);
    if (i && c.time <= cs[i-1].time) sorted = false;
    if (i && c.time - cs[i-1].time > tfsec && c.time - cs[i-1].time <= Math.max(21600, 3*tfsec)) missing += Math.round((c.time-cs[i-1].time)/tfsec)-1;
    if (c.time % tfsec !== 0) mis++;
    if (!(c.high >= Math.max(c.open,c.close) && c.low <= Math.min(c.open,c.close) && c.open>0 && c.close>0)) bad++;
  }
  return {n: cs.length, sorted, dup, bad, missing, misaligned: mis,
          first: cs.length?cs[0].time:0, last: cs.length?cs[cs.length-1].time:0,
          source: state.source, sym: state.symbol, tf: state.tf};
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1400, "height": 900})
    page.set_default_timeout(120000)
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)) if "WebSocket" not in str(e) else None)
    page.goto("http://127.0.0.1:8000/", wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)

    # --- Live XAUUSD 1m ---
    page.evaluate("async () => { await loadSymbol('XAUUSD', '1m'); }")
    page.wait_for_function("() => state.symbol === 'XAUUSD' && state.tf === '1m' && state.candles.length > 900", timeout=60000)
    page.wait_for_timeout(800)
    v = page.evaluate(VAL); print("live 1m:", v)
    ok("live 1m: source Tether Gold", "Tether Gold" in (v["source"] or ""), v["source"])
    ok("live 1m: sorted+unique", v["sorted"] and v["dup"] == 0)
    ok("live 1m: OHLC valid", v["bad"] == 0)
    ok("live 1m: minute-aligned", v["misaligned"] == 0)
    ok("live 1m: no missing minutes", v["missing"] == 0, f"missing={v['missing']}")
    page.screenshot(path="/tmp/candlefix_live1m.png")

    # --- Window replay (-48h): same source now ---
    center = int(time.time()) - 48 * 3600
    page.evaluate(f"async () => {{ await enterWindowReplay({center}, 'date'); }}")
    page.wait_for_timeout(1200)
    v2 = page.evaluate(VAL); print("window -48h:", v2)
    ok("window: source Tether Gold (same as live)", "Tether Gold" in (v2["source"] or ""), v2["source"])
    ok("window: sorted+unique+valid", v2["sorted"] and v2["dup"] == 0 and v2["bad"] == 0)
    ok("window: no missing 1m", v2["missing"] == 0, f"missing={v2['missing']}")

    # --- Back to live (pehle window/replay exit, warna loadSymbol wahi date anchor rakhta hai) ---
    page.evaluate("() => { try { exitReplay(true); } catch(e) {} }")
    page.wait_for_timeout(800)
    page.evaluate("async () => { await loadSymbol('XAUUSD', '1m'); }")
    page.wait_for_function("() => state.symbol === 'XAUUSD' && state.candles.length > 900 && !windowView", timeout=60000)
    t0 = page.evaluate("state.candles[state.candles.length-1].time")
    page.wait_for_timeout(14000)  # ~2 polls (6s interval)
    v3 = page.evaluate(VAL); print("after live polls:", v3)
    ok("live polls: still unique+sorted", v3["sorted"] and v3["dup"] == 0)
    ok("live polls: OHLC valid", v3["bad"] == 0)
    print(f"last candle time: {t0} -> {v3['last']}")
    page.screenshot(path="/tmp/candlefix_final.png")

    ok("no JS page errors (excl. sandbox ws)", len(errs) == 0, "; ".join(errs[:4]))
    b.close()

fails = [r for r in results if not r[1]]
print(f"\n=== {len(results)-len(fails)}/{len(results)} PASS ===")
if fails: print("FAILED:", [f[0] for f in fails])
