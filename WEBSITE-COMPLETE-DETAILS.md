# 📋 Aapki Website — Poori Details (Section 1 se 77 tak)

**Website ka naam:** TradeView (TradingView jaisi charting app)
**GitHub:** `Shahid3117/TradeView-App` (HEAD `3c94878` — §76+§77 push ho gaya)
**Live:** `tradeview-app.onrender.com` (Render par auto-deploy)

---

## 1. Data kahan se aata hai (server feeds — sab FREE, koi API key nahi)

| Source | Kya milta hai | Kaise |
|---|---|---|
| **Binance Spot** (data-api.binance.vision) | Crypto ke saare USDT pairs (BTC, ETH, SOL...) lagbhag **live** | Public API, koi key nahi |
| **Yahoo Finance** | Stocks, indices (NIFTY, BANKNIFTY, S&P...), GC=F gold futures, TCS, Reliance, AAPL, NVDA | Public API, **thoda delayed** ho sakta hai |
| **HistData archive** | XAUUSD (gold) ka **purana M1 data 2010–2026 tak** | Free archive (is data me volume 0 hota hai) |
| **Gold brokers** | `OANDA:XAUUSD`, `FOREXCOM:XAUUSD`, `FXCM:XAUUSD` — deep history | Label ke saath alag symbols |
| **Gold perps (futures exchanges)** | `OKX:XAUUSDT`, `GATE:XAUUSDT`, `BITGET:XAUUSDT`, `MEXC:XAUUSDT` | Free public feeds, naam me "Perp/Futures" saaf likha rehta hai |
| **Pax Gold** | `PAXGUSDT` — gold ke liye backup live feed | Binance par |

Matlab: crypto + stocks + gold — teeno milte hain. Purana deep data bhi hai, live data bhi hai.

---

## 2. Timeframes (16 ready-made + custom)

**16 timeframe buttons:** 1m, 3m, 5m, 15m, 30m, 45m, 1h, 2h, 3h, 4h, 1d, 1w, 1M, 3M, 6M, 12M

- **Custom interval:** number keys (0–9) dabane se popup khulta hai — apna time (jaise 7m, 2d) bana sakte ho
- Har timeframe par chart, indicators, drawings, sessions sab sahi kaam karte hain

---

## 3. Chart types — 17 (dropdown me)

| # | Type | Matlab simple me |
|---|---|---|
| 1 | **Candles** | Aam candlestick chart |
| 2 | **Heikin Ashi** | Smooth/filtre hue candles |
| 3 | **Hollow Candles** | Khokhle candles (rang pichhle close se banta hai) |
| 4 | **Bars** | OHLC bars (chhoti lines wala purana style) |
| 5 | **Line** | Sirf close price ki line |
| 6 | **Area** | Line ke neeche rang bhara hua |
| 7 | **Baseline** | Line + beech me ek base line, upar/neeche rang alag |
| 8 | **Step Line** | Seedhi-step wali line |
| 9 | **Line with Markers** | Line par har point par dot |
| 10 | **Columns** | Har candle ki vertical column |
| 11 | **HLC Area** | High-Low-Close ka band (area) |
| 12 | **High-Low** | Sirf high aur low ki lines |
| 13 | **Renko** | Renko bricks (seedhi-time nahi, sirf price move par brick) |
| 14 | **Range** | Range chart (har range target par naya point) |
| 15 | **Line Break** | 3-line break chart |
| 16 | **Kagi** | Kagi reversal line |
| 17 | **Point & Figure** | X/O wala PnF chart |

> Imaandari wali baat: Renko/Range/LineBreak/Kagi/PnF **close-price se bane hue approximations** hain (TradingView jaise tick-accurate nahi), lekin visually sahi kaam karte hain.

**Compare mode:** ⊕ button dabakar koi dusra symbol chuno — woh **% line** banke isi chart par overlay ho jata hai (do coins ki chaal compare karne ke liye).

---

## 4. Indicators — 37 total

### Chart ke UPAR banne wale (overlays) — 20
SMA 20/50/200, EMA 9/20/50/100/200, WMA, HMA, DEMA, TEMA, VWMA, **Ichimoku Cloud** (poora — Tenkan, Kijun, Senkou A/B, Chikou), **Donchian Channels**, **Keltner Channels**, Bollinger Bands, VWAP, Supertrend, PSAR

### Neeche alag pane me banne wale (oscillators) — 15
Volume, RSI, MACD, Stochastic, Stoch RSI, ATR, ADX (+DI/−DI ke saath), CCI, Williams %R, ROC, Momentum, Awesome Oscillator, MFI, OBV, Chaikin MF (CMF)

### Har indicator ke saath
- Legend me naam + **live value** dikhti hai
- **Gear ⚙** = settings (Inputs / Style / Visibility tabs — length, rang, motai sab badal sakte ho)
- **Eye 👁** = hide/show, **Trash** = hatao (undo se wapas bhi aata hai)
- Indicator search box se jaldi dhoondo (`/` key ya panel me)

### ⭐ 2 khaas session indicators (alag se, aapke liye)
1. **FX Market Sessions** — London / New York / Tokyo session boxes chart par (har session ka rang, high-low labels)
2. **Shahid Session** — isi ka dusra version, apni alag settings ke saath

Dono ki settings apni jagah save hoti hain, dono 15m aur 1h dono timeframes par sahi dikhte hain, aur **chart ghumane/zoom karne par boxes hiltay-dulte nahi** (ye §72–73 me fix kiya gaya tha, tests se verified).

---

## 5. Drawing tools — 33

**Trend lines group:** Trendline, Ray, Extended Line, Info Line, Horizontal Ray, Parallel Channel, **Gann Fan**, **Regression Trend** (fit line + ±1σ channel)
**Fibonacci/Gann group:** Fibonacci Retracement, Fib Extension, Pitchfork, **Fibonacci Time Zone**
**Patterns:** XABCD Harmonic, Head & Shoulders, Elliott Impulse
**Position/range:** Long Position, Short Position, Price Range, Date Range
**Lines:** Horizontal Line, Vertical Line
**Akar (shapes):** Rectangle, Circle, Triangle, Path, Brush, Highlighter
**Likha padhi (annotation):** Text, Anchored Note, Callout, Price Label, Icon
**Measure tool**

### Drawings ke saath kaam karne wali cheezein
- **Floating toolbar** — drawing select karte hi chhota panel khulta hai (rang 80-color palette, motai, line-style, opacity, text size)
- **Magnet mode** — drawing ke points candles se chipak jate hain
- **Favorites ⭐** — pasandeeda tools ki apni chhoti bar
- **Drawing templates** — ek drawing ki style dusri par lagao
- **Undo/Redo (Ctrl+Z/Y)**, Clone/Paste (Ctrl+C/V), Lock, Hide all (Ctrl+Alt+H)
- **Object tree** — saari drawings ki list (Objects tab), wahan se select/delete
- Saari drawings **time+price par anchored** hain — chart pan/zoom karo to drawings hiltay nahi

### Long/Short Position tool (khaas)
- 3-point box: Entry, Stop-Loss, Target — **R:R ratio auto calculate**, risk $ aur lots sizing bhi
- Default **1:1 R:R**, pills chart par chipke rehte hain, zoom/pan par sahi jagah rehte hain (§53–54, §46 fixes)

---

## 6. Watchlist + Symbol Search

- **Watchlist tab** (right side): by default 11 symbols — XAUUSD, GC=F, BTCUSDT, ETHUSDT, SOLUSDT, ^NSEI, ^NSEBANK, RELIANCE.NS, TCS.NS, AAPL, NVDA — price + % change live refresh hota hai
- Symbol jodo/hatao, row par click = chart khul jata hai
- **Symbol Search (Ctrl+K):** bada popup, broker tabs ke saath (Binance/Yahoo/gold brokers...), custom symbol type karke bhi khol sakte ho
- Search ki har row me **+ button** — seedha watchlist me add (§38)

---

## 7. 📊 Screener lite (§77 — naya)

Topbar me **▦ Screener button** → badi table:
- **Top-30 Binance USDT pairs** (volume ke hisaab se; stablecoin/leveraged pairs excluded) + **aapki watchlist** ke symbols = **38 rows**
- Har row: **Price, 24h %, Volume, RSI(14) 1h, MA20 1h, Signal** (🔥 Overbought / ❄️ Oversold / ▲ MA20 upar)
- **Search, Filter** (sirf Gainers / Losers / RSI≥70 / RSI≤30 / MA20-upar wale), **column header click = sort**
- **Row par click = usi symbol ka chart**
- Modal khula ho to har 30 second auto-refresh; data 60-second cache ke saath (server tez rehta hai)

---

## 8. Bar Replay (§2 se hai, protected feature)

- **"Select Starting Point" menu:** Bar Pick (jahan click karo wahan se replay), Date Pick, ya Random Bar (blind backtest — aage ka data chhupa rehta hai)
- Play/Pause (Space), aage badho (→), speed control, date par jump
- Exit karne par chart **live par wapas** aa jata hai
- Replay ke dauran indicators, drawings, sessions sab sahi kaam karte hain (data slice hota hai, future leak nahi)

---

## 9. Backtest / Strategy Tester (§3)

- Simple strategy tester (Pine-free apna engine): entry/exit rules, date range select karke purane data par test
- Timeframe badalne par bhi replay position preserve rehti hai (§10)

---

## 10. Alerts

- Price alert lago (Alt+A), horizontal line par right-click se bhi
- Alerts tab me list, active/triggered status
- ⚠️ Note: alerts **browser me hi** chalti hain (tab band ho to kaam nahi karenge) — server-side alerts abhi nahi hain

---

## 11. ☁️ Cloud Sync lite (§76 — naya)

Topbar me **☁ button**:
- **"Naya key banao"** — `TRADE-XXXX-XXXX` jaisi key banti hai, isi browser me save
- **Sync now** — drawings, alerts, watchlist, settings sab server par save (apne hi server par)
- Dusre phone/laptop/browser me **wahi key** daal kar **"Cloud se load"** — poora setup waisa hi mil jata hai
- **Auto-sync** checkbox — change hone par khud cloud save (15-second check)
- ⚠️ Key hi password hai — share mat karo, kho gayi to cloud copy nahi milegi. Server redeploy par cloud copy reset ho sakti hai; **local data hamesha safe** rehta hai

---

## 12. Settings, Layouts, Templates, Theme

- **Chart Settings modal:** Symbol, Status Line, **Scales & Lines** (Normal/Log/Percent, right/left axis, labels), **Canvas** (chart styles, margins, buttons), Trading, Alerts, Events — live preview ke saath
- **Theme:** Light/Dark (dark = TradingView jaisa black)
- **Timezone:** duniya ke **598 timezones**, IST quick button, chart ka timezone save rehta hai
- **Layouts:** layout save karo, naam do, wapas load karo (topbar dropdown)
- **Templates:** chart template save/apply ("Save as…", defaults) — poora look ek click me
- **Watermark**, axis labels, last-price line, countdown badge (right axis par candle close hone ka timer)

---

## 13. Keyboard shortcuts (~35)

| Key | Kaam |
|---|---|
| Ctrl+K | Symbol search |
| `/` | Indicators panel |
| Chart par type karo | Seedha symbol search khulta hai |
| `,` | Interval box |
| 0–9 | Quick interval popup |
| Alt+A | Alert lagao |
| Alt+H / V / T / F | HLine / VLine / Trendline / Fibonacci |
| Alt+Shift+R | Rectangle |
| Alt+R | Chart reset view |
| Alt+L / Alt+P | Log scale / Percent scale |
| Alt+W | Watchlist me add |
| Alt+S | Screenshot copy |
| Alt+G | Go-to-date (date par jump) |
| Alt+C | Cursor mode |
| Shift+T | Objects tree |
| Alt+Shift+S | Sell (paper) |
| Ctrl+Z / Ctrl+Y | Undo / Redo |
| Ctrl+C / Ctrl+V | Drawing copy/paste |
| Ctrl+Alt+H | Saari drawings hide/show |
| Ctrl+, | Settings |
| Ctrl+S | Save |
| Ctrl+↑↓←→ | Zoom / scroll |
| Space / → / Shift+↓ | Replay play / step |
| Delete | Selected drawing hatao |
| Ctrl+drag | Drawing clone |
| Wheel-click | Drawing delete |
| `?` | **Poori shortcut list (help modal)** |

---

## 14. Aur chhoti-badi cheezein jo hain

- **Right-click menu** chart par: Reset view, Copy price, alert lagao, order lagao (paper), line banao, template submenu, settings...
- **Paper trading** (nakli trade) — Buy/Sell buttons, real paisa nahi lagta
- **Screenshot** — PNG download ya copy (Alt+S)
- **Fullscreen** mode
- **Candle countdown** right axis par + legend par live timer
- **Mobile/chhoti screen** par topbar scroll ho jata hai (§71)
- **Auto-save:** har setting refresh ke baad wapas milti hai (neeche list)

---

## 15. Save hone wali cheezein (34 settings keys)

Settings/theme/timezone · indicators + unki style + order · drawings + templates + favorites · alerts · watchlist · paper trades · layouts + templates · dono session indicators ki settings · magnet mode · cursor style/lock · position tool defaults · recent colors · **sync key + auto-sync + last sync time**

---

## 16. Server endpoints (apna server.py — 9 routes)

| Route | Kaam |
|---|---|
| `/` aur `/static/*` | Website page + files |
| `/api/klines` | Candles data (saare symbols/timeframes) |
| `/api/tickers` | Watchlist ke live prices/% |
| `/api/goldspot` | Gold spot bhav |
| `/api/goldhist` | Gold ka purana deep history (2010–2026) |
| `/api/sync/push` + `/api/sync/pull` | ☁ Cloud Sync (§76) |
| `/api/screener` | 📊 Screener data (§77) |
| `/health` | Server zinda hai ya nahi |

**Files:** `server.py` (backend) · `static/index.html` (poori app ek file me) · `static/lightweight-charts.js` (chart library v4.2.0)

---

## 17. Section-wise safar (1 → 77, short me)

- **§1–7 Shuruaat:** Gold symbol, Bar Replay, Backtest, TV jaisi feel, data sources ki summary
- **§8–12 V2:** Full feature set, deep history 2015–2026, TV layout replica, tools working
- **§13–19 Drawings+ data:** Auto-deselect workflow, broker gold feeds (OANDA/FXCM...), Random Bar, scales/crosshair, SMC/ICT drawings, shortcuts+timezone
- **§20–28 TV look:** UI clean-up, left toolbar flyouts, search modal, floating toolbar, right-click menu, settings modal, auto-save+undo, fullscreen+screenshot, 44px dark topbar
- **§29–37 Position+gold feeds:** Long/Short handles, gold system upgrade, 1m anomaly fixes, OKX/Gate/Bitget/MEXC gold perps
- **§38–46 Watchlist+position polish:** + watchlist button, favorite tools, interval popup, countdown badge, position TV parity (pills, anchoring)
- **§47–54 Menus+fixes:** Right-click upgrade, indicator legend, settings dark, position drag bugs fix, market-anchored position
- **§55–62 Settings pakke:** 80-color picker, 598 timezones, screenshot-exact settings, templates, status line, Scales tab, Canvas tab
- **§63–71 Sessions:** FX Market Sessions (§63–68), price-tap bugfix (§69), **Shahid Session add (§70)**, topbar scroll (§71)
- **§72–73 Session fixes:** 1h rendering theek, pan/zoom par drift fix
- **§74 App sweep:** ATR crash fix, aur shortcuts, help modal (?), indicator search
- **§75 TV parity push:** Chart types 6→**17**, indicators 17→**35**, +3 drawing tools, Compare overlay, ~35 shortcuts
- **§76 (M2) Cloud Sync lite** ☁️
- **§77 (M3) Screener lite** 📊

---

## 18. Jo abhi NAHI hai (imaandari wali list — roadmap)

| Cheez | Haqeeqat |
|---|---|
| **Pine Script** | ❌ TradingView ka private system hai — is architecture me nahi ban sakta (blocker) |
| **Multi-chart (ek screen me kai chart)** | ❌ Abhi ek chart hai — **M5 milestone** me 2-pane pehle aayega |
| **MTF sync** (1 chart par 15m+1h ek saath) | ❌ Abhi ek time par ek timeframe — **M4** aayega |
| **News / Economic Calendar** | ❌ Free reliable feed nahi milti — blocker (API key mile to banega) |
| **Proper account/login** | ❌ Abhi key-based sync hai (uska halka version) |
| **Volume Footprint / Profile** | ❌ Tick data chahiye hota hai, free feeds me mushkil (P2) |
| **Baaki indicators (~65)** | ⏳ TSI, UO, CMO, Aroon, Volume Profile-lite... batches me aayenge (M6) |
| **Baaki drawings (~57)** | ⏳ Gann Box, Fib Spiral... batches me (M6) |
| **Server-side alerts** | ❌ Alerts browser me hi chalte hain |

**Aage ka plan (milestones):** M4 MTF sync lite → M5 Multi-chart 2-pane → M6 baaki indicators/drawings batches

---

## 19. Testing status (sab fail-safe verified)

- Har naye kaam ke saath **Playwright automatic tests** chalte hain
- Aakhiri haal: test77 (Screener) **21/21** · test76 (Sync) **19/19** · test75 **56/56** · test74 **28/28** · sessions/drift suites **19/19, 16/16, 67/67** — sab PASS, 0 errors
- Stress test: 328 operations, 0 fail

---
*Ye document code aur CHANGES_REPORT.md (Section 1–77) se verify karke banaya gaya hai — 21 December 2026 ko (§77 ke baad, GitHub HEAD 3c94878).*
