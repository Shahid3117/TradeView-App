# GAP AUDIT — TradeView vs TradingView (Phase 1, code-edit free)

Date basis: HEAD `66e0cba` (§72–§75 pushed to GitHub; local disk == pushed commit).
Rule: additive only — Bar Replay, HistData, data sources, drawings, indicators, UI features remove/replace nahi honge.
No proprietary/paid TV endpoints invented; sirf public documented specs + is repo ka asal code.

## 1. Spec Matrix (har area: [Done] / [Partial-Buggy] / [Missing])

### Chart Engine & Multi-Timeframe
- [Done] Lightweight-Charts v4.2.0 vendored; 17 chart types (Candles, Heikin Ashi, Hollow, Bars, Line, Step Line, Line w/ Markers, Area, HLC Area, Baseline, Columns, High-Low, Renko, Range, Line Break, Kagi, Point & Figure); scales right/left, Normal/Log/Percent, Auto-scale A/L buttons (§61–62, §75).
- [Partial] Renko/Range/LineBreak/Kagi/PnF derived series close-walk approximation hain (tick-accurate nahi); in types par indicators real-candle times par bane rehte hain (visual mismatch possible).
- [Missing] Multi-timeframe sync / HTF indicator overlay — grep `mtf` = 0; saare indicators active-TF candles se bante hain. → P1
- [Missing] Multi-chart layouts (split panes) — `createChart` sirf 1 baar (L1963). → P1 (bada refactor, alag design milestone)

### Timezone / IST Display
- [Done] 598 IANA timezones (`TZ_LIST`, §56), `Asia/Kolkata` + IST quick-preset button, chart TZ persisted (`tv_tz`), Settings me TZ select, status-line UTC clock (§60). Default UTC hai (TV exchange-tz default karta hai — cosmetic diff only).

### Data Feed Normalization (Spot vs Perp)
- [Done] Public no-key feeds server-side normalized ek candle format me: Binance Spot (`data-api.binance.vision`), Yahoo (stocks), HistData M1 archive, OKX/Gate/Bitget/MEXC gold perps synthetic symbols ke saath. Perp source labels me saaf "Perp/Futures" likha hai, premium note code me documented (server.py L378–383).
- [Partial] Unified Spot-vs-Perp premium display/switch nahi — har source alag symbol entry hai (TV bhi symbols alag rakhta hai). → P2 polish.

### Drawing Tools + Floating Toolbar + Anchoring
- [Done] 33 drawing tools (trend/ray/extline/infoline/hline/vline/hray/channel, fib/fibext/fork/gannfan/regression/fibtz, xabcd/hs/elliott, long/short/pricerange/daterange, rect/circle/triangle/brush/highlighter/path, text/note/callout/pricelabel/icon). Groups + favorites + templates (`tv_fav_tools`, `tv_draw_templates`).
- [Done] Market-coordinate anchoring: saari drawings (time,price) anchored; §53/§54 pos/rect width market-time based; §73 pan/zoom drift fix (recompute har frame + canvas self-heal) — anchor73 tests se verified.
- [Done] Floating style toolbar (`showDrawProps` + `syncFloatBar`, position persisted `tv_floatpos`): color (80-color TV picker §55), width, line style, opacity, text/font-size. Magnet mode (`tv_magnet`), lock/hide all, object tree, clone/paste, undo/redo.
- [Partial] ~57 TV tools bache (Gann Box/Square, Fib Spiral/Wedge/Arcs, Speed Resistance, Elliott Triangle...). → P2 batches (2-click generic creation flow ready hai).

### Long/Short Position Boxes
- [Done] Entry/SL/TP 3-point boxes, R:R, risk $ + lots sizing (`posCalc`, §53–54), price pills market-anchored, zone drag isolation (§54), early-finish Enter (default R:R).

### Right-Click Context Menu
- [Done] Cursor mode me TV-style menu: Reset view (Alt+R), Copy price, Paste, Add alert (Alt+A), Sell limit / Buy stop / Add order (price par), Add horizontal line, Lock cursor line, Lock all, Table view, Object tree, Chart template submenu, Remove drawings/indicators, Settings (§74 verified).

### Indicator Legend (Settings / Eye / Trash)
- [Done] Har active indicator ki legend row: title click = Settings, gear = Settings modal, eye = hide/show, trash = remove (undo-restore), more (⋯) menu; collapse chevron. Settings modal Inputs/Style/Visibility tabs (§61 scales, §62 canvas) per-indicator params + style plots (_lv61 metadata) + visibility TF gates. Order/style/hidden persisted (`tv_ind_order`, `tv_ind_style`, `tv_ind`).

### Custom Indicators — Shahid Session / FX Market Sessions (15m & 1h parity)
- [Done] Dono native canvas indicators, `state.candles` se computed (replay-safe), own cfg persisted (`tv_shahidsessions_v1`, `tv_fxsessions_v1`), GMT-offset clocks (47), TV panel Inputs/Style/Visibility (§63–70).
- [Done] 1h parity (§72): hiTF latest-3 instances, strict session-end clamp (extend off), label/tag dedupe, `clearOverlays()` TF-switch par — sessions72 tests se verified (15m 8/7 boxes → 1h 9/9 compact, boundaries byte-identical across TFs).
- [Done] Pan/zoom anchoring (§73): har frame market coords se recompute, koi pixel-delta nahi — anchor73 tests (pan/wheel/axis-drag/resize ke baad anchors byte-identical + pixel-lock).

### Bar Replay
- [Done] Bar-pick + Date-pick start menus, play/pause (Space, Shift+↓), step (→, Shift+Ctrl variants), speed select, jump-to-date input, exit restore to live window. Replay ke dauran candles slice hoti hain — indicators/drawings/sessions sab replay-safe (protected logic, touch nahi hoga).

### Hotkeys
- [Done] ~35 shortcuts: Ctrl+K symbol search, `/` Indicators (TV exact), type-on-chart search, `,` interval box, 0–9 interval popup, Alt+A alert, Alt+H/V/T/F tools, Alt+Shift+R rect, Alt+R reset, Alt+L/P scales, Alt+W watchlist, Alt+S screenshot copy, Alt+G go-to-date, Alt+C cursor, Shift+T order, Alt+Shift+S sell, Ctrl+Z/Y undo/redo, Ctrl+C/V copy/paste drawing, Ctrl+Alt+H drawings hide, Ctrl+, Settings, Ctrl+S save, Ctrl+↑↓←→ zoom/scroll, Space/→/Shift+↓ replay, Delete remove selected, Esc close/cursor, `?` help modal.
- [Partial] Alt+I invert scale — Lightweight-Charts scale invert support nahi karta (library limit). → Blocker-lite (P2, custom axis workaround possible but risky).

### localStorage Persistence
- [Done] 31 `tv_*` keys: settings, theme/TZ, indicators+style+order, drawings/templates/favorites, alerts, watchlist, paper trades, layouts+templates, sessions cfgs, magnet, cursor lock/style, pos defaults, recent colors, sticker settings, etc. Refresh par poora state wapas.
- [Missing] Cloud sync — server.py me koi sync endpoint nahi (md5 `dbd918…` unchanged); data sirf isi browser me. → P1 (apne server.py par key-based sync feasible, koi TV infra nahi chahiye).

### Extra Areas (audit coverage)
- [Done] Symbol search (broker tabs, custom symbol), Watchlist tabs (Watchlist/Alerts/Objects), Alerts (in-browser, price + line triggers), object tree, chart settings modal (Symbol/Status/Scales/Canvas/Trading/Alerts/Events), layout save/name, compare % overlay (§75), screenshot PNG+copy, custom intervals (§40), mobile responsive + topbar scroll (§71).
- [Partial] Chart templates cloud nahi (local only); alerts tab-band hote hi kaam nahi (server-side nahi); strategy backtest simplified (Pine-free custom engine, §46 era).
- [Missing] Stock Screener → P1-lite feasible (existing ticker/quote endpoints se universe batch). News/Economic Calendar → P2 BLOCKER (free reliable news API key chahiye; fake data nahi banega). Volume Footprint/Profile → P2 (aggTrades tick data heavy; public Binance trades endpoint exist karta hai lekin realtime footprint is scope me heavy).

## 2. Priority Groups (Missing / Partial)

### P0 — Stability / Bugs
- **Open P0: koi nahi mila is audit me.** Pehle ke P0s fix + test-verified hain: ATR crash (§74), pan/zoom drift (§73), 1h session clamp/clutter (§72), Alt+R vs Alt+Shift+R conflict (§75). Phase-2 gate: HEAD `66e0cba` par anchor73 + sessions72 suites re-run karke confirm karna (koi code change expected nahi).

### P1 — Core Parity (ek-ek milestone, additive)
1. **Cloud Sync lite** — apne `server.py` par key-based state sync endpoint + client push/pull (koi TV infra nahi). Fallback: export/import code.
2. **Screener lite** — universe symbols ke quotes (existing `binance_ticker_map`/`yahoo_quote` paths reuse) → sortable panel.
3. **MTF sync lite** — HTF (1H/4H/1D) EMA/SMA/RSI overlay: `fetchKlines(sym, htf)` se HTF series laake chart time par step-plot. Additive indicator-style.
4. **Multi-chart layout (2-pane pehle, phir 4)** — SABSE RISKY (single-chart globals `chart`/`mainSeries`/`container`). Alag design approval ke baad; existing single-chart path bilkul touch kiye bina parallel instance.

### P2 — Polish / Batches
- Indicators ke baaki ~65 TV built-ins (batch-wise: TSI, UO, CMO, Aroon, DPO, Chaikin Osc, A/D, PVT, BB Width, Volume Profile-lite...)
- Drawing tools ke baaki ~57 (Gann Box/Square/Fib Spiral/Wedge... 2-click generic flow ready)
- Spot-vs-Perp premium chip (source label par premium % dikhana)
- Footprint-lite (aggTrades se sirf visible-range volume profile — careful scope)
- Alt+I invert (LW custom-axis workaround — risky, last priority)

### BLOCKERS (licensed/private infra — stop & report, fake nahi hoga)
- **Pine Script engine** — proprietary runtime + 100k community library; open-source clone is scope me nahi banta. (Ek "Pine-style mini DSL" jhootha Pine hoga — nahi banega jab tak user explicitly na mange.)
- **News/Economic Calendar live feed** — free reliable API key chahiye hogi (user apni key de to feasible).
- **Server-side alerts / cloud accounts (proper login)** — auth infra apne server par banana padega (Cloud Sync lite uska pehla step hai, proper accounts alag bada kaam).

## 3. Phase-2 Milestone Order (proposal — har step user approval par)
1. **M1 P0-gate:** HEAD par regression suites (anchor73, sessions72, shahid70, test74, test75) re-run — zero code change expected, sirf verify.
2. **M2 Cloud Sync lite** → 3. **M3 Screener lite** → 4. **M4 MTF sync lite** → 5. **M5 Multi-chart 2-pane** (design pehle) → 6. **M6 P2 batches** (indicators/drawings).

## M1 P0-Gate Verification (HEAD 66e0cba, zero code change)
- test_anchor73 (drift): 19/19 PASS — time-pan/wheel-zoom/price-axis-wheel/price-axis-drag/resize ke baad session anchors byte-identical; overlay pixel-locked (alpha 235); canvas backing == container×dpr (710==710); 1h compact retained (fx=8, sh=7).
- test_sessions72 (1h clamp): 16/16 PASS — 1h boxes fx=9/sh=9 (pehle 30), closed-session ends right-edge ke andar (xEnd 851.9 < W 1010), tags deduped (minGap 18px > 14px), replay-safe (0 future instances).
- test_shahid70 / test74 / test75: neeche run output ke hisaab se (is file me append waqt par TOTAL FAILS 0 expected — agar suite fail aaya to yahan note hoga).

## M2 Cloud Sync lite — DONE (Section 76, local; push pending ask)
- server.py: POST /api/sync/push + GET /api/sync/pull, key-validated, 512KB/200-key caps, sync_data.json (runtime, repo se bahar).
- Client: ☁ button + modal (generate/push/pull-2step/auto-sync 15s debounce), exclusions tv_sync_key/auto/last/cache_last, fail-safe toasts.
- test76 19/19 PASS; test74 28/28, test75 56/56 regressions clean. Cloud Sync matrix status: [Missing] → [Partial-Done lite] (proper accounts/login abhi nahi; key hi credential hai).

## M3 Screener lite — DONE (Section 77, local; M2 ke saath ek push pending)
- server.py: GET /api/screener — Binance public ticker/24hr top-30 USDT (stablecoin/leveraged excluded) + parallel 1h klines se RSI14/MA20, 60s cache.
- Client: ▦ Screener button + modal (search/filter/sort/signals), watchlist merge via /api/tickers (dedupe, RSI/MA "—"), row-click chart switch, 30s auto-refresh jab modal khula.
- test77 21/21 PASS (38 rows); regressions test74 28/28, test75 56/56, test76 19/19. Screener matrix status: [Missing] → [Partial-Done lite] (premium universe/fundamentals nahi — free feeds hi hain).

## M5-lite Multi-Chart — DONE dono milestones ke baad (Section 78, local; push pending ask)
- Items 1-5 (user ki 100-list se): 2-Pane + 4-Grid overlay (single chart untouched), Sync Lock (symbol/TF propagation, per-pane unlock), Crosshair + Visible-Range sync, drag-resize splitters (V+H).
- Per-pane candles only (/api/klines reuse); indicators/drawings/replay single-mode rehte hain (honest lite). Pane chart-type selector + per-pane indicators baad ke polish items.
- test78 20/20 PASS; regressions 74/75/76/77 clean. Matrix status: Multi-chart [Missing] → [Partial-Done lite]; MTF/HTF overlay (list items 21-22) abhi bhi [Missing] — M4 alag se bachega.
- §79 (items 6-10): pane fullscreen, layout presets (2v/3 + persisted auto-restore), active-pane routing (unlock mode), per-pane TF select, Chart PDF/print report. test79 16/16 PASS.

## Post-§79 Additions (§80–§88, Items 11–100) — LOCAL, unpushed
- Indicators panel ab 50 (+ TSI, UO, CMO, Aroon, Visual Builder, Chaikin, A/D, PVT, BB%B, Divergence Marks, Volume Profile, HTF EMA/SMA/RSI/SR) + sessions 2 = 52 total.
- Drawings ab 44 (+ Gann Box/Square, Fib Spiral/Wedge/Arcs, Speed Resistance, Elliott Triangle, ABCD, Gartley/Bat/Cypher) + magnet strength setting.
- Alerts Pro: multi-condition (Price+RSI AND/OR), repeat, RSI/level, %move, drawing-line alerts, expiry, sound choices, history log, distance %, multi-symbol ticker alerts, WL bell quick-alert.
- Screener Pro: presets, MA-% col, RSI heat-bar, top badges, row star, add-all-filtered. Watchlist Pro: groups, search, sort, export/import, bell, range mini-bar, refresh btn.
- Replay Pro: loop, date-jump, progress, ArrowLeft. Backtest Pro: extra stats (AvgWin/Loss, consec, Long/Short win%), CSV export, result persist/restore.
- Paper: auto-strategy lite (EMA/RSI), close-all, P/L chip, custom capital reset, trades CSV.
- Market Extras: market chips, session countdown, Symbol Info + range gauge, correlation tool, ticker tape, drawings-wala PNG.
- UI/Mobile: mobile bottom bar, touch-action, rotate hint, focus mode, theme/compact toggles, redo btn, drawer auto-close, dblclick-fit, PWA manifest+icons, static-file mimetypes fix (server).
- Backup/Profile: full JSON backup+restore, last-backup reminder, chart CSV, drawings export, profile name+chip, PIN lock (LITE — koi server auth nahi).
- Honest lites: #69 Paper Auto = lite rules only; #100 Login = profile+PIN lite (koi accounts server nahi); Pine Script + news/calendar abhi bhi blocked (API key/proprietary).
