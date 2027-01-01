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
    pg.evaluate("document.querySelector('.ind-chk[data-ind=\"sma20\"]').click()"); pg.wait_for_timeout(700)
    pg.evaluate("openChartSettings()"); pg.wait_for_timeout(600)
    pg.evaluate("switchCsTab('statusline')"); pg.wait_for_timeout(600)
    pg.query_selector("#settingsModal .cs-modal").screenshot(path="/tmp/§60_statusline.png")
    ui = pg.evaluate("""() => {
      const rows=[...document.querySelectorAll('#csPane-statusline .frow')].map(r=>r.textContent.trim().replace(/\\s+/g,' '));
      const chks={}; document.querySelectorAll('#csPane-statusline input[type=checkbox]').forEach(c=>chks[c.id]=c.checked);
      return {rows, chks, secs:[...document.querySelectorAll('#csPane-statusline .cs-sec')].map(e=>e.textContent.trim()),
        desc: document.querySelector('.cs-sl-desc') ? document.querySelector('.cs-sl-desc').textContent.trim() : null,
        modes:[...document.querySelectorAll('#csTitleModeSel option')].map(o=>o.value+':'+o.textContent.trim()),
        modeVal: document.querySelector('#csTitleModeSel').value};
    }""")
    print(ui)
    check("Sections INSTRUMENT + INDICATORS", ui["secs"]==["Instrument","Indicators"], str(ui["secs"]))
    check("Instrument rows exact order", ui["rows"][:8]==["Logo","Title NameSymbolSymbol and name","Open market status","Chart values","Bar change values","Volume","Last day change values","Buy/sell buttons"], str(ui["rows"][:8]))
    check("Indicators rows Titles/Arguments/Values", ui["rows"][8:]==["Titles","Arguments","Values"], str(ui["rows"][8:]))
    check("Desc text exact", ui["desc"]=="Displays buy and sell buttons directly on the chart", str(ui["desc"]))
    check("Title modes Name/Symbol/Symbol and name", ui["modes"]==["name:Name","symbol:Symbol","symbolName:Symbol and name"], str(ui["modes"]))
    check("Defaults screenshot jaise", ui["chks"]=={"csLogoChk":True,"csTitleChk":True,"csMktStatusChk":True,"csChartValuesChk":True,"csBarChangeChk":True,"csVolumeChk":False,"csDayChangeChk":False,"csBuySellChk":True,"csIndTitlesChk":True,"csIndArgsChk":True,"csIndLegendValuesChk":True} and ui["modeVal"]=="name", str(ui["chks"])+" mode="+ui["modeVal"])

    def legend():
        return pg.evaluate("""() => { const el=document.querySelector('#legend');
          return {html: el.innerHTML, text: el.innerText, disp: getComputedStyle(el).display,
            sym: el.querySelector('.sym') ? el.querySelector('.sym').textContent : null,
            logo: !!el.querySelector('.lg-logo'), dot: el.querySelector('.lg-dot') ? el.querySelector('.lg-dot').className : null,
            dotTitle: el.querySelector('.lg-dot') ? el.querySelector('.lg-dot').title : null}; }""")
    L = legend()
    check("Legend default: Title Name mode (Bitcoin)", L["sym"]=="Bitcoin", str(L["sym"])[:80])
    check("Legend logo badge + green dot (crypto open)", L["logo"]==True and L["dot"] and "open" in L["dot"] and L["dotTitle"]=="Market Open", str(L["dot"])+" "+str(L["dotTitle"]))
    check("Legend OHLC + bar change %, Vol/Day absent (defaults)", ">O</span>" in L["html"] and "(+" in L["text"] or "(-" in L["text"], L["text"][:120].replace(chr(10),' '))
    check("Vol/Day default absent", "Vol" not in L["text"] and "Day" not in L["text"])
    check("Buy/Sell buttons visible (default on)", pg.evaluate("!document.querySelector('#chartBuySell').hidden")==True)

    def tog(cid, on):
        if on: pg.check("#"+cid)
        else: pg.uncheck("#"+cid)
        pg.wait_for_timeout(500)

    tog("csLogoChk",False); check("Logo OFF -> badge gaya", legend()["logo"]==False)
    tog("csLogoChk",True); check("Logo ON -> badge wapas", legend()["logo"]==True)
    tog("csMktStatusChk",False); check("Market status OFF -> dot gaya", legend()["dot"] is None)
    tog("csMktStatusChk",True); check("Market status ON -> dot wapas", legend()["dot"] is not None)
    tog("csTitleChk",False)
    L=legend()
    check("Title OFF -> .sym gaya + mode select disabled", L["sym"] is None and pg.evaluate("document.querySelector('#csTitleModeSel').disabled")==True)
    tog("csTitleChk",True)
    check("Title ON -> select enabled", pg.evaluate("!document.querySelector('#csTitleModeSel').disabled")==True)
    pg.select_option("#csTitleModeSel","symbol"); pg.wait_for_timeout(500)
    check("Title mode Symbol -> BTC/USDT", legend()["sym"]=="BTC/USDT", str(legend()["sym"]))
    pg.select_option("#csTitleModeSel","symbolName"); pg.wait_for_timeout(500)
    check("Title mode Symbol and name -> dono", legend()["sym"]=="BTC/USDT · Bitcoin", str(legend()["sym"]))
    pg.select_option("#csTitleModeSel","name"); pg.wait_for_timeout(500)
    check("Title mode Name -> Bitcoin", legend()["sym"]=="Bitcoin")
    tog("csChartValuesChk",False)
    L=legend()
    check("Chart values OFF -> OHLC gaya, bar change bacha", ">O</span>" not in L["html"] and ("(+" in L["text"] or "(-" in L["text"]), L["text"][:100].replace(chr(10),' '))
    tog("csChartValuesChk",True)
    tog("csBarChangeChk",False)
    L=legend()
    import re
    check("Bar change OFF -> (+%) pattern gaya, OHLC bacha", not re.search(r"\([+-][\d.,]+%\)", L["text"]) and ">O</span>" in L["html"], L["text"][:120].replace(chr(10),' '))
    tog("csBarChangeChk",True)
    tog("csVolumeChk",True)
    check("Volume ON -> Vol dikha", "Vol" in legend()["text"])
    tog("csVolumeChk",False)
    check("Volume OFF -> Vol gaya", "Vol" not in legend()["text"])
    tog("csDayChangeChk",True)
    L=legend()
    check("Day change ON -> Day segment dikha", "Day" in L["text"] and bool(re.search(r"\([+-][\d.,]+%\)", L["text"])), L["text"][:160].replace(chr(10),' '))
    tog("csDayChangeChk",False)
    tog("csBuySellChk",False)
    check("BuySell OFF -> chart buttons hidden", pg.evaluate("document.querySelector('#chartBuySell').hidden")==True)
    tog("csBuySellChk",True)
    try: pg.wait_for_function("!document.querySelector('#chartBuySell').hidden", timeout=8000)
    except Exception: pass
    check("BuySell ON -> chart buttons visible", pg.evaluate("!document.querySelector('#chartBuySell').hidden")==True)

    # Indicators granular
    def ind():
        return pg.evaluate("""() => { const el=document.querySelector('#indLegend');
          return {disp:getComputedStyle(el).display, title:!!el.querySelector('.ind-ltitle'), params:!!el.querySelector('.ind-lparams'), val:!!el.querySelector('.ind-lval'), rows: el.querySelectorAll('.ind-lrow').length}; }""")
    I=ind(); check("Ind default titles+args+values", I["rows"]>=1 and I["title"] and I["params"] and I["val"], str(I))
    tog("csIndTitlesChk",False); check("Titles OFF -> naam gaya, row bacha", ind()["title"]==False and ind()["rows"]>=1)
    tog("csIndTitlesChk",True)
    tog("csIndArgsChk",False); check("Arguments OFF -> params gaya", ind()["params"]==False)
    tog("csIndArgsChk",True)
    tog("csIndLegendValuesChk",False); check("Values OFF -> value gaya", ind()["val"]==False)
    tog("csIndLegendValuesChk",True)
    tog("csIndTitlesChk",False); tog("csIndArgsChk",False); tog("csIndLegendValuesChk",False)
    check("Teeno OFF -> indLegend hidden", ind()["disp"]=="none")
    tog("csIndTitlesChk",True); tog("csIndArgsChk",True); tog("csIndLegendValuesChk",True)
    check("Teeno ON -> wapas", ind()["disp"]!="none" and ind()["title"] and ind()["val"])

    # Saare instrument OFF -> legend hidden
    for cid in ["csLogoChk","csTitleChk","csMktStatusChk","csChartValuesChk","csBarChangeChk"]:
        tog(cid,False)
    check("Saare instrument OFF -> legend hidden", legend()["disp"]=="none")
    tog("csTitleChk",True)
    check("Title ON -> legend wapas visible", legend()["disp"]!="none")
    for cid in ["csLogoChk","csMktStatusChk","csChartValuesChk","csBarChangeChk"]:
        tog(cid,True)

    # Cancel: draft changes revert (volume ON + mode symbol draft me karke cancel)
    tog("csVolumeChk",True)
    pg.select_option("#csTitleModeSel","symbol"); pg.wait_for_timeout(500)
    pg.click("#csCancel"); pg.wait_for_timeout(900)
    L=legend()
    check("Cancel -> mode/name + Vol wapas default", L["sym"]=="Bitcoin" and "Vol" not in L["text"], L["text"][:100].replace(chr(10),' '))
    pg.query_selector("#chartWrap").screenshot(path="/tmp/§60_chart_legend.png")

    # OK commit: Volume ON + mode symbol persist
    pg.evaluate("openChartSettings()"); pg.wait_for_timeout(500)
    pg.evaluate("switchCsTab('statusline')"); pg.wait_for_timeout(400)
    pg.check("#csVolumeChk"); pg.wait_for_timeout(300)
    pg.select_option("#csTitleModeSel","symbol"); pg.wait_for_timeout(400)
    pg.click("#csOk"); pg.wait_for_timeout(800)
    L=legend()
    check("OK commit -> legend me Vol + Symbol mode", "Vol" in L["text"] and L["sym"]=="BTC/USDT", L["text"][:110].replace(chr(10),' '))
    pg.evaluate("openChartSettings()"); pg.wait_for_timeout(500)
    st=pg.evaluate("({vol: document.querySelector('#csVolumeChk').checked, mode: document.querySelector('#csTitleModeSel').value})")
    check("Reopen sync: Volume checked + mode symbol", st["vol"]==True and st["mode"]=="symbol", str(st))
    pg.click("#csCancel"); pg.wait_for_timeout(700)

    # On-chart Buy click -> paper position banti hai
    pg.evaluate("document.querySelector('#paperQty').value = '1'"); 
    before = pg.evaluate("paper.positions.length")
    vis = pg.evaluate("!document.querySelector('#chartBuySell').hidden")
    check("BuySell buttons visible (committed default ON)", vis==True)
    pg.click("#cbBuy"); pg.wait_for_timeout(700)
    after = pg.evaluate("paper.positions.length")
    check("Chart Buy click -> paper position bani", after==before+1, f"{before} -> {after}")
    check("no page errors", len(errs)==0, str(errs[:3]))
    b.close()
print("TOTAL FAILS:",len(fails),fails)
