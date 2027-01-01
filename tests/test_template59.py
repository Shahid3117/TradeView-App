from playwright.sync_api import sync_playwright
URL="http://127.0.0.1:8000/"
fails=[]
def check(name,cond,extra=""):
    print(("PASS " if cond else "FAIL ")+name+(f" | {extra}" if extra else ""),flush=True)
    if not cond: fails.append(name)
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1400,"height":850})
    errs=[]
    pg.on("pageerror", lambda e: errs.append(str(e)) if "WebSocket" not in str(e) else None)
    pg.goto(URL)
    pg.wait_for_function("state.candles.length > 100 && !document.querySelector('#loader').classList.contains('show')", timeout=90000)
    pg.wait_for_timeout(1800)
    pal0 = pg.evaluate("pal().up")
    pg.evaluate("openChartSettings()"); pg.wait_for_timeout(700)
    foot = pg.evaluate("document.querySelector('#settingsModal .cs-foot').innerText")
    st = pg.evaluate("""() => ({btn: !!document.querySelector('#csTemplateBtn'),
      btnText: document.querySelector('#csTemplateBtn') ? document.querySelector('#csTemplateBtn').textContent.trim().replace(/\\s+/g,' ') : null,
      sel: !!document.querySelector('#presetSel'),
      menuHidden: document.querySelector('#csTemplateMenu').hidden,
      tplCount: (JSON.parse(localStorage.getItem('tv_chart_templates')||'[]')).length})""")
    print(st, "| footer:", foot.replace(chr(10),' / '))
    check("Template button hai, preset select gaya", st["btn"]==True and st["sel"]==False, str(st))
    check("Button text 'Template'", st["btnText"]=="Template", str(st["btnText"]))
    check("Footer me Blue/Purple/Custom nahi", all(w not in foot for w in ["Blue","Purple","Teal","Custom"]), foot.replace(chr(10),' / '))
    check("Menu band shuru me + koi saved template nahi", st["menuHidden"]==True and st["tplCount"]==0)

    def open_menu():
        pg.click("#csTemplateBtn"); pg.wait_for_timeout(450)
    def menu_items():
        return pg.evaluate("""() => [...document.querySelectorAll('#csTemplateMenu .cs-tpl-item')].map(b=>b.textContent.trim().replace(/\\s+/g,' '))""")
    def set_color(hexv):
        pg.evaluate(f"""() => {{ const c=document.querySelector('#csUpBody'); c.value='{hexv}';
          c.dispatchEvent(new Event('input',{{bubbles:true}})); }}"""); pg.wait_for_timeout(450)

    # Menu contents (TV jaisa: Save as… / Apply defaults, saved list khaali)
    open_menu()
    items = menu_items()
    check("Menu items exact [Save as…, Apply defaults]", items==["Save as…","Apply defaults"], str(items))
    check("Divider hidden (saved list khaali)", pg.evaluate("document.querySelector('#csTplDiv').hidden")==True)
    pg.query_selector("#csTemplateMenu").screenshot(path="/tmp/§59_menu.png")
    # Esc menu band kare, settings khuli rahe
    pg.keyboard.press("Escape"); pg.wait_for_timeout(400)
    check("Esc se menu band, settings OPEN", pg.evaluate("document.querySelector('#csTemplateMenu').hidden")==True and pg.evaluate("document.querySelector('#settingsModal').classList.contains('open')"))

    # Apply defaults: custom color ke baad wapas default
    set_color("#ff00ff")
    check("edit -> pal magenta (custom state)", pg.evaluate("pal().up")=="#ff00ff")
    open_menu(); pg.click("#csTplDefaults"); pg.wait_for_timeout(600)
    check("Apply defaults -> pal TV default", pg.evaluate("pal().up")=="#26a69a", pg.evaluate("pal().up"))
    check("Apply defaults ke baad menu band", pg.evaluate("document.querySelector('#csTemplateMenu').hidden")==True)

    # Save as… flow
    set_color("#00ffcc")
    open_menu(); pg.click("#csTplSaveAs"); pg.wait_for_timeout(600)
    check("Save dialog open + settings bhi open", pg.evaluate("document.querySelector('#csTplSaveModal').classList.contains('open')") and pg.evaluate("document.querySelector('#settingsModal').classList.contains('open')"))
    pg.query_selector("#csTplSaveModal .cs-tplsave-modal").screenshot(path="/tmp/§59_savedialog.png")
    pg.click("#csTplSaveBtn"); pg.wait_for_timeout(400)
    check("Khaali naam par Save nahi hota (dialog open)", pg.evaluate("document.querySelector('#csTplSaveModal').classList.contains('open')"))
    pg.fill("#csTplNameInput","Mera Template")
    pg.press("#csTplNameInput","Enter"); pg.wait_for_timeout(600)
    check("Enter se save -> dialog band", pg.evaluate("!document.querySelector('#csTplSaveModal').classList.contains('open')"))
    tpl = pg.evaluate("JSON.parse(localStorage.getItem('tv_chart_templates')||'[]')")
    check("Template storage me save (naam+color)", len(tpl)==1 and tpl[0]["name"]=="Mera Template" and tpl[0]["cs"]["upBody"]=="#00ffcc", str(tpl)[:160])

    # Saved template apply
    set_color("#123456")
    check("edit -> pal #123456", pg.evaluate("pal().up")=="#123456")
    open_menu()
    items = menu_items()
    check("Menu me saved template dikha", items==["Save as…","Apply defaults","Mera Template✕"], str(items))
    pg.click(".cs-tpl-row"); pg.wait_for_timeout(600)
    check("Saved template apply -> pal #00ffcc", pg.evaluate("pal().up")=="#00ffcc", pg.evaluate("pal().up"))
    check("Apply ke baad menu band", pg.evaluate("document.querySelector('#csTemplateMenu').hidden")==True)

    # Cancel -> snapshot restore (pal wapas shuru wala)
    pg.click("#csCancel"); pg.wait_for_timeout(800)
    check("Cancel par pal restore", pg.evaluate("pal().up")==pal0, f"{pal0} -> {pg.evaluate('pal().up')}")
    pg.evaluate("openChartSettings()"); pg.wait_for_timeout(600)
    check("Reopen par menu band hai", pg.evaluate("document.querySelector('#csTemplateMenu').hidden")==True)

    # Delete template
    open_menu(); pg.click(".cs-tpl-del"); pg.wait_for_timeout(450)
    tpl2 = pg.evaluate("JSON.parse(localStorage.getItem('tv_chart_templates')||'[]')")
    check("Delete se template gaya", tpl2==[], str(tpl2))
    check("Delete ke baad menu me sirf 2 items", menu_items()==["Save as…","Apply defaults"])
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)

    # Same naam overwrite
    set_color("#abcdef")
    open_menu(); pg.click("#csTplSaveAs"); pg.wait_for_timeout(500)
    pg.fill("#csTplNameInput","Dup"); pg.click("#csTplSaveBtn"); pg.wait_for_timeout(500)
    set_color("#010203")
    open_menu(); pg.click("#csTplSaveAs"); pg.wait_for_timeout(500)
    pg.fill("#csTplNameInput","Dup"); pg.click("#csTplSaveBtn"); pg.wait_for_timeout(500)
    tpl3 = pg.evaluate("JSON.parse(localStorage.getItem('tv_chart_templates')||'[]')")
    check("Same naam overwrite (1 entry, latest color)", len(tpl3)==1 and tpl3[0]["cs"]["upBody"]=="#010203", str(tpl3)[:140])

    # Save dialog Esc: sirf dialog band, settings open
    open_menu(); pg.click("#csTplSaveAs"); pg.wait_for_timeout(500)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(400)
    check("Dialog Esc -> dialog band, settings OPEN", pg.evaluate("!document.querySelector('#csTplSaveModal').classList.contains('open')") and pg.evaluate("document.querySelector('#settingsModal').classList.contains('open')"))
    pg.click("#csCancel"); pg.wait_for_timeout(600)
    check("no page errors", len(errs)==0, str(errs[:3]))
    b.close()
print("TOTAL FAILS:",len(fails),fails)
