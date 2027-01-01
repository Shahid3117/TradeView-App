# AGENT_HANDOFF — Is Website Ka Poora Context (Dusre Agent Ke Liye)

> **User (Shahid) Hinglish me baat karta hai — reply hamesha Hinglish (simple Hindi + English mix) me do, chhota aur saaf.**
> Ye file padhkar tum is project par wahin se kaam aage badha sakte ho jahan pichhla agent chhoda tha.

---

## 1. Project Kya Hai
TradingView-style charting website hai (candles, indicators, drawings, alerts, replay, backtest, paper trading, screener, multi-chart). User ka goal: "website ko accha se accha banana hai" — user feature ideas deta hai (jaise "100 ideas ki list se 6-100 tak karo"), agent batch-wise implement + test karke aage badhta hai. **User se baar-baar poochhna nahi hai** — kaam karte raho, har batch ke baad short summary do.

## 2. Tech Stack (sabse important — koi build step nahi hai)
- **Frontend:** ek hi bada file `static/index.html` (~13,000 lines vanilla JS + inline CSS). Lightweight Charts **v4.2.0** vendored hai (`static/lightweight-charts.js`) — CDN mat lagao, offline bhi chalega.
- **Backend:** `server.py` — Python stdlib `http.server` based (Flask nahi). Koi pip dependency nahi.
- **Data:** Binance public REST (klines/tickers/fapi), Yahoo Finance (stocks/NIFTY), HistData archive (purana gold data). Sab free public endpoints, koi API key nahi.
- **Storage:** browser `localStorage` (keys `tv_*` hain) + server-side `sync_data.json` (cloud-sync lite ke liye, runtime file hai).
- **Deploy:** GitHub repo `Shahid3117/TradeView-App` (main branch) → Render auto-deploy. Live URL pehle se configured hai (user ko pata hai).

## 3. Run Kaise Karein (local)
```bash
cd tradingview-clone          # repo root yahi folder hai
python3 server.py             # http://127.0.0.1:8000 par chalega
```
Server restart karna pade to: `ss -tlnp | grep ':8000 '` se pid pakdo, `kill <pid>`, phir dobara start karo. **pkill unreliable hai** (kabhi kill nahi karta).

JS syntax check (har change ke baad zaroor):
```bash
python3 -c "
import re
src=open('static/index.html').read()
open('/tmp/main.js','w').write(max(re.findall(r'<script>(.*?)</script>', src, re.S), key=len))"
node --check /tmp/main.js && echo NODE_OK
```
⚠️ `node --check <(...)` process-substitution **fail** hota hai — JS hamesha temp file me likh kar check karo.

## 4. Status — Kya-Kya Ban Chuka Hai (§1–§88, sab VERIFIED)
GitHub `main` @ **`a9ed997`** (2026-12-31 push) == local. md5 proof: index.html `4fe7de92…`, server.py `7835e7fd…`.
Har section ki poori detail `CHANGES_REPORT.md` me hai (append-only log). Summary:

- **Chart engine:** 17 chart types (candles, HA, hollow, bars, line, area, baseline, step, markers, columns, renko, range, linebreak, kagi, PnF…), 16 timeframes (1m–12M + custom), 598 timezones (IST default), scales (log/%), screenshots/PDF.
- **Indicators (50 panel + 2 session):** SMA/EMA/WMA/HMA/DEMA/TEMA/VWMA (9,20,50,100,200), Ichimoku, Donchian, Keltner, BB, VWAP, Supertrend, PSAR, RSI, MACD, Stoch, StochRSI, ATR, ADX, CCI, Williams%R, ROC, Momentum, AO, MFI, OBV, CMF, TSI, UO, CMO, Aroon, Chaikin, A/D, PVT, BB%B, **Visual Builder (custom1: source RSI/MACD/Close + smoothing)**, **Divergence Marks**, **Volume Profile Lite**, HTF EMA/SMA/RSI/S-R panels. + protected native: **FX Market Sessions** aur **Shahid Session** (inhe haath mat lagao bina poore test ke — §72/§73 me hard-won fixes hain, replay-safe rendering hai).
- **Drawings (44):** trend/ray/extline/infoline/hline/vline/hray/channel, Fib retracement/ext/timezone, Pitchfork, Gann Fan/Box/Square, Fib Spiral/Wedge/Arcs, Regression, Speed Resistance, XABCD, Elliott impulse/triangle, ABCD, Gartley/Bat/Cypher, Head&Shoulders, Long/Short position, price/date range, rect/circle/triangle, brush/highlighter/path, text/note/callout/price-label/icon, measure. Magnet modes (off/weak/strong) + weak-strength setting (Shift+click magnet button).
- **Alerts:** price (above/below), multi-condition (Price+RSI AND/OR), repeat (crossing-edge, spam-proof), RSI-level, %move, **drawing-line alerts** (line move = alert follow karta hai), expiry, sound choices (beep/double/chime/silent) + browser notification toggle, history log (`tv_alert_log`), distance-% list me, dusre symbols ke alerts ticker-stream se bajte hain, watchlist 🔔 quick-alert.
- **Screener lite:** server Binance top-30 + 1h RSI/MA20, client watchlist merge, presets save, MA-se-% column, RSI heat-bars, top gainer/loser badges, row ⭐ add/remove, "filtered sab watchlist me".
- **Watchlist:** groups (folders), search filter, sort (%/A-Z/manual), 24h range mini-bar per row, export/import JSON-CSV, ↻ refresh, 🔔 quick alert.
- **Multi-chart lite (§78-79):** 2-Pane/Stack/3-Pane/4-Grid overlay layouts, sync lock (symbol+TF), crosshair/range sync, draggable splitters, per-pane TF select, pane fullscreen, Chart PDF. (Panes me sirf candles — indicators/drawings single mode me hain, ye honest lite limit hai.)
- **MTF/Futures (§81):** HTF overlays + MTF dashboard modal (EMA50 trend + RSI per TF cell) + Futures modal (server `/api/perpdata`: funding, mark/index, OI, L/S ratio) + perp premium chip + source badge (LIVE/DELAYED/ARCHIVE) + favourite TFs (Alt+click TF button).
- **Replay:** play/pause (Space), speed 1–50x, step ⏮⏭ + step-size, **loop**, **date-jump**, progress chip, ←/→ keys, select-bar start. **Backtest:** 4 strategies (SMA/EMA cross, RSI, BB) + SL/TP/commission/date-range, extra stats (AvgWin/Loss, consec, Long/Short win%), equity curve, trades table + CSV export, result persist/restore on reload.
- **Paper trading:** manual buy/sell/close/close-all, live P/L + topbar chip, limit/stop orders, **auto-strategy lite** (EMA 9/21 cross ya RSI rule, har nayi candle par), custom-capital reset (prompt), trades CSV.
- **Market extras:** topbar market-open chips (NSE/crypto/FX sessions), session countdown, Symbol Info modal (24h range gauge), correlation tool (Pearson on log-returns), ticker tape, drawings-ke-saath PNG export.
- **UI/Mobile:** mobile bottom quick-bar (≤880px), touch-action fix, portrait rotate hint, focus mode (⤢, Esc se exit), theme quick-toggle, compact topbar, dblclick-chart = fit, drawer auto-close on mobile, PWA lite (manifest + icons + install button).
- **Backup/Profile (§88):** 💾 modal — poora `tv_*` JSON backup download + restore (2-step confirm), last-backup reminder, chart CSV, drawings JSON; profile naam (topbar 👤 initials chip) + **PIN lock lite** (4–6 digit, reload par auto-lock). ⚠️ Ye **asli login nahi hai** — koi server auth nahi; PIN sirf kholne se rokta hai, backup me PIN kabhi nahi jata.
- **Protected/sacred cheezein:** FX Sessions + Shahid Session indicators, Cloud Sync lite (§76, server `/api/sync/*`, key-based), magnet/drawing drag isolation (§53-54 fixes).

## 5. Tests (repo me `tests/` folder — 65 files)
Playwright Python suites. Pehle server chalao (`python3 server.py`), phir:
```bash
python3 tests/test88.py   # latest section ka suite
```
Main verified suites: `test74` (28), `test76` (19, cloud sync), `test77` (21, screener), `test78` (20, multi), `test79` (16), `test80` (16), `test81` (14), `test82` (8), `test83` (22, alerts), `test84` (21), `test85` (21), `test86` (15), `test87` (24, desktop+mobile), `test88` (22), `test_sessions72`, `test_anchor73`, `test_shahid70`, `stress74`. Baaki purane section tests bhi hain ( kuch experimental ho sakte hain).
⚠️ Kuch tests screenshot `/home/user/section*.png` par likhte hain — dusri machine par ye folder bana lena ya path badal dena, warna screenshot step fail hoga (app sahi hoga).
⚠️ Playwright prompt dialogs: `dialog.accept()` bina text ke **khaali string** aata hai — hamesha explicit text do (`d.accept("5000")`).
⚠️ Python `page.wait_for_function(expr, arg)` me arg **keyword-only** hai: `arg=` likho.
⚠️ Dark-theme screenshot chahiye to `tv_settings` me theme preset karke reload karo (settings picker theme draft me lagata hai, turant apply nahi hota).

## 6. Hard Rules (ye purane agents ke mehnge sabak hain — mat todna)
1. **Badge/chip spans kabhi `#symExch` span ke ANDAR mat lagao.** `loadSymbol` us span ka textContent set karta hai aur andar ki cheezein wipe/crash ho jayengi. Hamesha sibling lagao (jaise `premChip81` hai).
2. **Lightweight Charts v4.2.0 API:** visible range ke liye `timeScale().getVisibleRange()` hai — `getVisibleTimeRange()` **exist nahi karta**. Series banate time `autoSize:true` + baad me `chart.remove()` = async "Object is disposed" pageerror — ResizeObserver + dead-flags use karo (§78 me fix hua tha).
3. **`priceFor` global nahi hai** — wo `renderPaper()` ke andar ka local const hai. Bahar se `priceFor85`-style apna helper banao.
4. **Ek hi file par parallel edits mat karo** — race ho jata hai aur edits gayab ho jate hain. Ek-ek karke.
5. **Har change ke baad:** `node --check` + related Playwright test + md5 (disk == served) + `CHANGES_REPORT.md` me section append. Test fail ho to app ko "fix" mat karo pehle — pehle confirm karo test purana to nahi (jaise test75 ka "35 indicators" assertion ab outdated hai, ab 50 hain).
6. **Push sirf user ke diye NAYE PAT se hota hai.** User har push ke liye alag PAT deta hai aur tumhe use revoke karne ko bhi bolna hai. **Token value kabhi kisi file, memory, ya report me mat likho** — sirf push command me one-shot use karo, output me redact karo.
7. **`sync_data.json` aur `.env` kabhi commit mat karo** (runtime/secret files; `.gitignore` me daale hain). Push se pehle `git status` me sirf intended files honi chahiyein.
8. **Render live sandbox/network se verify nahi hota** (onrender.com sandbox se unreachable rehta hai). Proof = GitHub raw md5 == local md5. Live check user hard-refresh se karega.
9. **Jhooth mat bolo:** jo lite hai use lite bolo (jaise PIN-login, multi-chart panes me indicators nahi). User ko honest disclosure pasand hai.
10. Backup har bade patch se pehle lo (`cp static/index.html /tmp/index_preNN.html`) — kuch ulta ho to wapas ja sakte ho.

## 7. Abhi Pending / Blocked (inka jhootha vaada mat karo)
- **Pine Script:** TradingView ki proprietary language hai — client-side clone feasible nahi. Mat banao.
- **News/Economic Calendar feed:** asal feed ke liye paid API key chahiye. Bina key ke fake data mat dikhao.
- **Proper server login/accounts:** abhi sirf profile+PIN lite hai. Asli login = backend auth + database chahiye hoga (Render free-tier filesystem ephemeral hai — `sync_data.json` reset ho sakta hai, ye UI me disclose hai).
- **MTF synced panes:** MTF *dashboard* hai (§81), lekin synced multi-TF panes (ek hi symbol ke 4 TF ek saath) nahi bane — ye alag feature hai agar user mange to.
- **MCX (₹) data:** koi free reliable source nahi mila; gold ke liye XAUUSD variants hain.
- Sandbox se `fapi.binance.com` aur `onrender.com` unreachable rehte hain — futures modal sandbox me `ok:false` honest error dikhata hai, Render/browser par live data aata hai.

## 8. Dusre Agent Ko Kaise Chalayein (user ke liye bhi)
1. GitHub repo `Shahid3117/TradeView-App` clone karo — yahi source of truth hai.
2. Agent ko ye handoff file (§4 status, §6 rules) padhne ko bolo.
3. Tests `tests/` me hain — pehle `python3 server.py` chalakar `test88.py` + `test74.py` chala kar dekh lo sab green hain, phir kaam shuru karo.
4. Naya kaam §89 se number karo, `CHANGES_REPORT.md` append karo, push sirf user ke fresh PAT se (aur use revoke karwao).

**Naye agent ko paste karne wala short prompt:**
```
Tum ek TradingView-style charting app par kaam karoge. Pehle repo ki AGENT_HANDOFF.md poori padho, phir CHANGES_REPORT.md ke last sections dekho. Server chala kar tests/test88.py aur tests/test74.py run karke verify karo sab pass hain. Uske baad main jo feature bolun wo §89 se implement karo: har change ke baad node --check + Playwright test + CHANGES_REPORT.md append. User Hinglish me baat karta hai, reply bhi Hinglish me do. Push sirf main PAT dunga tabhi karna, aur token kahin save mat karna.
```
