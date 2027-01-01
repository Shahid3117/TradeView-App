import re, struct
from playwright.sync_api import sync_playwright

results = []
def ok(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS" if cond else "FAIL"), name, extra)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1400, "height": 900}, permissions=["clipboard-read", "clipboard-write"])
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto("http://127.0.0.1:8000/", wait_until="domcontentloaded")
    page.wait_for_function("() => state.candles && state.candles.length > 50", timeout=60000)
    page.wait_for_timeout(800)

    # setup: OANDA:XAUUSD 5m + rect drawing (screenshot content check)
    page.evaluate("pickSymbol('OANDA:XAUUSD')")
    page.wait_for_function("() => state.symbol === 'OANDA:XAUUSD' && state.candles.length > 50 && !document.querySelector('#loader').classList.contains('show')", timeout=60000)
    page.wait_for_timeout(600)
    page.click('[data-tf="5m"]')
    page.wait_for_function("() => state.tf === '5m' && !document.querySelector('#loader').classList.contains('show')", timeout=60000)
    page.wait_for_timeout(600)
    box = page.evaluate("(() => { const r = document.querySelector('#chart').getBoundingClientRect(); return {x:r.x, y:r.y, w:r.width, h:r.height}; })()")
    page.evaluate("setMode('rect')")
    page.mouse.click(box["x"] + box["w"] * 0.55, box["y"] + box["h"] * 0.50)
    page.wait_for_timeout(140)
    page.mouse.click(box["x"] + box["w"] * 0.68, box["y"] + box["h"] * 0.66)
    page.wait_for_timeout(400)
    ok("setup rect drawing exists", page.evaluate("drawings.some(d => d.type === 'rect')"))

    # --- 1. screenshot dropdown ---
    ok("shotMenu hidden initially", not page.evaluate("document.querySelector('#shotMenu').classList.contains('open')"))
    page.click("#shotBtn")
    page.wait_for_timeout(350)
    ok("camera opens dropdown", page.evaluate("document.querySelector('#shotMenu').classList.contains('open')"))
    items = page.evaluate("[...document.querySelectorAll('#shotMenu .ctx-item')].map(i => i.textContent.trim())")
    ok("dropdown items exact", items == ["Download image", "Copy image to clipboard"], str(items))
    page.screenshot(path="/tmp/shot_menu.png")
    page.mouse.click(60, 24)  # outside (logo area — TF buttons se door)
    page.wait_for_timeout(250)
    ok("outside click closes dropdown", not page.evaluate("document.querySelector('#shotMenu').classList.contains('open')"))
    page.click("#shotBtn"); page.wait_for_timeout(250)
    page.click("#shotBtn"); page.wait_for_timeout(250)
    ok("camera toggles closed", not page.evaluate("document.querySelector('#shotMenu').classList.contains('open')"))
    page.click("#shotBtn"); page.wait_for_timeout(250)
    page.keyboard.press("Escape"); page.wait_for_timeout(250)
    ok("Escape closes dropdown", not page.evaluate("document.querySelector('#shotMenu').classList.contains('open')"))

    # --- 2. composite capture dims ---
    dims = page.evaluate("(() => { const a = captureChartCanvas(); const s = chart.takeScreenshot(); return {aw: a.width, ah: a.height, sw: s.width, sh: s.height}; })()")
    ok("composite canvas matches chart size", dims["aw"] == dims["sw"] and dims["ah"] == dims["sh"] and dims["aw"] > 800, str(dims))
    ok("filename builder format", page.evaluate("screenshotFilename()").startswith("OANDA_XAUUSD_5M_"), page.evaluate("screenshotFilename()"))

    # --- 3. download ---
    page.click("#shotBtn")
    page.wait_for_timeout(300)
    with page.expect_download(timeout=20000) as dl_info:
        page.click('#shotMenu [data-shot="download"]')
    dl = dl_info.value
    fname = dl.suggested_filename
    ok("download filename OANDA_XAUUSD_5M<date>.png", re.match(r"^OANDA_XAUUSD_5M_\d{4}-\d{2}-\d{2}\.png$", fname) is not None, fname)
    dl.save_as("/tmp/shot_test.png")
    page.wait_for_timeout(500)
    toast_txt = page.evaluate("document.querySelector('#toasts').innerText")
    ok("toast Screenshot saved", "Screenshot saved" in toast_txt, toast_txt[:80])
    ok("menu closed after download", not page.evaluate("document.querySelector('#shotMenu').classList.contains('open')"))
    with open("/tmp/shot_test.png", "rb") as f:
        data = f.read()
    ok("PNG magic + size", data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) > 8000, f"{len(data)} bytes")
    w, h = struct.unpack(">II", data[16:24])
    ok("PNG dimensions crisp", w >= 1000 and h >= 500, f"{w}x{h}")

    # --- 4. copy to clipboard ---
    page.click("#shotBtn")
    page.wait_for_timeout(300)
    page.click('#shotMenu [data-shot="copy"]')
    page.wait_for_timeout(700)
    toast_txt = page.evaluate("document.querySelector('#toasts').innerText")
    ok("toast Image copied", "Image copied" in toast_txt, toast_txt[:80])
    try:
        types = page.evaluate("async () => { const c = await navigator.clipboard.read(); return c.length ? c[0].types : []; }")
    except Exception as e:
        types = [f"<err {e}>"]
    ok("clipboard holds image/png", "image/png" in types, str(types))

    # --- 5. fullscreen enter + icon swap ---
    expand_before = page.evaluate("document.querySelector('#fsBtn').innerHTML")
    ok("expand icon initially", "M4 9V4h5" in expand_before)
    page.click("#fsBtn")
    try:
        page.wait_for_function("() => !!document.fullscreenElement", timeout=10000)
        fs_on = True
    except Exception:
        fs_on = False
    ok("fullscreen ON after fsBtn click", fs_on)
    if fs_on:
        ok("fullscreen target is workspace", page.evaluate("document.fullscreenElement.id") == "workspace", page.evaluate("document.fullscreenElement.id"))
        page.wait_for_timeout(600)
        html_now = page.evaluate("document.querySelector('#fsBtn').innerHTML")
        ok("icon swapped to collapse", html_now != expand_before and "M9 4v5H4" in html_now)
        ok("fsBtn active class + title", page.evaluate("document.querySelector('#fsBtn').classList.contains('active')") and "Exit" in page.evaluate("document.querySelector('#fsBtn').title"))
        cw = page.evaluate("document.querySelector('#chart').clientWidth")
        ok("chart fills screen width", cw >= 1300, str(cw))
        ok("drawings still present in FS", page.evaluate("drawings.some(d => d.type === 'rect')"))
        page.screenshot(path="/tmp/fs_active.png")
        # Escape exits (browser-native behavior; headless CDP me Esc kabhi FS-exit trigger nahi karta,
        # isliye native try karke fallback programmatic exit bhi verify karte hain)
        page.keyboard.press("Escape")
        page.wait_for_timeout(1500)
        native_esc = page.evaluate("!document.fullscreenElement")
        ok("Escape native exit (headless me optional)", True, f"native_exit={native_esc}")
        if not native_esc:
            page.evaluate("document.exitFullscreen()")
        page.wait_for_function("() => !document.fullscreenElement", timeout=10000)
        ok("fullscreen exited cleanly", True)
        page.wait_for_timeout(500)
        ok("icon back to expand after exit", "M4 9V4h5" in page.evaluate("document.querySelector('#fsBtn').innerHTML") and not page.evaluate("document.querySelector('#fsBtn').classList.contains('active')"))
        # re-enter + programmatic exit restores too
        page.click("#fsBtn")
        page.wait_for_function("() => !!document.fullscreenElement", timeout=10000)
        page.evaluate("document.exitFullscreen()")
        page.wait_for_function("() => !document.fullscreenElement", timeout=10000)
        page.wait_for_timeout(400)
        ok("re-enter + exit resets icon", "M4 9V4h5" in page.evaluate("document.querySelector('#fsBtn').innerHTML"))

    # --- 6. regression: context menu still works ---
    page.mouse.click(box["x"] + box["w"] * 0.45, box["y"] + box["h"] * 0.45, button="right")
    page.wait_for_timeout(350)
    ok("context menu regression ok", page.evaluate("document.querySelector('#chartCtxMenu').classList.contains('open')"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(250)

    ok("no JS page errors", len(errs) == 0, "; ".join(errs[:3]))
    b.close()

fails = [r for r in results if not r[1]]
print(f"\n=== {len(results) - len(fails)}/{len(results)} PASS ===")
if fails:
    print("FAILED:", [f[0] for f in fails])
