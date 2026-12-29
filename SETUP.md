# TradeView App — Setup & Free Deployment Guide

Private personal use. 100% free: no paid APIs, no login, no database.
All personal data (watchlist, drawings, alerts, paper trades, layouts) is stored
in the browser's localStorage only.

## Folder structure

```
TradeView-App/
├── server.py                    ← local server (Python stdlib only, zero install)
├── SETUP.md                     ← this file
├── CHANGES_REPORT.md            ← full changes report
├── nextjs-api-route.ts          ← optional Next.js API route for Vercel deploy
└── static/
    ├── index.html               ← the whole charting app (UI + indicators + drawings + ICT/SMC + backtest + paper trading)
    └── lightweight-charts.js    ← TradingView Lightweight Charts v4.2.0 (official open-source library)
```

## Option 1 — Run locally (easiest, 1 minute)

You only need **Python** (free, python.org — on Windows tick "Add to PATH" during install).

1. Unzip `TradeView-App.zip`
2. Open a terminal in the folder
3. Run:
   - Windows: `python server.py`
   - Mac/Linux: `python3 server.py`
4. Open **http://localhost:8000** in your browser

The server serves the app and proxies free data (no API key):
- Crypto + spot gold → Binance public data (`data-api.binance.vision`)
- Stocks / indices / futures / forex → Yahoo Finance chart API

**OANDA Practice key (optional — sirf real clean XAUUSD chahiye to):** `server.py` ke paas wali `.env` file kholo aur `OANDA_API_KEY=` ke baad apni OANDA Practice API key paste karo (account id bhi chahiye to `OANDA_ACCOUNT_ID=` line add karo) — server restart karne par XAUUSD auto `OANDA` feed par switch ho jayega. Ye key sirf backend padhta hai, browser/frontend me kabhi nahi jaati; Render par ho to key repo me mat daalo — Render → Environment → `OANDA_API_KEY` variable me daalo.

To stop the server press `Ctrl+C` in the terminal.

## Option 2 — Free online hosting for a friend (link sharing)

### Render / Railway (recommended — runs server.py as-is)
1. Push this folder to a private GitHub repository.
2. On [render.com](https://render.com) → New → Web Service → connect the repo.
   - Runtime: **Python**
   - Build command: `true` (no dependencies to install — stdlib only)
   - Start command: `python server.py`
   - (The server reads the `PORT` environment variable automatically.)
3. You get a public `*.onrender.com` link — share it with your friend.
4. Railway is the same: New Project → Deploy from GitHub repo → set start command `python server.py`.

Free tiers may sleep when idle; the first visit after a nap can take ~30–60s to wake up. That is normal and still $0.

### Vercel with Next.js (using the included API route)
The frontend only needs two JSON endpoints (`/api/klines`, `/api/tickers`), so on Vercel you run it inside a tiny Next.js shell:

1. `npx create-next-app@latest my-chart-app` (TypeScript template)
2. Copy `nextjs-api-route.ts` → `app/api/[...all]/route.ts` in that project
   (it handles `/api/klines`, `/api/yahoo` and `/api/tickers` — same free Binance/Yahoo sources, no CORS issues)
3. Copy `static/index.html` → `public/app.html` and `static/lightweight-charts.js` → `public/static/lightweight-charts.js`
4. Make `app/page.tsx` render a full-screen iframe pointing to `/app.html`
5. `git push` → import the repo in [vercel.com](https://vercel.com) → deploy (free hobby plan)

> Note: GitHub Pages / Netlify static-only hosting cannot run the Yahoo proxy (browser CORS blocks Yahoo directly). Crypto data (Binance Vision) does allow direct browser calls, but stocks/gold futures need the proxy above — hence Render/Railway/Vercel-Next are the free paths that fully work.

## Using the app

- **Symbol search**: type `BTCUSDT`, `XAUUSD`, `RELIANCE.NS`, `^NSEI`… or pick a tab (Crypto / Gold / Forex / Indices / Stocks)
- **Timeframes**: 1m–1M buttons (top bar and bottom bar) or number keys `1`–`9`
- **Chart types**: Candles, Heikin Ashi, Hollow, Bars, Line, Area
- **Indicators** button: SMA, EMA 9/20/50/200, VWAP, Bollinger, Supertrend, PSAR, RSI, MACD, Stochastic, ATR, Volume
- **ICT/SMC button**: FVG boxes, Order Blocks, BOS/CHoCH, Equal Highs/Lows, session killzones
- **Drawing toolbar (left)**: trendline, ray, horizontal line, vertical line, channel, Fibonacci, rectangle, text, measure — with Magnet, Lock, Hide, Undo (Ctrl+Z) / Redo (Ctrl+Y), Delete key. Click a drawing to drag it or edit color/style.
- **Right sidebar tabs**: Watchlist (live prices) · Alerts (list + delete) · Objects (drawing list)
- **Replay**: bottom black bar — Play/Pause, Select bar (date jump), speed 1x–50x, step forward/back
- **Backtest**: Backtest button → Strategy Tester (SMA/EMA crossover, RSI, Bollinger) with full report + equity curve + trades table; Paper Trading tab for practice trades with live P/L
- **Layouts**: Settings → layout name → Save Layout (symbol, timeframe, indicators, theme, watchlist all saved locally)

## Keyboard shortcuts

| Key | Action |
|---|---|
| `1`–`9` | Switch timeframe (1m 3m 5m 15m 30m 1H 4H 1D 1W) |
| `Space` | Play/Pause bar replay |
| `Ctrl+Z` / `Ctrl+Y` | Undo / Redo drawing |
| `Ctrl+C` / `Ctrl+V` | Copy / Paste drawing |
| `Delete` | Delete selected drawing |
| `Alt+Drag` | Measure (any mode) |
| `Esc` | Close dialogs/popups |

## Honest limitations

- No Pine Script scripting — ready-made visual strategies are built in instead.
- Free data history is limited (Binance ~1000 candles per request; Yahoo intraday ranges are capped). The backtest panel shows the exact range used.
- Yahoo stocks/futures can be delayed; crypto and spot gold (Binance) are live.
- MCX Gold (₹/10g) has no free direct feed — XAUUSD spot (via Tether Gold) and COMEX GC=F are provided instead.
- This is a charting/backtesting practice tool, not financial advice.
