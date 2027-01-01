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
    pg.evaluate("openChartSettings()"); pg.wait_for_timeout(800)
    st=pg.evaluate("""() => {
      const cs = s => getComputedStyle(document.querySelector(s));
      const R = s => { const r=document.querySelector(s).getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; };
      const modal=document.querySelector('#settingsModal .cs-modal');
      const chk=document.querySelector('#csBodyOnChk');
      const chkU=document.querySelector('#csColorPrevChk');
      const sw=document.querySelector('#settingsModal .tv-color-swatch');
      const panesw=document.querySelector('#csPane-symbol .cs-swlab');
      return {
        modalBg: cs('#settingsModal .cs-modal').backgroundColor,
        headH3: cs('#settingsModal .cs-head h3').display,
        closeX: R('#csCloseX'),
        chkAppearance: cs('#csBodyOnChk').appearance || cs('#csBodyOnChk').webkitAppearance,
        chkBg: cs('#csBodyOnChk').backgroundColor,
        chkBorder: cs('#csBodyOnChk').borderTopColor,
        chkR: R('#csBodyOnChk'),
        unchkBg: cs('#csColorPrevChk').backgroundColor,
        frowBorder: cs('#csPane-symbol .frow').borderTopWidth,
        frowJustify: cs('#csPane-symbol .frow').justifyContent,
        swR: R('#settingsModal .tv-color-swatch'),
        swBg: cs('#settingsModal .tv-color-swatch').backgroundColor,
        selR: R('#csTzSel'), selBg: cs('#csTzSel').backgroundColor, selImg: cs('#csTzSel').backgroundImage.length>10,
        swlabDisp: getComputedStyle(panesw).display,
        noteDisp: getComputedStyle(document.querySelector('#csPane-symbol .cs-note')).display,
        templateText: document.querySelector('#csTemplateBtn') ? document.querySelector('#csTemplateBtn').textContent.trim().replace(/\s+/g,' ') : '',
        cancelBg: cs('#csCancel').backgroundColor, okBg: cs('#csOk').backgroundColor,
        bodyChecked: chk.checked, prevUnchecked: !chkU.checked,
        sideW: document.querySelector('#settingsModal .cs-side').getBoundingClientRect().width,
        sideBorder: cs('#settingsModal .cs-side').borderRightWidth,
      };
    }""")
    print(st)
    check("modal bg #131313", st["modalBg"]=="rgb(19, 19, 19)", st["modalBg"])
    check("Settings title hidden (screenshot)", st["headH3"]=="none")
    check("close X visible chhota", st["closeX"]["w"]>=20 and st["closeX"]["h"]>=20, str(st["closeX"]))
    check("checkbox custom appearance none", st["chkAppearance"]=="none", st["chkAppearance"])
    check("checked checkbox white bg", st["chkBg"]=="rgb(242, 242, 242)", st["chkBg"])
    check("unchecked checkbox transparent", st["unchkBg"]=="rgba(0, 0, 0, 0)")
    check("checkbox 20x20", abs(st["chkR"]["w"]-20)<=1 and abs(st["chkR"]["h"]-20)<=1, str(st["chkR"]))
    check("rows par divider nahi", st["frowBorder"]=="0px", st["frowBorder"])
    check("rows flex-start (column alignment)", st["frowJustify"]=="flex-start", st["frowJustify"])
    check("swatch 40x40", abs(st["swR"]["w"]-40)<=1 and abs(st["swR"]["h"]-40)<=1, str(st["swR"]))
    check("swatch ring dark bg", st["swBg"]=="rgb(19, 19, 19)", st["swBg"])
    check("swatch aur select ek column (x +-3)", abs(st["swR"]["x"]-st["selR"]["x"])<=3, f"sw={st['swR']['x']} sel={st['selR']['x']}")
    check("select bg #131313 + chevron svg", st["selBg"]=="rgb(19, 19, 19)" and st["selImg"], st["selBg"])
    check("select width ~202", abs(st["selR"]["w"]-202)<=2, str(st["selR"]["w"]))
    check("Up/Down label hidden (Symbol)", st["swlabDisp"]=="none")
    check("Symbol note hidden", st["noteDisp"]=="none")
    check("Template option text exactly 'Template'", st["templateText"]=="Template", st["templateText"])
    check("Cancel transparent bg", st["cancelBg"]=="rgba(0, 0, 0, 0)", st["cancelBg"])
    check("OK white bg", st["okBg"]=="rgb(242, 242, 242)", st["okBg"])
    check("sidebar ~262 wide, no border", abs(st["sideW"]-262)<=2 and st["sideBorder"]=="0px", f"{st['sideW']} {st['sideBorder']}")
    # checkbox uncheck/check via playwright (custom styled par bhi kaam kare)
    pg.uncheck("#csBodyOnChk"); pg.wait_for_timeout(400)
    check("Body uncheck works", pg.evaluate("!document.querySelector('#csBodyOnChk').checked"))
    pg.check("#csBodyOnChk"); pg.wait_for_timeout(400)
    check("Body re-check works", pg.evaluate("document.querySelector('#csBodyOnChk').checked"))
    # X button close karta hai (cancel semantics)
    pg.click("#csCloseX"); pg.wait_for_timeout(600)
    check("X click -> modal band", pg.evaluate("!document.querySelector('#settingsModal').classList.contains('open')"))
    check("no page errors", len(errs)==0, str(errs[:3]))
    pg.query_selector("#settingsModal .cs-modal").screenshot(path="/tmp/§57_test_final.png") if False else None
    b.close()
print("TOTAL FAILS:", len(fails), fails)
