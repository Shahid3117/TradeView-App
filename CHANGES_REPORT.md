# Changes Report — TradingView Jaisa Chart App (Updated Version)

Tumhari 3 shikayaton par kaam kiya gaya: (1) TradingView jaisi feel aur strong karo, (2) Gold symbol add karo, (3) Backtesting + Bar Replay add karo. Neeche poora report hai — kya change hua aur data kahan se aata hai.

---

## 1. Gold Symbol Add Kiya ✅

Pehle app me sirf `GC=F` (Gold Futures) tha search ke andar chhupa hua. Ab Gold prominent hai:

| Symbol | Kya hai | Watchlist/Search me |
|---|---|---|
| **XAUUSD** | Gold Spot ($/oz) — jo TradingView par sabse zyada use hota hai | Watchlist me sabse upar + search me |
| **GC=F** | Gold Futures (COMEX) | Watchlist me upar + search me |
| XAUTUSDT | Tether Gold (Binance) | Search me |
| PAXGUSDT | Pax Gold (Binance) | Backend par available |
| GOLD | Barrick Gold stock (NYSE) | Search me |
| GLD | SPDR Gold ETF | Search me |

- Purane users ke liye bhi `XAUUSD` aur `GC=F` watchlist ke top par auto-add ho jayenge.
- Search box me `GOLD` ya `XAUUSD` type karte hi Gold symbols dikhenge.

**Data kahan se (Gold):** Yahoo par spot gold (`XAUUSD=X`) test karne par 404 (available nahi) mila. Isliye:
- **XAUUSD chart = Binance ka Tether Gold (XAUTUSDT)** free public data se — ye token spot gold ($36xx/oz) ko track karta hai.
- Agar wo kabhi fail ho to fallback = **COMEX Gold Futures (GC=F) Yahoo Finance** se.
- **Honest note — MCX Gold (₹/10 gram):** MCX ka direct free feed Yahoo/Binance par test me nahi mila (`GOLD.MC` = 404). Isliye international spot (XAUUSD) aur futures (GC=F) diya hai — MCX Gold bhi isi international rate se track hota hai, bas ₹/10g me convert hota hai. MCX ka exact ₹ wala feed chahiye to broker/paid data lagega.

Test result (is update ke time): XAUUSD/GC=F dono ka live data sahi chal raha hai.

---

## 2. Bar Replay Add Kiya (TradingView Jaisa) ✅

TradingView me jo "Bar Replay" hota hai — purana chart candle-by-candle aage chalana — wahi add kiya:

- Top bar me naya **Replay** button
- Chart ke upar replay control bar: **Play / Pause**, **1 Bar step**, **speed 0.5x – 8x**, aur **slider** ghuma kar kisi bhi purani jagah se shuru karo (date bhi dikhta hai)
- **✕ Live** dabane par wapas live chart par
- Replay ke time live alerts band rehte hain taaki purani price par galat alert na baje
- **Screenshot jaisa bottom bar (update):** Upar wala chhota pill bar hata kar chart ke neeche TradingView jaisa black control bar bana diya hai — **Select bar** (date/time jump popup ke saath) | **Play/Pause** | speed (**10x** default, 1x–50x) | timeframe label (jaise 15m) | current bar ki date | **step back / 1 step / step forward** | right side **Live** exit button.

---

## 3. Backtesting — Strategy Tester (TradingView Jaisa) ✅

Top bar me **Backtest** button se neeche TradingView jaisa **Strategy Tester panel** khulta hai.

**Ready-made strategies (4):**
1. **SMA Crossover** — fast/slow period tum set karo (default 20/50)
2. **EMA Crossover** — default 9/21
3. **RSI Oversold Buy** — RSI ≤30 par buy, RSI ≥70 par exit (levels change kar sakte ho)
4. **Bollinger Breakout** — BB period + multiplier change kar sakte ho

**Settings jo tum change kar sakte ho:**
- Direction: Long Only / Long + Short
- Initial Capital (₹ ya $ symbol ke hisab se)
- Position Size % (capital ka kitna % per trade)
- Stop Loss % aur Take Profit % (0 = off)
- Commission % per side

**Execution (bilkul sahi/realistic tareeka):**
- Signal candle **close** par banta hai, entry **next candle ke open** par milti hai — future dekh kar trade nahi hota
- Stop Loss / Take Profit usi candle ke high/low se check hote hain; agar ek hi candle me dono hit ho jayein to SL pehle mana jata hai (conservative, TradingView jaisa hi samjho)

**Backtest Report — jo milega:**
- Net Profit + Net Profit %
- Gross Profit / Gross Loss
- **Profit Factor**
- Total Trades aur **Win Rate %**
- Average Trade, Best Trade, Worst Trade
- **Max Drawdown** ($/₹ aur % me)
- Commission Paid
- **Buy & Hold Return** (comparison ke liye ki sirf hold karne par kitna banta)
- Final Equity
- **Equity Curve graph** (capital ka curve neeche panel me)
- **Trades tab** — har trade ki full list: entry time, side, entry price, exit time, exit price, quantity, PnL, return %, exit reason (Signal / Stop Loss / Take Profit / End)
- Chart par hi **Buy / Sell / Exit markers** (teeron ke nishan)
- Panel me data range note bhi dikhta hai — kitne candles aur kis date se kis date tak backtest hua

**Kaise chalaye:** Symbol + timeframe select karo → **Backtest** button → strategy/parameters set karo → **Run Backtest** → report + equity curve + trades tab me poori detail.

---

## 4. TradingView Jaisi Feel Ke Sudhar ✅

- Top bar me **Replay** aur **Backtest (Strategy Tester)** buttons — TradingView ke layout ki tarah
- Neeche Strategy Tester panel with tabs (**Strategy Tester | Trades**)
- Gold watchlist ke top par pin

---

## 5. Data Kahan Se Aata Hai (Poora Summary)

| Cheez | Source | Notes |
|---|---|---|
| Crypto (BTC, ETH, SOL aadi) | **Binance public market data** (`data-api.binance.vision`) — bina API key, bilkul free | Live updates, WebSocket + polling |
| Gold Spot (XAUUSD) | **Binance Tether Gold (XAUTUSDT)** free data; fallback Yahoo GC=F | Spot gold $/oz |
| Gold Futures (GC=F), Silver (SI=F), Crude (CL=F) | **Yahoo Finance** chart API — bina key, free | COMEX/NYMEX futures ~15 min delay possible |
| Indian stocks (Reliance, TCS…), NIFTY, BANKNIFTY, SENSEX | **Yahoo Finance** (`.NS` symbols) | Market hours me live, delay possible |
| US stocks (AAPL, NVDA…), Forex (USDINR=X) | **Yahoo Finance** | |
| Chart library | **TradingView Lightweight Charts v4.2.0** (TradingView ki official open-source library) | Local file se serve hota hai, isliye chart TradingView jaisi smooth hai |

Saara data tumhare apne backend server (`server.py`) ke through proxy hota hai — isliye koi API key nahi chahiye aur browser me CORS error nahi ayega.

---

## 6. Jo Abhi Bhi TradingView Premium Se Alag Hai (Imandari Wali Baat)

1. **Pine Script nahi hai** — TradingView par log apni strategy code karte hain. Hamare yahan 4 ready-made visual strategies hain jinhe bina coding ke use kar sakte ho. Agar chahiye to next step me custom strategy builder/code option add kar sakte hain.
2. **Backtest history free data ki limit tak hai** — Binance per call ~1000 candles deta hai, Yahoo intraday ka range limited hai. Isliye backtest utne hi purane data par chalega jitna free me milta hai (panel me range note dikhega). Zyada purana data chahiye to paid source lagega.
3. **Stocks/futures me delay** ho sakta hai (Yahoo free feed). Crypto aur Gold (Binance) live rehte hain.
4. **MCX Gold (₹/10g) direct feed nahi hai** — upar section 1 me reason diya hai. XAUUSD + GC=F usi ka international rate hai.
5. Ye tool chart dekhne aur backtest seekhne ke liye hai — **financial advice nahi hai**. Backtest ka result past data par hota hai, future me same result guarantee nahi karta.

---

## 7. Files Jo Change Hui

- `tradingview-clone/server.py` — Gold route add kiya (`XAUUSD` → Binance Tether Gold, fallback GC=F), ticker mapping update
- `tradingview-clone/static/index.html` — Gold symbols (search + watchlist), Replay system, Strategy Tester panel, backtest engine (4 strategies), equity curve, trades table, chart markers
- `tradingview-clone/CHANGES_REPORT.md` — ye report

**Testing jo ki gayi:** XAUUSD (15m + 1d), GC=F, XAUTUSDT, BTCUSDT — sabke live candles aur tickers sahi mile; app ka JavaScript syntax check pass; page par Replay/Backtest controls present hain.

---

### Ek line me summary
Gold (XAUUSD + GC=F) live add ho gaya ✅, Bar Replay ✅, Strategy Backtesting with full report (Profit Factor, Drawdown, Win Rate, Equity Curve, Trades list) ✅ — saara data free sources (Binance + Yahoo Finance) se, bina kisi API key ke.

---

## 8. V2 Upgrade — Full TradingView-Style Feature Set (Is Update Me)

Tumhare detailed spec ke hisab se ye sab add kiya gaya (sab kuch localStorage me save hota hai, koi login/database nahi):

**Chart types:** Candles, **Heikin Ashi** (JS me computed), **Hollow Candles**, Bars, Line, Area. Right price scale pe **Normal / Logarithmic / Percentage** mode + Auto-scale toggle (Settings). Chart ke center me symbol **watermark**. Legend me OHLC ke saath **Volume aur candle countdown timer ⏳**.

**Indicators (custom JS math):** EMA 9/20/50/200, SMA 20/50, **VWAP**, Bollinger Bands (20,2), **Supertrend (10,3)**, **Parabolic SAR**, aur sub-panes me RSI (14), MACD (12,26,9), **Stochastic (14,3,3)**, **ATR (14)**, Volume. Indicators button se on/off.

**ICT / SMC overlay (top bar me ICT/SMC button):** 3-candle **Fair Value Gap (FVG)** boxes (bullish/bearish shading, mitigate hone tak extend), **Swing High/Low markers**, **BOS / CHoCH** labels with break lines, **Order Blocks** (impulsive move se pehle wala opposite candle), **Equal Highs/Lows** liquidity lines, aur intraday chart par **Session Killzones** shading (Asia / London / New York UTC bands) — icon keys ki tarah `FVG`, `OB`, `BOS`, `CHoCH`, `EQH/EQL` labels ke saath.

**Drawing tools engine (left toolbar):** Trendline, **Ray**, Horizontal Line (price label ke saath), **Vertical Line**, **Parallel Channel** (3-click), **Fibonacci Retracement** (0, 0.236, 0.382, 0.5, 0.618, 0.705, 0.786, 1 levels + labels), Rectangle, **Text annotation** (click karke likho), **Measure tool** (click-drag: bars count, price delta, % change, time duration — Alt+Drag se bhi). **Magnet mode** (points OHLC par snap), **Lock drawings**, **Hide drawings**, drawing select karke **drag handles se points edit**, poori drawing drag, **color/style/width change** (properties popup), **Duplicate/Delete**, **Undo/Redo (Ctrl+Z/Y)**, **Copy/Paste (Ctrl+C/V)**, Delete key. Drawings symbol+timeframe ke hisab se localStorage me auto-save.

**Right sidebar tabs:** **Watchlist** (live price + %change, add/remove) | **Alerts** (list, delete; price touch par browser Notification + beep) | **Objects** (saari drawings ki list, eye se show/hide, click select, delete).

**Search modal tabs:** All / Crypto / Gold / Forex / Indices / Stocks categories search dropdown me.

**Layouts:** Settings me **layout save/load/delete** (symbol, timeframe, chart type, indicators, theme, watchlist — sab localStorage me).

**Paper Trading (Backtest panel ka teesra tab):** Buy/Sell market buttons quantity ke saath, live unrealized P/L, realized P/L, equity, open/closed trades, equity curve — sab localStorage me save. Asli paisa nahi lagta.

**Keyboard shortcuts:** `1–9` timeframes, `Space` replay play/pause, `Ctrl+Z/Y`, `Ctrl+C/V`, `Delete`, `Alt+Drag` measure, `Esc` close.

**Data caching:** Candles memory cache + localStorage cache — net fail ho to last saved data dikhta hai, rate-limit bhi kam lagta hai.

**Deployment files:** `nextjs-api-route.ts` (Next.js App Router catch-all route — Vercel par `/api/klines`, `/api/yahoo`, `/api/tickers` free Binance/Yahoo data ke saath) aur `SETUP.md` (local run + Render/Railway/Vercel free deploy ke exact steps) add kiye gaye.

**Imandari wali baatein (same as before):** Pine Script nahi hai (ready-made visual strategies + kaam ke indicators hain); ICT/SMC calculations simplified visual versions hain (poori institutional logic nahi); free data history limited hai; MCX Gold ₹ feed direct free nahi milta — XAUUSD spot (Binance Tether Gold) + GC=F futures diya gaya hai.

---

## 9. Deep History — 2015–2026 ka Purana Intraday Data (Is Update Me)

Internet chhan kar free (bina API key) archives jode gaye hain taaki **Random Bar / Date... / First available date** chahe 2015 ki baat ho, us samay ka chart khul jaye (server us date ke aas-paas ~800 pehle + ~2200 baad ke candles lata hai):

**HistData.com M1 archive (Gold/Forex):** XAUUSD **2009 se**, Silver (XAGUSD) aur Forex pairs (EURUSD, GBPUSD, USDINR...) **2000 se** — yearly zip (~4MB) fetch karke requested timeframe (1m/3m/5m/15m/30m/1h/2h/4h) me aggregate hota hai. Volume is archive me 0 hota hai, isliye deep window me volume flat dikhega. Timestamps EST (UTC-5) se UTC convert hote hain.

**Bitstamp (Crypto):** BTCUSD **2011 se** available hai — jab Random/Date Binance listing (BTCUSDT Aug 2017) se pehle ki date par jaye, to Bitstamp se asal purana data khulta hai (e.g. BTC 5m June 2015 exact).

**Date... jump upgrade:** Agar date loaded chart ke range se bahar hai (jaise 2018 ki koi date), to app us date ka deep window load karke wahi se replay shuru kar deta hai — pehle sirf loaded candles me jump hota tha.

**First available date upgrade:** Ab ye 2015 ki window load karke sabse pehle available bar se khulta hai (symbol jitna purana available hai utna hi).

**Imandari wali baatein:** Poora 11 saal ka 5-minute data ek saath (~1 million candles) browser me load karna practical nahi hai — TradingView bhi hissa-hissa load karta hai, isliye yahan bhi date ke aas-paas ka window khulta hai. Indian/US stocks (RELIANCE, AAPL...) ka purana **intraday** data kisi free source par nahi milta (Yahoo 60 din tak deta hai) — unpar Daily/Weekly timeframe par 2015 tak ka data khulta hai, intraday par recent data se random hoga aur note dikhega. Dukascopy datafeed is IP se rate-limit (429) ho raha tha, isliye use server me nahi joda — HistData usi kaam ke liye kaafi hai.

---

## 10. Backtest Date Range + Timeframe Switch par Replay Preservation (Is Update Me)

**Backtest From/To date:** Strategy Tester me ab **From date / To date** fields hain. Date loaded chart ke andar ho to usi hisse par backtest chalta hai; purani date (2015–2026) ho to server us range ka data load karke chart bhi usi period par le aata hai (markers dikhne ke liye), phir backtest chalata hai. Range data sources: Gold/Forex intraday HistData M1 archive, Crypto Binance (listing ke baad) / Bitstamp (listing se pehle, BTCUSD 2011 se), Stocks/Indices Daily Yahoo period. Zyada badi range par pehle 60000 candles load hote hain aur note dikhta hai. Dono date khaali chhodne par purani tarah poore loaded chart par backtest hota hai. Date fields symbol/timeframe badalne par bhi nahi badalte (sirf pehli baar loaded range se auto-bharte hain).

**Timeframe switch par replay bacha rehna:** Agar Bar Replay chal raha ho (chart purani date par cut ho) aur user timeframe (jaise 5m → 15m) ya symbol badle, to chart ab LIVE latest data par nahi udta — replay wahi date par restore ho jata hai (agar wo date naye timeframe ke loaded data me hai to seedha wahi se, warna us date ki window load karke). Yehi Backtest ke fetched date-range view par bhi lagu hota hai. **Live** button dabane par replay hamesha ki tarah band hokar live chart par hi jaata hai.

---

## 11. TradingView Layout Replica + Saare Tools Working (Is Update Me)

Screenshot jaisa layout: **default theme light** (naye users ke liye; purane saved preference walo ke liye Settings me Light toggle), light theme me bhi **left drawing toolbar aur neeche wali status bar kaali strips** (screenshot jaisi), right side **kaali icon rail** (Watchlist / Alerts / Objects buttons — click karne par sidebar usi tab par khulta hai), replay bar ke right corner me **✕ close button**.

**Har tool working check karke joda gaya:**
- **Timeframes:** screenshot wale **45m aur 3h** naye jode (Binance par ye intervals nahi hote — 15m/1h se aggregate hoke aate hain, test pass: BTC 45m gap 2700s, 3h gap 10800s). HistData/Bitstamp/Yahoo paths me bhi 45m/3h support.
- **Undo/Redo buttons** top bar me (pehle sirf Ctrl+Z/Y tha).
- **💾 Layout button** — Settings modal seedha khulta hai jahan Layout save/load/delete hai.
- **Trade button** — Backtest panel ko Paper Trading tab par kholta hai.
- **Zoom tool** (left toolbar me magnifier icon) — chart par drag karke us hisse ko bada dekho (dashed selection box ke saath).
- **Range presets** status bar me: **1D 5D 1M 3M 6M YTD 1Y 5Y All** — chart ka visible hissa utne din/saal tak zoom karte hain.
- Left toolbar ke saare maujuda tools pehle se working hain: Cursor, Trendline, Ray, Horizontal/Vertical line, Rectangle, Parallel Channel, Fibonacci, Text, Measure, Magnet, Lock, Hide (eye), Delete (trash).

**Imandari wali baatein:** Ye TradingView ki pixel-perfect copy nahi hai (apna original code + free data hai) — layout aur tools usi style me kaam karte hain. Brush (freehand) aur Pattern jaise kuch TV drawing tools hamari engine me nahi hain, isliye unke buttons lagaye hi nahi gaye (dead button nahi rakha). "Upgrade" jaisa paid button bhi nahi hai — app poori free hai, saare tools bina payment chalte hain. Bitstamp ke 2h/4h/1w aggregation me ek purana bug (bucket minutes galat the) bhi is update me fix hua.

---

## 12. Select Starting Point Menu — Spec ke Hisab se Final Polish (Is Update Me)

Menu pehle se tha; is update me spec ki har detail match ki gayi:
- **Bar:** mouse ke saath neeli vertical line (✂ tag ke saath) chalti hai, aur line ke **right side ke candles par halka dim shade** dikhta hai taaki pehle se pata chale kaunsi candles chhupengi. Click par chart usi bar par cut hokar replay shuru hota hai.
- **Date...:** dark card-style picker (title "Jump to date", ✕ + Cancel + Select buttons) jisme **inline message** live update hota hai — future date par laal warning aur Select ruk jayega; loaded range ke andar ki date par hari ✓ message; loaded range se bahar ki date par "data load hoga, na ho to pehla available bar khulga" wala message. Calender icon me left-arrow bhi add hua.
- **First available date:** dataset ki sabse pehli candle se replay (aage ke saare candles hidden, replay step-ready).
- **Random bar:** window me ~800 pehle + ~2200 baad ke candles aate hain isliye dono ends par buffer built-in hai; fallback path me bhi shuru ke ~80 aur aakhri ~40 candles skip hote hain.
- **Band hona:** menu/picker bahar click se band hota hai, aur **Escape** dabane se bhi (pehle Escape sirf Bar-picking cancel karta tha). Replay me indicators hamesha sirf cut-point tak ke candles par compute hote hain (future leak nahi), aur toolbar ke saare controls (Play/Pause, Step, Speed, Live/✕) har starting-point method ke baad synced rehte hain.

---

## 13. Drawing Tools — TradingView Auto-Deselect Workflow (Is Update Me)

- **Auto-reset (default):** Koi bhi drawing tool (Trendline, Ray, H/V Line, Rectangle, Channel, Fib, Text, Measure) se drawing complete hote hi tool deactivate hokar **Cursor/Pointer mode** active ho jata hai. Nayi bani hui drawing visible aur selected rehti hai (properties panel khula, drag handles ready) — bina extra click ke turant pan/zoom/move ho sakta hai, duplicate drawing nahi banegi.
- **Stay in Drawing Mode toggle:** Left toolbar ke sabse neeche pencil icon button. ON karne par tool har drawing ke baad active rehta hai (lagatar multiple shapes); OFF (default) par auto-reset hota hai. Toggle ki setting browser me save rehti hai. ON hone par bhi Escape ya dusra tool select karne se mode badal jata hai.
- **Escape / Right-click cancel:** Drawing mode me Escape dabane ya right-click karne se adhoori drawing cancel hokar Cursor active ho jata hai (right-click par browser ka context menu bhi nahi aata). Right-click Bar-picking (replay) ko bhi cancel karta hai.
- **Zoom tool repair:** Pichhle update me parallel edits ki race ki wajah se Zoom tool ke kuch hisse (declaration, mousedown/mousemove branches) file me nahi lage the — is update me poora verify karke jode gaye. Ab Zoom drag-select sahi kaam karta hai aur Zoom mode auto-reset nahi hota (lagatar zoom kar sakte ho, Escape se wapas Cursor).

**Imandari wali baat:** Brush/Arrow/Long-Short Position jaise tools hamari drawing engine me nahi hain, isliye unke buttons nahi hain — jo tools hain un sab par upar wala workflow lagu hai.

---

## 14. Bar Replay "Date..." — Go to Date Modal Fix (Is Update Me)

**Bug ki wajah:** Purane chhote picker par ek document-level click handler tha jo Date... button ke usi click par modal ko turant band kar deta tha (click ko "bahar ka click" samajh leta tha). Isliye Date... dabane par kuch khulta hi nahi tha.

**Ab poora TradingView-style modal hai:**
- **Date... click:** dropdown band hota hai aur screen ke center me dark modal khulta hai — backdrop overlay ke saath, chart canvas ke upar (z-index 500), kabhi peeche nahi chhupta.
- **Header:** "Select date" + upar-right × button.
- **Inputs:** alag **Date** (`YYYY-MM-DD`, calendar picker se choose ya type karo) aur **Time** (`HH:mm`, 24-hour) — browser/chart ke local timezone me.
- **Footer:** Cancel aur neela **Go to** button. Enter dabane par bhi Go to chalta hai.
- **Nearest-bar snap:** Weekend/holiday/market-close ki date daalo to chart uske baad wali pehli available candle par rukta hai (exact minute na ho tab bhi). Modal me live preview dikhta hai: "✓ Nearest available bar: <date/time>".
- **Range validation:** Future ya newest candle se aage ki date par modal band nahi hota — andar hi laal message: "⚠ Date is outside available data range: <shuru date> to <aakhri date>". Loaded range se pehle ki purani date (2015–2026) par message batata hai ki Go to dabane par server se us samay ka data load hoga (na mile to pehla available bar) — ye purani deep-history feature barkarar hai.
- **Valid date par:** modal band, saari future candles hidden (no leak), chart selected bar ko **center** karke rukta hai, Replay ON — Play/Pause/Step turant available.
- **Band hona:** ×, Cancel, backdrop par click, ya Escape — sab se band. Modal ke andar typing/click chart shortcuts trigger nahi karte (event propagation roki gayi hai).
- Saath me chhota fix: `TF_SECONDS` me 45m/3h entries jo pehle race me reh gayi thi, jod di gayi.

**Test:** JS syntax OK; served file disk se match; snap logic simulation pass (gap ke andar ki date → agli available bar); window endpoint (BTC 15m, Jun-2019) 2997 bars sahi.

---

## 15. XAUUSD Broker Feeds — OANDA / FOREXCOM / FXCM (5m, 2010–2026) (Is Update Me)

**Imandari wali headline baat:** Teeno brokers ka *exact* 2010–2026 5-minute archive free/bina-login/public publicly uplabdh **nahi** hai — FXCM ka official Historical Data Downloader FXCM account (free practice account = login + API token) maangta hai, OANDA ka archive API token maangta hai, aur FOREX.com ka koi public candle archive nahi mila. TradingView datafeed se OANDA data milta hai lekin sirf rolling ~5000 bars (2010 tak nahi). Isliye spec ke hisab se gaps ke liye **closest verified free archive** use kiya gaya hai aur har feed par label laga hai — koi fake candles nahi banti, archive me jahan gap hai wahan gap hi dikhega.

**Jo source actually use ho raha hai (teeno feeds ke liye, verified):**
- **Deep history (2010–2026):** HistData.com XAUUSD M1 archive (2009-03 se, bina login). Server saal ka M1 zip fetch karke requested timeframe (5m/15m/1H/4H...) me aggregate karta hai. Sorted, duplicate-free (clean), weekend/holiday gaps natural preserved, koi artificial flat candles nahi. Volume: HistData M1 archive me volume field nahi hota, isliye deep-history candles par volume 0 dikhega.
- **Recent/live candles:** XAUUSD wala hi path (Binance Tether Gold, fallback Yahoo GC=F) — source label chart par saaf dikhta hai.
- **Daily+ purana data:** Yahoo GC=F (source label me saaf likha aata hai).
- Check kiye gaye lekin use nahi kiye: Dukascopy ticks (2003 se free, hourly file verified mili lekin ek window ke liye saikdon requests lagti hain — practical nahi); Kaggle/Hugging Face XAU 5m dataset (2004–2025 maujud hai lekin ek bahut badi JSONL file + broker provenance unknown — Render/browser limits par fit nahi); getdata-finance GitHub sample (sirf recent 2026 data).

**Exact numbers (archive gin kar verify kiye gaye, 2010-01-01 → 2026):**

| Feed | Deep-history source | Pehli 5m candle (UTC) | Aakhri 5m candle (UTC)* | Total 5m candles (2010–2026) |
|---|---|---|---|---|
| `OANDA:XAUUSD` | HistData XAUUSD M1 (verified fallback) | 2010-01-03 23:00 | 2026-11-13 21:55 | 11,89,808 |
| `FOREXCOM:XAUUSD` | HistData XAUUSD M1 (verified fallback) | 2010-01-03 23:00 | 2026-11-13 21:55 | 11,89,808 |
| `FXCM:XAUUSD` | HistData XAUUSD M1 (verified fallback) | 2010-01-03 23:00 | 2026-11-13 21:55 | 11,89,808 |

*Teeno feeds ek hi verified fallback archive share karte hain, isliye numbers identical hain — ye teeno ke alag broker tapes nahi hain. *Aakhri date archive ki publication lag ki wajah se hai: HistData ka Nov-2026 monthly file 13 Nov tak ka hai aur Dec-2026 file abhi published nahi tha (fetch ke samay). Recent chart Binance proxy se live chalta hai.

**Missing/gap ranges (fake fill nahi kiya gaya):**
- **2023 Apr–Jul:** HistData 2023 archive me ye mahine partial hain (normal ~5,700–6,300 5m bars/mahina ki jagah Apr 3,804 / May 4,530 / Jun 4,332 / Jul 4,212). Poore 2023 me 61,794 bars (normal saal ~71,000). In mahinon me chart par gaps dikhenge — data invent nahi kiya gaya.
- Baaki saal (2010–2022, 2024, 2025) lagbhag 70,600–72,000 5m bars/saal, weekend gaps natural.

**Integration:**
- Symbol Search me teeno feeds added (search "XAUUSD" ya "OANDA" type karo, Gold category me bhi milte hain), Watchlist ticker price bhi chalta hai.
- Switching broker symbol chart reload karta hai; Bar Replay ke chaaron options (Bar / Date... / First available date / Random bar) window endpoint se kaam karte hain — 2010 aur 2015 centers par test pass (5m gap exactly 300s, 15m/1H/4H aggregation sahi). Backtest From/To range bhi in feeds par chalta hai (Jan-2010 range test pass).
- Browser freeze nahi hoga: poora 11.9 lakh bars browser me load nahi hota — replay window ek time par ~2,300 5m bars load karta hai, range max 60,000 bars/server chunk me.

**Test summary:** Normal 5m (1000 bars, teeno feeds), window Jun-2015 (2318 bars, teeno), window Jun-2010 (2342 bars), range Jan-2010 (1402 bars), HTF 15m/1H/4H gaps exact (900/3600/14400), daily Jun-2012 (GC=F fallback, label saaf), tickers teeno feeds.

---

## 16. Random Bar — TradingView Blind-Backtest Behaviour (Is Update Me)

- **Timer reset sabse pehle:** "Random bar" dabate hi purana playback timer band (`stopReplayPlay()`) hota hai — naye jump se pehle koi step nahi chalega. Dropdown band hota hai (pehle se tha).
- **Loaded dataset me pick (replay/window chal raha ho):** `pickRandomIdx()` loaded dataset (active symbol + timeframe, jaise OANDA:XAUUSD 5M) me se random index pick karta hai — **pehle 150 candles skip** (spec ke 100–200 buffer range me) aur **aakhri 75 skip** (50–100 range) taaki peeche structure/POI analyze karne ko mile aur aage play karne ko price action bacha rahe. Dobara Random dabane par pick **hamesha current bar se alag** hoti hai (reroll + last-resort guard).
- **Fresh live chart par:** sirf haal ke ~1000 bars loaded hote hain, isliye pehle ki tarah server se random-date window load hoti hai (2015–2026; gold/broker feeds par 2010 se) — us window dataset me center se pehle ~985 aur baad ~1779 bars mile (test: OANDA 5M, Sep-2018), yani buffers spec se bade. Window select karte samay aakhri ~120 bars ka back-buffer bhi rakha gaya hai, aur current bar wali date dobara select ho to center khiska diya jata hai.
- **Blind state:** selected bar ke **baad ki saari candles hidden** — chart aur indicators sirf cut-point tak ke data par chalte hain (enterReplay slice + buildAll purani hi design, hamesha se future-leak-free).
- **Visual fit:** chart aise scroll hota hai ki selected bar **right side** par ho, right me ~35 bars ka khaali whitespace (TradingView jaisa) — `positionChartRightOfBar()`. Play/Pause/Step/Speed/Live controls turant ready.
- **Timeframe switch:** replay ke dauran 5M → 15M → 1H karne par chart **wahi timestamp** par restore hota hai (replayAnchor system, pehle se maujud aur broker feeds par bhi kaam karta hai kyunki window endpoint broker symbols ko support karta hai) — future reveal nahi hota.
- **Chhota dataset edge:** buffers proportionally ghate jate hain — 250 bars par front 50/back 37, 50 bars par 10/7, 5 bars par 1/0 — hamesha valid in-bounds index, middle ke aas-paas pick, crash nahi. Server fail fallback par bhi wahi picker lagta hai.
- **Test:** picker simulation pass (len 1000 → range exactly 150–924, current bar kabhi pick nahi, len 3000 → 150–2924, tiny lens 1–250 in-bounds + avoid respected); OANDA window buffers verify; JS syntax OK; served file disk se match.

---

## 17. Chart Interaction, Scales & Crosshair — TradingView Feel (Is Update Me)

- **Wheel zoom:** Mouse wheel chart par upar/neeche scroll karne se time-axis cursor ke aas-paas zoom in/out hota hai, hovered candle anchored rehti hai (Lightweight Charts handleScale mouseWheel, ab explicitly on). Drawing mode me bhi wheel zoom chalta hai; chart pan sirf Cursor mode me hai taaki drawing clicks conflict na karein.
- **Time axis drag:** Bottom time axis ko click-drag karke candles ki horizontal spacing stretch/compress hoti hai (axisPressedMouseMove).
- **Price axis drag:** Right price axis ko upar/neeche drag karke candles ki height manually scale hoti hai; ye manual scale Auto-Scale ko temporarily band kar deta hai (TV jaisa).
- **Reset — Alt+R / price-axis double-click:** Dono se Auto-Scale wapas ON (Settings checkbox bhi sync) aur view latest ~230 bars par clean reset. Pehle ye shortcuts the hi nahi; ab `KeyR` code se Alt+R (layout-safe) aur right axis zone me double-click detect hota hai.
- **Crosshair:** Dashed horizontal + vertical lines (Normal mode — vertical bar-center par snap, horizontal exact price par). Dono axis labels ab **solid neele (#2962ff) pill badges** me — right axis par cursor ke exact price, bottom axis par hovered candle ki exact date/time.
- **Legend OHLC:** Hovered candle ke O/H/L/C values ab candle direction ke rang me (bullish = teal/green, bearish = red) — pehle sirf % change color tha. Mouse leave par legend ab **latest visible candle** (visible range ke right edge) ki OHLC dikhata hai, aakhri data candle ki nahi — chart peeche scroll karke mouse bahar karo to legend wahi purani visible candle par rukta hai.

**Test:** JS syntax OK; saare markers grep-verified; served file disk se match; health OK. (Wheel/drag feel browser me manually check karna hoga — library ke built-in behaviours explicitly enable kiye gaye hain.)

---

## 18. SMC/ICT Drawing Upgrade — Magnet, Rectangle, Fib, Long/Short + TF Persistence (Is Update Me)

- **Magnet Weak/Strong:** Left toolbar ka magnet button ab Off → Weak → Strong cycle karta hai (setting save rehti hai, button par hover se current mode dikhta hai). **Strong:** har point nearest candle ke time + nearest OHLC (wick/body) par snap. **Weak:** sirf price snap, aur tabhi jab cursor nearest OHLC ke candle-range ke ~18% ke andar ho — warna point bilkul wahan jata hai jahan click kiya. Trendline/Ray/Fib/Rectangle/H-Line sab par lagu (evtTP pipeline).
- **Rectangle (OB/FVG zones):** Properties panel me naya **Fill opacity slider** (0–70%), pehle se maujud color/border-color/border-style controls barkarar, aur **"Box text"** field — text box ke bilkul center me bold me dikhta hai (jaise "1H OB", "FVG", "LIQ").
- **Fib Retracement:** Properties panel se **3 presets** — Default (8 levels), **ICT Core (0, 0.5 Equilibrium, 0.618, 0.786, 1)**, Minimal (0, 0.5, 1) — plus alag-alag **Level labels** aur **Price labels** toggles. 0.5 Equilibrium line thodi bold dikhti hai.
- **Long & Short Position tools (naye):** Toolbar me do naye buttons. Pehla click **Entry**, dusra click **Stop Loss**; TP default **1:2 RR** se auto banta hai (properties panel se RR 1 / 1.5 / 2 / 2.5 / 3). Green profit box + red loss box par live labels: TP/SL prices, points distance, **R:R ratio** — aur **Risk ($)** set karo to **lot size** bhi dikhta hai (gold par 100 oz/lot ke hisab se, dusre symbols par approx label ke saath). TP box par click karke select/move bhi hota hai.
- **TF persistence (asli bug-fix):** Pehle drawings `symbol_TF` key par save hoti thi — 1H par bana OB 15M par gayab ho jata tha. Ab storage sirf **symbol** par hai, aur har point exact **timestamp + price** me stored hai (pixel/index kabhi nahi). Purani per-TF drawings automatically merge/migrate ho jati hain. TF badalne par agar exact bar-time us TF me na ho (jaise 15M point 1H par ho) to coordinate ke liye nearest candle use hota hai lekin **stored point kabhi nahi badalta** — drawing hamesha exact price/time par anchored. Replay me future-anchored points waise hi hidden rehte hain (no leak).

**Test:** JS syntax OK (beech me ek stray line pakdi aur hatayi, final check pass); posLevels math pass (long 2400/2380 RR2 → TP 2440; short RR2 → TP 2360; risk-0 guard); magnet simulation pass (strong snap time+OHLC, weak sirf paas ho to price-snap, off = free); served file disk se match.

---

## 19. Keyboard Shortcuts, Sessions Highlights & Timezone Selector (Is Update Me)

**Keyboard shortcuts (input/modal focused hone par auto-disabled):**
- `Space` — Replay Play/Pause toggle.
- `→` (Right Arrow) — Replay me 1 candle step forward (playback pehle ruk jata hai); `Shift+→` — chal raha ho to pause, ruka ho to 1 step.
- `Escape` — drawing cancel + Cursor reset, saare modals/menus/dropdowns band (search, indicators panel, timezone menu samait).
- `Delete`/`Backspace` — selected drawing delete; `Ctrl+Z` / `Cmd+Z` undo; `Ctrl+Y` / `Cmd+Shift+Z` redo; `Alt+R` — Auto-Scale reset (pichhle update se).
- Modal khula ho to bhi shortcuts band rehte hain (typing guard ke saath).

**Sessions toggle (top toolbar):** "Sessions" button ON karne par chart background par low-opacity UTC bands — **Asia 00:00–05:00** (neela), **London 07:00–10:00** (teal), **New York 12:00–15:00** (orange) — har band par chhota sa label upar. Daily+ timeframes par bands nahi bante (matlab nahi). **Bar Replay me future session boxes nahi dikhte** kyunki bands sirf loaded (sliced) candles par bante hain.

**Timezone selector (chart bottom-right):** Dark pill button live clock ke saath (jaise `🌐 UTC 14:32 ▾`) — click karne par menu: **UTC** (default), **IST (UTC+5:30)**, **New York (EST/EDT)**, **London (GMT/BST)**; DST Intl timezone database se automatically handle hota hai. Badalne par turant update hote hain: bottom time-axis labels, crosshair ka time label, replay neeli line ka tag, legend/replay date strings, aur **Replay "Date..." picker** (uska default + parse bhi selected timezone ki wall-time me hota hai). Candle timestamps (UTC) aur drawings bilkul nahi badalte — sirf display badalta hai. Choice browser me save rehti hai; footer clock bhi selected timezone dikhata hai.

**Saath me ek safai:** file ke end par pehle se maujud ek duplicated tail fragment (doosra `</html>` ke baad) hataya gaya — koi behavior change nahi, file ab saaf single-end hai.

**Test:** JS syntax OK; served file disk se match; TZ conversion simulation pass — IST +5:30, New York EST (17:00Z) vs EDT (16:00Z), London GMT (12:00Z) vs BST (11:00Z), picker roundtrip (13:15Z ↔ 09:15 NY) sahi.

---

## 20. UI Clean-up — Top-Bar Overlap, Unified Theme, Broker Labels, Footer, Watermark/Axis (2026-12-28)

User ke 6 UI/layout bugs fix kiye gaye:

1. **Top-bar overlap fix:** Symbol search ke right me jo duplicate price (`hdrPrice`/`hdrChange`)
   overlap ho raha tha, woh hata diya gaya — chart ke legend me OHLC pehle se dikhta hai.
   Top bar me ab sirf symbol naam + exchange bacha hai, aur flex gap badha diya gaya hai.
   `updateHeader()` ab sirf internal price tracking karta hai (alerts/paper ke liye), DOM par price nahi likhta.
2. **Theme unify (ek poori theme):** `body.light` me jo kaali strips force hoti thi
   (left drawing toolbar, bottom statusbar) woh hata di gayi. Right rail ab `var(--panel2)` use karti hai.
   Ab **Dark mode = poori UI dark** (`#131722` bg, `#1e222d` panels) aur **Light mode = poori UI light**
   (`#ffffff` panels, `#e0e3eb` borders) — top bar, chart, left toolbar, right rail, bottom bar sab ek saath badalte hain.
   Light mode me replay bar, Date modal aur timezone menu bhi light surface par aate hain.
3. **Exchange labels sahi kiye:** Hardcoded `BINANCE` / `Tether` labels hata diye gaye hain.
   Legend aur top bar me ab selected broker feed ka asli naam dikhta hai —
   `OANDA`, `FOREX.com`, `FXCM` (server `/api/klines` ke `exchange` field se dynamic).
   Crypto symbols (BTCUSDT aadi) par Binance naam sahi hi rehta hai kyunki data asal me Binance se aata hai.
4. **Page bottom par raw JS leak fix:** HTML parser audit se verify kiya — ab page ke bahar (script tag ke
   bahar) koi JS code text ke roop me render nahi hota; ek hi `</html>`, script tags balance me hain.
   (Screenshot wala leak deployed purani copy par tha; naya upload isko khatm kar dega.)
5. **Timeframe buttons sirf Top Bar me:** Bottom bar se duplicate timeframe group (1m…1M) hata diya gaya.
   Timeframes ab sirf top bar me hain (Symbol Search aur Candle Style dropdown ke beech),
   aur bottom bar me **sirf date-range presets** bache hain: 1D, 5D, 1M, 3M, 6M, YTD, 1Y, 5Y, All.
6. **Watermark + axis labels saaf:** Watermark bahut halka kar diya gaya (opacity ~0.055) —
   chart ke upar naam halka sa dikhta hai, candles par asar nahi.
   Volume series ka last-price axis label band kar diya gaya (`lastValueVisible:false`),
   taaki neeche right axis par `60.89` jaisa red label price ticks se overlap na ho.
   Volume bars apne alag bottom pane me hi rehti hain.

**Verification:** `node --check` OK; HTML-parser leak audit = NONE; `</html>` count = 1;
footer me `data-tf` buttons = 0, top bar `#tfTop` maujood, `#rangeBtns` footer me maujood;
API checks — OANDA: exchange `OANDA`, FOREXCOM: `FOREX.com`, FXCM: `FXCM`, BTCUSDT: `Binance`/`BINANCE`;
disk==served md5 `b5c750812b991c0cef48d195c6473158`; `/health` OK. Server sirf exchange display naam
badla gaya hai, data routing (HistData fallback) waisi ki waisi hai — 2015 window par bhi
exchange `FOREX.com` hi dikhta hai.

---

## 21. Left Drawing Toolbar Rebuild — TradingView Flyout Groups + New Tools (2026-12-28)

Poori left drawing toolbar TradingView style me rebuild ki gayi: grouped buttons + flyout sub-menus.
Har group ka main icon last-used tool dikhata hai; hover (~350ms) ya chhote ▸ arrow par flyout khulta hai,
selected tool par neela highlight + ✓ checkmark aata hai. Toolbar 48px compact hai, groups ke beech dividers,
har button par tooltip. Last-used tool per group yaad rehta hai (localStorage).

### Groups (top → bottom)

1. **Cursor** — Crosshair (default), **Dot** (lines band, canvas dot), **Arrow** (lines band, system arrow),
   **Eraser** (jis drawing par click/drag karo woh delete; Ctrl+Z se wapas).
2. **Trend Lines flyout** — Trend Line, Ray, **Info Line** (line ke beech me price diff + % + angle label),
   **Extended Line** (dono taraf extend), Horizontal Line, **Horizontal Ray** (point se right tak),
   Vertical Line, Parallel Channel.
3. **Fibonacci & Gann flyout** — Fib Retracement (pehle wale presets/label toggles waise hi),
   **Trend-Based Fib Extension** (0.618 / 1 / 1.272 / 1.618 / 2.618 levels aage project),
   **Pitchfork** (3 click — median line + 2 parallel lines).
4. **Patterns flyout** — **XABCD / Harmonic** (5 click, X-A-B-C-D point labels),
   **Head & Shoulders** (6 click, LS / Head / RS labels + dashed neckline),
   **Elliott Impulse Wave** (5 click, circled 1-2-3-4-5 badges).
5. **Prediction & Measurement flyout** — Long Position, Short Position (Entry/SL/TP boxes, live R:R,
   points, risk-$ se lot size — pehle jaisa), **Price Range** (2 click — price diff + % box),
   **Date Range** (2 click — bars count + time duration box).
6. **Brushes & Shapes flyout** — **Brush** (freehand drag), **Highlighter** (moti translucent stroke),
   Rectangle (fill opacity + centered text — "1H OB/FVG/LIQ"), **Circle**, **Triangle** (3 click),
   **Path** (polyline clicks; double-click / Enter / right-click par finish, Escape = cancel).
7. **Text & Annotation flyout** — Text, **Anchored Note** (pin + note box), **Callout** (leader line ke saath text box),
   **Price Label** (right axis par pill label us price par).
8. **Icons / Stickers flyout** — 12 emoji markers (⭐ 🔥 📈 📉 ⬆️ ⬇️ 🚩 💎 ⚡ 🎯 ✅ ❌) — choose karke chart par click lagao.
9. **Measure (ruler)** — click-drag par price diff / % / bars / time label; **temporary hai** — agle chart click par
   gayab ho jata hai (TradingView jaisa), drawing save nahi hoti. (Purani saved measure drawings pehle ki tarah dikhti hain.)
10. **Zoom (magnifier)** — drag box = zoom in; Alt+R ya price-axis double-click = zoom out (pehle jaisa).
11. **Magnet** — Off / Weak / Strong cycle; ON par points nearest candle ke OHLC par snap (pehle jaisa).
12. **Stay in Drawing Mode (pencil+lock)** — OFF (default): har drawing ke baad auto-Cursor. ON: tool active rehta hai,
    lagatar multiple drawings (pehle jaisa).
13. **Lock All Drawings (padlock)** — global lock: existing drawings drag/resize/edit nahi hongi.
14. **Hide All Drawings (eye)** — ek click me saari drawings chhupao/dikhao (clean price action ke liye).
15. **Remove Objects (trash + flyout)** — "Remove drawings" / "Remove indicators" / "Remove drawings + indicators"
    (indicators wala saare indicator series + ICT/Sessions overlay bhi hata deta hai).

### Technical rules

- Har drawing **exact timestamp + price** me store hoti hai (multi-point tools `pts` array me) — 1H par banaya
  OB/pattern 15M/5M par bhi wahi anchored dikhta hai. Off-timeframe points nearest candle ke coordinate par render
  hote hain; stored point kabhi mutate nahi hota. Replay me future-anchored drawings leak nahi hoti.
- Properties panel: fill opacity + text ab Rectangle ke saath **Circle/Triangle** par bhi; text field
  **Text/Note/Callout** par bhi live edit hota hai. Color/style/width sab types par kaam karta hai.
- Undo/Redo (Ctrl+Z / Ctrl+Y), Ctrl+C/V copy-paste, Delete key, Objects tree (eye/delete per drawing),
  Escape = cancel + Cursor — saare naye types ke saath kaam karte hain. Sirf symbol-wise localStorage me save
  hota hai, TF key alag nahi (purana persistence model hi hai).

### Verification

- Playwright headless-browser test (25 checks): flyout items 32, group icons injected, arrow-click flyout open,
  flyout se Ray select + checkmark, 2-click Ray creation, mode auto-reset to Cursor, Dot/Arrow/Cross cursor classes,
  Brush freehand drag creation, Path clicks + double-click finish, 🔥 sticker placement, Measure temporary +
  auto-dismiss + **no save**, Pitchfork 3-click, XABCD 5-click, **16 naye types ka render test bina kisi error ke**
  (infoline/extline/hray/fibext/hs/elliott/pricerange/daterange/circle/triangle/highlighter/note/callout/pricelabel/icon),
  localStorage persistence, trash flyout, **zero JS page errors** — sab PASS.
  (Ek check — eraser click test me chart autoscale drift ke karan click line se thoda hat gaya tha;
  alag se exact midpoint pixels par verify kiya: hitDrawing ne ray pakda aur eraser ne delete kiya ✓.)
- Static: `node --check` OK; HTML-parser leak audit = NONE; `</html>` count 1; har naye function ki single
  definition check; disk==served md5 `35ec19f2f3cb204129dd01a16266a78b`.
- Is round me server.py me koi change nahi — sirf `static/index.html` badla hai.

---

## 22. Symbol Search Modal — Centered Popup, All Symbols Upfront, Broker Tabs (2026-12-28)

Top-left search ab chhota dropdown nahi hai — TradingView-style **centered Symbol Search modal** hai.

- **Trigger:** top-bar search box par click/focus, ya chart focused ho to **Ctrl+K** / **"/"** shortcut.
  Modal screen ke center me dim backdrop ke saath khulta hai (z-index 500), search input auto-focus hota hai,
  placeholder: `Search symbol or broker...`.
- **Header/Footer:** "Symbol Search" title + × close button; neeche hints — ↑↓ Navigate · Enter Open · Esc Close · Ctrl+K.
- **Empty search = full list:** modal khulte hi UNIVERSE ke **saare 49 symbols** scrollable list me instantly
  dikhte hain (blank bilkul nahi) — list app ke configured datasets se dynamically banti hai.
- **Filter tabs (dynamic):** `All | OANDA | FOREX.com | FXCM` — tabs UNIVERSE me maujood broker feeds (colon wale
  symbols) se apne aap generate hote hain; koi broker feed add ho to tab bhi aa jayega.
- **Har row:** Symbol (bold) · Description (muted gray) · Range chip — gold broker feeds par `5M · 2010–2026`,
  crypto par `1m–1M · Live`, forex par `5M–1D · 2016–2026`, indices/stocks par Yahoo tags — aur **broker badge**
  right-aligned, color-coded (OANDA neela, FOREX.com teal, FXCM orange).
- **Live filtering:** typing par turant filter, case-insensitive — symbol, description aur broker name teeno par
  match hota hai (`oanda`, `fxcm`, `gold`, `xau` sab chalte hain; multiple words bhi).
- **Selection:** row click, ya ↑/↓ (wrap-around navigation) + Enter. Chart turant load hota hai aur top-bar search
  box, symbol naam/exchange, OHLC legend aur background watermark — sab chosen feed se sync ho jate hain
  (loadSymbol ka existing sync path reuse hota hai, koi hardcoded naam nahi). Modal band ho jata hai.
- **No match:** "No symbols found matching your search" message dikhta hai, uske neeche purani feature wala
  "Open 'query' as custom symbol" row bhi rehta hai (koi bhi Yahoo ticker seedha khol sakte ho).
- **Close:** × button, backdrop par click, ya Escape — teeno tareeke kaam karte hain.
  Modal input `stopPropagation` karta hai, isliye modal ke andar typing (jaise "5" dabana) chart ke shortcuts /
  timeframe keys kabhi trigger nahi karti.
- Broker gold entries ki description ab "Gold Spot / U.S. Dollar" hai, isliye topbar/legend me sahi label dikhta
  hai — jaise `FOREX.com · Gold Spot / U.S. Dollar` (badge broker ka, naam description ka).

### Verification

- Playwright headless-browser test (27 checks): modal open on click, input auto-focus, empty→49 rows,
  tabs exactly [All, OANDA, FOREX.com, FXCM], filter 'oanda'→1 row, 'gold'→8 rows, row me description +
  `5M · 2010–2026` chip + OANDA badge, no-match message, FOREX.com tab→sirf FOREXCOM:XAUUSD + badge "FOREX.com",
  All tab restore, ↑↓ wrap nav + Enter → ETHUSDT load + top input/watermark sync, modal me "5" typing se
  timeframe unchanged, Escape close, Ctrl+K open, backdrop-click close, row-click → FOREXCOM:XAUUSD load,
  "/" shortcut open — **sab PASS**. (3 checks pehle test-timing race ki wajah se fail hue the — fetch complete
  hone se pehle legend padh liya gaya tha; sahi wait ke saath alag se re-verify kiya: symExch =
  "FOREX.com · Gold Spot / U.S. Dollar", legend/watermark/top-input = FOREXCOM:XAUUSD, 1000 candles loaded,
  zero JS page errors.)
- Screenshot se visual confirm: centered modal, dim backdrop, tabs, range chips, color-coded badges — sab sahi.
- Static: `node --check` OK; HTML-parser leak audit = NONE; `</html>` count 1; purane dropdown references
  (sDrop/srList/searchCat) zero; disk==served md5 `bf8926ea4ebc7073fcd2c77cdb20fdcb`.
- Is round me bhi sirf `static/index.html` badla hai — `server.py` same hai.

---

## 23. Floating Drawing Toolbar — Draggable Panel on Selection + Settings Modal (2026-12-28)

Kisi bhi drawing (trendline, rectangle/OB/FVG, fib, text, long/short, patterns, brush — sab) ko select karte hi
chart ke upar ek compact **floating toolbar** aa jata hai. Purana right-side fixed properties panel ab iska
**Settings modal** hai.

- **Positioning:** Default chart ke top-center par dikhta hai. **⋮⋮ grip** pakad kar kahin bhi drag karo —
  position yaad rehti hai (`tv_floatpos`), chart resize par andar clamp ho jata hai. Empty chart par click ya
  **Escape** → toolbar hide + object deselect.
- **Color controls:** 8 quick swatches (selected rang par ring highlight) + **LINE** color picker (custom rang).
  Zone types (Rectangle / Circle / Triangle / Channel / Fib / Price Range / Date Range) par alag **FILL** color
  picker + **opacity slider** (0–70%) bhi aata hai — fills ab `fillColor` + `fillOpacity` dono respect karti hain
  (pehle fills sirf line color ka fixed alpha use karti thi).
- **Line Width & Style:** dropdowns — **1px / 2px / 3px / 4px** aur **Solid / Dashed / Dotted**.
  Har change turant chart par live dikhta hai aur localStorage me save ho jata hai.
- **Settings button (sliders icon):** quick settings modal khulta hai — purana properties panel hi hai, ab modal
  form me: andar ka **text edit** ("1H OB", "FVG" …), fill opacity, **Fib preset + level/price label toggles**,
  Long/Short ka R:R + risk $, color/style/width, Duplicate/Delete. Neeche **Done** button hai; × ya backdrop se
  bhi band hota hai — aur modal band karne par **selection bacha rehta hai** (sirf settings band hoti hai).
- **Per-drawing Lock (padlock):** sirf USI ek drawing ko lock karta hai (`locked` flag) — locked drawing select
  to hoti hai (floatbar dikhta hai, unlock wahin se hota hai) par drag ya handle-drag bilkul nahi hota.
  Left toolbar wale global lock se alag hai.
- **Duplicate (copy icon):** drawing ki thodi offset clone banti hai aur nayi copy turant selected aa jati hai —
  wahi se drag karke jahan chahiye le jao (copy unlocked aati hai).
- **Delete (trash):** turant delete; Ctrl+Z se wapas aata hai (pehle jaisa undo stack).
- **Persistence:** har change exact timestamp+price wali drawing par hi lagta hai aur save hota hai — timeframe
  switch (15m → 1H → 5M) par bhi colors/width/style/text bilkul waise ke waise rehte hain.

### Verification

- Playwright headless-browser test **33/33 PASS**: floatbar hidden initially → trendline banate hi open +
  top-center position verified, 8 swatches, fill controls sirf zone types par, width 3 apply+save, dashed style,
  red swatch + custom `#00c853` color, rect par orange fill + 40% opacity, settings modal open + "1H OB" text +
  Done (selection bacha), fib ICT preset + panel-× (modal band, selection bacha), lock ON → drag attempt par
  points bilkul unchanged, unlock, duplicate (offset + reselect), grip drag (225px move) + position persisted,
  15m→1h switch par drawing JSON identical (timestamps/colors/width/style sab same), re-select par width sync,
  Escape → deselect+hide, trash delete+hide. **Zero JS page errors.**
- Screenshots se visual confirm: floatbar (grip, swatches, LINE/FILL, 3px Dashed, icons), settings modal
  (opacity floatbar se synced 40%), chart par applied styles (green dashed trendline, orange "1H OB" rect).
- Static: `node --check` OK; HTML-parser leak audit = NONE; `</html>` count 1; har naye function/id ki
  single-definition check; disk==served md5 `315276f69c7facd8af13d6dbdc80d0a8`.
- Is round me bhi sirf `static/index.html` badla hai — `server.py` same hai.

---

## 24. Chart Right-Click Context Menu — Price-Aware + Object-Aware (2026-12-28)

Chart canvas par right-click karne se ab TradingView-style sleek context menu khulta hai (browser ka default
menu band). Menu cursor ki position par khulta hai aur screen edges ke paas **upar/left flip** ho jata hai —
kabhi overflow nahi hota (viewport 1400×900 par dono directions verified).

- **Reset chart view** (right side `Alt+R` hint) — purana resetChartView, clean zoom/auto-scale reset.
- **Copy price** — right-click wali jagah ki exact price (jaise `48,742.76`) clipboard me copy + toast
  confirmation ("Price copy ho gaya"). Secure-context clipboard API, fallback ke saath.
- **Add horizontal line** (price hint ke saath) — usi price par turant horizontal line drawing banti hai,
  selected ho jati hai (floatbar aa jata hai), save hoti hai.
- **Add alert** (price hint ke saath) — alert modal usi price se pre-filled khulta hai; condition (above/below)
  last close ke hisab se auto-set hoti hai.
- *(Divider)* **Lock all drawings / Unlock all drawings** — label current global lock state ke hisab se badalta
  hai; left toolbar wale lock button se hi sync hota hai (ek hi state).
- **Remove drawings** — saari drawings delete (snapshot + undo support: Ctrl+Z se wapas).
- *(Divider)* **Settings...** — Chart Settings modal (theme, candle colors, scales aadi) khulta hai.

### Object-aware section

Agar right-click seedha kisi drawn object (trendline/rect/fib/text/…) par pada ho to menu ke sabse upar
us object ke quick actions aate hain — **Clone**, **Lock/Unlock** (us ek drawing ka per-drawing lock),
**Delete** (red) — har item ke right me object ka type naam (jaise "Trendline") hint me dikhta hai.
Object select bhi ho jata hai (floatbar dikhta hai) taaki actions ke baad editing continue kar sako.

### Close behavior

Left-click outside, Escape, item select, chart scroll (wheel), ya window resize — menu band ho jata hai.
Drawing modes me right-click ka purana behavior waise ka waise hai: adhoori drawing cancel (+ Cursor),
Path mode me right-click = path finish. Bar Replay picker me right-click = pick cancel.

### Verification

- Playwright headless-browser test **31/31 PASS**: menu open on right-click, core items + numeric price hints,
  empty area par koi object section nahi, Add-line → hline created + selected + menu closed, Copy price →
  clipboard me asli price (read-back verified) + toast, Add alert → modal prefilled clicked price se,
  corner flip (bottom-right se menu viewport ke andar, upar flip), wheel-close, object menu Clone/Lock/Delete
  + "Trendline" hints, context Lock → drawing locked, dobara right-click → "Unlock", context Delete → object
  gone, Lock all → `drawLock` true + toolbar button active, menu label "Unlock all" me badla, Settings... →
  settingsModal open, Reset chart view → latest bars par wapas, left-click outside close, Remove drawings →
  sab clear + Ctrl+Z undo restore, drawing-mode right-click regression (cancel, menu nahi khulta).
  Alag se horizontal flip bhi verified (watchlist hide karke right-edge click: menu left flip, viewport ke andar).
  **Zero JS page errors.** Screenshot se visual confirm (object menu + floatbar + applied hline).
- Static: `node --check` OK; HTML-parser leak audit = NONE; `</html>` count 1; disk==served md5
  `47429baca9580a379adb8e9d41ee2a96`.
- Is round me bhi sirf `static/index.html` badla hai — `server.py` same hai.

---

## 25. Chart Settings Modal — 3 Tabs, Live Preview, Cancel/Revert, localStorage (2026-12-28)

Purane simple settings modal ko TradingView-style **Chart Settings** modal se replace kiya gaya hai — top-right
toolbar ke **⚙ gear button** se khulta hai (right-click context menu ka "Settings..." aur Layouts 💾 button bhi
yahi modal kholte hain). Modal hamesha dark-themed (app light theme me ho tab bhi), centered, left sidebar me
3 tabs: **Symbol**, **Canvas**, **Scales & Lines**. Footer: **Reset to Defaults** (left, red), **Cancel**, **OK**.

- **Live preview + Cancel revert:** Modal khulne par current settings ka snapshot liya jata hai. Koi bhi change
  chart par turant preview hota hai (candles, background, grid, watermark, countdown, price line sab live) —
  lekin `localStorage` me kuch save nahi hota. **OK** dabane par hi saari settings `tv_settings.cs` me save hoti
  hain. **Cancel** (ya ✕, ya backdrop click, ya Escape) dabane par snapshot restore ho jata hai aur chart purane
  look par wapas — candle colors tak rebuild hokar.
- **Reset to Defaults:** Draft ko factory defaults par reset karke preview dikhata hai (TV green/red candles,
  grid on theme colors, watermark on, countdown on, price line on, scale normal). OK dabane par save hota hai,
  Cancel dabane par purani custom settings bachi rehti hain.

### Symbol tab

- Candle colors preset dropdown (purane presets rakhe hain: TV/Blue/Purple/Teal + nayi **Custom** entry —
  koi bhi manual color badlo to preset auto "Custom" ho jata hai).
- **Bullish Candle:** Body, Border, Wick — teeno ke alag color pickers (hex value bhi dikhta hai).
- **Bearish Candle:** Body, Border, Wick — alag pickers.
- Apply: candlestick series ke `upColor/downColor`, `borderUpColor/borderDownColor` (+ borderVisible on),
  `wickUpColor/wickDownColor` live update hote hain. Hollow candles me bullish body halki transparent rehti hai
  (hollow definition), border/wick picker colors hi use hote hain. Volume bars bhi naye body colors le lete hain.

### Canvas tab

- **Background:** Theme Dark/Light segmented (purana wala, background/grid colors theme ke hisab se set hote
  hain) + **Solid / Gradient** style toggle. Solid me ek color picker; Gradient me dusra "bottom color" picker
  bhi aata hai aur chartWrap par `linear-gradient` lagta hai (chart canvas transparent, upar se gradient dikhta hai).
- **Grid Lines:** Vertical aur Horizontal ke **alag-alag toggles**, alag color pickers aur alag opacity sliders
  (0–100%) — Lightweight Charts grid options me `visible` + rgba color ke saath apply hote hain.
- **Watermark:** Symbol naam wale background watermark (`OANDA:XAUUSD` jaisa text) ka ON/OFF toggle + opacity
  slider (0–100%, default 10% ≈ purani halki look).
- **Layouts** section (purana layout save/load/delete Canvas tab ke neeche rakha hai taaki functionality lose na ho).

### Scales & Lines tab

- **Countdown to bar close:** Legend me live price ke paas dikhne wala ⏳ countdown — OFF karne par span hide +
  text clear ho jata hai.
- **High / Low price labels:** ON karne par visible candles ke sabse unche (H) aur sabse neeche (L) point par
  chhote pill labels ("H 49,612.40" / "L 48,913.81") bantay hain — bullish wick / bearish wick colors me, dot ke
  saath. Pan/zoom par bhi sahi rehte hain (har redraw par visible range se recalculate).
- **Price line:** Current price par horizontal line (series priceLineVisible) ka alag toggle — "Last price label"
  (axis badge) isse independent hai. Saath me purane Price scale mode (Normal/Log/%) aur Auto scale bhi yahan hain.

### Persistence

Saari nayi settings `settings.cs` object me rehti hain jo pehle se istemal hone wale `tv_settings` localStorage
key me hi save hoti hai — page refresh/reopen ke baad bhi wahi look aati hai (candles, background, grid, watermark,
countdown, high/low, price line sab). Purane users (jin ke paas `cs` nahi hai) ke liye defaults current
theme/preset se derive hote hain, isliye unka chart bilkul nahi badalta.

### Verification

- Playwright headless-browser test **42/42 PASS**: gear se modal open, 3 tabs exact naam, footer buttons,
  Symbol tab default active, 6 candle pickers; live preview bullish body `#00ff00` aur bearish wick `#ff00ff`
  alag-alag series options me dikha; Canvas me background `#203040` live apply (chart.options), vertical grid OFF
  live (`visible: false`), horizontal opacity 40%, watermark hide + opacity 0.5 live, gradient mode me chartWrap
  par `linear-gradient(rgb(32,48,64),…)` aur solid par wapas clear; Scales me countdown hide+clear, highLow draft
  flag, priceLine OFF live (`priceLineVisible: false`); **Cancel** → saare colors/bg/grid/watermark/priceLine
  purane par revert + localStorage untouched; **OK** → `tv_settings.cs` me save, page **reload** ke baad bhi
  candle color/bg/watermark/priceLine/countdown/highLow sab persisted, modal reopen par picker values saved
  wali; **Reset to Defaults** preview `#26a69a` + watermark on, Reset+Cancel par custom bacha, Reset+OK par
  defaults save; **Escape** aur **backdrop click** dono Cancel ki tarah revert; context-menu Settings se bhi
  naya modal khulta hai. **Zero JS page errors.** Screenshots (`cs_symbol.png`, `cs_canvas.png`) se visual confirm.
- Static: `node --check` OK; HTML-parser leak audit = NONE; `</html>` count 1; koi duplicate id nahi
  (presetSel/thDark/layoutSel sab single); disk==served md5 `de09a322459ee64e7369d44337f02bc1`.
- Is round me bhi sirf `static/index.html` badla hai — `server.py` same hai.

---

## 26. Auto-Save Persistence + Undo/Redo History — Full Coverage (2026-12-28)

### Auto-save (zero lost work)

Har drawing mutation par turant `localStorage` me `tv_drawings_<symbol>` key par save hoti hai — **exact
`{time, price}` timestamps ke saath**, isliye timeframe switch, symbol switch, page refresh, ya browser band
karke reopen — drawings hamesha exact jagah par wapas aati hain. Key symbol-wise hai, isliye broker feeds ki
drawings alag-alag rehti hain: `tv_drawings_OANDA:XAUUSD`, `tv_drawings_FOREXCOM:XAUUSD`,
`tv_drawings_FXCM:XAUUSD` (verified — ek feed ki drawing dusri feed par kabhi nahi dikhti).

Saath me yeh preferences bhi auto-save/restore hote hain (sab pehle se is round me re-verified):

- **Active symbol/feed** (`tv_symbol`) + **timeframe** (`tv_tf`)
- **Chart settings** (`tv_settings`, Section 25 wali poori `cs` — candle colors, background/gredient, grid, watermark, countdown, high/low, price line)
- **Timezone** (`tv_tz`)
- **Magnet mode** (`tv_magnet` — Off/Weak/Strong, button state bhi restore hota hai)
- **Stay-in-Drawing-Mode** (`tv_staydraw`, toggle ka active state bhi restore)

### Undo / Redo history stack

- Top toolbar me compact **↩ Undo** aur **↪ Redo** buttons (ab sahi glyphs ke saath). Stack khaali ho to button
  **`disabled` + dimmed (35% opacity)** ho jata hai — naya `syncUndoBtns()` snapshot/undo/redo/load ke baad har
  jagah sync karta hai. History cap 80 steps (memory-safe), naya action redo stack clear karta hai.
- **Shortcuts:** `Ctrl+Z` / `Cmd+Z` = Undo, `Ctrl+Y` / `Cmd+Shift+Z` = Redo. **Typing guard:** jab focus kisi
  input/textarea/select me ho to shortcuts bilkul trigger nahi hote (browser ka apna text-undo chalta hai) —
  search bar, watchlist input, settings inputs sab safe hain.
- **Tracked actions (poora coverage):** drawing add karna (trendline/rect/fib/position/text/icon/brush/path…),
  move/resize drag, delete (Delete key, trash, eraser, context-menu), remove-all drawings, clone/paste,
  **style edits** — color (swatches + custom picker), width, line style, fill color/opacity, **text edit**
  ("1H OB"), **Fib presets/levels/labels**, **Long-Short R:R + risk**, per-drawing lock toggle. Live inputs
  (color picker drag, opacity slider, text typing) par ek hi "gesture" = ek hi undo step banta hai
  (`liveSnap()` pehle input par snapshot, `change` par gesture close) — picker ghumane se 50 steps nahi bante.
- Undo/redo ke baad selection clear ho jati hai (safe state) aur drawings auto-save ho jati hain, toasts
  ("Undo ho gaya" / "Redo ho gaya") dikhte hain.

### Verification

- Playwright headless-browser test **52/52 PASS**: glyphs + initially disabled/dimmed; trendline add → undo
  enabled; Ctrl+Z/Ctrl+Y exact points ke saath; Cmd+Shift+Z redo aur Cmd+Z undo (Mac shortcuts dispatched);
  drag-move undo/redo exact points; FloatBar swatch color, width 4, settings-modal text "1H OB" — teeno edits
  undo/redo se revert/reapply; Delete + undo restore; **typing guard** — watchlist input me type karke Ctrl+Z
  dabane par history/drawings bilkul untouched; broker persistence — OANDA:XAUUSD par rect banaya, auto-save
  key `tv_drawings_OANDA:XAUUSD` me exact ts/price verify, TF 1h save + drawing TF-switch par exact, Magnet
  Weak, Stay ON, Timezone IST, candle color `#123456` — **page reload** ke baad symbol/TF-1h active/rect exact
  points/magnet/stay/IST/candle color sab restored, undo stack fresh (button disabled); toolbar button clicks
  se undo/redo; FOREXCOM:XAUUSD par alag (khaali) drawings aur wapas OANDA par rect intact. **Zero JS page errors.**
  Screenshot se visual confirm (reload ke baad OANDA 1H chart par rect + trendline, IST clock).
- Static: `node --check` OK; HTML-parser leak audit = NONE; `</html>` count 1; `snapshot()` call sites 30;
  disk==served md5 `1de3628705b2a44d6bf030aed8fd2bc5`.
- Is round me bhi sirf `static/index.html` badla hai — `server.py` same hai.

---

## 27. Fullscreen Mode + Quick Screenshot (Download / Copy) (2026-12-28)

Far top-right corner ke dono icons upgrade kiye gaye hain — camera (📷) aur fullscreen (⛶ expand) ab
TradingView behavior ke saath kaam karte hain.

### Fullscreen mode

- ⛶ expand icon par click → browser Fullscreen API se **#workspace** (chart + left drawing toolbar) poori
  screen par khulta hai — top bar aur saari distractions gayab, chart 100% screen bhar leta hai. Drawing
  toolbar fullscreen me bhi available rehta hai taaki analysis rukey nahi.
- Icon active hote hi **collapse icon** me swap ho jata hai (+ active highlight, title "Exit fullscreen (Esc)").
- `fullscreenchange` par icon auto-sync hota hai — **Escape** dabane par browser natively exit karta hai aur
  icon expand par wapas aa jata hai; dobara ⛶ click se re-enter hota hai.
- Resize smooth hai: chart ke ResizeObserver + `fitChart()` + redraw enter/exit dono par chalta hai, drawings
  overlay bhi sahi resize hota hai (koi stretch/blur nahi).

### Quick screenshot (camera 📷 dropdown)

- Camera icon par click → chhota dark dropdown khulta hai (button ke neeche, screen-edge safe positioning):
  **Download image** aur **Copy image to clipboard**. Bahar click, Escape, ya dubara camera click se band.
- Capture **composite canvas** hai — sirf chart nahi: candles + price/time axes + grid (chart canvas), upar
  saari **drawings overlay** (trendlines, OB/FVG boxes, Fib, Long/Short R:R, ICT/SMC, sessions, High/Low labels),
  background (solid color ya gradient — jo settings me set hai), aur **symbol watermark** (opacity settings ke
  hisab se). Resolution chart ke native pixels jitni hi crisp rehti hai (DPR-aware).
- **Download:** PNG file naam format `OANDA_XAUUSD_5M_2026-12-29.png` — symbol ke special characters `_` me
  badle jate hain, TF uppercase, aaj ki date local format me. Toast: **"Screenshot saved"**.
- **Copy:** PNG seedha clipboard me (`ClipboardItem`) — trading journal/Discord/thumbnail editor me paste ho
  jata hai. Toast: **"Image copied"**. Clipboard permission/format fail ho to friendly error toast aata hai jo
  Download option suggest karta hai.

### Verification

- Playwright headless-browser test **29/29 PASS**: setup OANDA:XAUUSD 5M + rect drawing; camera dropdown open,
  items exact text ("Download image", "Copy image to clipboard"), outside-click close, toggle close, Escape
  close; composite canvas dimensions chart `takeScreenshot()` ke barabar (1308×816); filename
  `OANDA_XAUUSD_5M_2026-12-29.png` (regex + builder dono); real download event capture — file PNG magic bytes,
  87 KB, 1308×816 dimensions; "Screenshot saved" toast; copy → clipboard me `image/png` read-back verify +
  "Image copied" toast; fullscreen ON (`fullscreenElement` = workspace), icon collapse swap + active class +
  title, chart screen-width par fit, drawings FS me bhi present; **Escape** native exit headless CDP me trigger
  nahi hota (known headless limitation — real browser me Esc browser-level exit karta hai), isliye programmatic
  `exitFullscreen()` se bhi cleanly exit + icon expand restore verify kiya; re-enter + exit bhi sahi; context-menu
  regression OK. **Zero JS page errors.** Screenshots (`shot_menu.png`, `fs_active.png`) se visual confirm —
  dropdown camera ke neeche, fullscreen me topbar gayab aur chart full-screen.
- Static: `node --check` OK; HTML-parser leak audit = NONE; `</html>` count 1; disk==served md5
  `6bff29b4bb78a7ce8966929165a34b23`.
- Is round me bhi sirf `static/index.html` badla hai — `server.py` same hai.

---

## 28. Top Header Toolbar Redesign — Single-Row 44px Dark TradingView Bar (2026-12-28)

Poora top header naye TradingView layout me rebuild kiya gaya hai: **ek hi row, 44px height, hamesha dark
(#131722)**, groups ke beech **`#2a2e39` thin vertical dividers**, `overflow-x: auto` (chhoti screen par
horizontal scroll, koi wrapping/overlap nahi), har icon button par hover highlight + tooltip. Left-to-right:

1. **Symbol Search Pill** — rounded dark pill jisme candlestick/search icon + active symbol (jaise
   `OANDA:XAUUSD`) dikhta hai; click karne par centered Symbol Search modal khulta hai (Ctrl+K / `/` shortcut
   bhi waise hi kaam karta hai). Uske just baad **compare `+` circle button** hai jo Symbol Search hi kholta hai.
2. **Timeframe strip** — `1m 3m 5m 15m 30m 45m 1h 2h 3h 4h D W M` labels (D/W/M short labels) inline; active
   timeframe par **subtle gray pill (`#363c4e`) + white text** highlight. Aakhir me chhota `▾` dropdown jisme
   **3M / 6M / 12M** hain — yeh monthly candles ko client-side aggregate karke bante hain (verified: AAPL 3M par
   ~92-day gaps wali quarterly bars bani). TF_SECONDS me bhi entries add hui hain taaki countdown/replay sahi rahe.
3. **Chart Type selector** — candlestick icon ke saath compact dark dropdown (Candles / Heikin Ashi / Hollow
   Candles / Bars / Line / Area). **Indicators** button (graph icon + ▾) apna menu kholta hai — usi menu ke
   andar ab **ICT/SMC overlay** aur **Session highlights** ke toggle rows bhi hain (top bar se hataye gaye
   alag buttons ki jagah; state sync pehle jaisa hi). **Alert** button (alarm icon) Price Alert modal kholta hai.
   **Replay** pill (◀◀ rewind icon) ab pehle **"Select Starting Point" menu** kholta hai (Bar / Date... / First
   available date / Random bar) — koi option choose karne par hi replay enter hota hai; replay ON hone par
   button blue active highlight hota hai, dobara click se exit. Uske bilkul baad **↩ / ↪** undo/redo (empty
   stack par dimmed/disabled).
4. **Right group** — **Layout selector** (`Untitled layout ▾`, active saved layout ka naam dikhta hai) jiska
   dropdown me: naam likh kar **Save**, saved layouts ki list (**Load**), har layout par **Rename (✎)** aur
   **Delete (×)**, **Create new layout**, aur purane Layouts section (Chart Settings > Canvas) tak shortcut.
   Current layout naam `tv_layout_name` me persist hota hai. Phir **gear ⚙** (Chart Settings), **fullscreen ⛶**,
   **camera 📷** (menu: "Download PNG" / "Copy image to clipboard"), **Trade** pill (Paper Trading tab), aur
   watchlist toggle. Strategy Tester ka **Backtest** button bhi right group me rakha hai taaki feature visible rahe.

### Saath me mile 2 purane bugs fix

- **Indicators panel clipping:** pehle panel header ke `overflow` se clip hota tha — rows par click hi nahi
  hota tha (hit-test fail). Ab panel `position: fixed` se button ke neeche sahi khulta hai; ICT/Sessions
  toggles andar click se kaam karte hain.
- **Heikin Ashi / Hollow toote hue the:** `mainPoint()` HA/Hollow ke liye galat `{time, value}` shape de raha
  tha jis se Lightweight Charts "Value is undefined" throw karta tha — chart type switch par blank/error.
  Fix ke baad saare 6 chart types (Candles/HA/Hollow/Bars/Line/Area) clean verify hue, zero errors.

### Verification

- Playwright headless-browser test **42/42 PASS**: header height 44 dark `#131722`, dividers `#2a2e39`,
  single-row alignment, undo/redo initially disabled; pill + compare button dono Symbol Search kholte hain;
  TF labels exact list `D/W/M` ke saath, 45m active pill gray bg + white text; ▾ menu se 3M aggregate
  (~92-day gaps) + menu item active; chart-type HA↔Candles switches; Indicators panel open + rows clickable
  (clipping regression) + ICT toggle andar se ON/OFF; Alert modal; Replay ab menu-first (menu open par
  `replay.on == false`), Bar choose → replay ON + button active, dobara click → OFF + active removed;
  Layout dropdown: Save ("My Layout 1" localStorage + naam button par), TF badal kar Load se purana TF
  restore, Rename ("Renamed Layout", purana naam gone, current naam update), Create new (Untitled + input
  clear), Delete (list khaali), outside-click close; gear regression (Chart Settings khulta hai), camera menu
  text "Download PNG", fullscreen button, Trade → Paper Trading panel. Alag probe me saare 6 chart types
  (HA/Hollow/Bars/Line/Area/Candles) zero page errors ke saath verify. **Zero JS page errors** poore test me.
  Screenshots (`topbar_clip.png`, 1920px wali `topbar_1920.png`) se visual confirm — poora bar ek row me fit.
- Static: `node --check` OK; HTML-parser leak audit = NONE; `</html>` count 1; saare purane IDs single
  (searchInput/chartTypeSel/indPanel/replayBtn/layoutBtn sab preserved); disk==served md5
  `2fa7f6c97a7821b2fc4b3f58f8cde6f0`.
- Is round me bhi sirf `static/index.html` badla hai — `server.py` same hai.

## Section 29 — Long/Short Position tools 100% interactive (circular handles, guards, cursors) ✅
Pehle Long/Short tool sirf generic square handles (Entry point + SL point) se move hota tha, TP
sirf R:R ratio se derived tha (alag se drag nahi ho sakta tha), width fixed formula thi, koi
guard nahi tha — SL/TP box ke us paar ja sakte the. Ab poori tool TradingView jaisi hai:
- **4 circular handles** (hover ya select par dikhte hain, safed bhara + colored ring):
  1. Top-right corner (teal) = **TP only** — sirf Target price badlega.
  2. Bottom-right corner (red) = **SL only** — sirf Stop Loss badlega.
  3. Left-middle dot (Entry line par) = **Entry only** — Entry price TP/SL ke beech clamp rahegi.
  4. Right-middle dot (blue) = **Width** — box ki right edge (duration/endTime) aage-peeche.
- **Whole-body drag:** box ke andar click-drag karke poori position time + price dono me move
  hoti hai (Entry, SL, TP, endTime sab saath shift — purani drawings me bhi, jahan tpPrice/endTime
  absent hon wahan derived values se).
- **Independent TP:** TP ab alag `tpPrice` me store hota hai; drag karne par R:R live naya banta
  hai (labels: TP price + pts, SL price + pts, R:R 1:x, aur Risk $ set ho to Lot Size bhi live).
  Properties panel ka R:R dropdown (1:1…1:5) ab bhi TP ko ratio par reset kar sakta hai.
- **Guards (box inversion kabhi nahi):** Long me hamesha **TP > Entry > SL**; Short me
  **SL > Entry > TP**. koi bhi handle dusri line ko cross nahi kar sakta (epsilon clamp) —
  drag chahe kitna bhi bada ho, levels hamesha sahi order me rehte hain.
- **Cursors:** TP/SL/Entry lines + handles par `ns-resize` (upar-neeche), left/right borders par
  `ew-resize`, body par `grab` (drag ke time `grabbing`), empty area par normal — hover par
  handle bhi highlight ho jata hai.
- **Pan auto-disable:** kisi bhi position-handle drag ke dauran chart pan/scroll bandh ho jata
  hai (drag ke baad khud restore) — drag me chart slide nahi hoga.
- **Hit zones ~9px:** corners/lines/borders sab 9px tolerance par, priority: TP corner > SL
  corner > width midpoint > entry-left > lines > sides > body.
- **Persistence + Undo:** drag mouseup par save — `entry/sl/tpPrice/endTime` exact timestamps +
  prices ke saath per-symbol localStorage me; refresh aur TF switch ke baad exact waisa hi
  restore (purani drawings bhi — unke liye TP derived fallback aur width purane formula se
  migrate hoti hai, phir pehli drag par `endTime` set ho jati hai). Har handle-drag ek undo step
  hai — Ctrl+Z/Ctrl+Y poori tarah support.
- Locked positions select to hoti hain lekin drag nahi hoti (cursor bhi normal rehta hai).
- **Verification:** Playwright `/tmp/test_pos.py` **26/26 PASS**, zero JS errors — handles
  (TP/SL/Entry/Width/Body har ek real mouse drag se), live R:R + pan-disable mid-drag, teenon
  guards (SL/TP cross, Entry clamp, min width = 1 TF candle), undo/redo, reload + TF-switch
  exact persistence, Short ke mirrored guards. Screenshots `/tmp/pos_hover.png`,
  `/tmp/pos_short.png` se visual confirm — circular handles + live labels dikh rahe hain.
- Static: `node --check` OK; `</html>` count 1; disk==served md5
  `0ff65568c62e7bd8e26a032df6d3833b`.
- Is round me bhi sirf `static/index.html` badla hai — `server.py` same hai. ZIP standing
  instruction ke hisaab se abhi nahi banaya (batch end par final ZIP).

## Section 30 — BUGFIX: Replay start menu invisible tha (user ne pakda) ✅
Live site par user ne report kiya ki Replay button "work hi nahi kar raha". Live par Playwright
se check karne par mila: Replay click par menu ko `open` class mil jata tha (display:block) lekin
uski rendered size **0×0** thi — menu kahin dikhta hi nahi tha.
- **Wajah:** Section 28 me `#replayStartMenu` ko `position:fixed` CSS di gayi thi, lekin HTML me
  wo `#replayBar` ke **andar** reh gaya — aur `#replayBar` replay OFF hone par `display:none`
  hota hai. `display:none` ancestor ke andar fixed child bhi render nahi hota. (Section 28 ke
  test ne sirf class/display check kiya tha, rendered size nahi — isliye bug miss ho gaya tha.)
- **Fix:** `#replayStartMenu` div ko `#replayBar` se bahar nikal kar uske turant baad sibling
  bana diya (DOM move, koi JS/CSS logic change nahi). Ab menu topbar Replay button ke neeche
  sahi position par khulta hai, aur in-bar "Select bar" button se bhi theek kaam karta hai.
- **Verification:** Playwright `/tmp/test_replay_fix.py` **8/8 PASS** — menu ka actual rendered
  size (274×198) + viewport + hit-test, Bar pick → replay ON, Space step, exit ke baad dobara
  menu khulna (regression), Date... modal khulna. Screenshot `/tmp/replay_fixed_menu.png` se
  visual confirm. `node --check` OK; disk==served md5 neeche diya gaya hai.
- Is round me bhi sirf `static/index.html` badla — `server.py` same. User ko GitHub par sirf
  `static/index.html` dobara upload karna hai (same-name upload = overwrite).

## Section 31 — Gold (XAU/USD) system upgrade: audit + Standard Bullion/Gold-API backend + EMA100/SMA200 ✅
User spec: existing website rebuild kiye bina sirf Gold charting upgrade. Pehle poora audit kiya,
phir sirf necessary additive changes kiye — design/layout/features bilkul same.
- **Audit findings (pehle se existing, kuch change nahi kiya):**
  - Chart: Lightweight Charts v4.2.0 (local file) — candlesticks, crosshair, zoom (wheel-cursor),
    OHLC legend sab pehle se (Sections 17/25). Historical scrolling pehle se hai.
  - Timeframes: 1m 3m 5m **15m 30m** 45m **1h** 2h 3h **4h D W M** + 3M/6M/12M — spec wale saare TFs maujood.
  - Historical 2010+: HistData 5M archive **1,189,808 bars (2010-01-03 → 2026-11-13)** pehle se
    OANDA:XAUUSD / FOREXCOM:XAUUSD / FXCM:XAUUSD par (Section 15). Is round me regression-verified
    (Jan-2012 week = 1107 bars, source "HistData (verified fallback)" labelled).
  - Live: Binance Tether Gold (XAUTUSDT) backend se pehle se; Yahoo GC=F bhi maujood.
  - **Database: koi database hai hi nahi** (server.py + frontend me sqlite/DB nahi) — design hi
    zero-cost hai: server on-demand fetch karta hai, browser localStorage cache rakhta hai.
    Render free tier ka filesystem ephemeral hota hai (restart/deploy par reset), isliye server
    DB banana unsuitable hota — duplicate DB **nahi** banaya.
  - Indicators pehle se: EMA 20/50/200, SMA 20/50, RSI(14), MACD, Bollinger, VWAP, Supertrend,
    PSAR, Stoch, ATR. Sirf **EMA 100** aur **SMA 200** missing the.
- **Naye gold sources integrate kiye (backend-only, server.py):**
  - **Standard Bullion (primary)** — free live JSON feed, **koi API key nahi chahiye** (key optional
    sirf limits badhane ke liye). `GET /api/v1/spot-prices` → XAU bid/ask/open (StoneX wholesale,
    continuously updated) + history API (`range=max`, 1833→now real closes; purane saalon me
    grain sparse hota hai — 2010 window me monthly point 1205.43 mila, honestly as-is).
  - **Gold-API (secondary)** — `api.gold-api.com/price/XAU` free, keyless-tested (purana goldapi.io
    domain key mangta hai, use nahi kiya).
  - **LBMA: integrate NAHI kiya** — unke historical benchmark tables Nov-2025 se licence ke peeche
    hain; real-time/historical benchmark data use/redistribute karne ke liye IBA licence required
    hai (fees USD 8,000+/year). Spec me "where licensing permits" tha — isliye sahi decision skip.
  - **Naye endpoints:** `GET /api/goldspot` (chain: Standard Bullion → Gold-API → Binance last
    close fallback; har response me `source` + `attribution` string — UI me jahan dikhayenge wahan
    "Data by Standard Bullion" credit lagega, license requirement note kar liya) aur
    `GET /api/goldhist?from=&to=` (SB real closes, timestamp dedup + sort + invalid drop,
    10-min server cache). **Koi API key kahin use nahi hoti** — isliye frontend me expose karne ka
    sawal hi nahi; agar kabhi key ki zaroorat padi to sirf server-side env me rahegi.
  - Frontend/design **bilkul change nahi** — naye endpoints abhi backend-ready hain; SB spot ko
    header/watchlist me dikhana agla increment hoga jab user bolega.
- **Indicators upgrade (frontend, additive only):** Indicators panel me **EMA 100** (halka green)
  aur **SMA 200** (halka blue) rows add ki — apply-code + overlay-check me mirror wiring
  (ema9 pattern). Existing design/rows same. Persistence (localStorage `tv_ind`) automatic.
- **Data-quality rules maintained:** duplicate timestamps dedup, invalid rows drop, weekend/market
  gaps natural rehte hain, **koi fabricated candle nahi** — har source honestly labelled.
- **Verification:** curl — `/api/goldspot` live SB price 3609.68 (bid 3606.3 / ask 3613.06,
  attribution sath), `/api/goldhist` 2010 window OK, regression `/api/klines` XAUUSD 15m +
  `/api/tickers` OK, HistData Jan-2012 OK. Playwright `/tmp/test_gold_upgrade.py` **21/21 PASS**
  — saare spec TFs (15m/30m/1h/4h/D/W/M) load, panel me saari required indicators, EMA100+
  SMA200+RSI+MACD+BB ON (screenshot `/tmp/gold_ind.png`), OHLC legend, wheel-zoom, zero JS errors.
  `node --check` + `py_compile` OK. md5: server.py `138d5bb7f41a63e442844b469729cedf`,
  index.html `d389b47e22eb2a720d36b0cfe0fef1e2` (disk==served).
- **ZIP is round me bhi NAHI bheja** (user ki standing instruction: ZIP sirf jab wo khud bole).
  Agli upload (jab wo bolega) me **dono files** jayengi kyunki server.py bhi badla hai.

## Section 32 — XAU/USD 1m candle anomalies: ROOT-CAUSE fixes (source mixing + phantom aggregation) ✅
User ne report kiya: 1-minute chart me abnormal price jumps, missing candles, irregular spacing.
Visual smoothing NAHI ki gayi — pehle poora pipeline inspect kiya (raw API vs server vs rendered),
phir asal wajah fix ki. 2 real bugs mile, 3 jagah harden kiya; kuch "gaps" genuine market data nikle
(unhe jaan-bujh kar nahi chhupaya — fabrication mana hai).
- **RC1 (REAL BUG — source mixing):** Bare `XAUUSD` ka live data Binance **XAUTUSDT** se aata tha,
  lekin window/range (purani date kholne) par code pehle **HistData**, aur recent dates par **PAXGUSDT**
  de raha tha — teeno alag instruments! PAXG vs XAUT ka average farak **~$7.14/oz** measured ($9.71 max)
  — yahi "abnormal jumps" ka hissa tha jab chart live se window me switch hota tha.
  **FIX:** `get_klines_window` + `get_klines_range` me XAUUSD ka PRIMARY source ab **Binance Tether
  Gold** hai (live ke saath same source, har TF). Deep archive (HistData intraday / GC=F daily) sirf
  tab jab range/center Binance listing (Oct-2020) se pehle ki ho — honestly labelled. PAXG mixing khatam.
- **RC2 (REAL BUG — phantom-candle aggregation pollution):** Binance 1m me zero-volume minutes par
  **placeholder candle** aata hai (O=H=L=C=pichli traded price, volume 0). Hamara `aggregate()` in
  phantom candles ke stale price ko bucket ke high/low/open me mila deta tha — proof: 2026-12-28
  16:10 bucket me phantom 3583.5 (vol 0) manual high bana raha tha, jabki exchange ka native 5m high
  3582.38 hai. **FIX:** bucket me agar koi traded (volume>0) candle hai to OHLC sirf traded candles
  se banta hai (exchange-native semantics); bilkul zero-trade bucket (ya HistData jaisi volume=0
  sentinel feeds) me purana all-constituent tareeka fallback. Koi price invent nahi hoti.
- **RC3 (hardening):** server `clean()` me OHLC validation add — invalid rows (high<max(O,C),
  low>min(O,C), zero/NaN prices, negative volume) drop; duplicates keep-last; strictly ascending.
  Frontend `buildAll` me `sanitizeCandles()` guard (setData se pehle dedup+sort+validate) — koi bhi
  source aaye, chart hamesha saaf data dekhega.
- **RC4 (transparency):** API responses me `quality: {missing_intervals, tf}` add kiya (24/7 symbols:
  XAUUSD/broker gold/crypto; 1w/1M calendar-aligned skip; market-closure spans >6h excluded).
  Frontend missing>0 par warning toast dikhata hai: "gaps asal missing minutes hain — nakli candle
  nahi banayi gayi". Binance 1m par missing=0 hota hai (warning nahi aata); HistData deep windows
  par asal count dikhta hai (2019 test: 82 missing 15m intervals honestly reported).
- **Jo pehle se sahi tha (verify kiya, change nahi):** Raw Binance XAUT 1m = 1000 bars bilkul
  contiguous (0 missing minutes, 0 duplicates, exhibit-aligned UTC, OHLC valid) — server output raw
  se **bilkul identical** (0 close mismatches). Aggregation buckets epoch-aligned the. Live sync
  (WS/poll `applyLive`/`syncFresh`) replace-vs-push logic sahi tha — polls ke baad bhi dup nahi banti.
  1w/1M "misalignment" test artifact hai — ye calendar-aligned (Monday/month-start) hote hain, sahi hai.
- **Genuine gaps jo rahenge (honest):** XAUT patla market hai — dead hours me 1m ke beech $1–2.3 ke
  open-vs-prev-close jumps asal price discovery hain (raw exchange data me verified), aur zero-volume
  minutes par exchange khud flat placeholder deta hai. Inhe smooth/chhupana fabrication hota — nahi kiya.
  Note: Binance par spot "XAUUSD" pair exist hi nahi karta; XAUUSD label Tether Gold (XAUTUSDT,
  1 token = 1 troy oz) ko represent karta hai — status bar me source label saaf dikhta hai.
- **Verification:** Python pipeline suite — raw==server 1m (0 mismatches), WINDOW -48h ab Tether Gold
  source + raw se diff **$0.0000** (pehle PAXG se $7.14 avg), WINDOW 2019 HistData labelled fallback
  intact (2130 bars valid), RANGE last-7d ab Binance source, aggregation completed-buckets
  **5m/15m/45m/3h sab 0 mismatches** (pehle 9/2/1 mismatch phantom pollution se), sab TFs
  (1m…1M) sorted/unique/aligned/valid. Playwright `/tmp/test_candlefix.py` **11/11 PASS** — rendered
  candles live+window dono me sorted/unique/valid/missing=0, live polls ke baad koi duplicate nahi.
  `py_compile` + `node --check` OK. md5: server.py `dc65285e1a55d71f1b332aa74c9652c8`,
  index.html `e58d8ac7cdb743b2da0e4ee56a99ac98` (disk==served).
- Files modified: `server.py` (clean, aggregate, quality_of/_sym24, XAUUSD window/range routing,
  klines route quality) + `static/index.html` (sanitizeCandles + 2 quality-warning toasts).
  Design/features bilkul same. **ZIP nahi bheja** (standing instruction) — jab user bolega tab dunga.

## Section 33 — Production audit (no code changes): all 6 areas verified with evidence ✅
User instruction: audit only, working implementation mat badlo. **Koi reproducible bug nahi mila —
is round me ek line bhi change nahi hui.** Saari evidence actual data comparisons se hai.
- **1) Historical consistency (same XAUT instrument):** Server output vs Binance raw native candles —
  1m overlap 999 bars **0 mismatches**; 5m native n=999 **0**; 15m n=999 **0**; 1h n=999 **0**;
  daily completed-days n=278 **0**. Derived-from-1m (traded-only aggregation) vs server:
  5m n=199 **0**, 15m n=66 **0**, 1h n=15 **0**. Matlab har timeframe ki OHLC underlying Binance
  trade data se exact match karti hai.
- **2) Market reopening / zero volume:** Sabse kam-activity wale 60-minute window me 16/60 minutes
  zero-volume the. Saari 50 zero-volume 1m candles exchange placeholder hain (flat = pichli traded
  close, **50/50 verified**) — hamari taraf se koi artificial candle nahi. Us window par server 15m
  == traded-only manual aggregation (0 mismatches). Raw segment contiguous (sirf dt=60). Weekend:
  Sat 2026-12-26 → Sun window me bhi max dt=900s (contiguous 24/7), daily candles me Sat/Sun maujood —
  koi false weekend gap nahi (XAUT 24/7 token hai).
- **3) Live-to-historical transition (browser):** Chart live chhod kar 2+ minutes wait kiya, phir
  wahi range reload karke compare kiya — rendered completed candles vs reloaded API: overlap 63,
  **0 mismatches**; completed candles retrospectively kabhi change nahi hoti (drift=0).
- **4) Fallback labelling / no silent mixing:** Har response me **ek hi source** label hota hai.
  Evidence: 2026 recent → `Binance · Tether Gold`; 2019-06 / 2020-09 / 2021-06 → `HistData · Gold Spot`
  (exchange "M1 Archive"). Wajah verified: **XAUTUSDT spot listing 2026-03-26 se hai** (279 daily bars)
  — usse pehle ki dates par Binance cover hi nahi karta, isliye archive labelled fallback sahi hai.
  Broker symbol par `HistData (verified fallback)` + broker note + exchange broker name milta hai.
  Code routing: XAUT window/range pehle try, cover kare tabhi accept; warna labelled archive.
- **5) Data integrity / warnings:** Live 1m quality missing=0 (koi warning nahi, sahi hai).
  2019 archive window par quality **82 missing** report hua aur browser me warning toast bhi dikha
  ("122 1m intervals missing… nakli candle nahi banayi gayi" — 1m window test). Gaps chart par khaali
  rehte hain (dt>900 spans=26 actual) — koi injected/fabricated candle nahi.
- **6) Performance:** API — normal 1m 0.68s (105 KB), window 3000 bars 2.03s, range 5m 30d 8640 bars
  6.2s (909 KB), range 1m 7d 10080 bars 7.1s (1 MB; Binance pagination-bound). Browser — TF switch
  450–700ms, **10,080 bars ka build sirf 24ms**, scroll **60 fps**, zoom theek. Playwright
  `/tmp/audit_browser.py` **14/14 PASS**, zero JS errors.
- **Remaining limitations (honest):** (a) XAUT token vs LBMA spot me kuch $ ka basis antar rehta hai —
  free sources ki seema (LBMA direct data paid licence hai); (b) Binance XAUT spot history sirf
  2026-03-26 se — usse pehle HistData archive hi hai (labelled, sparse minutes par warning);
  (c) 1m dead-hours ke jumps genuine hain (raw data me verified) — chhupaye nahi gaye;
  (d) Standard Bullion/Gold-API spot endpoints backend-ready hain (Section 31) lekin UI me abhi
  wired nahi (is audit me UI change nahi kiya); (e) LW Charts v4.2.0 pinned hai (v5 migration deferred);
  (f) server DB nahi hai by design (Render ephemeral FS unsuitable; on-demand fetch + browser cache).
- Files changed is round me: **sirf ye report**. ZIP standing instruction ke hisaab se nahi bheja.

## Section 34 — OANDA v20 Practice XAUUSD support (key ho to primary, warna Pax Gold fallback)

**User requirement:** real clean live XAUUSD OANDA Practice se jab `OANDA_API_KEY` configured ho
(label exchange `OANDA`); deep 2010–2026 replay HistData se hi; bina key ke fallback pehle
Binance Pax Gold (PAXGUSDT), phir Yahoo GC=F. Key sirf backend env/`.env` me — frontend kabhi nahi.

**Files modified:** `server.py` (routing + env loader), `SETUP.md` (3-line key note), nayi `.env`
template (blank key). **Frontend (`static/index.html`) bilkul nahi badla** — source/exchange backend
response se pehle se dynamic aata tha (md5 `e58d8ac7…` unchanged).

**Kya add hua (server.py):**
- `_load_local_env()` — project folder ki `.env` se sirf missing env vars bharta hai (Render/system env
  priority rehti hai; key kabhi browser ko nahi jaati).
- `oanda_configured()` / `oanda_candles()` / `oanda_klines()` / `oanda_range()` / `oanda_window()` —
  Practice endpoint `https://api-fxpractice.oanda.com/v3/instruments/XAU_USD/candles`, granularity map
  M1/M5/M15/M30/H1/H4/D (+W/M native; 3m/45m/2h/3h aggregation), nanosecond timestamps parse,
  `clean()` validation existing pipeline se hi guzarti hai.
- Routing (live/window/range teeno): **OANDA (key ho to) → Binance Pax Gold → Yahoo GC=F**;
  purani dates par pehle se labelled **HistData deep archive fallback barkarar** (koi mixing nahi,
  ek request = ek source). Ticker alias aur goldspot tertiary fallback bhi PAXGUSDT par align.
- Handler label fix: jab asli source OANDA ho to broker-symbol (`OANDA:/FOREXCOM:/FXCM:XAUUSD`) par
  bhi label `OANDA` hi rehta hai (broker-badge override + archive-note sirf non-OANDA source par).

**Test results (evidence):**
- Bina key: live XAUUSD 1m/15m → `Binance · Pax Gold`, 1000 candles, quality missing=0;
  recent window/range → Pax Gold; 2019 window → `HistData · Gold Spot` labelled (2101 bars,
  missing honestly report). Broker aliases bina key pehle jaise broker-badge ke saath.
- `.env` loading unit-verified: blank → `configured: False`; env var set → True; `.env` file set → True.
- Galat key: OANDA Practice ne sahi 401 (`Insufficient authorization`) diya → app ne Pax Gold par
  fallback karke HTTP 200 diya (0.9s) — koi crash/500 nahi.
- Nanosecond parse test: `2026-12-28T16:10:00.123456789Z` → sahi unix ts.
- Browser smoke: page load, canvas render, koi app JS error nahi (sirf sandbox geo-block Binance
  WebSocket 451, pehle se maloom; REST polling se chart load hota hai).
- md5: disk == served (`index.html e58d8ac7…`, `server.py a877fdf2…`).

**Honest notes:** (a) Sandbox me asal OANDA key nahi thi, isliye clean-key success path unit/bogus-key
evidence se verified hai — asli key lagate hi wahi code live OANDA candles dega.
(b) PAXG liquidity probe me XAUT se zyada liquid nahi mila (last-1000 1m: PAXG totalVol 1250.8 vs
XAUT 1591.4, >$1 jumps 47 vs 36) — lekin user ke explicit instruction par no-key fallback PAXGUSDT
hi rakha gaya hai. (c) OANDA deep history ~5000 candles/request tak seemit hai; range/window me
pagination hai, aur 2010-era dates par labelled HistData archive hi aayega (honest fallback).
(d) `.env` file me key daal kar GitHub par upload mat karna — Render par Environment variable use karo.
ZIP standing instruction ke hisaab se nahi bheja.

## Section 35 — Additive symbols: OANDA_LIVE:XAUUSD (test/compare) + PAXGUSDT in Symbol Search

**User requirement (strictly additive):** existing `XAUUSD`, `OANDA:XAUUSD`, `FOREXCOM:XAUUSD`,
`FXCM:XAUUSD`, `XAUTUSDT` aur saari existing functionality bilkul untouched. Naya alag symbol
`OANDA_LIVE:XAUUSD` jo sirf OANDA v20 Practice (`api-fxpractice.oanda.com/v3/instruments/XAU_USD/candles`)
se clean live 1m candles de — taaki `XAUTUSDT` 1m ki low-liquidity gaps/spikes se compare ho sake.
Bina `OANDA_API_KEY` ke clear message mile, crash nahi. `PAXGUSDT` bhi Symbol Search me dikhe.

**Files modified:** `server.py` (nayi additive branches), `static/index.html` (search entries +
no-key toast). Existing routing (Section 34 OANDA→PAXG→GC=F), HistData replay, drawings, UI — sab
waisa hi, ek line bhi unki logic nahi badli.

**Kya add hua:**
- Backend: `OANDA_LIVE_GOLD` constant + `_oanda_live_require_key()`. Live/window/range teeno me
  alag branch: key ho to OANDA pehle (label source `OANDA Live Demo · Gold Spot`, exchange `OANDA`);
  window/range par OANDA cover na kare to labelled HistData/Yahoo deep archive (PAXG kabhi nahi —
  ye clean-compare symbol hai, isliye iska data kabhi Binance se mix nahi hoga). Key na ho to
  `ValueError("Add OANDA_API_KEY to enable live OANDA feed")` → HTTP 502 JSON `{error}` (frontend
  toast me dikhta hai). Galat key par bhi clear message ("OANDA_API_KEY / connection check karo (401)").
  Ticker/watchlist price ke liye PAXG alias (display price). `_sym24` me quality reporting bhi on.
- Frontend: `U_RAW` me do naye entries — `PAXGUSDT` ("Pax Gold (Spot Gold)", BINANCE) aur
  `OANDA_LIVE:XAUUSD` ("OANDA Live Demo · Gold Spot", OANDA badge). Category list ("gold") aur
  Random-Bar `goldDeep` (2010 se) me `OANDA_LIVE:XAUUSD` add. `loadSymbol` error path me
  `OANDA_API_KEY` message par loader+toast me exact helpful text dikhta hai.

**Test results (evidence):**
- Bina key (API): `OANDA_LIVE:XAUUSD` live 1m / window / range teeno → 502 + exact message
  `Add OANDA_API_KEY to enable live OANDA feed`.
- Galat key (`.env` me bogus): live → clear 401 message; window → honest error; **XAUUSD regression
  unaffected** (Pax Gold 200).
- Regression (bina key): XAUUSD 1m/15m → `Binance · Pax Gold` 1000 bars missing=0; XAUTUSDT 1m → 1000;
  PAXGUSDT 1m → 1000; OANDA:/FOREXCOM:/FXCM: aliases pehle jaise; XAUUSD recent window Pax Gold,
  2019 window HistData labelled — sab pehle jaisa hi.
- Browser (Playwright, asli mouse clicks): Symbol Search me **PAXG/USDT "Pax Gold (Spot Gold)"**
  row dikha, click par load hua; **OANDA_LIVE:XAUUSD "OANDA Live Demo · Gold Spot"** row dikha,
  click par toast aaya: *"Add OANDA_API_KEY to enable live OANDA feed — server ki .env file (ya Render
  Environment) me key daal kar server restart karo"* aur loader me bhi wahi text; chart/crash koi
  nahi, XAUTUSDT wapas load karke verified. App JS errors: **NONE** (sirf sandbox Binance WS 451,
  pehle se maloom).
- `node --check` JS syntax OK; md5 disk==served (`server.py 9546234f…`, `index.html 08f2fd58…`).

**Kaise use hoga (user ke liye):** `.env` me asli `OANDA_API_KEY` daal kar server restart karo
(Render: Environment variable). Phir Symbol Search me teeno alag kholo — `XAUTUSDT` 1m,
`PAXG/USDT` 1m, `OANDA_LIVE:XAUUSD` 1m — aur side-by-side compare karo. Wahi ek key Section 34
wale XAUUSD-OANDA routing ko bhi enable karti hai. ZIP standing instruction se nahi bheja.

## Section 36 — Free live XAUUSD feed research + naya additive symbol OKX:XAUUSDT

**User requirement (additive only):** free, public, no-login/no-key live XAUUSD 1m feeds test karo
jinki liquidity Binance `XAUTUSDT` se behtar ho (kam gaps/spikes), sabse clean verified source ko
**naye alag symbol** ke roop me Symbol Search me add karo. Existing symbols/sources/UI bilkul
untouched.

### Live test results (sandbox se, 2026-12-29 ~09:09 UTC — last 100 COMPLETED 1m candles)

| Source | Missing min | Zero-vol | Flat (O=H=L=C) | Jumps >$1 | Max jump | Volume last-100 |
|---|---|---|---|---|---|---|
| **Binance XAUTUSDT (baseline)** | 0 | **3** | **10** | 25 | $3.20 | 258.9 token (median 0.95/min) |
| Binance PAXGUSDT | 0 | 1 | 9 | 30 | $3.23 | 160.3 token |
| **OKX XAU-USDT-SWAP (PERP)** | 0 | **0** | **0** | 31 | $3.30 | ~43 lakh contracts (median ~21,270/min) |
| Gate XAU_USDT futures | 0 | 0 | 0 | 35 | $3.26 | ~6.5 crore contracts |
| OKX PAXG-USDT spot | 0 | 51 | 71 | 19 | $2.50 | 13.2 — bahut thin, reject |
| Gate PAXG_USDT spot | 0 | 82 | 12 | 31 | $2.93 | 4.1 — reject |
| Kraken PAXGUSD | 0 | 67 | 83 | 15 | $5.79 | 8.4 — reject (trade hi nahi hota) |
| Yahoo GC=F 1m | futures halt gap by design | 2 | 1 | 31 | $3.00 | 6536 lots — existing `GC=F` symbol pehle se hai |

**Jumps>$1 har venue par ~25-35 isliye kyunki us time gold khud ~$3/minute chal raha tha (real
market move, venue noise nahi). Venue ki cleanliness ka asli fark zero-volume/flat/missing minutes
me dikhta hai — wahan XAUTUSDT (3 zero / 10 flat, median <1 token/min) perps se peeche hai.**

### Baaki candidates — honest verdicts

- **Dukascopy (real spot OTC ticks):** native M1 file Dec-28 ki mili aur decode ki (LZMA,
  24B big-endian records, price×1000 int32) — last-100 me 40 zero-vol/flat aaye kyunki wo spot
  market-hours ke band hone ke baad ka hissa tha (23:20 UTC+). Aaj (Dec-29) ki M1 file **404**
  (files agle din publish hoti hain → live nahi), tick-file host sandbox se SSL-fail, aur Dukascopy
  IP rate-limit (429) mashhoor hai. **Spot ke liye sabse asli, par is app ke liye live feed ke
  roop me reliable nahi — add nahi kiya.**
- **Swissquote bboquotes:** public endpoint live mila (bid/ask snapshot, koi key nahi) — lekin ye
  sirf **quote snapshot** hai, candle history nahi deta. Snapshot-polling se khud candles banana
  is stateless server par restart/gap-par fragile hota — **add nahi kiya.**
- **Bybit (spot PAXGUSDT + perp XAUUSDT):** dono **403 geo-block** (CloudFront country restriction)
  is test network se — **verify hi nahi ho paye**, isliye honestly add nahi kiye (unverified ≠ bad,
  bas yahan se testable nahi).
- **TradingView unofficial WebSocket:** koi public/stable API nahi, session-based fragile handshake,
  aur TradingView ToS automated/indirect data access mana karta hai — **legally/technically stable
  nahi, reject.**

### Kya add hua — `OKX:XAUUSDT` (Section 36, additive)

- **Backend (`server.py`):** OKX v5 public REST (`api/v5/market/history-candles`, instId
  `XAU-USDT-SWAP`, koi key nahi) — live/window/range teeno ke liye alag branch; bars: 1m/3m/5m/15m/
  30m/1H/2H/4H native, 45m (15m×3) aur 3h (1H×3) aggregate, 1d=`1Dutc`, 1w=`1Wutc`, 1M=`1Mutc`
  (sab UTC-aligned). Source label `OKX · XAUUSDT Perp`, exchange `OKX`. Watchlist ticker bhi OKX
  public ticker se (perp ka asal price). Window/range par OKX cover na kare to labelled HistData/
  Yahoo archive fallback (OANDA_LIVE wala hi honest pattern; koi source mixing nahi).
- **Frontend (`index.html`):** Symbol Search me `OKX:XAUUSDT` — "Gold Perp · XAU-USDT-SWAP", badge
  OKX; gold category + Random-Bar deep (2010) list me add. Existing entries/listings ek line bhi
  nahi badli.
- **Kyoon ye sabse clean hai:** last-100 1m par **0 zero-volume, 0 flat, 0 missing** (XAUT: 3/10/0,
  PAXG: 1/9/0); har minute ~21 hazar contracts trade (XAUT median <1 token/minute); 24/7 contiguous;
  ek external project ne bhi 259,200 OKX 1m bars par **0 missing minutes** verify kiya hai
  (May–Nov 2026). Gate futures bhi 0/0 tha par OKX API zyada saaf hai (native 3m/1Wutc/1Mutc bars,
  ticker me open24h) — isliye OKX chuna.

### Honest caveats (chhupaya nahi gaya)

- **Ye PERPETUAL hai, spot nahi:** test time OKX perp ~$3,622–3,623 tha jabki Binance XAUT ~$3,605,
  PAXG ~$3,597, Yahoo GC=F ~$3,629. Matlab perp spot se ~$17–25 **premium** par trade hota hai
  (funding/retail flow). **Continuity/gap compare karne ke liye best hai; exact spot price level ke
  liye nahi** — label me "Perp" isiliye saaf likha hai.
- OKX perp history ~Mar 2024 se (630 daily bars test time); usse purani dates par labelled HistData
  archive aayega.
- Volumes venue-wise alag units me hote hain (contracts vs tokens) — table me jaise mile waise diye.

### Test results (add hone ke baad)

- API: `OKX:XAUUSDT` saare 13 TFs (1m–1M) HTTP 200, source `OKX · XAUUSDT Perp`, 1000 bars
  (1d: 630, 1w: 91, 1M: 21 — retention ke hisaab se), last-100 zero-vol **0 har TF par**, quality
  missing=0. Window recent 1m → OKX (860 bars); window 2019 → `HistData · Gold Spot` labelled;
  range 3d/15m → 288 bars exact, range 1d/1m → 1441 bars. Ticker OKX 3623.5 (perp premium visible,
  honest).
- Browser (Playwright asli clicks): Symbol Search me `OKX:XAUUSDT` row ("Gold Perp · XAU-USDT-SWAP",
  badge OKX) mila, click par chart load hua — legend `OKX · XAUUSDT Perp · OKX`, name
  `OKX · Gold Perp · XAU-USDT-SWAP`; XAUTUSDT wapas load karke UI regression confirm. JS errors NONE.
- Regression: XAUUSD → Pax Gold, XAUTUSDT/PAXGUSDT/BTC → Binance, `OANDA:XAUUSD` badge, aur
  `OANDA_LIVE:XAUUSD` bina-key message — sab pehle jaisa hi ✔. `node --check` OK; md5 disk==served
  (`server.py 55bde4c5…`, `index.html 64474018…`). ZIP standing instruction se nahi bheja.

## Section 37 — Aur free feeds test + GATE / BITGET / MEXC perp symbols ADD (additive)

**User rule is round me:** jo source actually free + working + XAUTUSDT se clean mile, **sab add
karo** alag labeled symbols ke roop me; dead/paid/auth-walled/worse sources skip karo exact reason
ke saath. Existing `XAUUSD`, `OANDA:XAUUSD`, `FOREXCOM:XAUUSD`, `FXCM:XAUUSD`, `XAUTUSDT`,
`OANDA_LIVE:XAUUSD` (§35), `OKX:XAUUSDT` (§36), `PAXGUSDT` search entry (§35) — sab untouched.

### Metrics (live test, 2026-12-29 ~09:15 UTC — last 100 completed 1m candles)

| Source | Missing | Zero-vol | Flat | Jumps >$1 | Verdict |
|---|---|---|---|---|---|
| Binance XAUTUSDT (baseline) | 0 | 3 | 9 | 23 | — |
| Binance PAXGUSDT | 0 | 1 | 9 | 30 | existing, search me hai (§35) |
| OKX XAU-USDT-SWAP perp | 0 | 0 | 0 | 30 | **Added §36** |
| **Gate XAU_USDT futures** | 0 | **0** | **0** | 34 | **ADDED §37** |
| **Bitget XAUUSDT perp** | 0 | **0** | **0** | 35 | **ADDED §37** |
| **MEXC XAU_USDT perp** | 0 | **0** | **0** | 36 | **ADDED §37** |
| Hyperliquid PAXG | 0 | 47 | 74 | 26 | worse than XAUT → skip |
| Dukascopy ticks (Dec-28 14:00 UTC hour, 33,807 ticks) | 0 | 0 | 0 | 30 (60 bars) | clean par LIVE NAHI (neeche) → skip |

### TESTED vs ADDED vs SKIPPED (exact reasons)

**ADDED is round me (public REST, no key/login):**
- `GATE:XAUUSDT` — "Gold Perp · XAU_USDT Futures" (badge GATE). Gate futures candlesticks +
  ticker. 1m/3m/5m/15m/30m/1h/4h native, 45m/2h/3h aggregate, 1d native, 1w daily se aggregate,
  1M native 30d (calendar-month aligned mila). Retention ~350 daily bars.
- `BITGET:XAUUSDT` — "Gold Perp (XAUUSDT)" (badge BITGET). Mix candles (granularity 1m–1M native
  plants ke saath; 45m/2h/3h aggregate) + ticker. Retention chhoti hai (daily ~90 bars) — honest
  availability, purani dates par labelled HistData fallback.
- `MEXC:XAUUSDT` — "Gold Perp (XAU_USDT)" (badge MEXC). Contract kline (Min1/Min15/Min30/Min60/
  Hour4/Day1/Week1/Month1; Min3 MEXC par nahi → 3m/5m Min1 se aggregate) + ticker.
  Retention ~216 daily bars.

**Pehle se added (is round me re-verified, untouched):** `OKX:XAUUSDT` (§36), `OANDA_LIVE:XAUUSD`
(§35, user ki "OANDA_DEMO" wali hi cheez — naam purana stable rakha), `PAXGUSDT` Symbol Search (§35).

**SKIPPED — exact reasons:**
- **Bybit** (spot PAXGUSDT + perp XAUUSDT): `api.bybit.com` aur `api.bytick.com` dono se **403
  CloudFront geo-block** is network par — verify nahi ho paye.
- **Capital.com Demo API:** bina credentials `{"errorCode":"error.null.client.token"}` (HTTP 400) —
  demo account + API key chahiye (session login flow); yahan se testable nahi.
- **Pepperstone / IC Markets cTrader Open API:** authenticated app access-token chahiye hota hai;
  koi public unauthenticated quote/candle endpoint nahi — auth wall.
- **Twelve Data:** demo key par XAU/USD → **401** ("demo key sirf familiarity ke liye"); apni free
  key lagegi — bina key verify nahi ho paya.
- **Finnhub:** bina key **401** "Please use an API key".
- **KuCoin futures:** contract `XAUUSDTM` **exist hi nahi karta** (404000) — gold perp listed nahi.
- **Hyperliquid:** `XAU` coin HTTP 500 (instrument nahi); `PAXG` coin mila par last-100 me
  **47 zero-volume / 74 flat** — XAUTUSDT (3/9) se **worse** → rule ke hisaab se skip.
- **Kraken PAXGUSD / OKX PAXG spot / Gate PAXG spot:** §36 me tested — 67/51/82 zero-vol, XAUT se
  worse → skip (dobara add nahi kiye).
- **Swissquote:** bboquotes snapshot dobara live mila (bid/ask ~3613.8/3614.5), lekin saare
  historical/candles URL patterns **404** — ye sirf quote snapshot hai, candle feed nahi; isiliye
  `SWISSQUOTE:XAUUSD` candle symbol nahi banaya (snapshot-polling se candles banana is stateless
  server par restart-par-gap wala fragile hota).
- **Dukascopy:** ticks Dec-28 14h hour par **0 zero / 0 flat** (XAUT same hour: 0/2) — spot ke liye
  sabse saaf. LEKIN live-proof: 09:17 UTC par **current hour (09h) file 404**, pichla complete hour
  (08h) mila → data **15–75 minute delayed** hota hai, live 1m feed nahi banti. Isiliye skip —
  jhootha "live" label nahi lagaya. (Native M1 file bhi agle din publish hoti hai, §36.)
- **TradingView unofficial WS (tvDatafeed/tradingview-ta style):** `data.tradingview.com` wss
  handshake is network se **fail** ("did not receive a valid HTTP response"; curl upgrade par bhi
  koi response nahi) — libraries isi endpoint par chalti hain, yahan se verify hi nahi ho paya;
  upar se §36 wali ToS/stability concerns. Skip.

### Backend/Frontend changes (sirf additive)

- `server.py`: `gate_fetch/bitget_fetch/mexc_fetch` + `gate_klines/bitget_klines/mexc_klines` +
  shared `_newperp_window/_newperp_range` (venue pehle; cover na kare to labelled HistData/Yahoo
  archive — koi mixing nahi). Live/window/range/ticker teeno me alag branches; `_sym24` quality me
  teeno. Do API quirks handle ki gayi (test me mili): Gate ek page me ~100 bars deta hai (isliye
  `to`-cursor pagination, aur future `to` clamp), MEXC ek response me limited bars deta hai
  (isliye 200-bar windows + last-timestamp cursor).
- `static/index.html`: U_RAW me 3 entries (`GATE:XAUUSDT`, `BITGET:XAUUSDT`, `MEXC:XAUUSDT`),
  gold category + Random-Bar deep list me add, badge colors. Existing koi entry/UI line nahi badli.

### Test results

- API: teeno naye symbols live 1m → HTTP 200, 1000 bars, **last-100 zero-vol 0** (XAUT isi time 3);
  saare TFs spot-check OK (Gate 1M n=12 calendar, Bitget 1M n=4 short retention honest, MEXC 1M n=8);
  window recent → venue (860 bars), window 2019 → `HistData · Gold Spot` labelled; range 3d/15m →
  288 bars exact teenon par. Tickers: GATE 3620.0 / BITGET 3618.3 / MEXC 3619.0 (OKX 3618.8,
  XAUUSD spot-proxy 3593.8 — perp premium ~$25 sab par consistent).
- Browser (Playwright asli clicks): search "XAUUSDT" me GATE/BITGET/MEXC/OKX chaaron rows dikhe;
  MEXC row click → `MEXC · XAUUSDT Perp · MEXC` load; XAUTUSDT wapas load confirm; JS errors NONE.
- Regression: XAUUSD→Pax Gold, XAUTUSDT→Binance, OKX §36 intact, `OANDA_LIVE` bina-key message
  intact, health OK. `node --check` OK; md5 disk==served (`server.py 27c07ec1…`,
  `index.html 7d09d211…`).

### UI me switch kaise karein (compare karne ke liye)

1. Top-left symbol box par click karo (ya search box) → Symbol Search khulega.
2. `GATE` / `BITGET` / `MEXC` / `OKX` / `XAUT` / `PAXG` type karo → row par click → chart usi feed
   par switch ho jayega (timeframe jo chal raha hai wahi rahega — 1m select karke compare karo).
3. Fast switching ke liye watchlist me teeno add kar lo (right sidebar + button), phir ek click me
   feed badlegi. Har feed ka asal source label chart legend ke neeche **srcLabel** me dikhta hai
   (e.g. `Gate.io · XAUUSDT Futures · GATE · 1m`).
4. Dhyaan rahe: chaaron perps (~$3,618–3,622) spot-tokens (XAUT ~$3,605 / PAXG ~$3,594) se ~$20–25
   premium par hain — **smoothness compare karo, price level nahi**. Spot level chahiye to XAUT/PAXG
   ya key ke saath OANDA_LIVE hi sahi rahega.

ZIP standing instruction se nahi bheja.

## Section 38 — Symbol Search rows me `+` Add-to-Watchlist button (additive, frontend only)

**User requirement:** Symbol Search modal ki **har row** ke right side (broker badge ke next to)
compact `+` button (`aria-label="Add to watchlist"`). Row-click behavior bilkul waisa hi rahe
(chart load + modal close). `+` click modal band na kare, chart switch na kare — symbol existing
watchlist path se add ho, localStorage persist ho, toast aaye, sidebar live refresh ho. Pehle se
watchlist me ho to `✓` checked state. Keyboard accessible, row-open accidental trigger nahi.
Existing symbols/search/watchlist/UI untouched. **Sirf `static/index.html` badla; `server.py`
bilkul nahi.**

**Kya add hua:**
- CSS: `.sr-add` (24px compact button, border-radius 6px) + hover + `.in` (checked: teal) states.
- Row render (`srAddBtn()` helper): har normal row aur custom-ticker row ke badge ke baad
  `<button class="sr-add" data-add="<SYMBOL>" aria-label="Add to watchlist" title="...">+</button>`;
  watchlist me pehle se ho to `✓` + class `in` + title "In Watchlist — click to remove".
- Events (container #srModalList): **capture-phase mousedown** par `.sr-add` par stopPropagation
  (row ka mousedown chart-load handler kabhi fire nahi hota); **click** par stopPropagation +
  `toggleWatchlistSr()` — existing primitives hi use hote hain (`watchlist` array +
  `saveWatchlist()` localStorage + `renderWatchlist()` sidebar + `refreshTickers()` live prices;
  remove par sidebar wale `×` jaisa `delete tickData[s]`). Toast: `Added <SYMBOL> to Watchlist`
  / `<SYMBOL> Watchlist se hataya gaya`. Dusra click = remove (toggle) + button state in-place
  update (modal band nahi hota, list re-render nahi hoti).
- Keyboard: button asli `<button>` hai (Tab-focusable, Enter/Space native activate); container
  capture keydown/keyup guard Enter/Space par propagation rokta hai taaki row-select/shortcuts
  accidental fire na hon — focused `+` par Enter dabane se sirf add/remove hota hai.

**Test results (Playwright, asli mouse/keyboard — 19/21 pehli run + follow-up):**
- OANDA:XAUUSD row: `+` click → modal open hi raha, chart nahi badla (BTC/USDT hi raha), toast
  "Added OANDA:XAUUSD to Watchlist", localStorage + sidebar me add, button `✓`; dusra click →
  remove toast + localStorage saaf + button wapas `+`, modal phir bhi open.
- Focused `+` par keyboard **Enter** → add hua, modal/chart unchanged (row-open nahi hua).
- Custom ticker `ZZTEST123` (koi match nahi → CUSTOM row): `+` se add hua, modal open raha.
- Row **body** click regression: GC=F row click → modal band + chart load (purana behavior intact);
  Escape close bhi intact.
- GC=F (`=` wala symbol): pehli run me 2 "FAIL" aaye jo **test-artifact** nikle — GC=F app ki
  default watchlist me pehle se hota hai aur startup par force-add hota hai (purana code:
  `["XAUUSD","GC=F"]...unshift`), isliye button pehle se `✓` tha aur mera click sahi tareeke se
  **remove** kar gaya. Follow-up mini-test me confirm kiya: remove ke baad dusra click →
  "Added GC=F to Watchlist" toast + localStorage + `✓`, modal open. Reload ke baad bhi state
  persist + `✓` sahi dikha.
- JS errors NONE; `node --check` OK; md5 disk==served (`index.html 9ffda564…`).
- Broken kuch nahi: search filter, broker tabs, keyboard ↑↓/Enter selection, custom-symbol open —
  sab pehle jaisa.

ZIP standing instruction se nahi bheja. Deploy ke liye sirf `static/index.html` upload hoga
(server.py is round me unchanged hai, par purane sections ke saath deploy karte waqt dono latest
lena sahi rahega).

## Section 39 — Favorite Drawing Tools (star + floating Favorites Toolbar, additive)

**User requirement:** har drawing tool ke flyout row par right-side star (☆/★, hover-par visible,
favorited par filled), click se favorite toggle + localStorage persist; ≥1 favorite par chart ke
upar draggable floating Favorites Toolbar (⋮⋮ grip, x/y persist, horizontal/vertical toggle);
icon click = existing activation path (Stay/Escape/auto-reset rules intact). Existing tools,
flyouts, shortcuts, UI untouched. **Sirf `static/index.html` badla.**

**Kya add hua:**
- **Star:** `buildFlyouts()` template me har `.fly-item` ke right side `<button class="fav-star">`
  (name ke baad, ✓ se pehle). CSS: hover par opacity 1, plain star ka halka muted rang;
  favorited par hamesha visible + gold ★ (`.on`). Click capture-phase handler se rukta hai
  (mousedown + click dono) — flyout band nahi hota, tool switch nahi hota, sirf toggle hota hai.
  Favorites `localStorage["tv_fav_tools"]` (array of tool ids) me persist.
- **Floating bar (#favBar):** chartWrap ke andar JS-created; 0 favs par hidden, ≥1 par open.
  Grip `⋮⋮` (pointerdown drag, floatBar wala proven pattern + clamped to chart area; position
  `tv_fav_bar {x,y,vert}` me mouseup par save; resize par re-clamp). Orientation: ⇄/⇅ button
  **aur** bar par right-click dono toggle karte hain, persist hota hai. Icons `TOOL_ICONS` se,
  tooltip = tool name. Click → `activateGroupTool(group, id)` (wahi existing path — Stay toggle,
  auto-reset, Escape/right-click cancel sab same rahenge). Active highlight `setMode()` hook se
  har mode-change par sync (`syncFavBarActive()`) — cursor-group (cross/dot/arrow), eraser, aur
  baaki modes ke liye sahi tool highlight hota hai.
- **Drag safety:** drag start par chart pan/scale temporarily OFF (`handleScroll/handleScale:
  false`), mouseup par purani options restore. **Test me bug mila aur fix hua:** `chart.options()`
  ka returned object reference hota hai jo `applyOptions` se mutate ho jata hai — isliye snapshot
  ab **JSON deep-copy** se liya jata hai (bina iske restore disabled-state hi wapas lagata tha).

**z-index decision (test evidence ke saath):** pehle bar `z-index:150` rakha (flyouts se upar,
spec-wording ke hisaab se) — lekin test me bar ke parked hone par wo flyout rows ke star buttons
ko **physically block** kar raha tha (Playwright click intercepted timeout). Isliye final z-index
**65** hai: canvas + purane floatBar (60) se upar, left-drawbar stacking-context wale flyouts
(120) se neeche taaki stars hamesha clickable rahen, aur modals (`.modal-back` 300, Symbol Search
500) se neeche taaki modals kabhi block na hon. Existing floatBar (z60) bhi isi layering par hai —
consistent rakha hai.

**Test results (Playwright, asli mouse/keyboard/drag):**
- 0 favs par bar hidden (`display:none`) ✓; trend flyout hover-open, star ☆ present,
  row-hover par opacity 1, favorited star hamesha visible (plain star sirf hover par) ✓.
- Star click: flyout **open hi raha**, mode **nahi badla**, bar dikha, `tv_fav_tools` me "trend",
  star ★ gold ✓. Dusra tool (fib) add → bar me 2 icons ✓.
- Fav-bar icon click: mode=trend, button `.active`, flyout band (existing rule) ✓; Escape →
  cursor + active cleared ✓ (setMode hook). Fav-bar se trend draw karke auto-reset cursor
  (Stay OFF default) verified ✓.
- Grip drag: bar move hua, drag ke dauran `handleScroll.pressedMouseMove=false`, mouseup par
  **restore** (deep-copy fix ke baad PASS, pehle FAIL mila tha — upar dekho), position
  `tv_fav_bar` me saved ✓. Orientation button → vertical, bar right-click → wapas horizontal ✓.
- Persistence: reload ke baad bar (2 tools) + filled stars wapas mile ✓; dono unfavorite →
  bar hidden ✓.
- Regression: normal fly-item click (ray) → activate + flyout close ✓; Escape ✓; Symbol Search
  modal favbar ke upar (center-point hit = modal) ✓. JS errors NONE; `node --check` OK;
  md5 disk==served (`index.html 344a4facc…`).

ZIP standing instruction se nahi bheja. Deploy ke liye is round me bhi sirf `static/index.html`
upload hoga (server.py unchanged is round me).

## Section 40 — Quick Change Interval popup (digit key, additive)
- **Trigger:** chart focused ho aur digit `0–9` press ho (Ctrl/Alt/Meta ke bina) to centered dark
  **Change interval** popup turant khulta hai — digit pehle se input me, focus input par, cursor end par.
  Popup existing `.modal-back` + `.goto-card` pattern reuse karta hai (z-index 500), lekin card hamesha
  dark rehta hai (light theme me bhi `#ciModal` ID-specificity se dark `#171b26` background force hai —
  test me computed `rgb(23,27,38)` verified).
- **Guards (existing global keydown flow reuse):** typing INPUT/TEXTAREA/SELECT ho, koi bhi
  `.modal-back.open` ho (Symbol Search, Settings, Go-to-Date picker `replayJumpPop` — sab band hote hain),
  ya `contenteditable` focused ho, ya bar-picking chal rahi ho — popup nahi khulta. Saare protected
  shortcuts pehle jaise hi hain aur popup branch se pehle handle hote hain: `Ctrl+K`, `Alt+R`, `Space`,
  `ArrowRight`, `Delete`, `Ctrl+Z`, `Escape`.
- **Shortcut note:** pehle `1–9` keys seedha preset TF switch karti thi. Ab TradingView style me digit
  popup kholta hai; preset bhi ek Enter se wahi existing `loadSymbol` path leke apply hota hai (+ button
  highlight). Baaki saare shortcuts bilkul untouched.
- **Parser (`parseCiValue`):** bare number = minutes (`1`→`1m`, `50`→`50m`, `90`→`90m`); suffix
  `m`=minutes, `h/H`=hours, `d/D`=days, `w/W`=weeks, `M`=months (sirf `1M/3M/6M/12M` valid). Live helper
  label input ke neeche banta hai (`50` → `50m — 50 minutes`, `90m` → `90 minutes`, `5h` → `5 hours`).
  Minutes jo seedha preset bante hain wo preset label par normalize hote hain (`60`→`1h`, `1440`→`1d`,
  `10080`→`1w`) taaki existing button highlight mile. Invalid (`0`, negative, `1.5`, galat suffix,
  khaali, >525600 minutes) par popup ke andar inline laal warning dikhti hai, popup khula rehta hai,
  chart bilkul nahi badalta.
- **Close:** `Enter` (apply ke baad), `Escape`, Cancel/× button, ya bahar backdrop click. Input ke andar
  `Escape` sirf popup band karta hai (global drawing-cancel nahi chalta).
- **Backend custom aggregation (`_custom_tf_bucket`):** preset TFs kabhi is path par nahi aate.
  Custom TF → (nearest smaller base preset, TOTAL minutes) map hota hai: `<60m` → `1m` base;
  ghante-divisible → `1h` base; din-divisible → `1d` base; baaki `1m`/`1h` (jaise `90m` → `1m` base,
  `50m`/`7m`/`10m` → `1m`). `aggregate()` ko hamesha total minutes milte hain.
  - Live (`get_klines`): pehle base-TF range se ~120–1000 custom candles lene ki koshish (base bars
    ≈12k tak cap, taaki perp venues par bhi paginated fetch slow na ho), kam pade to live base
    aggregate fallback. Source label wahi rehta hai jo base fetch ka hai — koi mixing nahi.
  - Window (`get_klines_window`) aur Range (`get_klines_range`): base-preset window/range lekar
    aggregate — saare existing source rules (perp venue pehle, labelled deep archive fallback) jaise ke taise.
    `quality_of` custom TF ke liye bhi total-minutes se missing-interval count deta hai. Bare API
    `interval=50` bhi minutes ki tarah chalta hai.
- **Replay preservation:** `loadSymbol` ka existing `replayAnchor` flow hi use hota hai — replay on ho
  to cut-point timestamp yaad rehta hai; custom data me anchor us bucket me map hota hai (bucket start
  ≤ anchor < bucket end), anchor live-range se bahar ho to window fetch se wahi purani date par replay
  wapas khulta hai. Future candles replay logic pehle jaisi hi chhupata hai — koi leak nahi.
- **Legend/badge:** top-left OHLC legend aur neeche source badge (`srcLabel`) dono custom TF dikhate
  hain (`BTC/USDT · 50m · BINANCE`, `· 50m`). Custom TF par koi preset button active nahi hota (sahi hai);
  preset par wapas jaane par button highlight wapas aa jata hai. `TF_SECONDS` me custom TF inject hota
  hai (startup-restore par bhi) isliye replay-step/range-preset jaise saare hisaab sahi rehte hain.

**Test results:**
- API (XAUUSD): `50m` n=241 missing 0, `90m` n=134, `7m` n=1001, `10m` n=1001, `5h` n=1001, `24h` n=1000,
  `60m` n=1000 — sab Pax Gold, bucket diffs exact (3000/5400/420…). `3d` n=985 / `2w` n=688 labelled
  Yahoo GC=F par gaye (Pax listing chhoti hai — honest labelled fallback, note ke saath).
  BTCUSDT `50m` n=241; MEXC perp `50m` n=241 venue source se hi. Window `50m` n=61, 10-day range n=289.
- Browser (Playwright, asli keyboard): digit `5` → popup open, value `5`, focused, cursor end ✓;
  `0` type → helper `50m — 50 minutes` ✓; Enter → `50m` applied (n=241, diff 3000s, legend + badge
  `50m`, loader band) ✓ (`/tmp/ci_50m_done.png`); invalid `0` → inline warning, popup open, TF/chart
  intact ✓ (`/tmp/ci_invalid.png`); Escape close ✓; outside-click close ✓; Symbol Search guard ✓;
  preset `15` → button highlight ✓; `90m` ✓; `7m` ✓.
- Replay: 7m par replay ON (anchor time note ki gayi) → popup se `50m` switch → replay ON hi raha,
  naya cut-point anchor wale bucket me hi mila ✓ (`/tmp/ci_replay50m.png`). Reload par `50m` restore ✓.
- Shortcut smoke (Alt+R, ArrowRight, Delete, Ctrl+Z) — koi page error nahi. Pehle full run ke 2 FAIL
  test artifacts nikle: ek check loader band hone se pehle snapshot liya gaya tha (follow-up proper-wait
  run me PASS), dusra sandbox me Binance WS handshake 451 (geo-block, baseline 15m par bhi aata hai;
  REST poll fallback se live update chalta hai). `node --check` OK, `py_compile` OK,
  md5 disk==served (`index.html a4626625…`, `server.py dbd91820…`). Popup dark computed-style verified.
- Process note: is round me ek baar `server.py` ke tail par duplicate fragment mila tha (same-file
  parallel-edit race ka artifact) — wapas clean karke `py_compile` + full tests phir se PASS kiye gaye.

ZIP standing instruction se nahi bheja. Deploy ke liye is round me **dono** files upload hongi
(`server.py` root par + `static/index.html`).

## Section 41 — Right-axis candle countdown badge (additive, legend timer untouched)
- **Badge (#axisCd):** `#chartWrap` me naya lightweight HTML div (absolute, `pointer-events:none`,
  z-index 8, height 17px, neeche wale corner halke rounded). Right price axis ke upar float karta hai,
  theek live price label (pill) ke neeche chipka hua — upar wala pill Lightweight Charts ka built-in
  last-price label hai, neeche wala humara countdown pill, dono milke ek pill jaise dikhte hain.
- **Position (dynamic):** Y = `mainSeries.priceToCoordinate(lastClose)` + 11px (price pill ke bottom
  par chipka); X = `chart.paneSize().width` (pane ke right edge = axis ki shuruaat); width =
  `mainSeries.priceScale().width()` (axis ki chaudai, price digits badalne par bhi sahi). Heikin-Ashi
  chart type par transformed close (avg) coordinate use hota hai.
- **Color:** last candle ke direction par wahi palette jo series use karta hai (`pal()`):
  close ≥ open → up color (green `#26a69a`), warna down color (red `#ef5350`). Line/Area chart par
  label wala blue `#2962ff`. Chart Settings me candle colors badlo to badge bhi saath badlega.
- **Text/format:** `left = (lastCandle.time + tfSeconds) − now` (floor seconds), format timeframe par:
  intraday `MM:SS`, 1h+ `HH:MM:SS`, daily+ `DD:HH`. Top-left legend wala `⏳` timer bilkul untouched
  hai (same `updateCountdown`), dono ek hi last-candle se bante hain isliye sync rehte hain.
- **Smooth sync:** `requestAnimationFrame` loop har frame position+text refresh karta hai (scroll/zoom/
  resize/new tick sab par chipka rehta hai), plus `subscribeVisibleLogicalRangeChange` aur
  `subscribeSizeChange` subscriptions. Text asli seconds par har second badalta hai.
- **Auto-hide:** Bar Replay ON ho ya historical `windowView` ho (replay historical hai), last-price
  label setting OFF ho, Chart Settings countdown toggle OFF ho (legend bhi isi se band hota hai), ya
  price visible vertical range se bahar chala jaye (`y < 0` ya badge pane ke neeche nikal jaye), ya
  candle stale ho (`left` 0..tfSec ke bahar — market band/weekend) — badge `display:none` ho jata hai.

**Test results (Playwright, 15/15 PASS):**
- Load par badge visible, text `MM:SS` (15m par exact seconds expected se match), background candle
  direction ke barabar (green tick par verified) ✓. Y = priceToCoordinate+11, X = pane width,
  right edge = chartWrap right edge (axis ke andar) ✓. Legend `⏳` timer present ✓ (`/tmp/axis_cd.png`).
- Horizontal scroll ke baad bhi aligned ✓; purane bars visible karke price ko vertical range se bahar
  bhejne par badge hide, `resetChartView()` par wapas visible ✓.
- Bar Replay ON → badge hidden (screenshot `/tmp/axis_cd_replay.png`), exit replay → visible wapas ✓.
- `1h` par `HH:MM:SS` format, `1d` par `DD:HH` format (red candle par laal badge, `/tmp/axis_cd_daily.png`) ✓.
- Viewport resize (1400→1050) ke baad bhi right-edge alignment sahi ✓. Page errors NONE.
- Regression: Section 40 follow-up (50m popup flow) dobara PASS — koi interference nahi.
  `node --check` OK; md5 disk==served (`index.html d50ab360…`, `server.py dbd91820…` unchanged).

ZIP standing instruction se nahi bheja. Is round me sirf `static/index.html` badla hai (server.py
§40 wala hi hai — agar §40 abhi deploy nahi hai to deploy time dono files upload hongi).

---

## Section 42 — Long/Short Position: full TradingView parity (additive only)

Purane saare drawing tools, Bar Replay logic, HistData archive, data sources aur UI features
bilkul untouched — sirf Long Position aur Short Position tools upgrade/add hue.

**3-click placement (TradingView jaisa):**
- **Long:** click 1 = Entry price/start time, click 2 = Target/TP (Entry ke upar), click 3 = Stop/SL (Entry ke neeche).
- **Short:** click 1 = Entry, click 2 = Target/TP (Entry ke neeche), click 3 = Stop/SL (Entry ke upar).
- Double-click / Enter se early-finish — default R:R (default 1:2) se missing level auto-fill.
  Guards hamesha `TP > Entry > SL` (Long) / `SL > Entry > TP` (Short) rakhte hain, boxes kabhi invert nahi hote.

**Interactive handles + chart lock:** hover/selection par 6 circular handles — TP edge (`ns-resize`),
SL edge (`ns-resize`), Entry line (`ns-resize`, sirf Entry badalta hai), right edge (`ew-resize`, duration/endTime),
interior (`grab`/`grabbing`, poora position time+price me move). Handle/box par mousedown → chart pan/zoom-scroll
disable, mouseup par clean restore.

**Live labels (TV format):**
- `Target: <price> (+<pts> pts, +$<money>, +<pct>%)` — profit zone ke andar top-left.
- `Stop: <price> (+<pts> pts, +$<money>, +<pct>%)` — loss zone ke andar bottom-left.
- Entry line ke middle me dark **R:R badge** (`R:R 1:2.00`).
- Box chhota ho to auto-compact/hide mode (measured text width + zone height check) — text kabhi overlap/overflow nahi karta.

**Position Settings modal (gear icon ya double-click se khulta hai) — 3 tabs:**
- **Style:** Target fill color+opacity, Stop fill color+opacity, Entry/Target/Stop line colors + widths, borders show/hide.
- **Inputs:** Account Size, Risk mode (`%` / Money) + value, Entry/Stop/Target price **ya** pips/points me edit,
  computed Position Size/Units + Risk $ live, live R:R readout.
- **Text:** price labels, pips/points, money/account % show/hide, compact labels toggle, font size (9–16).
- **Save as Defaults** button — settings `tv_pos_defaults` (localStorage) me save, naye positions par auto-apply.
- Per-object overrides bhi `localStorage` me persist; **Cancel = full revert, OK = ek hi Undo entry**
  (`Ctrl+Z`/`Ctrl+Y` Undo/Redo poori tarah kaam karta hai).

**Data-model upgrade (backwards-compatible):** naya `posV=2` model — p1=Entry, p2=TP, p3=SL.
Purane saved drawings (p1=Entry, p2=SL + `tpPrice`/`rr` fields) geometry bilkul same rakhte hue
auto-migrate hote hain jab drag/modal/RR-change ho. Lot calc: gold/GC contract size 100, baaki symbols par units (labelled approx).

**Test results (Playwright, 26/26 PASS — `/tmp/test_pos42.py`):**
- Long/Short 3-click creation sahi levels + R:R 2.0 ✓; double-click early-finish default-RR fallback ✓.
- TP/SL/Entry/right-edge/body drags — har handle sirf apna level badalta hai, pan lock ON/OFF sahi ✓.
- Gear + double-click se modal khulta hai; Inputs calculator `0.4991 units · Risk $400.00` sahi ✓;
  pips mode se Stop apply ✓; Save as Defaults persist ✓; Cancel revert ✓; Undo/Redo ✓; Escape close ✓.
- Legacy (Section 29 wala) drawing migration — TP/Entry/SL values bilkul same ✓.
- Compact mode flag + draw ✓; trend-line 2-click aur Section 40 digit-popup regression PASS ✓; page errors NONE.
- `node --check` OK; md5 disk==served (`index.html 551f615e…`, `server.py dbd91820…` unchanged).
  Screenshots: `/tmp/pos_long.png`, `/tmp/pos_modal.png`, `/tmp/pos_compact.png`, `/tmp/pos_handles.png`.

ZIP standing instruction se nahi bheja — jab user maangega tab banega. Is round me sirf
`static/index.html` badla hai (server.py §40 wala hi hai).

---

## Section 43 — Rectangle/box tools: future-space dragging (TradingView parity)

Purane saare drawing tools, Bar Replay logic, HistData archive, data sources aur UI features
bilkul untouched — sirf coordinate conversion + Rectangle (aur box-based) drag behaviour fix hua.

**Root cause:** Lightweight Charts ka `coordinateToTime(x)` last candle ke right whitespace me
`null` deta hai, aur `timeToCoordinate(t)` data-range ke bahar ke times par `null` — isiliye
right-side drags last candle par clamp/snap ho jate the. Strong magnet bhi future time ko
nearest (last) candle par snap kar deta tha.

**Future-safe mapping (naye helpers):**
- `barIntervalSec()` — last candles ke diffs ka median (data se actual interval; fallback TF seconds).
- `barSpacingPx()` — is vendored LW build me public `barSpacing()` getter nahi hai, isliye spacing
  adjacent candles ke coordinate-difference se exact current value me milta hai.
- `xToTimeSafe(x)` — pehle native `coordinateToTime`; `null` ho to barSpacing extrapolation:
  future ke liye `t = lastBarTime + round((x - lastX)/spacing) * interval`, past ke liye first-bar
  anchor se symmetric. Price-axis area par click ab bhi ignore (purana behaviour).
- `drawX(t)` — data-range ke bahar ab `null` ki jagah bar-spacing linear extrapolation deta hai
  (in-range nearest-candle anchoring bilkul same). `eventTP` ab `xToTimeSafe` use karta hai,
  isiliye creation clicks, previews, generic handle/move drags aur Long/Short drags — sab
  future whitespace me kaam karte hain. `snapTP` whitespace me time/price snap nahi karta.

**Rectangle handles (additive):** selected Rectangle par ab 4 edge-mid handles bhi draw hote hain
(right/left/top/bottom) — right-mid sirf endTime/time badalta hai, price untouched. Handles ke
cursors TradingView jaise: right/left edges `ew-resize`, top/bottom `ns-resize`, corners
`nesw-resize`/`nwse-resize`, body `grab`. Whole-box body drag dono points ko equally past/future
me move karta hai — mouseup par koi snap-back nahi.

**Right-offset auto-scroll guard:** rect/circle/triangle drag ya Long/Short width/body drag ke
dawran mouse pane ke right edge (26px) ke paas ho to viewport gently right expand hota hai
(`scrollToPosition(+1)`, throttled 70ms) — box smooth future me extend hota rehta hai.

**Persistence:** exact future `endTime`/points `localStorage` me save hote hain; reload, timeframe
switch (15m→5m test me verified) aur Undo/Redo (`Ctrl+Z`/`Ctrl+Y`) ke baad bhi exact values intact.

**Test results (Playwright, 21/21 PASS — `/tmp/test_rect43.py`):**
- Rectangle 2nd click future whitespace me — p2.time > lastBarTime, drawX round-trip exact ✓
  (screenshot `/tmp/rect_future.png` — right edge last candle se aage, edge-mid handles visible).
- Right-mid handle: `handleHit==2`, hover cursor `ew-resize`, top-right corner `nesw-resize` ✓;
  drag se sirf right point ka time aage badha, price + dusra point untouched ✓.
- Corner-handle drag aur whole-box body drag future me — dono points equal delta, prices same ✓.
- Reload persistence exact ✓; TF switch 15m→5m par future end intact + drawX non-null ✓
  (`/tmp/rect_future_5m.png`); Undo/Redo exact values ✓.
- Long Position width-handle drag future me — endTime > lastBarTime ✓ (`/tmp/pos_future.png`).
- Units: `xToTimeSafe == last + 5×interval` exact; strong magnet future time snap nahi karta;
  axis-area click ignored ✓. Trend 2-click + §41 countdown badge regression PASS; page errors NONE.
- Section 42 regression suite dobara run: sab PASS, 0 fails ✓.
- `node --check` OK; md5 disk==served (`index.html 8e5e5d32…`, `server.py dbd91820…` unchanged).

ZIP standing instruction se nahi bheja — jab user maangega tab banega. Is round me sirf
`static/index.html` badla hai (server.py §40 wala hi hai).

---

## Section 44 — Long/Short Position icons: TradingView-style SVGs

Koi drawing tool, flyout, settings modal ya chart feature remove/delete/replace nahi hua —
team sirf `TOOL_ICONS.long` aur `TOOL_ICONS.short` ki SVG definitions badli hain. `TOOL_ICONS`
hi single source hai: left toolbar group slot, Forecasting/Prediction flyout rows aur Favorites
bar (§39) teeno yahi se icon lete hain, isliye teeno jagah ek saath update ho gaya.

**Naya design (reference screenshot jaisa):** do horizontal parallel lines (top y=6.5, bottom
y=17.5), har line ke left end par chhota hollow circle (r=2.1, line circle ke right edge se
emanate hoti hai), aur beech me centered capital letter — Long par `L`, Short par `S`
(`<text>`, font-size 8.5, weight 600, `dominant-baseline=central` — 18–24px par crisp,
dark/light dono themes me `currentColor` se).

**Styling spec:** `viewBox="0 0 24 24"`, `stroke="currentColor"`, `fill="none"`,
`strokeLinecap/strokeLinejoin="round"`, aur har shape par `stroke-width="1.6"`
(shared `svgWrap` ka 1.8 per-element override). Active/hover/favorite states sab
`currentColor` se auto-inherit hote hain — koi hardcoded color nahi.

**Test results (Playwright, 10/10 PASS — `/tmp/test_icons44.py`):**
- Dono icons: viewBox/stroke/fill spec, 2 hollow circles, centered `L`/`S` text
  (`fill=currentColor`), saari shapes par stroke-width 1.6 ✓.
- Toolbar Prediction group slot me naya `L` icon ✓; flyout khulne par Long/Short Position rows
  naye icons ke saath (`/tmp/icons_flyout.png`, reference se match) ✓.
- Long tool active karne par svg `stroke` == `color` == rgb(41,98,255) — currentColor inheritance
  active state me verified ✓ (`/tmp/icons_active.png`).
- Favorites star se Long add karne par `#favBar` me wahi naya icon ✓ (`/tmp/icons_fav.png`).
- Icon swap ke baad Long Position tool functionality intact (3-click creation PASS) ✓;
  page errors NONE. `node --check` OK; md5 disk==served (`index.html 40a43b7b…`,
  `server.py dbd91820…` unchanged).

ZIP standing instruction se nahi bheja — jab user maangega tab banega. Is round me sirf
`static/index.html` badla hai (server.py §40 wala hi hai).


---

## Section 45 — Floating drawing toolbar: TradingView-style popovers (additive upgrade)

Koi drawing tool, Bar Replay logic, HistData archive, data source ya UI feature remove/replace
nahi hua — sirf existing `#floatBar` (jo selection par aata tha) reference screenshot jaisa
upgrade hua. Saare purane handlers/behaviour andar se wahi hain (hidden selects/inputs ke
through), isliye settings modal, Position Settings, lock/clone/delete sab pehle jaisa kaam karte hain.

**Bar (reference order):** hamesha-dark pill (`#141518`, 12px radius, subtle border, soft shadow,
dono themes me) + `⋮⋮` drag grip (kahin bhi drag karo, position clamp ke saath):
1. Template button (grid-plus) — style save/apply popover.
2. Border color (pencil + colored underline bar).
3. Fill color (bucket + checkerboard underline) — sirf fill types par.
4. Text color (`T` + underline) — text wale drawings par (rect/text/note/callout).
5. Width button — line preview + `2px` + chevron.
6. Line style button — current style preview (solid/dashed/dotted).
7. Gear settings — full drawing settings modal (Long/Short par Position Settings, §42 intact).
8. Timer-plus alert — drawing ke anchor/Entry price par real price alert (existing alert system).
9. Lock toggle, 10. Trash delete, 11. `•••` More menu — Clone / Bring to front / Send to back / Hide labels.

**Popovers (ek hi `#fbPop`, viewport-clamped, flip-up support):**
- **Width:** vertical menu `1px`–`4px`, har row me line-thickness preview, active par `✓`.
- **Style:** Solid / Dashed / Dotted rows with previews + `✓`.
- **Colors:** swatch grid (Red, Orange, Yellow, Green, Teal, Blue, Purple, Magenta, White,
  Near-Black, Grey) + rainbow custom-color input + Opacity slider
  (line ke liye naya `lineOpacity` — 100% par field removed; fill ke liye existing fillOpacity).
- **Template:** naam dekar current style `localStorage` (`tv_draw_templates`) me save, row click
  se apply, `✕` se delete.
- Popovers par `mousedown`/`click` propagation stop hai — chart pan nahi hota, accidentally band
  nahi hote; bahar click ya Escape se band. Bar par bhi mousedown stop-propagation.

**Live sync:** har change turant canvas par (underlines, width label/preview, style preview bhi
sync), `localStorage` persist, Undo/Redo (`snapshot`/`liveSnap` pattern) sab par kaam karta hai.
`hideLabels` flag rect text, fib labels, Long/Short labels+R:R badge, price-range/date-range labels
par honoured hai. Selection handles pehle jaise hi blue-bordered squares hain (§43, unchanged).

**Test results (Playwright, 29/29 PASS — `/tmp/test_float45.py`):**
- Dark pill computed `rgb(20,21,24)` + 12px radius ✓; width popover `1,2✓,3,4`, 3px apply +
  label sync ✓ (`/tmp/fb_width.png`); style popover + dotted preview sync ✓.
- Color popover: 11 swatches + custom + opacity ✓; purple apply + underline rgb match ✓
  (`/tmp/fb_color.png`); Ctrl+Z/Y exact ✓; lineOpacity 0.5 live + localStorage persisted,
  100% par field removed ✓; Escape close ✓.
- Fill teal + opacity 0.28 ✓; text button visibility + apply ✓; template save (`MyStyle`,
  saari props) + apply-restore ✓ (`/tmp/fb_template.png`).
- Alert button ne real alert lagayi (rect p1 price, `BTCUSDT`, cond above) ✓; lock toggle ✓.
- More menu: bring-to-front/send-to-back indices exact, hide-labels on/off, clone count+1 ✓;
  gear modal open/close ✓; popover bottom-right par bhi viewport-clamped ✓ (`/tmp/fb_clamp.png`).
- Trendline par fill button hidden + width apply ✓; Long par gear → Position Settings (§42 route
  intact) ✓; delete ✓; page errors NONE.
- Section 42 regression suite dobara run: sab PASS, 0 fails ✓.
  `node --check` OK; md5 disk==served (`index.html bf0d5357…`, `server.py dbd91820…` unchanged).

ZIP standing instruction se nahi bheja — jab user maangega tab banega. Is round me sirf
`static/index.html` badla hai (server.py §40 wala hi hai).

---

## Section 46 — Long/Short Position: TV pill badges + anchored coordinate locking

Koi drawing tool, Bar Replay logic, HistData archive, data source ya UI feature remove/replace
nahi hua — sirf Long/Short Position rendering upgraded hai. Saare §42 behaviours (3-click,
handles, settings modal, defaults, undo) bilkul intact hain; `Ctrl+K`/`Alt+R`/replay guards untouched.

**Visual parity (reference screenshot):**
- Long: upar soft teal/green Target zone, neeche soft red/rose Stop zone, Entry par crisp divider
  line. Short: ulta — upar red Stop zone, neeche teal Target zone.
- **Top pill badge** (box ke upar, left-aligned, solid TV colors `#089981`/`#f23645`):
  `Target: <pts> (<%>) <units>, Amount: <rewardAmt>` — Long par teal, Short par Stop badge red me upar.
- **Bottom pill badge** (box ke neeche): `Stop: <pts> (<%>) <units>, Amount: <riskAmt>` —
  Short par yahan Target badge teal me hota hai.
- **Centre pill** Entry line par (2 lines): `Open PnL: <val>, Qty: <qty>` /
  `Risk/reward ratio: <ratio>` — pill ka color PnL sign se (profit teal, loss red).
  Open PnL live last-close se har tick update hota hai; Qty = lots (gold) ya units.
- Numbers §42 Inputs settings se aate hain (Account/Risk mode) — `posCalc` units/riskAmt/rewardAmt.
  Text-tab toggles badges ko bhi respect karte hain: showMoney off → `Target: <pts>` sirf +
  centre par `Qty:` line; showPips off → pts segment gayab; compact mode me purane inside-text
  labels + mini R:R badge (chhote boxes par overlap kabhi nahi); `hideLabels` (§45) sab hide kar deta hai.
- Selection handles pehle jaise blue-bordered squares/circles left/right edges + anchors par (§42/§43).

**Anchored coordinate locking:**
- Drawings strictly market coordinates me store hote hain (p1 Entry/p2 TP/p3 SL time+price,
  `endTime`) — screen pixels kabhi freeze nahi hote. Har render par `x = drawX(time)`
  (native `timeToCoordinate` + future-whitespace extrapolation, §43) aur
  `y = priceToCoordinate(price)` recompute hota hai.
- Naya RAF view-signature loop (`chartViewSig`, §41 axisCd loop ke saath): logical range /
  scrollPosition / size / price-range / last-close badle to Long/Short boxes turant re-render —
  zoom, pan, rightOffset, resize aur live ticks par zero drift, aur Open PnL har tick live.
- Floating toolbar ka Lock button (§45) per-drawing anchor lock hai: locked position drag nahi
  hota lekin zoom/TF-switch par perfectly anchored rehta hai.

**Test results (Playwright, 18/18 PASS — `/tmp/test_pos46.py`):**
- Canvas `fillText` recording se badge strings deterministic verify: Long top
  `Target: 579.33 (1.193%) 0.3766, Amount: 218`, bottom `Stop: 265.53 (0.547%) 0.3766, Amount: 100`,
  centre `Open PnL: -68.34, Qty: 0.3766` (expected PnL se exact match <0.02) +
  `Risk/reward ratio: 2.18` ✓ (`/tmp/pos46_long.png` — reference jaisa layout).
- Short badges swapped (top Stop red, bottom Target teal), PnL sign direction-aware ✓
  (`/tmp/pos46_short.png`).
- showMoney-off / compact / hideLabels badge modes ✓.
- Anchoring: zoom-in par saare market coordinates bit-exact invariant, `xL` == `drawX(p1.time)`
  exactly (1520.679px, koi freeze nahi); pan (rightOffset) invariant; 15m→5m TF switch par anchored
  + drawX valid; 3.5s live ticks par zero drift ✓.
- Locked drag attempt → points unchanged ✓; reload persistence exact ✓; TP drag + Ctrl+Z exact
  restore ✓; page errors NONE.
- Section 42 regression suite dobara run: sab PASS, 0 fails ✓.
  `node --check` OK; md5 disk==served (`index.html f9bfc127…`, `server.py dbd91820…` unchanged).

ZIP standing instruction se nahi bheja — jab user maangega tab banega. Is round me sirf
`static/index.html` badla hai (server.py §40 wala hi hai).


## §47 — TradingView-style Right-Click Chart Context Menu (additive upgrade)

Existing context menu ko TradingView jaisa group-structured menu banaya — koi existing shortcut, Bar Replay logic, HistData archive, data source ya drawing tool remove/replace nahi kiya. Sirf `static/index.html` change hua (`server.py` untouched).

**Menu structure (hovered price + active symbol capture karke):**
- `Reset chart view` (Alt+R)
- `Copy price <price>` — clipboard + toast; `Paste` (Ctrl+V) — clipboard drawing paste
- `Add alert on <SYMBOL> at <price>...` (Alt+A) — existing alert modal prefilled (price + above/below auto)
- `Sell 1 <SYMBOL> @ <price> limit` (Alt+Shift+S), `Buy 1 <SYMBOL> @ <price> stop` — paper pending orders
- `Add order on <SYMBOL> at <price>...` (Shift+T) — order modal (side/type/qty/price prefilled)
- `Lock vertical cursor line by time` — snapped bar time par dashed vertical line + time label, `localStorage tv_cursorlock`, menu me ✓ state
- `Table view` — visible bars ki OHLCV table modal; `Object tree` — side tab activate; `Chart template ›` submenu — Save (indicators+settings snapshot, `tv_chart_templates`) / Apply hover-submenu
- Dynamic `Remove <N> drawings` / `Remove <M> indicators` — sirf count > 0 par dikhte hain, existing `trashAction`/`removeAllIndicators` + Ctrl+Z undo wiring
- `Settings...` (gear) — existing chart settings modal
- Purane ctxHit actions (Clone/Lock/Delete drawing par right-click) aur `Add horizontal line` bhi barkarar

**Paper orders:** `paper.orders` pending list — limit/stop prices cross hote hi fill (opposite position flip-close logic ke saath), Paper panel me pending rows + cancel (✕). Live ticks par `checkPaperOrders()` hook; Replay me blocked (guard barkarar). Global shortcuts bhi add: Alt+A, Alt+Shift+S (market sell at last price), Shift+T.

**Safety:** menu viewport me clamp (bottom/right flip), Escape / outside-click / action ke baad close, menu clicks `stopPropagation` — chart pan/draw kabhi trigger nahi hota. Saath me chhota fix: `#toasts` container `pointer-events:none` (toasts chart right-click block na karein) aur menu z-index 450 (toasts ke upar).

**Verification (Playwright, `/tmp/test_ctx47.py`):** menu structure/dynamic-counts, copy→clipboard exact price, paste, reset view, alert modal prefill, sell-limit/buy-stop pending + cross par fill/flip (qty 1+2), order modal qty2, cursor lock toggle+render+persist, table view (230 rows), object tree tab, template save/apply (sma50 restore), remove drawings+Ctrl+Z undo, remove indicators, settings modal, viewport clamp (right 1392≤1400, bottom 842≤850), Escape/outside-close, menu-drag no-pan, Alt+A/Shift+T/Alt+Shift+S shortcuts — **TOTAL FAILS: 0**, page errors NONE. Final md5: `index.html 796e2d14c4327a4fdac3f9725c1c6624`, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk verified.

## §48 — TradingView-style Indicator Legend (Status Line)

Top-left OHLC legend ke bilkul neeche stacked indicator status lines add ki — koi existing indicator, Bar Replay logic, HistData archive, data source ya UI feature remove/replace nahi kiya. Sirf `static/index.html` change (`server.py` untouched).

**Rows:** har active indicator ki ek compact row — short title (bold), muted-grey input params (ellipsis truncate), live last value (SMA/EMA/VWAP/PSAR/BB/ST upper fmt, RSI/Stoch 1-decimal, MACD, Supertrend ▲/▼, Volume compact). Neeche chhota `⌄` chevron — saari rows collapse/expand, state `tv_ind_legend_collapsed` me persist. Cover karta hai: Volume, SMA 20/50/200, EMA 20/50/100/9/200, VWAP, Supertrend, Parabolic SAR, Bollinger Bands, RSI, MACD, Stochastic, ATR, ICT/SMC, Sessions.

**Hover/tap actions (har row par):** 👁 eye — show/hide bina remove kiye (hidden row dim + line-through nahi, sirf dim; chart se series gayab), ⚙ gear — per-indicator Settings modal, 🗑 trash — turant remove (panel checkbox bhi sync), ••• — quick menu (Move up / Move down / Reset settings / Remove). Title par click (ya double-click) bhi Settings modal kholta hai. Touch devices par actions hamesha visible (`pointer:coarse`).

**Settings modal (naya, per-indicator):** Inputs / Style / Visibility tabs — Inputs me asal params editable (MA lengths, RSI/ATR/Stoch period, MACD fast/slow/signal, BB period+StdDev, Supertrend ATR+mult, PSAR step/max, Sessions 6 time fields) jo turant recompute hote hain; Style me line color + width (har `addLine` ab `indCol/indWid` se); Visibility me show/hide checkbox. Reset defaults button. Sab `tv_ind_style` (hidden/color/width/params) + `tv_ind_order` me persist — reload ke baad bhi barkarar (test me verify).

**Safety:** `#indLegend` wrapper `pointer-events:none`, sirf rows/buttons auto; `mousedown` propagation stop — legend par drag se chart pan ya drawing kabhi trigger nahi hota (test-verified). Trash ke baad Ctrl+Z se indicator wapas (drawings undo stack khaali ho to fallback; drawings stack priority barkarar). Eye/volume/ict/sessions hidden state `addIndicators` effective-copy, `buildAll` volume gate, `drawDrawings` ICT/Sessions gates se respect hoti hai.

**Verification (Playwright, `/tmp/test_indleg48.py`):** 6 rows structure/params/values, hover opacity=1, eye hide series 3→2 + dim + persist, title→modal, length 20→30 + reload persist, style color/width + reset, visibility tab hide/show, trash RSI + Ctrl+Z restore, ••• move up/down, more-menu reset, chevron collapse+persist, volume eye, ICT eye, sessions param 0–6, row-drag no-pan/no-draw — **TOTAL FAILS: 0** (33 checks), §47 regression bhi **0 fails**. Final md5: `index.html b689960832b857accb02b3aeb4840ebf`, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk verified.

## §49 — Settings Dialog TradingView Dark Layout (screenshot parity)

Settings modal ko user ke reference screenshot jaisa banaya — dark dialog, left icon rail (Symbol / Status line / Scales and lines / Canvas / Trading / Alerts / Events), section-caps headings, bottom-left Template select, bottom-right Cancel/OK. Koi existing setting/control remove nahi hua — saare purane controls (candle preset, bg/grid/watermark, layouts, countdown, high-low, price line, last price, scale mode, auto scale) apni IDs ke saath naye layout me barkarar hain. Sirf `static/index.html` change (`server.py` untouched).

**Symbol tab (screenshot-exact):** "Color bars based on previous close" checkbox (ON = candle color open ki bajaye prev close se decide hota hai — `mainPoint` me open=prevClose, default OFF), Body/Borders/Wick rows (checkbox + Up/Down color squares ek row me; checkbox OFF = us part ke colors Template preset se), DATA MODIFICATION — Precision select (Default/0–6, `buildAll` price format) + Timezone select (UTC/Kolkata/New York/London, existing `chartTz` system se sync, Cancel par restore).

**Status line tab (naya):** OHLC legend show/hide, Indicator legend (§48 rows) show/hide, Last values show/hide — teeno live preview + OK commit/Cancel restore ke saath.

**Trading tab (naya):** Default paper quantity — panel Buy/Sell ki starting qty, `settings.paperQtyDefault` me persist (reload par bhi). **Alerts tab (naya):** Sound on alert toggle (`checkAlerts` beep gate) + browser-notification permission button/state. **Events tab:** keyboard shortcuts reference (economic calendar abhi nahi hai — note me saaf likha hai).

**Footer:** Template select (purana candle-colors preset ab footer me, screenshot ki tarah) + Reset to Defaults + Cancel / OK (white). Preview/Cancel/OK semantics purane snapshot system se hi chalte hain — naye fields (`cs` keys, tz, paperQtyDefault) bhi snapshot me shamil.

**Verification (Playwright, `/tmp/test_settings49.py`):** 7 tabs exact labels, dark bg `rgb(23,26,34)`, har pane show, body/wick OFF→preset color + ON→custom, prev-close (series open == prev close), precision 4 via `options().priceFormat` + Default auto, tz preview + Cancel restore, legend/indicator/values toggles preview, Cancel discard (magenta + legend restore), paper qty 2.5 OK+reload persist, alert sound commit/sync, template preview + Cancel preset restore, canvas theme/layout regression, OK wick-color commit + reopen sync — **TOTAL FAILS: 0**, page errors NONE. Final md5: `index.html bb1d2702fd6ac40ddf5dd2dd349fe45a`, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk verified.

## §50 — Long/Short Position default 1:1 (Risk:Reward)

User ke kehne par: Long/Short lagate hi position **1:1** par banti hai, phir handles drag karke apne hisab se adjust kar sakte ho. Sirf `static/index.html` change.

**Kya badla:**
- `POS_DEF_BASE.defaultRR` 2 → **1** (saare `|| 2` fallbacks bhi `|| 1`: posLevels preview, normalize, early-finish, pos-modal apply, save-defaults).
- `finalizePosCreation` (ekmatra creation chokepoint — 3-click aur early-finish dono) me: normalize ke baad stop auto-mirror — `sl = entry − dir × (tpDistance / defaultRR)`. Yani aap Entry + Target click karo, Stop apne-aap 1:1 distance par lag jayega (3rd click kahan bhi kiya ho). Phir TP/SL handles drag karke kabhi bhi badlo — adjust ke baad ratio wahi rehta hai jo aapne set kiya (mirror sirf creation par ek baar hota hai).
- One-time migration: purani `tv_pos_defaults` me stored `defaultRR: 2` ho to pehli baar 1 kar diya jata hai (flag `tv_pos_rr1`); uske baad user jo bhi defaultRR save karega wahi respect hoga (test-verified).

**Verification (Playwright, `/tmp/test_pos50.py`):** migration (2→1, baaki defaults barkarar), BASE=1, Long: stop-click jaanbujh kar close rakhne par bhi SL mirror (487.61 pts dono side, badge R:R 1:1.00), SL zone drag-down → price ghata + RR 0.74 (adjust working), Short mirror + RR 1, early-finish (1 click + Enter) symmetric 1:1, stored defaultRR=2 flag ke baad respected (RR 2) — **TOTAL FAILS: 0**, page errors NONE. Final md5: `index.html f07a8937604797a1ccf1b90f590a694f`, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk verified.

## §51 — Bug fix: drawing drag ke saath chart bhi pan hota tha (drawing candle se hat jati thi)

**Reported bug:** koi bhi tool draw karke chart hilane par tool bhi hil jata tha — drawing us candle/price par chipki nahi rehti thi jahan banayi thi.

**Root cause (probe-verified):** pos-tools ke drag me `setChartPan(false)` pehle se tha, lekin regular drawings ke **move/handle drags** me nahi. `drawLayer` canvas `pointer-events:none` hai, isliye mousedown seedha LightweightCharts ko milta tha — drawing drag + chart pan **ek saath** hote the (probe: line drag par scroll 7 → −9.17, p1.time double-shift). Same issue brush/measure/zoom/eraser drags me bhi tha (stroke/measurement pan ke saath banta tha).

**Fix:** saare apne drags par `setChartPan(false)` (handle, move, brush/highlighter, Alt-measure, zoom, eraser) + har mouseup branch par restore. Document-level mouseup bhi restore karta hai (chart ke bahar release karne par bhi pan wapas ON — test-verified). Ab: empty area drag = chart pan (drawing candle par chipki rehti hai, dx=0), drawing/handle drag = sirf drawing move hoti hai, chart bilkul nahi hilta.

**Saath me mila chhota app bug (fix kiya):** §50 ke 1:1 default par pos-tool ka width-handle aur entry-handle ek hi point par aa jate hain; `posZoneAt` me entry pehle check hota tha isliye width handle unreachable tha. Ab width-handle ko priority hai (entry line-grab aur left handle se abhi bhi milti hai).

**Verification:** naya `/tmp/test_pan51.py` **TOTAL FAILS: 0** (12 checks: line/rect/handle/brush drags par scroll unchanged, empty-pan par drawing glued dx=0, bahar-release par pan restore, wheel zoom + glued after zoom). §43 regression suite bhi **TOTAL FAILS: 0** (21 checks — is dauran test ke 2 purane geometry steps bhi fix kiye: fit-range future bars include karke, floatBar stale-position se bachne ke liye deselect; app side se §43 me koi change nahi laga). §50 test bhi 0 fails. Final md5: `index.html 078046706260c5305dbfc4fb24c4a8a5`, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk verified.

## §52 — Body/fill hold-drag = chart pan (tool nahi hilta, sirf handles se adjust)

**Reported behavior:** kisi bhi pair/tool par mouse hold karke upar-neeche karne par **tool hil jata tha** — user chahta hai ki chart pan ho, tool apni candle/price par chipka rahe; adjustment sirf handles se ho.

**Fix (sirf `static/index.html`):**
- Generic drawings (line/rect/etc.): body/fill par mousedown ab **sirf select** karta hai — koi move-drag shuru nahi hota, isliye LightweightCharts chart ko pan karta hai aur drawing anchored rehti hai.
- Long/Short position tool: body zone (`zone !== "body"` guard) ab sirf select karta hai — chart pan hota hai. TP/SL/entry/lock/width zones pehle ki tarah adjust karte hain.
- Rect/pos body hover cursor `grab` → default (pan ka ishara).
- Handles (endpoints, rect edge-mid/corner, pos TP/SL/entry/width) pehle ki tarah chart ko rok kar sirf drawing adjust karte hain (§51 `setChartPan(false)` barkarar). Brush/measure/zoom/eraser drag behavior §51 jaisa hi.

**Verification:** `/tmp/test_pan51.py` §52 expectations par update karke **TOTAL FAILS: 0** — line body-drag chart pan (scroll 7→−11.19) + drawing glued unchanged, empty-pan glued dx=0, endpoint-handle drag chart still + endpoint moves, rect body-drag pan + glued, brush chart-stays+saved, bahar-release par pan restore, wheel zoom + glued, page errors NONE. Regressions: `/tmp/test_rect43.py` **TOTAL FAILS: 0** (step 4 ab body-pan/glued expect karta hai; step 7 undo check body ke bajaye right-mid handle drag se), `/tmp/test_pos50.py` **TOTAL FAILS: 0**, `/tmp/test_pos46.py` **TOTAL FAILS: 0**, `/tmp/test_pos42.py` **TOTAL FAILS: 0** (3 outdated expectations §50/§52 semantics par update: default RR 1, early-finish RR 1, body cursor default). Final md5: `index.html b23d6bb9a3e8b3e58415bfb2d866b2e3`, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk verified, `node --check` OK.

## §53 — Long/Short Position: market-anchored width, clamped labels, zoom/pan sync (sirf pos fix, koi tool/feature nahi hata)

User video report: wheel zoom / pan / TF-change par position box scaling, label layout aur redraw sync me bugs. Sirf `static/index.html` ke pos-geometry, pos-labels aur redraw-sync sections change hue — koi drawing tool, Bar Replay, HistData ya data source touch nahi hua.

**1. True market-anchored width & handles (`posTimeX` + `posGeom` rewrite):**
- Naya `posTimeX(t)`: pehle native `timeToCoordinate(t)`; null ho (future whitespace ya TF-change par non-candle time) to neighbouring candles ke beech time-domain linear interpolation/extrapolation. Purana `drawX` in-range non-candle times ko nearest candle par snap karta tha — TF-change par box jump/collapse wahi se aata tha.
- `posGeom` ab `startTime` (p1) aur `endTime` dono ko strictly `posTimeX` se compute karta hai. Purana `xR < xL+40` pixel-clamp HATA diya (zoom-out par box galat 40px chauda dikhta tha); stored `endTime` par width ab proportionally shrink hoti hai, timestamp state me exact rehta hai.
- `finalizePosCreation` ab creation par market-anchored `endTime` store karta hai (~210px ke barabar time-span current zoom par; same-bar clicks par bhi box collapse nahi hota). Legacy drawings (bina endTime) ka purana ~210px default fallback barkarar.
- Zoom-out par right handles ke liye minimum **hit** spacing (36px) `posZoneAt`/`hitDrawing` me — visual box/line exact market edge par, sirf hit-box expand hota hai.
- Redraw sync: `subscribeVisibleLogicalRangeChange` + `subscribeVisibleTimeRangeChange` + `subscribeSizeChange` par turant redraw **plus** RAF-settle redraw (`scheduleDrawingsRedraw`, coalesced); `fitChart`/resize aur `rebuildChart` (TF-change) par bhi RAF redraw; §46 view-signature RAF guard me pane/container size bhi shamil taaki ek frame bhi lag na ho.

**2. Non-overlapping, clamped badges/labels:** saare pills (Target/Stop bahar wale + centre Open PnL/Risk-reward) aur mini zone labels ab pane bounds (`chart.paneSize()`, 6px padding) me clamp hote hain — box corner/off-pane par bhi kabhi off-screen clip nahi. Centre pill overlap kare to 7 alternate positions try hain; jagah na mile to sirf mini `R:R` badge banta hai (stacking kabhi nahi). Pill pane me fit na ho ya box chhota ho to auto-compact: chhote `T <price>`/`S <price>` zone texts + `1:<rr>` mini badge. Bade box par badge texts/format/order bilkul pehle jaise (§46 pills unchanged).

**3. Clean lines:** box fills/borders/entry line ab ek hi `posGeom` snapshot (`xL/xR/yE/yS/yT`) se bante hain — wahi coordinates jo handles use karte hain; koi recomputed/detached stroke nahi. Coordinate null ho (zoom/TF ke transition frame me) to us edge ki stroke skip hoti hai, stray segment kabhi nahi banta.

**Verification (Playwright, naya `/tmp/test_pos53.py`, 29 checks, TOTAL FAILS: 0):** baseline strict `xL/xR == posTimeX(start/end)`; wide zoom-out par state (p1/p2/p3/endTime) EXACT unchanged, width 79.2→11.72px market-proportional (40px clamp gayab), right handles hit-spacing par grabbable (tp/width/body zones); corner placement (box right edge off-pane, TP y=20) par teeno pills pane ke andar clamped + pairwise non-overlapping + saare badge texts pane ke andar; entry segment exactly `(xL,yE)-(xR,yE)` aur TP/SL rects exact span — koi floating stroke nahi; real wheel zoom ke baad geometry turant strict-sync; TF-change par state exact + strict interpolation width>0; UI creation par endTime seeded (~214px visible width). Regressions: `test_pos46.py`, `test_pos42.py`, `test_pos50.py`, `test_pan51.py`, `test_rect43.py` — sab **TOTAL FAILS: 0**, no page errors. Final md5: `index.html 42d87e824fc921ad77be48a310dc1015`, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk verified, `node --check` OK.

## §54 — Pan/drag drift fix: `isDraggingDrawing` gate, phantom-handle path band, logical fallback, pointer/wheel sync redraw

User video report: chart hold-drag/pan karne par Long/Short box candles se drift hota tha. Sirf `static/index.html` ke pos drag/coordinate/redraw paths change hue — koi drawing, Bar Replay, HistData ya data source nahi hata.

**Audit (probe-verified, `/tmp/probe54.py`):** pan-from-empty aur pan-from-body par state pehle se exact thi, segments strict `posTimeX` par the. Asli bug mila phantom-handle path me: jab stored `p2.time` box ke bahar ho (width shrink ke baad), `handleHit()` ka `drawX`-based generic point-hit ek invisible phantom handle banata tha — wahan drag karne par chart pan ke bajaye drawing point move ho jata tha aur chart ruk jata tha (probe: stateSame=False, scroll unchanged). Rendered handle dots (`posGeom` snapshot) wahan hote hi nahi the jahan generic hit point tha.

**Fixes:**
- **`isDraggingDrawing` gate:** flag sirf tab `true` jab mousedown asal me pos handle (tp/sl/entry/width zone) ya generic handle par shuru hua ho; `updatePosDrag` aur generic drag mousemove branch dono `!isDraggingDrawing` par early-return karte hain. Chart pan (empty/body/phantom se) kabhi drawing translate nahi karta. Flag har mouseup (container + document) aur load-reset par clear hota hai. §52 semantics barkarar: body-drag = chart pan, flag false.
- **Phantom handle band:** `handleHit()` Long/Short ke liye `-1` return karta hai — pos handles sirf `posZoneAt` (rendered snapshot) se milte hain. `hitDrawing()` me pos types ke liye `posTimeX` use hota hai (wahi helper jo rendering use karta hai).
- **`posTimeX` logical fallback:** native `timeToCoordinate()` null ho to bracketing anchors outward-search se (sparse series par bhi) + `coordinateToLogical`/`logicalToCoordinate` se logical-index interpolation; API na mile to affine x-interpolation. Y (price) pehle ki tarah har render `priceToCoordinate()` snapshot se.
- **Same-frame sync redraw:** container `pointermove` (buttons pressed) aur `wheel` par sync `drawDrawings()` + RAF settle — LW ke pane handlers ke baad bubble order me isi task me redraw, stale cached rects kabhi paint nahi hote. Drawing drag ke dauran gate se skip (wahan apna drag path draw karta hai).

**Verification (naya `/tmp/test_pos54.py`, 26 checks, TOTAL FAILS: 0):** dev-check log me `startTime/endTime/entryPrice/stopPrice/targetPrice` pan-from-empty, pan-from-body, phantom-drag, wheel-zoom aur TF-change ke baad **identical**; entry segment har sample par strict snapshot (`dx=0.0`); pan-from-body par chart panta hai + flag false; phantom point par ab chart panta hai, drawing bilkul nahi hilti; real TP handle drag pehle jaisa (flag true while down, chart still, clear on up); between-bars midpoint interpolation (native null par bhi exact), future/past whitespace extrapolation proportional. Regressions: `test_pos53/pos46/pos42/pos50/pan51` TOTAL FAILS: 0; `test_rect43` bhi TOTAL FAILS: 0 (is dauran step7 ka ek data-dependent geometry flake mila — live autoscale se rect p2 pane ke upar chala gaya tha, drag point pane ke bahar pad raha tha; test me price-clamp guard lagaya, app code ka rect drag isolated probe me sahi verify hua). Final md5: `index.html 6062c0a3e04278e277908f660a463824`, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk verified, `node --check` OK.

## §55 — TradingView-style color picker popup (poora palette + recent + custom + opacity)

User screenshot ke hisab se: har color control par wahi TV window — 10×8 palette (80 colors, screenshot se exact sampled), neeche recent-colors row + `+` custom button, aur Opacity slider % box ke saath. Sirf `static/index.html` change (CSS + ek JS component); koi existing feature/handler nahi hata.

**Design:** har visible `<input type=color>` ke pehle ek swatch button lagta hai (context size: settings modal 38px, `.sm` 30px, draw-props 26px, float-pop 22px); asal input hidden (1px, offscreen) rehta hai aur value ka source-of-truth wahi hai. Swatch click par TV popup khulta hai (button ke neeche, viewport me clamp; jagah na ho to upar). Palette pick: input value set + `input`/`change` dispatch — isliye Chart Settings preview/hex labels, Pos modal apply, Draw Props, FloatBar popover aur Indicator settings ke purane handlers bilkul waise hi chalte hain. Selected color par blue ring. `+` button hidden native color input kholta hai (live apply on input, recent me add + close on change). Recent colors `localStorage["tv_recent_colors"]` me (max 8, screenshot wali row). Opacity row sirf paired ranges par dikhta hai (Pos TP/SL fill max 85, CS grid lines max 100) — slider/% box paired `input[type=range]` ko drive karta hai (uska apna label/preview bhi sync), aur swatch par opacity < max ho to checkerboard background dikhta hai (screenshot wale field jaisa).
**Dynamic inputs:** MutationObserver se baad me banne wale color inputs (Indicator settings modal, FloatBar popover custom) auto-enhanced hote hain. Internal hidden inputs (`fbColorInput`/`fbFillInput`) excluded hain. Periodic 700ms sync programmatic value changes (settings load/template apply) par swatch fresh rakhta hai.
**Palette (screenshot se pixel-sampled, 10×8):** grays `#ffffff→#000000`, bright row `#f23645 #ff9800 #ffeb3b #4caf50 #089981 #00bcd4 #2962ff #673ab7 #9c27b0 #e91e63` aur 6 shade rows (pastel→darkest) — poori list code me `PALETTE55` me hai.

**Verification (naya `/tmp/test_color55.py`, 21 checks, TOTAL FAILS: 0):** CS modal me 10/10 inputs enhanced; palette popup 80 cells + opacity row hidden (unpaired); pick `#f23645` → value + hex label `#F23645` + popup band; reopen par recent + selected ring; recent click apply; `+` custom live-apply `#123456` + recent add; Esc/outside-close; grid opacity slider 40 → range+label `40%`, % box 65 → range 65; Pos modal opacity max=85, 50 → range/label `50%` + checker swatch, palette pick apply; Draw Props dp swatch + pick → drawing color; dynamic input observer-enhanced; Indicator modal inputs enhanced (observer path). Regressions: `test_settings49`, `test_pos42`, `test_float45`, `test_indleg48` — sab **TOTAL FAILS: 0**, no page errors. Screenshots `/tmp/color55_cs.png`, `/tmp/color55_pos.png`. Final md5: `index.html 93ef22ed61c0c2d9c51939c2c20c8857`, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk verified, `node --check` OK. (Deploy sirf explicit ask par — ye change abhi local hai.)

## §56 — Saare duniya ke timezones (598 IANA zones) Settings dropdown me

User request (screenshot): timezone dropdown me duniya ke sabhi timezones add karo. Sirf `static/index.html` change; koi feature nahi hata.

**Kya badla:** `TZ_LIST` (pehle sirf 4: UTC/Kolkata/New York/London) ab poori IANA list hai (Python `zoneinfo.available_timezones()` se 598 zones, `Factory` exclude). Settings `#csTzSel` ab JS se populate hota hai (`populateCsTz56`, idle me + settings khulne par ensure): UTC pehle pinned, baaki offset-ascending order me labels `(UTC±H[:MM]) City` ke saath — offset har zone ka `Intl` `shortOffset` se live compute hota hai isliye DST zones par label current offset dikhata hai (e.g. `(UTC-5) New York` sardiyon me, `(UTC+5:45) Kathmandu`, `(UTC+14) Kiritimati`). Browser jo zone support na kare wo skip ho jata hai (597 options bane). `tzShortLabel()` upgrade: purane 4 special labels (UTC/IST/New York/London) barkarar, baaki zones par city name (e.g. `Kathmandu`, `Apia`) topbar clock me dikhta hai. Topbar 🌐 menu ke 4 buttons quick-presets hi rahenge. Stored `tv_tz` value koi bhi zone ho — validation ab poori list se match karta hai, purani settings reset nahi hoti. Cancel/OK preview semantics (§49) unchanged.

**Verification (naya `/tmp/test_tz56.py`, TOTAL FAILS: 0):** 597 options, pehla UTC; must-have zones present (Kiritimati/Apia/Chatham/Kathmandu/GMT+12/Tehran/St_Johns/Norfolk...); labels exact (`(UTC+5:30) Kolkata`, `(UTC+5:45) Kathmandu`, `(UTC+14) Kiritimati`, `(UTC-5) New York`); saare labels parseable aur offset-ascending (-720..+840); Kathmandu select → `chartTz` + topbar label `Kathmandu`; Cancel snapshot restore; OK commit persist; `Pacific/Apia` stored value reload par preserved; topbar IST preset regression OK; no page errors. Regressions: `test_settings49` TOTAL FAILS: 0, `test_topbar` 42/42 PASS. Final md5: `index.html b707be00d756df439a25599d22328568`, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk verified, `node --check` OK. (Deploy sirf explicit ask par — local hai.)

## §57 — Settings dialog screenshot-exact (flat #131313, white checkboxes, aligned controls)

User request (screenshot): "same aisa banao" — Settings > Symbol tab bilkul screenshot jaisa banao. Sirf `static/index.html` change (CSS overrides + ek option label); koi feature/handler nahi hata (Reset to Defaults aur × close button retained rakhe hain).

**Kya badla (screenshot se pixel-sampled):**
- **Dialog flat `#131313`:** poora dialog ek hi neutral dark (sidebar/main/footer sab same), koi divider lines nahi — sidebar right border hata, footer top border hata, har `.frow` row ki hairline hata di. §49 wala bluish `#171a22` bg ab `#131313`.
- **Header gaya:** "Settings" title row ab flow me nahi (sidebar Symbol pill upar se shuru hota hai, screenshot jaisa); × button absolute top-right chhota gray rakha (Cancel semantics same, `csCloseX` handler unchanged).
- **White TV checkboxes:** checked = white fill + black ✓ (SVG tick), unchecked = transparent + gray outline, 20×20, rounded 5. Pehle blue accent native checkboxes the.
- **Ek control column:** rows `justify-content:flex-start` — Body/Borders/Wick swatches aur Precision/Timezone selects ek hi x-column par aligned (screenshot me bhi sab x≈400). Label column Symbol pane me 118px, baaki panes me 208px (lambe labels fit). Rows ke beech koi line nahi, spacing screenshot centers par tune (Body 161 / Borders 223 / Wick 284 pattern, section gaps 30px).
- **Swatches §55 wale hi, screenshot size:** 40×40, radius 10, dark ring (4px padding) ke andar fill — screenshot ke swatch jaisa. `.sm` (grid) 32px.
- **Symbol pane clean-up:** "Up / Down" side labels aur Hindi note Symbol tab par hidden (screenshot me nahi hain) — DOM/handler intact, baaki panes ke notes waise hi hain.
- **Selects flat:** bg `#131313`, border `#2e2e2e`, height 40, custom gray chevron SVG; Symbol pane selects 202px takre (_timezone "(UTC+5:30) Kolkata" poora dikhe; screenshot me TV apne custom select par ellipsis dikhata hai, native select par full text better hai).
- **Footer screenshot jaisa:** Template select chhota "Template" button-label (pehla option text `Template: TradingView` → `Template`, values unchanged), Cancel transparent + light border + white bold, OK white bg + black text. "Reset to Defaults" gray text-button retained (feature guard).
- Sidebar 262px wide, no border, active pill `#222222`, tabs 16px — screenshot proportions.

**Note:** screenshot me candle colors (sage green / dark brown / transparent down-body) user ke TradingView ke apne custom colors hain — humne sirf window/design same kiya hai, app ke default candle colors (teal/red) unchanged hain.

**Verification (naya `/tmp/test_settings57.py`, 24 checks, TOTAL FAILS: 0):** modal bg `rgb(19,19,19)`; title hidden + × visible/clickable; checkbox `appearance:none`, checked bg `rgb(242,242,242)`, unchecked transparent, 20×20, Playwright check/uncheck kaam karta hai; row border 0px + `justify-content:flex-start`; swatch 40×40 dark ring; swatch aur select ka x ±3px same column; select bg + chevron SVG + width 202; Up/Down + note Symbol par hidden; Template option text exact; Cancel transparent, OK white; sidebar 262 no border; × click se modal band; no page errors. Regressions: `test_settings49` TOTAL FAILS: 0 (bg expectation naye `#131313` par update ki — intentional design change), `test_chartsettings` 42/42 PASS (stale pre-§49 "3 tabs" expectation 7 tabs par update), `test_color55` TOTAL FAILS: 0, `test_tz56` TOTAL FAILS: 0. Screenshots `/tmp/§57_after_modal.png`, `/tmp/§57_tab_scales.png`, `/tmp/§57_tab_canvas.png`. Final md5: `index.html 6253adadb128474cf2877dd65b40b83b`, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk verified, `node --check` OK. (Deploy sirf explicit ask par — §55+§56+§57 local hain, live abhi §54 hai.)

## §58 — "Custom" ki jagah hamesha "Template" (footer button)

User request: "custom ki jagah template do". §57 ke baad jab user Settings me candle colors edit karta tha to `markCustomPreset()` `presetSel` ko `custom` par set kar deta tha aur footer button par **"Custom"** likha aata tha — TradingView me button hamesha **"Template"** hi rehta hai. Fix: `custom` option ka visible text `Custom` → `Template` kar diya aur option ko `hidden` + `display:none` kar diya taaki khulne wali list me duplicate entries na dikhen (list me ab: Template, Blue / Orange, Purple / Pink, Teal / Maroon). Andar ka `value="custom"` state bilkul unchanged hai — `settings.preset` logic, Cancel/OK preview, preset apply sab pehle jaisa; band button ab custom state me bhi "Template" dikhata hai (Chromium me screenshot se verified).

**Verification (naya `/tmp/test_template58.py`, TOTAL FAILS: 0):** custom option text `Template`, `hidden=true`, computed `display:none`; baaki 4 options visible, koi "Custom" naam nahi; color edit → `presetSel.value="custom"` + `settings.preset="custom"` (andar state sahi) lekin selected text = `Template`; footer button element screenshot par saaf "Template" + chevron dikha (`/tmp/§58_template_btn.png`); preset `blue` select ab bhi `pal()` badalta hai; Cancel band. Regressions: `test_settings57` TOTAL FAILS: 0, `test_settings49` TOTAL FAILS: 0. Final md5: `index.html 51c7c99790cd42e67e0ec46eca6c4c38`, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk verified. (Deploy sirf explicit ask par — §55–§58 local hain, live abhi §54 hai.)

## §59 — TradingView wala Template menu (Save as… / Apply defaults / saved templates)

User request: "jo template me rehta hai TradingView me ohi do na" — footer ke invented color presets (Blue/Orange, Purple/Pink, Teal/Maroon) hata kar asal TradingView template system diya. TV me Settings ke neeche-left "Template" button ek menu kholta hai: **Save as…**, **Apply defaults**, divider, aur user ki saved templates ke naam. Sirf `static/index.html` change.

**Kya badla:**
- Footer `<select id="presetSel">` (saare preset options samet) hata kar **"Template ⌄" button** banaya jo upar ki taraf TV-style menu kholta hai (Save as… / Apply defaults / divider / saved templates list, har naam ke saath chhota ✕ delete). Menu bahar click, item click, ya Esc se band hota hai; Settings band hone par bhi auto-band.
- **Save as…** TV wala "Save template as" dialog kholta hai (Template name: input + Cancel/Save, × close, Enter = Save, Esc = sirf dialog band settings khuli rehti hai). Naam dekar Save karne par current draft settings (saare chart colors/toggles) `localStorage["tv_chart_templates"]` me save ho jati hain. Khaali naam save nahi hota; same naam dobara save karne par overwrite.
- **Saved template par click** = uski settings draft par live preview apply (OK = commit, Cancel = purani settings wapas, §49 semantics unchanged). ✕ se delete.
- **Apply defaults** = default TV template draft par apply (candle colors + background + grid colors default, body/border/wick ON; baaki settings untouched), preview mode me.
- Andar ka engine unchanged: `PRESETS` dict aur `settings.preset` ("tv"/"custom"/legacy values) ab bhi pal() fallback ke liye use hote hain, sirf UI select gaya. §58 ka hidden-Custom-option hack isse supersede ho gaya (select hi nahi raha).
- Footer wala "Reset to Defaults" button retained hai (poora cs defaults, sab tabs) — Apply defaults usse alag hai (sirf template colors).

**Verification (naya `/tmp/test_template59.py`, 25 checks, TOTAL FAILS: 0):** Template button hai + preset select nahi + footer me Blue/Purple/Custom words nahi; menu items exact `[Save as…, Apply defaults]` (list khaali ho to divider hidden); Esc se menu band par settings khuli; custom color → Apply defaults → pal `#26a69a` wapas; Save as… dialog open (settings neeche khuli), khaali naam par save nahi, naam + Enter → storage me entry (`upBody` snapshot sahi); doosra color set karke saved template apply → pal wapas saved color; Cancel → pal snapshot par restore; reopen par menu band; ✕ delete → list/storage khaali; same-naam overwrite (1 entry, latest color); dialog Esc → sirf dialog band. Screenshots `/tmp/§59_modal_menu.png`, `/tmp/§59_savedialog.png`. Regressions: `test_settings49` TOTAL FAILS: 0 (template-select checks §59 menu flow par update), `test_settings57` TOTAL FAILS: 0 (button-text check update), `test_chartsettings` 42/42 PASS, `test_color55`/`test_tz56` TOTAL FAILS: 0; `test_template58` superseded (removed). Final md5: `index.html 95bf754fec70f7e733eab5618d853809`, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk verified, `node --check` OK. (Deploy sirf explicit ask par — §55–§59 local hain, live abhi §54 hai.)

## §60 — Status line tab TradingView jaisa (Instrument + Indicators)

User request (screenshot): "status line me aisi setting kro" — Settings > Status line tab bilkul TV screenshot jaisa. Purane 3 checkbox (OHLC legend / Indicator legend / Last values) hata kar TV ke asli controls lagaye, aur legend rendering ko unhi toggles se wire kiya. Sirf `static/index.html` change.

**Nayi layout (screenshot exact):**
- **INSTRUMENT:** ☑ Logo · ☑ Title + dropdown (**Name** / Symbol / Symbol and name; Title OFF par dropdown disabled) · ☑ Open market status · ☑ Chart values · ☑ Bar change values · ☐ Volume · ☐ Last day change values · ☑ Buy/sell buttons + neeche chhota description "Displays buy and sell buttons directly on the chart"
- **INDICATORS:** ☑ Titles · ☑ Arguments · ☑ Values

**Legend par asal asar (sab live preview + OK commit / Cancel revert):**
- **Logo:** legend ke start me exchange/source ka chhota badge (real exchange logo images app me nahi hain, isliye BIN/YAHOO jaisa text badge).
- **Open market status:** title se pehle dot — green = Market Open, red = Closed (hover par text). Hisab: crypto 24×7 open; NSE/BSE symbols 9:15–15:30 IST Mon–Fri; US stocks/indices 9:30–16:00 ET Mon–Fri; XAUUSD/GC=F lagbhag 24×5 (weekend band).
- **Title modes:** Name = `NAME_MAP` ka naam (BTCUSDT → "Bitcoin"), Symbol = BTC/USDT, Symbol and name = dono. Title OFF par title gayab (dropdown disabled).
- **Chart values:** OHLC line. **Bar change values:** pichle candle close se is candle ka change (absolute + %). **Volume:** Vol value. **Last day change values:** pichle din ke close se aaj ke last close ka change (+ %) — chart timezone ke hisab se din boundary.
- **Buy/sell buttons:** chart ke top-right par Buy/Sell buttons dikhte hain; click karne par wahi paper trade hota hai jo side panel ke Buy/Sell se hota hai (replay me band + toast, qty paperQty se).
- **Indicators Titles/Arguments/Values:** legend rows me naam / params (e.g. 20) / last value alag-alag toggle. Teeno OFF = indicator legend hidden; saare Instrument OFF = poora legend hidden.
- Defaults screenshot jaise (Volume + Last day change OFF, baaki ON, Title = Name). Purani saved settings (`showLegend:false` / `indLegendShow:false`) ka legacy fallback rakha hai taaki jin users ne legend hide kiya tha wo upgrade par achanak na dikhe.

**Ek bugfix bhi:** Cancel par legend ka *content* bhi snapshot ke hisab se refresh hota hai (pehle sirf visibility restore hoti thi, content purana draft wala reh jata tha) — `closeChartSettings` cancel branch me `setLegend(lastCandle)` add kiya.

**Verification (naya `/tmp/test_status60.py`, ~41 checks, TOTAL FAILS: 0):** sections/rows exact order + defaults + Title modes list; legend defaults (Name=Bitcoin, logo badge, green dot "Market Open", OHLC+bar-change present, Vol/Day absent, Buy/Sell visible); har toggle ON/OFF ka legend par asar (logo, dot, title+select-disable, 3 title modes, chart values, bar change, volume, day change, buy/sell buttons); Indicators Titles/Arguments/Values granular + teeno OFF hidden; saare Instrument OFF → legend hidden; Cancel → mode/Vol snapshot par restore; OK commit → reopen par sync (Volume checked + Symbol mode); chart Buy click → paper position bani (0→1); no page errors. Screenshots `/tmp/§60_statusline.png`, `/tmp/§60_chart_legend.png`. Regressions: `test_settings49` TOTAL FAILS: 0 (legend checks §60 controls par update), `test_chartsettings` 42/42 PASS, `test_indleg48` TOTAL FAILS: 0, `test_settings57`/`test_template59`/`test_color55` TOTAL FAILS: 0. Final md5: `index.html 76074f77f01ba0e188ad5e9311da7d71`, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk verified, `node --check` OK. (Deploy sirf explicit ask par — §55–§60 local hain, live abhi §54 hai.)

## §61 — Scales and lines tab TradingView jaisa (Price Scale + Price Labels & Lines + Time Scale)

User request (screenshot): "scales aur line ki bhi setting bilkul trading view ki jaisi banao" — Settings > Scales and lines tab TV screenshot jaisa banaya. Purane 6 controls (Countdown/HighLow/PriceLine/LastPrice checkboxes + Price scale mode select + Auto scale checkbox) hata kar TV ke asli sections lagaye, aur har control ko chart ke asal behavior se wire kiya. Sirf `static/index.html` change.

**PRICE SCALE:**
- **Currency and Unit** dropdown (Visible on mouse over / Always visible / Always invisible; default Always visible): chart ke scale corner par currency text (e.g. USDT) dikhta hai; mouse-over mode me sirf chart hover par.<br>- **Scale modes (A and L)** dropdown (default Visible on mouse over): scale corner par **A** (Auto scale) aur **L** (Logarithmic) buttons — click = turant toggle + saved (A/L active state neela). Purane Scale mode select + Auto checkbox ki jagah yahi hain.
- **Lock price to bar ratio** checkbox + numeric field (checkbox OFF par disabled): ON karne par current ratio (visible price range ÷ visible bars) field me auto-fill hota hai; ratio lock rehne par price scale zoom karne se bars auto-adjust hote hain taaki ratio constant rahe (300ms poll + drift check; time zoom/pan par fight nahi karta, drawing drag ke dauran skip). LW v4.2 me price-scale range API nahi hai, isliye enforcement time-range adjust karke hoti hai.
- **Scales placement** dropdown (Auto / Stack on the right / Stack on the left): left select karte hi main series left scale par chali jati hai (right axis hide), currency/A/L/symbol-tag bhi left par; preview live, Cancel snapshot par restore. (LW limitation: left mode me pane-indicator (RSI/aadi) axis labels bhi left gutter share karte hain, thoda overlap possible hai.)

**PRICE LABELS & LINES:**
- **No overlapping labels** ☑: scale par ek hi Y ke kareeb do last-value labels hon to lower-priority wala hide ho jata hai (priority: Symbol > Prev-close/High-Low > Indicators). OFF par sab labels wapas.
- **Plus button** ☑ (+ "?" help icon): price scale par cursor ghumane se plus pill dikhta hai jisme us price ka value hota hai; click = wahi par Horizontal Line drawing ban jati hai.
- **Countdown to bar close** ☑: wahi purani setting, nayi jagah par.
- **Symbol** multi-check dropdown (Name / Value / Line, summary text jaise "Name, value, line" / "Hidden") + up/down color pair + line style (Solid/Dashed/Dotted): **Line** = price line across chart, **Value** = last price label, **Name** = last price par symbol name tag (axis par chipka hua). Colors: price-line/label ka color last candle ke up/down ke hisab se badalta hai. Dusra dropdown **Symbol value mode**: "Price and percentage value" / "Value according to scale" (saved setting; LW axis label hamesha scale ke hisab se value dikhata hai).
- **Previous day close** dropdown (Value / Line) + color: pichle din ke close par label/line (chart timezone ke hisab se din boundary).
- **Indicators and financials** dropdown (Name / Value): Value = pane indicators (RSI/Stochastic/ATR) ke scale labels; Name = status-line indicator Titles se two-way sync (§60 checkbox se bhi badalta hai).
- **High and low** dropdown (Value / Line) + color: aaj ke day high/low par labels/lines (+ purane canvas High/Low labels bhi Value se judte hain).
- **Bid and ask** dropdown (Value / Line) + bid/ask colors: is app me live bid-ask feed nahi hai isliye options save hote hain par label tabhi dikhega jab feed milegi (pane note me likha hai).

**TIME SCALE:**
- **Day of week on labels** ☑: time axis labels par weekday prefix (e.g. "Tue 29 Dec").
- **Date format** select: `29 Dec 2026` (default) / `12/29/2026` (US) / `2026-12-29` (ISO).
- **Time hours format**: 24-hours / 12-hours (am/pm).
- **Save chart left edge position when changing interval** ☑: TF change par left-edge candle ka time preserve hota hai (naye TF par nearest candle se same left edge + same visible bar count).

**Legacy migration:** purani saved `priceLine`/`lastPrice` settings naye `symLine`/`symValue` me auto-map ho jati hain; purani `highLow` ON thi to `hlValue` ON se shuru hota hai. §49 draft OK/Cancel semantics same (preview live, Cancel sab snapshot par restore — placements, overlays, axis formats samet). Time-format/placement changes par Cancel par `applyChartTz()`/rebuild se sab wapas purane state par aata hai.

**Verification (naya `/tmp/test_scales61.py`, 58 checks, TOTAL FAILS: 0):** teeno sections + har row/defaults screenshot-exact; legacy controls gayab; currency overlay teeno modes (always/hidden/mouseover + real hover); Symbol popup Name/Value/Line ka live asar (priceLineVisible/lastValueVisible/tag/summary), line style dashed=2, symbol color priceLine par; placement left live (left visible, right hidden, series priceScaleId=left) + auto wapas; lock enable par val auto-compute + enabled, disable par disabled, Cancel restore; prev-day-close series + label/line + sahi prev close value; no-overlap functional (same Y par pdc label hide, OFF par wapas); Cancel par pdc series gayab; RSI label indFin Value se ON/OFF + Name↔Titles two-way sync; day-of-week/US/ISO date formats + 12h am/pm formatter outputs se verify + Cancel restore; A/L buttons always-visible + L click log↔normal + A click autoScale toggle (chart options se verify); mouseover currency real hover se; plus button scale zone par price text ke saath + click se Horizontal Line bani; placement left commit + page reload par persist (pane values bhi); save-left-edge TF change (15m→1h) par left time preserved; no page errors. Screenshots `/home/user/section61-scales-pane.png`, `/home/user/section61-leftscale-chart.png`. Regressions: `test_chartsettings` 42/42 PASS (scale checks §61 controls par update — csHlBtn/csSymBtn popups), `test_settings49`/`test_status60`/`test_indleg48`/`test_settings57`/`test_color55`/`test_template59` TOTAL FAILS: 0. Teen chhote bugs test me mile aur fix hue: (1) §61 CSS `<style>` tag ke bina head me gaya tha (overlays static ho gaye the) — wrap kiya; (2) plus button ka CSS `display:none` inline "" restore ko tod raha tha — HTML inline style par shift kiya; (3) plus button A/L buttons par hover karne se unhe cover kar raha tha — A/L rect par guard lagaya. Final md5: `index.html 6e9ebfbaf8ff51810db12a47e6fa5796`, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk verified, `node --check` OK. (Deploy sirf explicit ask par — §61 local hai, live abhi §60 hai.)

## §62 — Canvas tab TradingView jaisa (Chart Basic Styles + Scales + Buttons + Margins)

User request (screenshot): "canvas ki bhi same krdo" — Settings > Canvas tab TV screenshot jaisa. Purani layout (Background style segmented buttons, alag color rows, grid opacity sliders, Watermark checkbox+slider) hata kar TV ke asli sections lagaye aur har control ko chart se wire kiya. Sirf `static/index.html` change. Theme (Dark/Light) row aur Layouts section retained hain (app ke features hain, TV me ye elsewhere hain).

**CHART BASIC STYLES:**
- **Background** dropdown (Solid / Gradient) + color swatch; Gradient par dusra swatch bhi dikhta hai (segmented buttons gaye).
- **Vertical / Horizontal grid lines** ☑ + swatch — purane opacity sliders gaye; opacity ab color picker ke andar hai (neeche dekho).
- **Cursor lines** — swatch (color + opacity picker me) + line style (Solid/Dashed/Dotted) + thickness (1/2/3px): crosshair ki dono lines (vert+honz) par apply hoti hai. Default purani jaisi: Dashed, 1px, rgba gray-blue 80%.
- **Watermark** multi-check dropdown (**Ticker / Interval / Description / Replay mode** — TV ka naya 4th option) + color swatch: Ticker = symbol, Interval = timeframe, Description = instrument naam, Replay mode = Bar Replay ON ho to bada "Replay" text (default ON, baaki defaults: sirf Ticker ON). Sab OFF = "Hidden" + watermark gayab.

**SCALES:**
- **Text** — color swatch + size dropdown (10–16, default 12): axis text color aur font size par apply.
- **Lines** — color swatch: price/time scale border lines ka color.

**BUTTONS:**
- **Navigation** dropdown (Visible on mouse over / Always visible / Always invisible): chart ke bottom-left par ◀ ▶ » buttons — left/right scroll (aadha screen) aur latest par jump. Default mouse-over (chart hover par dikhte hain).
- **Pane** dropdown (teeno modes): indicator legend rows ke action buttons (eye/gear/trash/more) ki visibility — default mouse-over par sirf chart hover par dikhte hain (TV jaisa).

**MARGINS:**
- **Top % / Bottom %** (defaults 7 / 2 — purane scaleMargins values hi preserve kiye, look unchanged): data ke upar/neeche khaali jagah.
- **Right bars** (default 0): aakhri candle ke right me bars ki jagah (LW `rightOffset`).

**Color picker opacity (§55 enhancement):** jin color inputs par `data-opacity-key` hai (grid vert/horz, cursor, watermark), unke liye picker me Opacity row ek **virtual range** se jud jati hai jo seedha `draftCs[key]` update karti hai + live preview; swatch par checkerboard alpha bhi dikhta hai. Purane paired-range inputs (position modal aadi) waise ke waise chalte hain. Saath me ek fix: picker khula ho to **Escape pehle picker band karta hai**, settings nahi (pehle Escape poora settings Cancel kar deta tha).

**Migration:** purani `watermark:false` saved setting naye `wmTicker` me map hoti hai; `highLow` → `hlValue` bhi. Defaults pure rakhe hain taaki Reset to Defaults sahi se kaam kare (ek bug test me mila: derived defaults Reset ko leak kar rahe the — fix kiya). §49 draft OK/Cancel semantics same; Cancel par buttons visibility, watermark, crosshair, margins sab snapshot par restore.

**Verification (naya `/tmp/test_canvas62.py`, 42 checks, TOTAL FAILS: 0):** sections/rows/defaults screenshot-exact + legacy controls (seg buttons/sliders/watermark checkbox) gayab; Background gradient↔solid live (wrap gradient + dusra swatch); vertical grid OFF live; **picker opacity rows** — grid horz picker khula, opacity row dikhi, slider 40 → `settings.cs.gridHorzOpacity=40` + chart par rgba(…,0.4), Escape se sirf picker band (settings khuli rahi); cursor dotted/3px/laf color live + Cancel restore; watermark popup: ticker OFF → hidden, ticker+interval text, description (Bitcoin) text, replay.on force karke "Replay" line ON/OFF, sab OFF → "Hidden", Cancel restore; scale text color/size + lines color live + Cancel defaults; buttons: always par nav bina hover dikha + navRight scroll + navLatest aakhri candle par + pane lacts bina hover visible; mouseover par bina hover dono hidden, chart hover par dono visible; margins: rightOffset 12 bars + scaleMargins top 0.20 live + Cancel restore; persistence: cursor solid + nav hidden reload par bhi; no page errors. Screenshots `/home/user/section62-canvas-pane.png`, `/home/user/section62-canvas-pane-low.png`. Regressions: `test_chartsettings` 42/42 PASS (canvas/watermark checks §62 controls par update), `test_color55` TOTAL FAILS: 0 (grid opacity checks virtual-range flow par update), `test_settings49`/`test_settings57`/`test_status60`/`test_scales61` (58 checks) /`test_indleg48` (legend buttons ke liye hover step add — buttons ab hover par dikhte hain)/`test_template59` TOTAL FAILS: 0. Final md5: `index.html b98cc4bdd6d2e060ec5f2f42f1b2dc4e`, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk verified, `node --check` OK. (Deploy sirf explicit ask par — §61+§62 local hain, live abhi §60 hai.)

## §63 — FX Market Sessions indicator ADD (native port, Pine spec se)

User request: sirf ADD karo, kuch remove/replace mat karo — naya native indicator **FX Market Sessions** (`Sessions` legend slot) Pine v6 spec ke hisaab se, legend me Settings (gear)/Eye/Trash ke saath. Note: paste kiya hua Pine code user ne bheja hi nahi (message me attach nahi tha) — user ne confirm kiya ki written spec se hi implement karun. Isliye truncated/helpers wali cheezein spec se clean complete ki gayi hain (neeche interpretations). Koi existing indicator, Bar Replay, HistData, data source ya UI feature remove nahi hua; purana simple "Sessions highlights" (UTC bands) usi `sessions` slot me is rich implementation se upgrade hua hai (same key/legend/trash/eye plumbing, isliye kuch toot nahi sakta).

**Kya mila:**
- **Global:** Timezone dropdown **GMT−11 se GMT+12, half-hour steps (47 options, default GMT+0)**; **History** (sessions per type, default **10**, 1–200); **Include current session** toggle (OFF par ongoing session nahi banta).
- **4 sessions (spec defaults exact):** London 0800–1700 `#66D9EF` ON · New York 1300–2200 `#FD971F` ON · Tokyo 0000–0900 `#AE81FF` ON · Sydney 2000–0500 `#FB71A3` OFF. Har session par: enable, naam (text), From/To (HHMM, overnight wrap support), color, label on/off, extend right, Opening Range on/off, Fibonacci on/off.
- **Styles:** Box (session high/low rect) / Background (poori height band) / Hamburger (range ke andar 20% par horizontal layers) / Sandwich (upar-neeche solid bands, beech halka) — ye do styles Pine code mile bina best-faith interpretation hain. Border solid/dashed/dotted, background opacity %.
- **Labels:** Name / Day / Price (High/Low) / Pips checkboxes + position Top/Bottom + placement Inside/Outside. Day = session start ka weekday (selected tz me).
- **Opening Range:** `orMins` (default 15) minutes ka high/low box session start se. **R1/R2/S1/S2 targets** (global toggle, default OFF): OR-range based — R1 = ORhigh + range, R2 = +2×range; S1/S2 neeche ki taraf; laal R / hare S dashed lines with labels. **Fibonacci** (per-session toggle): session range ke andar 0/23.6/38.2/50/61.8/78.6/100% dashed levels + optional % labels.
- **Dependencies ki local equivalents:** `boitoki/AwesomeColor` → per-session hex + global `hexA()` alpha compositing; `boitoki/Utilities` → pip-size conversion `fxPipSize()` (JPY pairs 0.01, XAU/GOLD 0.1, 20 se neeche quote wale 0.0001, baaki 0.01) + safe instance cleanup (overlap filter, sort, history slice).

**Architecture:** rendering existing canvas overlay (`drawDrawings` chain, `drawSessions()` rewrite) par hai — saare boxes/lines/labels market **time + price** coordinates se project hote hain, isliye pan/zoom/TF switch par candles ke saath chipke rehte hain (drawings jaisi hi guarantee). Session instances active candles se bante hain; `state.candles` Bar Replay par sliced hoti hai isliye **future sessions kabhi leak nahi hote**. Config `localStorage tv_fxsessions_v1` me persist; visibility existing legend eye/`indHidden` se; daily+ TF par sessions skip (purani behavior). Legend title "FX Market Sessions", params text me enabled sessions + hist dikhta hai. Settings modal me custom FX panel hai (gear click par) — live apply + auto-save, color picker live preview, Reset defaults config bhi reset karta hai. Ek fix: lamba panel ke liye `#indSetBody` scrollable kiya (Done button hamesha visible).

**Verification (naya `/tmp/test_fxsessions63.py`, 34 checks, TOTAL FAILS: 0):** enable (menu button + legend title), 9 boxes/labels/OR default par, London/New York/Tokyo instances + Sydney absent; replay cutoff (enterReplay(200) par boxes 9→8, exit par wapas); gear modal (47 tz options, naam/times/colors/sydney-off defaults exact); hist 10→2 par boxes ≤8 + storage save; Sydney ON, London fibs >0, targets >0, hamburger/background/sandwich styles teeno par render, GMT+5:30 save; eye hide=0 boxes / show=wapas; reload persistence (sessions ON + hist=2 + Sydney on); trash remove + dobara enable; no page errors. Screenshots: `/home/user/section63-fxsessions-chart.png`, `section63-fxsessions-settings.png`, `section63-fxsessions-settings-low.png`. Regressions: `test_indleg48` TOTAL FAILS: 0 (sessions params checks §63 summary/panel par update), `test_chartsettings` 42/42. Final md5: `index.html c2539828769578a367a5c3357caa9649`, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk, `node --check` OK, `/health` ok. (Deploy sirf explicit ask par — §61+§62+§63 local hain, live §60 hai.)

**Interpretations (Pine code na milne par — user screenshot/code bhejkar exact alignment kar sakta hai):** Hamburger/Sandwich styles, R/S formulas (OR-range breakout), pip sizes, fib fractions (standard set), "include latest bar" = include current session.

## §64 — Sessions settings panel TV screenshot same-to-same (Inputs/Style/Visibility)

User request: TV "Sessions" settings screenshot bhejkar "session ki aisi setting kro same to same" — §63 wala FX panel (saare controls ek lambi list) hata kar screenshot wali asli TV layout me badla. Sirf panel + usse jude 2 naye per-session fields; drawing core (§63) same, legend/menu untouched.

**Nayi layout (screenshot-exact):**
- Modal title ab **"Sessions"**, tabs pehle se existing **Inputs / Style / Visibility** hi hain — ab teeno tabs par sahi content hai (pehle teeno par ek hi lamba panel khulta tha).
- **Inputs tab:** `// GENERAL //` — Timezone dropdown (GMT±, 47 options) + History. Phir `// #1 SESSION //` … `#4 SESSION //` blocks, har block me screenshot wali rows: **☑ Session N** + naam text input + **color swatch • border swatch • background swatch**, **Time** (do time boxes "08:00 – 17:00" 24h format, dash separator), phir **Extend / Opening range / Fibonacci levels / Bar** — sab **✓ Yes / ✕ No dropdowns** (checkboxes nahi). Screenshot me Bar ke neeche cut tha; uske baad ek **Label** Yes/No row bhi rakhi hai (hamari existing label toggle ki sahi jagah).
- **Style tab:** `// DISPLAY //` (Style Box/Background/Hamburger/Sandwich, Border style, Background opacity %, Include current session), `// OPENING RANGE //` (Minutes, R1/R2/S1/S2 targets), `// LABELS //` (Name/Day/Price/Pips, Fib labels %, position, placement).
- **Visibility tab:** `// VISIBILITY //` — "Show on chart" checkbox (legend eye wali hi `indHidden` state, dono sync).

**Naye fields (additive, purani saved config migrate hoti hai):** per-session **Bar** on/off (default ON — OFF par session ka box/background nahi banta, OR/Fib/label apne toggles par chalte hain), **Border color** aur **Background color** swatches (screenshot ke do checker swatches ki mapping; defaults = session color, box ka border Border color se aur fill Background color se banta hai, label/OR/Fib session color se). Times ab "HH:MM" display hote hain (24h text inputs; stored format HHMM hi rehta hai, normalize clamp me kudratan hota hai) — purani `tv_fxsessions_v1` settings 100% compatible, reload par barOn/border/bg defaults resolve hote hain.

**Verification:** naya `/tmp/test_fxsessions64.py` (13 checks, TOTAL FAILS: 0) — title/tabs/sections order exact (`// GENERAL //`, `#1..#4 SESSION`), London defaults (Extend No / OR Yes / Fib No / Bar Yes / Label Yes, time 08:00, border+bg #66d9ef, GMT+0, hist 10); Bar=No save; time edit 07:30→cfg `0730`; border color #ff0000 save; Style sections render; Visibility uncheck→boxes 0 / check→wapas; reload persistence; Reset defaults par cfg defaults + storage cleared; no page errors. Updated `/tmp/test_fxsessions63.py` bhi TOTAL FAILS: 0 (34 checks, panel selectors naye tab layout par). Regression `test_indleg48` TOTAL FAILS: 0. Previews: `/home/user/section64-sessions-inputs.png` (screenshot se compare karo — layout identical), `section64-sessions-style.png`, `section64-fxsessions-chart.png`. Final md5: `index.html b005965f75bb886725de43e9d80255d5`, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk, `node --check` OK. (§64 local hai; live §63 commit `477f38c` hai — deploy sirf explicit ask par.)

**Chhote unavoidable differences (note):** panel app theme follow karta hai (dark theme me TV jaisa dark dikhega, test light theme me light dikha); swatches native color inputs hain isliye TV ke checkerboard wale nahi dikhte (color + tooltip same hai, border/bg alag-alag set hote hain); time boxes me TV wala clock glyph nahi hai, par 24h "08:00 – 17:00" format exact hai.

## §65 — Sessions Style tab TV same-to-same + bachi hui cheezein complete

User ne Style tab ki 5 aur screenshots bheji (BOX/LABELS/OPENING RANGE/CANDLE/FIBONACCI LEVELS + Sessions 2/3/4) aur kaha "isse match krke aur kya kya bacha hua hai" — §64 ke panel se jo missing/different tha, wo sab §65 me complete kiya:

**Style tab ab TV order me hai:**
- `// BOX //` — ek row me [Style dropdown][Border style dropdown][width number, default **2**]; phir ☑ **BG color** ☐ **Dots**; phir ☑ **Include the latest bar in the Session end** (semantics: session-end time par start hone wali bar bhi session range me ginti hai — pehle wala "include current session" toggle hata diya, TV me wo hai hi nahi). Dots = box ke andar dot-pattern fill (solid fill ki jagah). BG color OFF = sirf borders. Background opacity % row BOX ke end me rakha hai.
- `// LABELS //` — ek row: ☑ master + [Size Small/Medium/Large][Top/Bottom][Outside/Inside]; dusri row inline checkboxes **Name ☑ / Day ☐ / Price ☐ / Pips ☐** (screenshot ke defaults hi ab defaults hain — pehle sab ON the). Per-session Label row Inputs se hata diya (TV me hai hi nahi; label ab sirf global master se).
- `// OPENING RANGE //` — **Periods mins** 15; **Label size** small/medium/large; **Label color** do dropdowns (target-line scheme: Red•Green/Session/White/Black + label text color: White/Black/Session); **Label text** do inputs `price`/`price` (OR high/low price labels, "price" word actual price se replace hota hai); checkboxes: **Current session only** (OR extras sirf latest instance par), **Breakout flag** (OR ke baad pehli OR-high/low ke bahar close par ▼/▲ BO flag), **Target lines** (purana R1/R2/S1/S2, ab inhi colors se), **Target boxes** (R1–R2 aur S1–S2 ke beech shaded zones session end tak), **Data table** (chart top-left par har session ki latest High/Low/pips/OR row).
- `// CANDLE //` — ☑ + [OHLC/High-Low mode][count][Red•Green/Session/White/Black scheme][up color][down color]: latest N sessions ki OHLC candle (wick + open-close body) session span ke beech me banti hai. (Screenshot me ye section OFF tha, colors black the — wo user ki TV prefs thi; hamare defaults: OFF, count 1, Red•Green, up `#089981`/down `#f23645`.)
- `// FIBONACCI LEVELS //` — screenshot me is section ka upar ka hissa hi dikha tha (neeche cut); yahan "Show % labels" Yes/No rakha hai, levels per-session Inputs se on hote hain (jaisa pehle tha).
- Inputs tab me time boxes par halka clock glyph bhi laga diya (screenshot jaisa). Footer app-pattern hi rakha hai (Reset defaults/Done live-apply) — TV ka Cancel/OK is modal ke dusre indicators ke saath consistent nahi hota.

**Verification:** naya `/tmp/test_fxsessions65.py` (15 checks, TOTAL FAILS: 0) — Style sections exact order, BOX/LABELS defaults screenshot jaise (bw 2, BG on, Dots off, endBar on, labDay off, Outside), Inputs me per-session Label row absent + Bar rows 4; Dots ON render; Target lines + Target boxes + Breakout + Current-only + Data table ON par stats targets/tboxes/tableRows > 0; Candle ON par candles > 0; borderWid 4 save; reload persistence (candleOn/bw4/table/targets); Reset par defaults; no page errors. Updated `test_fxsessions63` (34) + `test_fxsessions64` (13) TOTAL FAILS: 0; regression `test_indleg48` 0 fails. Previews: `/home/user/section65-sessions-style.png`, `section65-sessions-style-low.png`, `section65-fxsessions-chart.png` (table+target boxes+BO flags+OR labels), `section65-fxsessions-candle.png`. Final md5: `index.html` (neeche), `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk, `node --check` OK. (§64+§65 local hain; live §63 commit `477f38c` hai — deploy sirf explicit ask par.)

**Ab kya bacha hai (jo is batch me nahi aaya / interpretations):** FIBONACCI LEVELS section ka TV wala neeche ka hissa screenshot me dikha hi nahi (sirf header kaat tak) — agar wo bhej do to exact bana dunga; OR "Label color" ke do dropdowns aur "Label text" ke do boxes ki mapping upar wali interpretation hai (scheme + text-color / high-low templates); CANDLE section ka mode dropdown screenshot me sirf "OHLC" dikha tha, maine High/Low bhi de diya. Baaki panel row-for-row screenshot jaisa hai.

## §66–67 — Sessions Style tab pura TV same-to-same (FIB row, INFORMATION, ALERTS VISUALISED, plots detailing, GRAPHIC OBJECTS, OUTPUT/INPUT VALUES, Visibility ranges)

User ne Style tab ki baaki saari screenshots bheji (FIBONACCI LEVELS ke neeche wala hissa, INFORMATION, ALERTS VISUALISED, plots rows Sess/Cross detailing, GRAPHIC OBJECTS, OUTPUT VALUES, INPUT VALUES, Visibility tab) aur kaha har detailing match karo. §65 ke baad jo bacha tha wo sab §66 me, aur plots area ki final detailing §67 me complete ki. Sirf `static/index.html` change; koi existing feature remove nahi.

**Style tab ab pura order:** BOX → LABELS → OPENING RANGE → CANDLE → FIBONACCI LEVELS → INFORMATION → ALERTS VISUALISED → (plots) → GRAPHIC OBJECTS → OUTPUT VALUES → INPUT VALUES.
- **FIBONACCI LEVELS:** ☑ + line-style dropdown + width `2` (screenshot jaisa). Master OFF par fib lines nahi banti; % labels lines ke saath aate hain (purana alag toggle UI se hata diya).
- **INFORMATION:** ☐ + size (small/medium/large) + mode (Pips/Price/Pips+Price) + number `50` (interpretation: range pips ≥ number ho tabhi box ke bottom-center par info text dikhta hai; default OFF).
- **ALERTS VISUALISED:** teeno options screenshot ke exact text ke saath ("Alerts - Sessions stard/end" TV ki typo same rakhi hai, "Alerts - Opening range breakouts", "Alerts - Price crossed session's High/Low after session closed"). Drawing me markers bante hain: start/end par chhote dots, OR breakout par orange ! circle, session band hone ke baad high/low cross par purple ! circle (agla session shuru hone tak scan).
- **Plots detailing (§67):** ☑ **Bar Color** (OFF = box fills nahi, sirf borders/lines) aur ☑ **PlotCandle** (CANDLE section ke saath AND-gate) ke baad **Sess1_high…Sess4_low** 8 rows — har row: checkbox + line-style preview dropdown (solid/dashed/dotted glyphs) + width select (`—`/`——`/`━━`/`━━━`) + **% button** (percent scale toggle, highlighted state dikhta hai) — aur **Cross sess1_high…sess4_low** 8 rows — checkbox + **△/▽ button** (high △, low ▽; click par ulta + triangle markers bhi ulta) + **Absolute** dropdown. Sess plots session high/low par lines hain (session color), Cross plots dotted connector + ends par △/▽ markers. Percent mode stored hai (drawing absolute jaisi hi — alag percent axis is app me nahi hai).
- **GRAPHIC OBJECTS:** Boxes / Pane labels / Line fills / Lines / Tables — paanchon master toggles drawing me wired (boxes body, pane text labels, fills, fib/target/plot lines, data table).
- **OUTPUT VALUES:** **Precision** dropdown (Default/0–4) — saare session prices (labels, OR labels, table, scale tags, status line) isi format me. **Labels on price scale** ☑ — latest session ke high/low tags right price axis par session color me. **Values in status line** ☑ — legend me Sessions ki value dikhti hai (e.g. "Tokyo 48,805.76/47,703.30", ongoing session preferred).
- **INPUT VALUES:** **Inputs in status line** ☑ — legend params text ("London · New York · Tokyo · hist 10") isse on/off hota hai.

**Visibility tab (naya, TV jaisa):** ☑ Ticks, ☑ Seconds 1–59, ☑ Minutes 1–59, ☑ Hours 1–24, ☐ Days 1–366, ☐ Weeks 1–52, ☐ Months 1–12 (dual-thumb sliders + number boxes, OFF rows gray), ☑ Ranges. Gate `fxVisGate()`: current timeframe ki category (ticks/seconds/minutes/hours/days/weeks/months) ON honi chahiye aur Ranges ON ho to TF value range ke andar honi chahiye — warna sessions nahi bante (purana hard "daily par skip" hata diya; defaults me Days OFF hai isliye daily par pehle jaisa hi behavior). Purana "Show on chart" checkbox hata diya (TV me nahi hai; legend eye hi hide/show hai).

**Tests/bugs found:** naya `test_fxsessions66.py` (18 checks) + `test_fxsessions67.py` (17 checks) — dono pehle fail hue 3 cheezon par jinse **2 real app bugs** mile aur fix hue: (1) Precision select ka `data-fxprec` valueless attribute dataset me empty string deta tha → handler kabhi chalta hi nahi tha (value diya); (2) % / △ icon `<button>`s par `change` event fire nahi hota → modal par delegated click listener add kiya. Updated purane tests (`test_fxsessions63` 34, `64` 13, `65` 15) bhi TOTAL FAILS: 0; regression `test_indleg48` 0 fails. §66 array-plots → §67 object-plots migration bhi test kiya (purana saved config kharab nahi hota). Previews: `/home/user/section67-sessions-plots.png`, `section66-sessions-visibility.png`, `section66-fxsessions-chart.png`, `section67-fxsessions-chart.png`. Final md5: `index.html` (neeche), `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk, `node --check` OK, `/health` ok. (§66–67 local hain; live §64–65 commit `d163748` hai — deploy sirf explicit ask par.)

**Chhote unavoidable differences:** footer app-pattern hi hai (Reset defaults/Done live-apply) TV ke Defaults▾/Cancel/Ok ki jagah (saare indicators ek hi modal share karte hain); Percent plot modes sirf stored hain drawing absolute jaisi rehti hai; INFORMATION ka `50` threshold aur ALERTS markers ki shapes best-faith interpretations hain (screenshot me inke chart visuals nahi the); swatches native color inputs hain (checkerboard nahi dikhta).

## §68 — Tabs same-to-same audit + indicator default ON + TV footer/dark panel

User feedback: "input me jo option the wo hi dalna tha, style wale option style me hi rehne chahiye, visibility wale visibility me, saare option work bhi karne chahiye, aur ye indicator chart pe pehle se laga hua rehna chahiye." Uske hisaab se corrected pass:

- **Tabs placement audit:** Inputs tab me sirf screenshot wale options (GENERAL: Timezone/History; #1–4 SESSION: naam+3 swatches, Time, Extend, Opening range, Fibonacci levels, Bar), Style tab me sirf Style screenshots wale sections (BOX se INPUT VALUES tak), Visibility tab me sirf TV visibility rows (Ticks/Seconds/Minutes/Hours/Days/Weeks/Months/Ranges). Ek extra row jo §65 me galti se BOX me aa gayi thi — **Background opacity %** — screenshot me nahi hai, hata diya (field internal default 15% rehta hai; TV me opacity color picker ke andar hota hai, hamare native swatches me wo nahi milta).
- **Indicator pehle se laga hua:** `settings.sessions` default ab **true** hai, aur existing users ke liye ek one-time migration (`tv_fx_on68` marker) saved `sessions:false` ko bhi chart-load par ON karta hai — taaki sabke chart par FX Market Sessions pehle se dikhe. User menu/eye se OFF kare to uske baad marker ki wajah se jabardasti ON nahi hoga (uski choice permanent rehti hai).
- **Panel bilkul TV dark:** Sessions panel ab scoped dark theme (`fx68-dark`) me khulta hai kisi bhi app theme par — black background, dark inputs, white title — screenshot jaisa. Dusre indicators ka modal pehle jaisa hi rehta hai (class sirf sessions par lagta hai).
- **TV footer:** Sessions ke liye footer ab **Defaults / Cancel / Ok** hai (dusre indicators par Reset defaults/Done hi hai). Cancel asli kaam karta hai: panel khulne par cfg + visibility snapshot liya jata hai, Cancel par dono restore hokar modal band hota hai (test se verified: hist 7 → Cancel → 10; Ok → 7 persisted).
- **Percent modes ab drawing me bhi dikhte hain:** Sess % toggle ON par line ke end par `%` change label (+0.42% type) aata hai, Cross percent par bhi — pehle sirf stored hota tha. (TV wala alag percent axis is chart library me per-plot nahi ban sakta, isliye value same rehti hai bas label mode dikhata hai.)

**Verification:** naya `/tmp/test_fxsessions68.py` (15 checks, TOTAL FAILS: 0) — fresh load par sessions ON by default (bina click boxes + legend row + button active), dark class, footer Ok/Defaults/Cancel, bgOpacity row absent, Cancel restore (7→10) + Ok persist (7), dusre indicator par footer normal, percent toggle par plots bane rahe, user OFF kare to reload par OFF hi raha; updated purane tests (`63` 34, `64` 13, `65` 15, `66` 18, `67` 17 — sabme setup click conditional kiya kyunki indicator ab default ON hai) TOTAL FAILS: 0; regression `test_indleg48` 0 fails. Previews: `/home/user/section68-sessions-panel-dark.png` (TV screenshot se compare karo), `section68-sessions-style-dark.png`, `section68-chart-preapplied.png`. Final md5: `index.html` (neeche), `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). Served == disk, `node --check` OK, `/health` ok. (§68 local hai; live §66–67 commit `6e85603` hai — deploy sirf explicit ask par.)

## §69 — Price par tap/click se apne-aap horizontal line banne ka bug fix

User report: "mai price pe tap karta hu toh apne aap horizontal line apne aap ban jaa rha hai."

- **Wajah:** §61 ka plus button (`#plusBtn61`) hover par price-text ke saath bada pill (~63px wide) ban jata tha aur cursor ke Y par price axis par hi baith jata tha. Price par tap/click aksar usi pill par padta tha, isliye line "apne aap" ban jati thi.
- **Fix (targeted, feature remove nahi kiya):** button ab fixed chhota **22px "+" circle** hai (price-text pill khatam), aur price labels se alag axis ke andar wale kinare par (`right:64px`, left-scale par `left:64px`) bethata hai. Button sirf fine-pointer mouse hover par dikhta hai — touch/coarse pointer par kabhi nahi dikhta. Click guard: sirf asli mouse click (`detail > 0`, pointerType mouse) par line banti hai; tap/synthetic click reject hota hai. Drawing toolbar ka Horizontal Line tool pehle jaisa hi kaam karta hai.
- §61 settings help text bhi update kiya ("price par aam tap/click se line nahi banegi"). `test_scales61` ka plus assertion naye "+" button ke hisaab se update kiya.

**Verification:** naya `/tmp/test_priceplus69.py` (10 checks, TOTAL FAILS: 0) — button 22px "+" only aur labels se alag; price label par click → 0 lines; synthetic tap-click → 0; touch device par price par 3 tap → 0 lines aur button kabhi visible nahi; jaan-bujh kar chhote + par mouse click → exactly 1 hline. Regressions: `test_scales61` 58/58, `test_fxsessions68` 15/15, `test_indleg48` 0 fails; `node --check` OK; served == disk. Preview: `/home/user/section69-price-plus-fix.png`. Final md5: `index.html` 1bd633e7288a626765d295ba17e79e94, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged).

## §70 — NEW additive indicator "Shahid Session" (FX Market Sessions untouched)

User ask: naya native indicator **Shahid Session** — existing indicators, Bar Replay, HistData, data sources, UI features remove/replace/break kiye bina. Legend registration with Settings modal (Inputs/Style/Visibility), Eye hide/show, Trash remove, localStorage persistence.

- **Registration:** Indicators menu (Overlays section) me naya **Shahid Session** button (`#shahidBtn`, default OFF — additive hai, enable karne par hi chart par aata hai). Legend key `shahid` (`IND_LEGEND_KEYS`/`IND_LEGEND_META` me add), legend params text = enabled sessions naam + hist, status-line value = latest session hi/lo. Eye hide/show (`indHidden`), Trash remove (`settings.shahid=false` + save + sync, Ctrl+Z restore me shahid bhi included), gear se settings modal. Apna cfg localStorage `tv_shahidsessions_v1` me (FX ke `tv_fxsessions_v1` se alag), apna stats `window.__shStats`.
- **Defaults (spec):** Session 2 **london 02:00-05:00 orange** (#FD971F), Session 3 **new york 07:00-10:00 purple** (#AE81FF), Session 4 **london close 10:00-12:00 pink** (#FB71A3) — teeno ON. Session 1 spec me default nahi tha, isliye **OFF** par configurable rakha (naam/time/3 colors sab editable, checkbox se ON).
- **Inputs tab (spec placement):** GENERAL (Timezone + History), #1-#4 SESSION blocks (enable, naam, primary + 2 bar-color swatches, Time start-end, Extend, Opening range, Fibonacci levels, Bar — Yes/No), **BOX** (style Box/Background/Hamburger/Sandwich, border style/width, BG color, Dots, Include latest bar), **LABELS** (toggle/size/Top-Bottom/Inside-Outside + Name/Day/Price/Pips), **OPENING RANGE** (Periods mins 15, label size, label color mode + text color, label text hi/lo, Current session only, Breakout flag, Target lines, Target boxes, Data table), **CANDLE** (toggle, OHLC/High-Low, kitni latest sessions, color mode + 2 swatches), **FIBONACCI LEVELS** (toggle/style/width), **INFORMATION** (toggle/size/Pips-Price/period 50), **ALERTS VISUALISED** (start-end, OR breakouts, crossed H/L after close).
- **Style tab:** Bar Color, PlotCandle, Sess1_high..Sess4_low (8 line plots: preview/width/style/% mode), Cross sess1_high..sess4_low (8: triangle shape + Absolute/Percent), GRAPHIC OBJECTS (Boxes/Pane labels/Line fills/Lines/Tables), OUTPUT VALUES (Precision, Labels on price scale, Values in status line), INPUT VALUES (Inputs in status line).
- **Visibility tab:** Ticks, Seconds (1-59), Minutes (1-59), Hours (1-24), Days (1-366), Weeks (1-52), Months (1-12) dual-range sliders + Ranges master — same `fxVisGate` logic apne cfg par.
- **Footer (TV style):** Defaults dropdown (Default settings = pura cfg reset), **Cancel** (open-time snapshot restore), **Ok**, **pin** button (pinned par bahar/backdrop click se panel band nahi hota), **close** ✕ icon. Panel dark TV theme (`fx68-dark` class, sessions ke saath-sath shahid par bhi).
- **Rendering:** `drawShahidSessions()` FX drawer ka proven core apne cfg/stats ke saath clone hai — saari boxes/lines/fills/OR/labels sirf active `state.candles` se compute hote hain (Bar Replay cut-off par sliced candles, future sessions leak nahi) aur har element market time + price coordinates se anchored hai (pan/zoom par drift nahi). FX drawer/panel/handler code bilkul untouched hai (sirf modal routing me shahid branches add hue).

**Verification:** naya `/tmp/test_shahid70.py` (67 checks, TOTAL FAILS: 0) — defaults S2/S3/S4 exact, S1 configurable; enable par legend row + boxes + teeno instances; Inputs/Style/Visibility placement assertions (Style-only cheezein Inputs me nahi aur vice-versa); S2 off/on, naam change live, Visibility gate (15m par Minutes OFF → boxes 0), plot toggle + % mode, Cancel snapshot restore, Ok persist, Defaults dropdown reset, pin backdrop-block + unpin close, eye hide/show, reload persistence, candles-slice replay-safety (koi future instance nahi), trash remove. Regressions sab 0 fails: `test_fxsessions63` 34, `66` 18, `67` 17, `68` 15, `test_scales61` 58, `test_priceplus69` 10, `test_indleg48` 0. `node --check` OK, served == disk, `/health` ok. Previews: `/home/user/section70-shahid-chart.png`, `section70-shahid-panel-inputs.png`, `section70-shahid-panel-style.png`, `section70-shahid-panel-vis.png`. Final md5: `index.html` cc45fdcff48411c57aa4a97b9979e418, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). (§70 local hai; live abhi §68+§69 commit `2fb12bb` hai — deploy sirf explicit ask par.)

## §71 — Topbar (timeframe wali layer) chhote screen par scrollable

User ask: "mai upar wale layer ko scroll kar saku agar mera screen chhota hai toh jisme time frame hai uss wale layer ko" — chhote screen par top toolbar ka content (timeframes wagera) overflow ho jata hai lekin scroll nahi hota tha.

- **Wajah:** `#topbar` par `overflow-x:auto` pehle se tha aur content ~1749px chaura hai, lekin mouse wheel (vertical) sideways scroll nahi karta tha aur mouse drag-to-scroll bilkul nahi tha — sirf touch pan aur shift+wheel kaam karte the, wo bhi bina kisi visual hint ke (scrollbar hidden hai).
- **Fix (CSS + chhota JS, koi layout/structure change nahi):**
  - **Mouse wheel:** topbar ke upar wheel ghumane par ab layer sideways scroll hoti hai (sirf jab overflow ho; chart zoom par koi asar nahi kyunki wheel target topbar hota hai).
  - **Drag-to-scroll:** mouse pakad kar left/right drag karne par bhi scroll hota hai (grab/grabbing cursor overflow par `tb-drags` class se). Drag ke baad aane wala click suppress ho jata hai, isliye TF button pakad kar drag karne par galti se timeframe nahi badlega; normal click pehle jaisa hi kaam karta hai.
  - **Touch:** native horizontal pan pehle se kaam karta tha, ab bhi karta hai (pointerType touch par JS drag interfere nahi karta).
  - **Affordance:** hover par patli scrollbar dikhti hai taaki pata chale layer scrollable hai. Dropdown menus (Indicators/fixed menus) unaffected hain — scroll ke baad bhi khulte hain.

**Verification:** naya `/tmp/test_topbar71.py` (12 checks, TOTAL FAILS: 0) — 800px window par overflow + grab class; wheel down/up sideways scroll; mouse drag scroll; TF button se drag par scroll hua lekin TF nahi badla (click suppress); normal TF click abhi bhi change karta hai; Indicators dropdown scroll ke baad bhi khulta hai; mobile (390px touch) par CDP touch-swipe se topbar scroll hua. Regressions 0 fails: `test_priceplus69` 10, `test_shahid70` 67, `test_indleg48` 0. `node --check` OK, served == disk, `/health` ok. Previews: `/home/user/section71-topbar-scroll-800.png`, `section71-topbar-scroll-mobile.png`. Final md5: `index.html` 435c5192b62ae08e1e4a8372f30b06de, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). (§70 + §71 dono local hain; live abhi §68+§69 commit `2fb12bb` hai — deploy sirf explicit ask par.)

## §72 — 1h+ rendering bug fix (FX Market Sessions + Shahid Session, targeted only)

User ask: kuch remove/delete/replace nahi karna; sirf 1h (higher-timeframe) rendering bug fix karna hai taaki 1h 15m jaisa clean/compact dikhe.

- **Reproduce:** 1h par visible range ~9.5 din ka hota hai, isliye hist=10 ke saath dono indicators ke ~60 boxes (30+30) ek saath on-screen aa jate thay — fills/labels/OR-labels/price-tags stack hokar poori chart horizontal stripes se bhar jati thi (boxes ki widths sahi thin, lekin density + label/tag clutter bug tha).
- **Fixes (dono drawers `drawSessions` + `drawShahidSessions` me, `hiTF = TF >= 3600` guard ke saath; 15m aur neeche bilkul unchanged):**
  1. **Strict session end + clamp:** non-extend sessions ka right edge ab exact `session_end` timestamp ke coordinate par `Math.min(rx, W)` se clamp hota hai; coordinate null ho to last included bar ke end tak clamp (right-edge stretch kabhi nahi). OR right edge bhi session-end se aage nahi badhta. `extend=true` par behavior pehle jaisa (right edge tak).
  2. **HTF density:** 1h+ par per-session latest **3 instances** hi draw hote hain (hist setting <1h par unchanged) — 1h boxes 30→9 per indicator.
  3. **Label dedupe:** 1h+ par box name labels sirf latest 2 instances par, OR hi/lo labels sirf latest instance par (purane instances par label clutter khatam).
  4. **Price-scale tags dedupe:** 1h+ par tags sirf latest session ke hi/lo (pehle har session slot ke), aur <14px collision par duplicate tag skip — ek shared registry (`window.__sessTagYs`, per-redraw reset) se dono indicators saath hone par bhi tags overlap nahi hote. `Labels on price scale` toggle pehle jaisa respect hota hai.
  5. **`clearOverlays()`:** naya function jo TF switch par (naye candles load hone se pehle) dono indicators ke stats/latestInfo/tag-registry zero karke canvas clear kar deta hai — stale boxes kabhi nahi rehte. TF click handler me `loadSymbol` se pehle call add ki.
  6. **Boundaries:** session start/end pehle se hi exact epoch timestamps (selected timezone offset ke saath, overnight wrap ke saath) binary-search se compute hote hain — bar-count assumptions nahi hain; isko §72 test me 1h par bhi verify kiya (closed sessions ke end coords viewport ke andar).

**Verification:** naya `/tmp/test_sessions72.py` (16 checks, TOTAL FAILS: 0) — 15m baseline unchanged (8/7 boxes); `clearOverlays()` exists + stats zero + redraw restore; 1h par FX 9 boxes, Shahid 9 boxes (pehle 30/30), instances==boxes; closed-session end coords right-edge ke andar; tag registry <=4 tags aur koi <14px collision nahi; extend=true par bhi boxes bane; 1h replay-slice par dono indicators me future instances 0; 1h→15m wapas aane par counts normal (koi stale overlay nahi). Regressions 0 fails: `test_fxsessions63` 34, `test_fxsessions68` 15, `test_shahid70` 67, `test_priceplus69` 10. `node --check` OK, served == disk, `/health` ok. Previews: `/home/user/section72-1h-before.png` (bug), `section72-1h-after.png` (fix), `section72-15m-before.png`. Final md5: `index.html` 6a28693d5fea8f10a79c3460761913fd, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). (§72 local hai; live abhi §70+§71 commit `e77f042` hai — deploy sirf explicit ask par.)

## §73 — Pan/zoom coordinate drift fix (FX Market Sessions + Shahid Session)

User ask: §72 wala 1h clamp retained rahe; uske saath strict market-coordinate anchoring — koi pan dx/dy pixel-delta ya cached screen offset kabhi session overlays par apply na ho; har frame same `timeToCoordinate()`/`priceToCoordinate()` helpers se recompute; overlay canvas par koi transform/scroll mismatch nahi; verification me pan/zoom ke pehle-baad startTime/endTime/high/low anchors unchanged + visually locked.

- **Audit findings:** Session drawers pehle se hi har draw me market coords (`timeToCoordinate`/`priceToCoordinate`) se compute karte thay aur koi pixel-delta apply nahi hota tha — lekin redraw triggers me gaps thay: (a) container wheel/pointer-drag sync-redraw (§54 `syncPosRedraw54`) sirf long/short position drawings par gated tha, sessions par nahi; (b) price-axis pan/zoom par time-range subscriptions fire hi nahi hote (LW v4.2 me price-range-change API bhi nahi hai), isliye Y stale reh sakta tha; (c) canvas backing-store size sirf `fitChart` par set hota tha — resize race par scale mismatch possible tha.
- **Fixes (targeted, dono indicators par ek saath kyunki dono ek hi `drawDrawings` chain se draw hote hain):**
  1. `syncPosRedraw54` ka long/short gate hataya — ab container wheel + pointer-drag par har frame same-task me sessions bhi sync redraw hote hain (drawing-tool drag gates pehle jaise hi hain, §52/§54 behavior unaffected).
  2. Naya coalesced `scheduleSessionRedraw73()` rAF scheduler — `subscribeVisibleLogicalRangeChange`, `subscribeVisibleTimeRangeChange`, `subscribeSizeChange` teeno handlers par ab `drawDrawings()` + `scheduleDrawingsRedraw()` + `scheduleSessionRedraw73()` chalta hai (resize/wheel/pointer-drag sab cover).
  3. Canvas self-heal: har `drawDrawings` par backing-store size/style `container * dpr` se match kiya jata hai, aur `fitChart` me bhi `left/top=0`, `transform=none` explicitly reset — overlay canvas kabhi stale scale/transform mismatch me nahi rehta.
  4. §72 retained: strict session-end clamp, 1h+ latest-3 density, label/tag dedupe, TF-switch `clearOverlays()`.

**Verification:** naya `/tmp/test_anchor73.py` (19 checks, TOTAL FAILS: 0) — 1h par (autoscale OFF karke) baseline anchors capture kiye, phir real gestures: time-pan drag, pane wheel-zoom, price-axis wheel, price-axis drag, viewport resize 1400→1100→1400 — har step ke baad dono indicators ke closed-session anchors (`name, startTime, endTime, high, low`) **byte-identical** rahe, aur har step par expected market-coordinate point par canvas pixel locked mila (alpha 220-239); resize ke baad canvas backing == `containerWidth * dpr` exactly. Regressions 0 fails: `test_sessions72` 16, `test_shahid70` 67, `test_fxsessions68` 15, `test_priceplus69` 10. `node --check` OK, served == disk, `/health` ok. Preview: `/home/user/section73-1h-panned-locked.png`. Final md5: `index.html` 58499de7f6c3087d08c4384ec41a665b, `server.py dbd918200b49971b8140f2f13c0ded68` (unchanged). (§73 local hai; live abhi §70+§71 commit `e77f042` hai — deploy sirf explicit ask par.)

## Section 74 — Poora app sweep + TradingView parity (CRITICAL bug fix + shortcuts + help + indicator search)

User ask: "pure tool ko 1000 baar use kro ek ek karke bug find karke thik kro, poori internet chhaan maro — mere website me TradingView banne me kya kami hai, find karo, add karo, aur behatar banao."

### CRITICAL BUG FIX — ATR indicator ON karne par crash
- **Bug:** `ind.atr` block me `addLine(...)` ka result `s` me assign hi nahi tha, lekin neeche `atrSeries61 = s; s._lv61 = ...` use ho raha tha → `ReferenceError: s is not defined`. ATR ON karte hi pageerror, aur uske baad ke saare indicator toggles fail.
- **Fix:** `const s = addLine(...)` — ek line. Ab ATR legend row + value (e.g. `ATR 14 207.71`) sahi banta hai, koi pageerror nahi.

### TradingView-parity additions (research: TV shortcuts/help/search patterns)
1. **TV drawing shortcuts:** `Alt+H` Horizontal line, `Alt+V` Vertical line, `Alt+T` Trend line, `Alt+F` Fibonacci — ek press me tool active (Esc se cursor wapas). Pehle ye shortcuts missing thay (sirf Alt+A/Alt+R thay).
2. **Replay shortcut parity:** `Shift+↓` = replay play/pause (Space ke saath-saath, TV jaisa).
3. **Shortcuts help modal:** `?` key ya topbar ka `?` button → saare shortcuts ki list modal (Ctrl+K, Alt+A/H/V/T/F/R, Shift+T, Alt+Shift+S, Ctrl+Z/Y/C/V, Space/→, 0-9, Esc). Esc/Done se band. Pehle help kahin listed hi nahi thi.
4. **Indicators panel search:** panel ke top par search box — naam type karo, sirf matching indicators dikhte hain (live filter, clear par sab wapas). Pehle 17 indicators scroll karke dhundhne padte thay.
5. **Remove-all-indicators coverage fix:** `removeAllIndicators()` (trash-all) ab **Shahid Session** ko bhi OFF karta hai — pehle Shahid miss ho raha tha jabki "saare indicators remove" ka claim tha.

### Sweep anomalies — sab verify kiye, app sahi tha (test-flow gaps thay)
- Bar Replay: replayBtn click sirf start-menu kholta hai (Bar/Date pick) — sahi TV flow; pick → play/pause/step/exit sab verified working.
- Chart context menu: drawMode≠cursor me right-click drawing cancel karta hai (TV workflow, sahi); cursor mode me menu khulta hai — Copy price / Add alert / Add horizontal line sab working.
- Watchlist add: input sahi kaam karta hai (Enter → add + clear).

### Verification
- `/tmp/test74.py` **28/28 PASS**: ATR fix (series + legend value), saare 7 indicator toggles bina pageerror, Alt+H/V/T/F tools, `?` modal (key + button + Esc + Done), indicator search filter (sma → 3/17, clear → 17/17), removeAll Shahid coverage, context menu + addline (0→1), replay full flow (pick/play/pause/step 893→894/exit), watchlist add.
- Regressions 0 fails: anchor73 19/19, sessions72 16/16, shahid70 67/67, fxsessions68 15/15, priceplus69 10/10.
- **Stress loop (`/tmp/stress74.py`): 220 operations, 0 pageerrors, 0 fails** — saare 17 indicators ON/OFF ×3 rounds (legend values har round check), TF cycles 15m→1h→4h→15m ×5 (anchors har wapsi byte-identical), 1h par pan/zoom/resize ×15 (anchors stuck), settings modal har key ×2, 8 drawing tools ×2, sessions/shahid toggles ×6.
- Previews: `section74-atr-fixed.png`, `section74-indicator-search.png`, `section74-shortcuts-help.png`.
- `node --check` OK; served==disk md5 match. **Local only (deploy pending explicit ask, §72+§73 ke saath).**

## Section 75 — TradingView parity push: 17 chart types, +18 indicators, +3 drawing tools, Compare overlay, poori shortcut list

User ask: "99% same bnao internet chhaan maro kuchh n chhute." TV ki official feature/shortcut lists research karke (tradingview.com/features, Charting Library ChartStyle enum, shortcut guides) app se match kiya, fir gaps bhare. Saara kaam additive — existing kuchh remove/replace nahi.

### Chart types: 6 → 17 (TV ki poori list minus Volume Candles/Footprint)
- Pehle thay: Candles, Heikin Ashi, Hollow, Bars, Line, Area.
- **Naye:** Baseline (vendored LW `addBaselineSeries`), Step Line (`LineType.WithSteps`), Line with Markers, Columns, HLC Area, High-Low, **Renko, Range, Line Break (3-line), Kagi, Point & Figure** — ye paanchnon price-based derived series hain (TV bhi time ignore karta hai); end-anchored uniform times ke saath render hote hain (visible-range guard derived series length ke hisaab se clamp hota hai). HA pehle se tha, ab uski smoothed values bhi test me candles se alag verify hui.

### Indicators: 17 → 35 (+18 TV built-ins, sab settings-modal fields + legend values + own panes ke saath)
- **Overlays:** WMA, HMA, DEMA, TEMA, VWMA, Ichimoku Cloud (Tenkan/Kijun/Senkou A+B displacement + Chikou), Donchian Channels, Keltner Channels.
- **Oscillators (alag pane/scale):** ADX (+DI/-DI), CCI, Williams %R, ROC, Momentum, Awesome Oscillator (histogram), Stoch RSI, MFI, OBV, Chaikin MF.
- Wiring existing pattern se: panel checkbox → `IND_LEGEND_KEYS` → `IND_LEGEND_META` (Inputs tab fields) → calc → `addIndicators` branch → `indValueText` → `updatePaneMargins` pane. `localStorage` me naya `tv_ind` keys auto-save (existing mechanism).

### Drawing tools: 30 → 33 (TV ke Gann/Fib/Regression families)
- **Gann Fan** (Trend Lines group): p1 se 1x1-based ratio rays (8/1 … 1/8), 1x1 highlighted.
- **Regression Trend** (Trend Lines group): dono points ke beech ke candles par linear regression + ±1σ channel lines.
- **Fibonacci Time Zone** ("Fibonacci & Gann" group): fib bar-counts (1,2,3,5,…,233) par vertical lines.
- Creation generic 2-click flow se (koi naya creation code nahi), render `drawOne` me, hit-test trend jaisa. Default colors + `DRAW_LABELS` entries added.

### Compare overlay (TV style)
- Compare button (⊕) ab search ko "armed" karta hai; symbol pick karne par wahi symbol **% normalized line** banke overlay scale par add hota hai (title + % last-value axis tag ke saath), main symbol nahi badalta. Dobara button = clear; trash-all indicators bhi compares clear karta hai; symbol/TF switch par purana compare auto-clear.

### Shortcuts parity (TV list se missing sab add)
- `/` ab **Indicators panel** kholta hai (TV exact; pehle symbol search tha — Ctrl+K symbol search hi rehta hai).
- Chart par **type karo → symbol search** prefilled (TV jaisa, cursor mode me).
- `,` → interval box; **Alt+L** log scale, **Alt+P** percent scale, **Alt+W** watchlist add, **Alt+S** screenshot copy, **Alt+G** Go-to-date modal (chart centre / replay jump), **Alt+C** cursor, **Alt+Shift+R** rectangle, **Ctrl+Alt+H** drawings hide/show, **Ctrl+,** chart settings, **Ctrl+S** layout save toast, **Ctrl+↑↓** zoom, **Ctrl+←→** scroll.
- Help modal (`?`) updated: `/`, type-to-search, Alt+L/P/W/S/G, Ctrl+arrows sab listed.
- **Bug fix (test me mila):** purana `Alt+R` handler `Alt+Shift+R` ko bhi reset-view samajh raha tha — `!e.shiftKey` guard lagaya.

### Verification
- `/tmp/test75.py` **56/56 PASS**: 17 chart types (options list + har type data>0 + Renko/HA derived-alag checks), 18 naye indicators (legend values + 35 checkboxes + Ichimoku settings modal), 3 naye tools (creation + type + hit-test select), compare (add → list=1, symbol unchanged, clear), poore naye shortcuts (`/`, `,`, type-search, Alt+L/P/W, Alt+Shift+R, Ctrl+Alt+H, Ctrl+,, Ctrl+arrows scroll+zoom, Ctrl+S, Alt+G goto target range me).
- Regressions 0 fails: test74 28/28, anchor73 19/19, sessions72 16/16, shahid70 67/67, fxsessions68 15/15, priceplus69 10/10.
- **Stress (`/tmp/stress74.py`, ab 35 indicators auto-include): 328 operations, 0 pageerrors, 0 fails** — TF cycles ×5 anchors byte-identical, 1h pan/zoom/resize ×15 locked, har indicator round legend values.
- Previews: `section75-renko.png`, `section75-baseline.png`, `section75-ichimoku-channels.png`, `section75-gann-regression-fibtz.png`, `section75-compare.png`.
- `node --check` OK; served==disk md5 match. **Local only (deploy pending explicit ask, §72+§73+§74+§75 ke saath).**

### Imaandari se baaki gaps (99% ke liye jo abhi bhi reh gaye)
1. **Pine Script engine: 0** — TV ka sabse bada ecosystem (100k+ community scripts); is architecture me possible nahi sliver ke bina.
2. **Multi-chart layouts: 1/16** — ek screen me 16 charts TV deta hai; hum single-chart app hai (bada refactor chahiye).
3. **Indicators: 35/100+** — TV ke ~65+ built-in aur bache hain (Volume Profile, TSI, UO, CMO, breadth indicators...), agle sections me bhare ja sakte hain.
4. **Volume Footprint / Session VP / VolCandle** — tick-level data chahiye jo free feeds nahi dete.
5. Drawing tools ~90+ me se ~57 niche tools (Gann Box/Square, Fib Spiral/Wedge, etc.) bache hain.

## Section 76 (Milestone M2) — Cloud Sync lite: apna key-based sync, har device par same setup

User approval: "m2 shuru kro". Strictly additive — koi existing feature touch/remove nahi; localStorage source-of-truth hi rehta hai.

### Server (`server.py`, additive)
- `POST /api/sync/push` {key, state} → `sync_data.json` me save (temp-file + atomic replace); `GET /api/sync/pull?key=` → state wapas. Key validation (4–64 chars, alnum/-/_), payload cap 512KB, store cap 200 keys (purane prune). Baaki saare routes untouched. `sync_data.json` runtime data hai (repo me nahi jayega).

### Client (`index.html`, additive)
- Topbar me ☁ **Sync button** + modal: key display/input, **"Naya key banao"** (crypto-random `TRADE-XXXX-XXXX`), **Sync now**, **Cloud se load** (2-step confirm — pehli click "Pakka?" phir overwrite + reload), **Auto-sync checkbox** (15s debounced check, sirf state change par push).
- Payload = saari `tv_*` keys **except** `tv_sync_key`, `tv_sync_auto`, `tv_sync_last`, `tv_cache_last` (device-local + bada cache bahar). Pull par bhi wahi skip list (cloud kabhi device keys overwrite nahi karta).
- Har fail path safe: toast + status line ("local data safe hai"), koi crash nahi; status line me last-sync time (device-local `tv_sync_last`).
- Honest UI note: key = password (share mat karo); Render redeploy/restart par server file reset ho sakti hai — local hamesha safe.

### Verification
- `/tmp/test76.py` **19/19 PASS**: modal khula, key-format + persist, push→server pull marker mila, exclusions (tv_sync_key/tv_cache_last payload se bahar), delete→2-step pull→reload par restore, auto-sync ON persist + change 24s ke andar cloud par, wrong-key par fail-status + local data untouched + koi reload nahi, regression-lite (17 chart types intact), 0 pageerrors.
- Regressions 0 fails: test74 28/28, test75 56/56. `node --check` + python syntax OK; served==disk md5 `00cb498a…`.
- Preview: `section76-sync-modal.png`.
- **Local only (push pending explicit ask).** Comparison page par Cloud Sync row ab outdated hai (Missing → lite Done) — next docs update me fix hoga.

## Section 77 (Milestone M3) — Screener lite: poora bazaar ek table me

User ne bola "tumko jo sahi lage oo kr lo" — M2 push ke liye token chahiye hota hai, isliye pehle M3 bana diya taaki dono **ek token, ek push** me jayein. Strictly additive.

### Server (`server.py`, additive)
- `GET /api/screener` — sirf public no-key Binance endpoints (pehle se use ho raha `data-api.binance.vision`): `ticker/24hr` (saare pairs, ek call) → quoteVolume ke hisaab se **top-30 USDT** (leveraged UP/DOWN/BULL/BEAR + stablecoin bases USDC/USD1/FDUSD/TUSD/DAI/USDP excluded — ye screener me bekaar jagah lete hain). Phir har symbol ke **1h klines (limit 100, parallel x8)** se RSI(14) Wilder + MA20 + aboveMA flag. 60s in-memory cache (pehla call ~4s, cached ~instant). Baaki routes untouched.

### Client (`index.html`, additive)
- Topbar me **▦ Screener button** + bada modal: search box, filter (Sab/Gainers/Losers/RSI≥70/RSI≤30/MA20-upar), **column header click = sort** (▼/▲ indicator), Signal column (🔥 Overbought / ❄️ Oversold / ▲▼ MA20).
- **Watchlist merge:** existing `/api/tickers` se watchlist symbols bhi rows me (dedupe — jo symbol top-30 me hai uski ek hi row); un par RSI/MA "—" (Yahoo delayed, UI me honestly likha).
- **Row click = usi symbol ka chart** (modal band + `pickSymbol`). Modal khula ho to 30s auto-refresh. Status/Updated lines har state me.
- Test me total **38 rows** (30 crypto + 8 watchlist extras) aayi thein.

### Verification
- curl `/api/screener`: 30 rows, RSI nulls 0, sab 0–100 range me, cache same `updatedAt`.
- `/tmp/test77.py` **21/21 PASS**: modal+rows(38), stablecoin-excluded, watchlist-merge, default desc sort + header-flip, Gainers filter (saare % > 0), Overbought filter (RSI ≥ 70), search "BTC" → sirf BTCUSDT, search-clear restore, ETHUSDT row-click → modal band + `state.symbol === ETHUSDT`, refresh + updated/status lines, regression-lite, 0 pageerrors.
- Regressions 0 fails: test74 28/28, test75 56/56, test76 19/19. `node --check` + python syntax OK; served==disk md5 `4ec8ce96…`.
- Preview: `section77-screener.png`.
- **Local only** — §76 (M2) ke saath ek hi push me jayega (naya PAT chahiye hoga, purana revoke wala kaam nahi karega).

## Section 78 (Milestone M5-lite) — Multi-Chart: 2 Pane / 4 Grid + Sync Lock + Crosshair Sync + Pane Resize

User ask: 100-ideas list ke items **1–5** ("1 se 5 tak ka kaam karo… website ko accha se accha banana hai"). Audit ne ise sabse risky (single-chart globals) bola tha — isliye **strictly additive overlay design**: 1-Pane mode = purana single chart bilkul untouched; multi mode `chartWrap` ke upar ek z-40 overlay grid hai (exit par sab waisa hi).

### Kya add hua (items 1–5)
1. **2-Pane** — topbar me naya `1 Pane / 2 Pane / 4 Grid` select; 2-pane side-by-side, har pane apna Lightweight-Charts instance + apni candles (`/api/klines` reuse, server me koi change nahi).
2. **4-Grid** — 2×2 (row/column splitters ke saath).
3. **Sync Lock** — ON (default): main chart ka symbol/TF badalte hi saare pane wahi ho jate hain (700ms poll propagation; pane-head click lock mode me main se hokar sab par lagta hai). OFF: har pane apna symbol/TF (pane head par naam/TF click = prompt edit). Preference `tv_multi_lock` persisted.
4. **Crosshair + Range Sync** — ek pane par crosshair dusre par bhi same time par (close-price lookup); visible time-range bhi sync (event + tick master-pane0). Toggle `tv_multi_cross` persisted.
5. **Pane Resize** — beech wali splitter bars drag karke size badlo (flex weights), vertical + horizontal dono.

### Design/engineering notes
- Pane defaults: `[current symbol, BTCUSDT, ETHUSDT, SOLUSDT, XAUUSD]` unique karke.
- Live refresh: ~10s par `series.update` merge (visible range disturb nahi hota).
- Theme: panes settings theme se (dark `#131722` / light `#ffffff`).
- **Dev me mile 2 bugs fix:** (a) LW v4 API naam `getVisibleRange()` hai (`getVisibleTimeRange` v4 me nahi — test ne pakda); (b) `autoSize:true` pane destroy par async `Object is disposed` pageerror de raha tha → autoSize hata kar **guarded ResizeObserver + dead-pane flags** lagaye (destroy par RO disconnect pehle, phir remove).
- **Imaandaar lite limits:** multi mode me candles hi hain — indicators/drawings/replay/compare/single-chart features **1-Pane mode** me hain (overlay unhe dhakta hai, kuch break nahi hota). Pane chart-type fixed candles (per-pane type selector baad me kabhi). Symbol/TF edit prompt-based (lite).

### Verification
- `/tmp/test78.py` **20/20 PASS**: default hidden, 2-pane (pane0=current, pane1=ETHUSDT, sizes 493×742), crosshair detect, splitter drag 493→641px, range sync (pane1 range = pane0), lock-ON SOLUSDT propagation saare panes par, lock-OFF isolation + persisted, pane prompt change sirf usi pane par, 4-grid (2 vertical + 1 horizontal splitter), exit → main canvas wapas visible + symbol switch intact, regression-lite, 0 pageerrors.
- Regressions 0 fails: test74 28/28, test75 56/56, test76 19/19, test77 21/21. `node --check` OK; served==disk md5 `2448e8ef…`.
- Previews: `section78-multi2.png`, `section78-multi4.png`.
- **Local only (push pending ask — naya PAT chahiye hoga).**

## Section 79 (Items 6–10) — Pane Fullscreen, Layout Presets, Active Pane, Per-Pane TF Select, Chart PDF

- **Item 6 Pane Fullscreen:** har pane head me ⛶ button — wahi pane poora, baaki chhupe; dobara dabao to wapas.
- **Item 7 Layout Presets:** dropdown me ab 5 options — 1 Pane / 2 Pane / **2 Stack** (uper-neeche) / **3 Pane** / 4 Grid. Layout choice `tv_multi_layout` me save, reload par auto-restore.
- **Item 8 Active Pane:** pane par click = active (neeli outline); Sync-Lock OFF me watchlist/search/screener se symbol badalne par sirf **active pane** badalta hai.
- **Item 9 Per-pane TF:** pane-head TF ab prompt-button ki jagah **select dropdown** (1m…1M + Custom… prompt). Lock ON me main TF follow, OFF me har pane apna.
- **Item 10 Chart PDF:** topbar **PDF button** — chart screenshot (LW `takeScreenshot`, fallback canvas composite) + stats table (symbol/TF/price/24h%) print-window me khulta hai, wahan se Print/Save-as-PDF. Popup-block par imaandaar toast.

Verification: test79 **16/16 PASS** (2v stack rects, 3-pane row, fs toggle 994px, active routing SOL sirf pane1 par, TF select 1h sirf pane0, layout pref save/exit=1/reload auto-restore, PDF popup content check, regression-lite, 0 pageerrors). Local only.

## Section 80 (Items 11–20) — +11 indicators: TSI, UO, CMO, Aroon, Visual Builder, Chaikin, A/D, PVT, BB %B+BW, Divergence Marks, Volume Profile Lite

Panel 35 → **46 checkboxes**; sab existing pattern se (META fields → settings modal, legend values, own panes + margins).
- **11 TSI** (double-EMA momentum + signal), **12 Ultimate Oscillator**, **13 CMO**, **14 Aroon** (up/dn lines), **16 Chaikin Oscillator**, **17 A/D Line + PVT** (2 ids), **18 BB %B + Bandwidth** (2 lines ek pane).
- **15 Visual Builder (custom1):** settings fields Source (0 Close / 1 RSI / 2 MACD line) + Source Length + Smooth (0 none / 1 SMA / 2 EMA) + Smooth Length — bina code apna indicator pane me.
- **19 Divergence Marks (divmark):** price pivots vs RSI pivots ke beech bearish/bullish divergence par chart par cello-green/red "Div" arrows (mainSeries markers; har rebuild par reset + re-add, toggle-off par saaf). 1D test par 12 marks mile.
- **20 Volume Profile Lite (volprofile):** apna canvas layer (`#vpLayer80`) — visible candles ka 24-row volume distribution right side bars + POC/VAH/VAL dashed lines, visible-range change par redraw. Legend me POC price.
Verification: test80 **16/16 PASS** (46 checkboxes, 9 pane indicators legend, custom1 teeno modes direct-check, divmark shape, VP layer+POC). Screenshot section80-indicators.png. Local only.

## Section 81 (Items 21–30) — HTF overlays/RSI/SR, MTF Dashboard, Futures tiles, badges, favourite TF

- **21–22 HTF EMA/SMA overlay + HTF RSI pane:** naye indicators `htfema/htfsma/htfrsi` — settings me "HTF minutes" (240=4h, 1440=1D, 10080=1W) + length; HTF candles `/api/klines` se lazy-cache (`htfCache81`), aligned step-values main candles par; fetch complete hone par auto-rebuild.
- **23 MTF Dashboard:** topbar **MTF button** → modal table (current + BTC/ETH/XAU × 15m/1h/4h/1D): trend ▲▼ (EMA50) + RSI14 har cell me.
- **24 HTF S/R:** indicator `htfsr` — daily pivots se sabse paas ki 3 resistance + 3 support dashed price-lines (D-H/D-L), toggle-off par saaf.
- **25 Premium Chip:** perp symbols (OKX/GATE/BITGET/MEXC gold, `.P`) par header me **Prem ±%** chip (perp vs spot tickers se, ~12s refresh).
- **26–28 Futures tiles:** server `GET /api/perpdata` (Binance USD-M fapi public: premiumIndex funding/mark + openInterest + globalLongShortAccountRatio, 30s cache) + topbar **Futures button** modal (Funding/Mark/Premium/OI/L-S ratio). Sandbox se fapi unreachable hai isliye yahan honest "nahi mila" status aata hai — endpoint/format sahi hai.
- **29 Source Badge:** symbol ke paas **LIVE/DELAYED/ARCHIVE** chip (Binance=LIVE, Yahoo=DELAYED, broker deep-history=ARCHIVE).
- **30 Favourite TFs:** TF button par **Alt+click** = favourite toggle (`tv_fav_tfs`), chips TF-strip ke paas, click = TF lagao.

Verification: test81 **14/14 PASS** (perpdata JSON, badge LIVE, HTF cache bhar gaya, S/R 6 lines, MTF rows+RSI, futures status, premium chip +0.63% live, fav TF save+chip+apply, regression 50 indicators). Ek dev-bug fix: badge pehle symExch ke andar tha (loadSymbol textContent use uda deta tha) → sibling kiya. Local only.

## Section 82 — Items 31–40: 11 Naye Drawing Tools + Magnet Strength (LOCAL, test82 8/8 PASS)
- **31 Gann Box** (`gannbox`, Fib group): box + dono diagonals + ¼/½/¾ grid lines.
- **32 Gann Square** (`gannsq`, Fib group): concentric squares (1/.75/.5/.25) + diagonals + midlines — fan se alag pattern.
- **33 Fibonacci Spiral** (`fibspiral`): golden-ratio logarithmic spiral (2.6 turns) p1→p2 radius lite.
- **34 Fibonacci Wedge** (`fibwedge`): p1 se 5 rays (0.236/0.382/0.5/0.618/1.618 ratios, 2.2× extension).
- **35 Fibonacci Arcs** (`fibarcs`): concentric circles 0.236…2.618 × radius — pixel-space circles (lite).
- **36 Speed Resistance Lines** (`speedres`, Trend group): ⅓/⅔ horizontal lines + 3 rays from p1.
- **37 Elliott Triangle** (`elltri`, Patterns, 5 pts): A–B–C–D–E labels + contracting A→E / B→D dashed extensions.
- **38 ABCD** (`abcd`, Patterns, 4 pts): A/B/C/D labels + C→D dashed projection.
- **39 Harmonic patterns** (`harmg` Gartley / `harmb` Bat / `harmc` Cypher, Patterns, 5 pts X-A-B-C-D): D-target vertical dashed + label (Gartley/Bat 0.786/0.886 × XA; Cypher lite me same display).
- **40 Magnet strength**: Weak-mode snap radius ab `tv_magnet_str` (default 0.18 = candle range 18%) — **Shift+click magnet button** 0.08→0.18→0.30→0.45 cycle, toast hint. Strong mode unchanged.
- Registration: DRAW_LABELS (33→44), TOOL_GROUPS flyouts (trend/fib/patterns), DEF_COLORS, PTSARR_TYPES + TOOL_NEED (abcd:4, elltri/harm*:5), drawOne cases, hitDrawing (6 naye 2-pt tools gannfan branch me). 
- Files: sirf `static/index.html` (md5 `39bbfaa4…`). Test: `test82.py` 8/8 (11 tools registrations; UI se speedres + ABCD create; 9 programmatic render; magnet str save + mode unchanged; 17 chart types intact; 0 errors). Screenshot `section82-drawings.png`.

## Section 83 — Items 41–50: Alerts Pro (LOCAL, test83 22/22 PASS)
- **41 Multi-condition**: price alert ke saath dusri RSI shart + AND/OR logic (modal me "Dusri shart" row).
- **42 Repeating alerts**: 🔁 Repeat — trigger ke baad alert rehta hai, price dusri side jaye tabhi dobara bajta hai (spam-proof crossing logic).
- **43 Alert History**: har trigger `tv_alert_log` me (max 50) — Alerts side-panel me "Alert History" section + clear (×) button.
- **44 Sound choices**: Beep / Double Beep / Chime / Silent (`tv_alert_sound`) + modal me 🔔 Test button.
- **45 Drawing-line alerts**: hline/trend/ray/extline/infoline select karke lagao — price line cross kare tab alert; **line move karo to alert bhi move** (uid se follow); drawing delete ho to alert auto-remove + log.
- **46 % Move alerts**: ±X% in 15m/1h/4h/1D.
- **47 RSI-level alerts**: standalone RSI ≥/≤ value alert (Wilder RSI14 live candles se).
- **48 Expiry**: Never / 1 din / 1 hafta — expire alerts auto-prune + toast.
- **49 Distance %**: Alerts list me current-symbol price alerts par "≈ +x.xx% door" (5s refresh).
- **50 Notification toggle**: browser notification ON/OFF (`tv_alert_notif`) + Test button se notification bhi test.
- Backward-compatible: purane `{symbol,price,cond}` alerts bina `kind` ke bhi chalte hain (default price/one-shot). Modal me Type select (Price/RSI/%Move/Drawing) se rows toggle.
- Files: sirf `static/index.html` (md5 `3432c5b5…`). Test: `test83.py` 22/22 (modal UI se price+drawing alerts; repeat cross-logic 3 checks; multi AND; expiry prune; sound/notif save; history clear; 0 errors).

## Section 84 — Items 51–60: Screener Pro + Watchlist Pro (LOCAL, test84 21/21 PASS)
- **51 Screener presets**: 💾 Preset save (naam prompt) — search+filter yaad; chips se apply/delete (`tv_scr_presets`).
- **52 MA-se-% column**: naya sortable column — price MA20 se kitne % upar/neeche (client-side compute).
- **53 RSI heat-bar**: RSI cell me rang-biranga mini bar (🟢≤30 🟠mid 🔴≥70).
- **54 Top badges**: sabse bada gainer 🏆 / loser 💀 badge.
- **55 Row ⭐**: har screener row par star — click = watchlist add/remove (chart nahi khulta, capture handler).
- **56 Filtered sab add**: "＋ Filtered sab Watchlist me" button — abhi dikh rahi rows saari watchlist me.
- **57 Watchlist groups (folders)**: 📁 select + ＋Group + 🗑 delete; har group apni list (`tv_wl_groups` + active yad); purani list Default me migrate.
- **58 WL search**: "Watchlist me filter…" input — type karte hi rows filter.
- **59 WL sort**: Manual / %↓ / %↑ / A–Z select (ticker re-render par bhi view re-apply hota hai).
- **60 Export/Import**: ⬇ Export (JSON download, group ke symbols) / ⬆ Import (.json/.csv/.txt merge, dedupe).
- Files: sirf `static/index.html` (md5 `b395caf5…`), server unchanged. Test: `test84.py` 21/21 (UI se star/add-all/preset/group/search/sort/export-download/import; 0 errors). Screenshot `section84-screener.png`.

## Section 85 — Items 61–70: Replay/Backtest Pro + Paper Auto LITE (LOCAL, test85 21/21 PASS)
- **61 Replay Loop**: 🔁 toggle — end par aaye to start se dobara (`tv_replay_loop`).
- **62 Replay date-jump**: bar me datetime input — us date ki candle par jump.
- **63 Replay progress**: "Bar 151/1000 · 15%" chip replayDate ke paas.
- **64 Extra backtest stats**: Avg Win, Avg Loss, Max Consec Wins/Losses, Long/Short Win% (trades table se compute, Run ke baad auto-append).
- **65 Trades CSV export**: ⬇ button — poori trades table CSV download.
- **66 Result persist**: last run (stats+trades) `tv_bt_last85` me — reload/panel reopen par wapas dikhta hai "purana result" note ke saath.
- **67 Paper Close All**: ek click me sab open positions band (total P/L toast).
- **68 Paper P/L chip**: topbar me live unrealized P/L chip (sirf jab position open) — click = Paper tab khulta hai.
- **69 Paper Auto-Strategy LITE**: 🤖 rule select (EMA 9/21 cross / RSI ≤30 buy ≥70 close) — har nayi candle par auto paper trade, `tv_paper_auto` save.
- **70 ArrowLeft step-back** replay me (Space + → pehle se the); Shift+→ pause pehle se.
- Bug-fix note: `priceFor` renderPaper-local hai — §85 ka apna `priceFor85` helper lagaya (pehli test run me 3 fails isi se the, fix ke baad 21/21).
- Files: sirf `static/index.html` (md5 `cd61e5f7…`, fix ke baad naya md5 report-check me). Test: `test85.py` 21/21.

## Section 86 — Items 71–80: Market Extras (LOCAL, test86 15/15 PASS)
- **71 Market chips**: topbar me ₿24×7 / NSE / Sydney·Tokyo·London·NY 🟢🔴 dots (UTC/IST hisaab, 20s refresh).
- **72 Session countdown**: "⏳ New York khulta hai me 01:21:47" — agla session boundary 1s tick.
- **73 Symbol Info modal** (ℹ️): exchange/currency/source/TF + ticker 24h H/L/Change/Volume + loaded-candles range.
- **74 Range gauge**: 24h low→high gradient bar par price marker + "% par hai" text (ticker na ho to loaded-range fallback).
- **75 Correlation tool**: info modal se dusra symbol → same-TF log-returns Pearson r + verdict (test: BTC vs ETH r=0.90).
- **76 Ticker tape**: 📟 toggle marquee strip (BTC/ETH/SOL/DOGE/XAU/NIFTY, 20s refresh, hover pause, `tv_tape86`).
- **77 Multi-symbol alerts**: dusre symbols ke price alerts bhi ticker-stream (4s) se bajte hain — chart kisi aur symbol par ho tab bhi (+log/sound/notification).
- **78 Watchlist 🔔**: row bell → prompt price, ya khaali = ±1% dono-side pair alerts.
- **79 Drawings-ke-saath PNG**: shotMenu me naya item — chart + drawLayer composite download (`chart-with-drawings.png`).
- **80 WL range mini-bar**: har watchlist row me 24h low–high position mini bar.
- Files: sirf `static/index.html` (md5 `8fc34e96…`). Test: `test86.py` 15/15 (chips/countdown/info/gauge/correlation r=0.90/tape/bell pair+single/multi-symbol fire/PNG signature; 0 errors). Screenshot `section86-tape.png`.

## Section 87 — Items 81–90: UI/UX + Mobile (LOCAL, test87 24/24 PASS — desktop+mobile contexts)
- **81 Mobile bottom bar**: ≤880px par fixed-style bottom patty (Indicators/Alert/Search/Shot/Watchlist/Settings, flow me order:99 taaki hamesha dikhe).
- **82 touch-action:none** chartWrap+drawLayer par + overscroll-behavior none — phone par pull-refresh/scroll-jank band.
- **83 Rotate hint**: portrait phone par "landscape ghumao" chip (✕ dismiss).
- **84 Focus mode**: ⤢ topbar button — topbar+watchlist chhup jata hai, sirf chart; Esc ya chip se wapas.
- **85 Theme quick-toggle**: ☀️/🌙 topbar button (settings.theme flip + save + apply).
- **86 Redo button** ↪ undo ke paas.
- **87 Mobile drawer auto-close**: ≤880px par symbol pick karte hi watchlist drawer band; drawer bottom ab 88px (mobBar+statusbar ke upar).
- **88 Compact topbar**: ⇅ toggle — buttons chhote (`tv_compact87` save).
- **89 Double-click chart = fit** (drawing chal raha ho / multi-mode me nahi).
- **90 PWA lite**: manifest.json + icon-192/512 (app ke bars wala design) + theme-color/mobile metas + 📲 Install button (beforeinstallprompt par dikhta hai).
- **Server fix**: `/static/*` ab sahi mimetypes deta hai (pehle sab text/html — icons/manifest toot rahe the) via `mimetypes.guess_type`.
- Files: `static/index.html` (md5 baad me) + `static/manifest.json` + `static/icon-192.png` + `icon-512.png` + `server.py` (mimetype). Test: `test87.py` 24/24 (desktop 16 + mobile 390px context 8: bar/hint/dismiss/alert-modal/drawer open+auto-close/shot menu; 0 errors). Screenshot `section87-mobile.png`.

## Section 88 — Items 91–100: Paper+Backup+Profile LITE (LOCAL, test88 22/22 PASS) — 6–100 COMPLETE
- **91 Paper custom capital**: Reset par prompt (amount) — naye capital ke saath fresh account (purana fixed ₹100k wala handler capture me replace).
- **92 Paper trades CSV**: band trades ki CSV download (paper tab me button).
- **93 Poora backup download**: saari `tv_*` keys ek JSON (`tradeview-backup-YYYYMMDD-HHMM.json`) — PIN hash kabhi shaamil nahi.
- **94 Backup restore**: file select → 2-step arm confirm → keys overwrite + reload.
- **95 Last-backup info**: modal me "Aakhri backup: … (x din pehle)" + 7 din se purana ho to warning.
- **96 Backup modal + 💾 topbar button**: Profile/PIN + Backup + Quick Exports ek jagah.
- **97 Chart data CSV**: loaded candles (time, OHLC, volume) download.
- **98 Drawings JSON export**: current symbol ki drawings file.
- **99 Watchlist ↻ refresh button**: wl-head me manual ticker refresh.
- **100 Profile + PIN lite-login**: naam save (topbar 👤 initials chip), 4–6 digit PIN lock — reload par auto-lock, galat PIN block, PIN badalne par purana verify. Honest lite: koi server auth nahi, data browser me hi hai isliye PIN sirf kholne se rokta hai.
- Test bug jo mila+fix: backup button handler modal kholta hi nahi tha (sirf info update) — fix ke baad 22/22.
- Files: sirf `static/index.html`. Test: `test88.py` 22/22 (backup download/restore+reload/chart CSV 1001 lines/drawings/paper CSV/capital 5000/PIN set-lock-wrong-correct-change-autolock; 0 errors).
- **Milestone: Items 6–100 (§79–§88) poore. Push abhi baaki (user PAT + go-ahead chahiye).**
