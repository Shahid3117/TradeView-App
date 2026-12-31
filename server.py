#!/usr/bin/env python3
"""TradeView backend: free market data proxy (Binance Vision + Yahoo Finance).
Serves the frontend and proxies public data APIs (no API key needed)."""
import os, re, json, time, io, zipfile, calendar, datetime, urllib.request, urllib.parse, urllib.error
import mimetypes as _mt
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from concurrent.futures import ThreadPoolExecutor

PORT = int(os.environ.get("PORT", "8000"))
ROOT = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(ROOT, "static")
BINANCE_BASE = "https://data-api.binance.vision"   # public market-data endpoint (no geo-block, no key)
YAHOO_BASE = "https://query2.finance.yahoo.com"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"}

def _load_local_env():
    # Project folder ki .env file se sirf MISSING env vars bharo (system/Render env priority rakhega).
    # API keys sirf server-side rehti hain — ye file kabhi frontend/GitHub me share mat karo.
    try:
        path = os.path.join(ROOT, ".env")
        if not os.path.isfile(path):
            return
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip(); v = v.strip().strip('"').strip("'")
            if k and k not in os.environ:
                os.environ[k] = v
    except Exception:
        pass

_load_local_env()

def fetch_json(url, timeout=15):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "ignore"))

def fetch_bytes(url, data=None, extra_headers=None, timeout=60):
    headers = dict(UA)
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def is_crypto_pair(sym):
    return bool(re.fullmatch(r"[A-Z0-9]{2,15}(USDT|USDC)", sym))

def aggregate(candles, minutes):
    # Section 32 (root-cause fix): Binance zero-volume minutes are placeholder candles
    # carrying the last traded price (O=H=L=C=prev close, volume 0). If such phantom
    # candles pollute bucket high/low/open, aggregated candles get wrong extremes and
    # fake jumps appear. So a bucket that has ANY traded (volume>0) candle is built
    # from traded candles only — exactly how the exchange builds native intervals.
    # Buckets with NO traded candle (e.g. HistData, whose volume is a 0 sentinel)
    # fall back to plain all-constituent aggregation. No prices are invented.
    if minutes <= 1:
        return candles
    buckets = {}
    order = []
    for c in candles:
        b = (c["time"] // (minutes * 60)) * (minutes * 60)
        vol = c.get("volume") or 0
        if b not in buckets:
            buckets[b] = {"time": b, "open": c["open"], "high": c["high"], "low": c["low"],
                          "close": c["close"], "volume": vol,
                          "_to": c["open"], "_th": c["high"], "_tl": c["low"], "_tc": c["close"], "_has": vol > 0}
            order.append(b)
        else:
            g = buckets[b]
            g["high"] = max(g["high"], c["high"]); g["low"] = min(g["low"], c["low"])
            g["close"] = c["close"]; g["volume"] += vol
            if vol > 0:
                if not g["_has"]:
                    g["_to"] = c["open"]; g["_th"] = c["high"]; g["_tl"] = c["low"]; g["_has"] = True
                else:
                    g["_th"] = max(g["_th"], c["high"]); g["_tl"] = min(g["_tl"], c["low"])
                g["_tc"] = c["close"]
    out = []
    for b in order:
        g = buckets[b]
        if g.pop("_has"):
            g["open"], g["high"], g["low"], g["close"] = g.pop("_to"), g.pop("_th"), g.pop("_tl"), g.pop("_tc")
        else:
            g.pop("_to"); g.pop("_th"); g.pop("_tl"); g.pop("_tc")
        out.append(g)
    return out

def clean(candles, cap=1500):
    # Section 32 (root-cause fix): strict validation — invalid OHLC rows are dropped,
    # duplicate timestamps keep the LAST value, output strictly ascending by time.
    # No candle is fabricated here; bad source rows are simply removed.
    seen = {}
    for c in candles:
        try:
            t = int(c["time"]); o = float(c["open"]); h = float(c["high"])
            l = float(c["low"]); cl = float(c["close"]); v = float(c.get("volume") or 0)
        except Exception:
            continue
        if o <= 0 or h <= 0 or l <= 0 or cl <= 0 or v < 0:
            continue
        if h < max(o, cl) or l > min(o, cl) or h < l:
            continue
        c["time"] = t; c["open"] = o; c["high"] = h; c["low"] = l; c["close"] = cl; c["volume"] = v
        seen[t] = c
    out = [seen[t] for t in sorted(seen)]
    return out[-cap:] if cap else out

def quality_of(candles, tf):
    # Section 32: data-quality info for the frontend warning. Missing intervals are
    # counted only within reasonable spans (market-closure/weekend spans excluded),
    # 1w/1M calendar-aligned timeframes skipped. Honest count — gaps are reported,
    # never filled with invented candles.
    sec = TF_SEC.get(tf)
    if not sec:  # Section 40: custom TF (50m...) ke liye total-minutes se seconds
        _cb = _custom_tf_bucket(tf)
        sec = _cb[1] * 60 if _cb else None
    if not sec or tf in ("1w", "1M") or not candles or len(candles) < 2:
        return None
    miss = 0
    limit = max(6 * 3600, 3 * sec)
    for i in range(1, len(candles)):
        dt = candles[i]["time"] - candles[i - 1]["time"]
        if dt > sec and dt <= limit:
            miss += int(round(dt / sec)) - 1
    return {"missing_intervals": miss, "tf": tf}

def _sym24(sym):
    # 24/7 markets (crypto pairs + gold tokens): missing-interval quality applies.
    s = (sym or "").strip().upper()
    return s == "XAUUSD" or s in BROKER_GOLD or s == "OANDA_LIVE:XAUUSD" or s == "OKX:XAUUSDT" or s in ("GATE:XAUUSDT", "BITGET:XAUUSDT", "MEXC:XAUUSDT") or is_crypto_pair(s)

# ---------------- Binance ----------------
def binance_klines(symbol, interval, limit=1000):
    base, agg_min = BIN_TF_MAP.get(interval, (interval, 0))
    if agg_min:  # 45m/3h: pagination se ~1200 aggregated candles lo
        end_ms = int(time.time() * 1000)
        start_ms = end_ms - 1200 * agg_min * 60000
        candles = binance_range(symbol, interval, start_ms, end_ms, max_n=1200)
        if not candles:
            raise ValueError("Binance: empty response")
        return candles, "Binance", "BINANCE", "USDT"
    url = f"{BINANCE_BASE}/api/v3/klines?symbol={urllib.parse.quote(symbol)}&interval={interval}&limit={limit}"
    rows = fetch_json(url)
    if not isinstance(rows, list) or not rows:
        raise ValueError("Binance: empty response")
    candles = [{"time": int(r[0] // 1000), "open": float(r[1]), "high": float(r[2]),
                "low": float(r[3]), "close": float(r[4]), "volume": float(r[5])} for r in rows]
    return clean(candles), "Binance", "BINANCE", "USDT"

TF_MS = {"1m": 60000, "3m": 180000, "5m": 300000, "15m": 900000, "30m": 1800000,
         "45m": 2700000, "1h": 3600000, "2h": 7200000, "3h": 10800000, "4h": 14400000,
         "1d": 86400000, "1w": 604800000, "1M": 2592000000}
# Binance par 45m/3h intervals nahi hain — chhote TF se aggregate hote hain (base, bucket-minutes)
BIN_TF_MAP = {"45m": ("15m", 45), "3h": ("1h", 180)}

def _custom_tf_bucket(tf):
    """Section 40: custom TF (50m/90m/5h/3d/2w...) -> (base_preset_tf, bucket_minutes) ya None.
    Preset TFs (TF_SEC me) kabhi yahan nahi aate — existing paths bilkul untouched."""
    if not tf or tf in TF_SEC or tf in ("3M", "6M", "12M"):
        return None
    m = re.match(r"^(\d+)(m|h|d|w)?$", tf)  # bare number = minutes (Section 40)
    if not m:
        return None
    n = int(m.group(1))
    if n <= 0:
        return None
    suf = m.group(2) or "m"
    mins = n if suf == "m" else n * 60 if suf == "h" else n * 1440 if suf == "d" else n * 10080
    if mins <= 0 or mins > 525600:
        return None
    # aggregate() ka minutes hamesha TOTAL custom minutes hote hain (45m->15m base par bhi 45)
    if mins < 60:
        return ("1m", mins)
    if mins < 1440:
        return ("1h", mins) if mins % 60 == 0 else ("1m", mins)
    return ("1d", mins) if mins % 1440 == 0 else ("1h", mins)
TF_SEC = {k: v // 1000 for k, v in TF_MS.items()}

def binance_range(symbol, interval, start_ms, end_ms, max_n=3500):
    """startTime/endTime ke saath pagination — 1000-candle limit ke paar purana data."""
    base, agg_min = BIN_TF_MAP.get(interval, (interval, 0))
    tf_ms = TF_MS.get(base, TF_MS.get(interval, 900000))
    factor = (agg_min * 60) // (tf_ms // 1000) if agg_min else 1
    candles = []
    cursor = int(start_ms)
    while cursor <= end_ms and len(candles) < max_n * factor:
        url = (f"{BINANCE_BASE}/api/v3/klines?symbol={urllib.parse.quote(symbol)}"
               f"&interval={base}&startTime={cursor}&endTime={int(end_ms)}&limit=1000")
        rows = fetch_json(url)
        if not isinstance(rows, list) or not rows:
            break
        batch = [{"time": int(r[0] // 1000), "open": float(r[1]), "high": float(r[2]),
                  "low": float(r[3]), "close": float(r[4]), "volume": float(r[5])} for r in rows]
        candles.extend(batch)
        nxt = batch[-1]["time"] * 1000 + tf_ms
        if nxt <= cursor:
            break
        cursor = nxt
        if len(batch) < 1000:
            break
    candles = clean(candles, cap=None)
    if agg_min:
        candles = clean(aggregate(candles, agg_min), cap=None)[:max_n]
    return candles

def binance_window(symbol, interval, center_sec):
    """Random Bar ke liye: center date ke aas-paas ~800 pehle + ~2200 baad ki window."""
    tf_ms = TF_MS.get(interval, 900000)
    center_ms = int(center_sec) * 1000
    candles = binance_range(symbol, interval, center_ms - 800 * tf_ms, center_ms + 2200 * tf_ms)
    note = ""
    if len(candles) < 50:
        # center shayad symbol ke listing se pehle hai -> center se aage ka earliest data lo
        later = binance_range(symbol, interval, center_ms, int(time.time() * 1000), max_n=3000)
        if len(later) > len(candles):
            candles = later
            note = "Is date par is symbol ka data available nahi tha — sabse pehle available bar se chart khola gaya hai."
    if candles and not note and candles[0]["time"] > int(center_sec) + TF_MS.get(interval, 900000) // 1000:
        note = "Is date par is symbol ka data available nahi tha — sabse pehle available bar se chart khola gaya hai."
    if not candles:
        raise ValueError("Binance window: empty response")
    return candles, note

def binance_ticker_map(symbols):
    """One call for all 24h tickers, filtered locally."""
    rows = fetch_json(f"{BINANCE_BASE}/api/v3/ticker/24hr", timeout=20)
    m = {r["symbol"]: r for r in rows if isinstance(r, dict) and "symbol" in r}
    out = {}
    for s in symbols:
        r = m.get({"XAUUSD": "PAXGUSDT", "OANDA_LIVE:XAUUSD": "PAXGUSDT", **{b: "PAXGUSDT" for b in BROKER_GOLD}}.get(s, s))  # XAUUSD/broker gold = spot gold alias
        if r:
            out[s] = {"price": float(r["lastPrice"]),
                      "changePct": float(r["priceChangePercent"]),
                      "high": float(r["highPrice"]), "low": float(r["lowPrice"]),
                      "volume": float(r["volume"])}
    return out

# ---------------- Yahoo ----------------
YMAP = {  # our timeframe -> (yahoo interval, range, aggregate minutes)
    "1m": ("1m", "7d", 1), "3m": ("1m", "7d", 3), "5m": ("5m", "60d", 1),
    "15m": ("15m", "60d", 1), "30m": ("30m", "60d", 1), "45m": ("15m", "60d", 45),
    "1h": ("60m", "180d", 1), "2h": ("60m", "180d", 120), "3h": ("60m", "180d", 180),
    "4h": ("60m", "365d", 240),
    "1d": ("1d", "730d", 1), "1w": ("1wk", "1825d", 1), "1M": ("1mo", "3650d", 1),
}

def yahoo_chart(symbol, interval="15m", rng="60d"):
    url = f"{YAHOO_BASE}/v8/finance/chart/{urllib.parse.quote(symbol, safe='')}?interval={interval}&range={rng}&includePrePost=false"
    data = fetch_json(url)
    res = (data.get("chart") or {}).get("result") or []
    if not res:
        err = ((data.get("chart") or {}).get("error") or {}).get("description", "Yahoo: no result")
        raise ValueError(err)
    return res[0]

def yahoo_period(symbol, interval, p1, p2):
    url = f"{YAHOO_BASE}/v8/finance/chart/{urllib.parse.quote(symbol, safe='')}?interval={interval}&period1={int(p1)}&period2={int(p2)}&includePrePost=false"
    data = fetch_json(url)
    res = (data.get("chart") or {}).get("result") or []
    if not res:
        err = ((data.get("chart") or {}).get("error") or {}).get("description", "Yahoo: no result")
        raise ValueError(err)
    return res[0]

def yahoo_candles(r, agg=1):
    ts = r.get("timestamp") or []
    q = ((r.get("indicators") or {}).get("quote") or [{}])[0]
    candles = []
    for i, t in enumerate(ts):
        try:
            c = {"time": int(t), "open": q["open"][i], "high": q["high"][i],
                 "low": q["low"][i], "close": q["close"][i],
                 "volume": q.get("volume", [0] * len(ts))[i] or 0}
        except Exception:
            continue
        if c["close"] is None or c["open"] is None:
            continue
        candles.append({k: (float(v) if k != "time" else v) for k, v in c.items()})
    return aggregate(clean(candles, cap=None), agg)

def yahoo_window(symbol, tf, center_sec):
    """Random Bar: Yahoo period1/period2 se center date ke aas-paas ki window.
    Daily/Weekly/Monthly me purana data milta hai; intraday Yahoo sirf recent deta hai,
    us case me caller normal recent data par fallback karta hai."""
    iv, rng, agg = YMAP.get(tf, ("15m", "60d", 1))
    tf_sec = TF_SEC.get(tf, 900)
    center = int(center_sec)
    start = center - 800 * tf_sec - 7200
    end = center + 2200 * tf_sec + 7200
    candles, note, exch, cur = [], "", "", ""
    try:
        r = yahoo_period(symbol, iv, start, end)
        candles = yahoo_candles(r, agg)
        meta = r.get("meta") or {}
        exch = meta.get("fullExchangeName") or meta.get("exchangeName") or ""
        cur = meta.get("currency", "") or ""
    except Exception:
        candles = []
    if len(candles) < 50:
        try:
            r = yahoo_period(symbol, iv, center, int(time.time()) + 86400)
            later = yahoo_candles(r, agg)
            if len(later) > 6000:
                later = later[:6000]
            if len(later) > len(candles):
                candles = later
                note = "Is date par is symbol ka data available nahi tha — sabse pehle available bar se chart khola gaya hai."
                meta = r.get("meta") or {}
                exch = meta.get("fullExchangeName") or meta.get("exchangeName") or exch
                cur = meta.get("currency", "") or cur
        except Exception:
            pass
    if candles and not note and candles[0]["time"] > center + tf_sec:
        note = "Is date par is symbol ka data available nahi tha — sabse pehle available bar se chart khola gaya hai."
    if not candles:
        raise ValueError("Yahoo window: empty response")
    return candles, note, exch, cur

def yahoo_klines(symbol, tf):
    iv, rng, agg = YMAP.get(tf, ("15m", "60d", 1))
    r = yahoo_chart(symbol, iv, rng)
    ts = r.get("timestamp") or []
    q = ((r.get("indicators") or {}).get("quote") or [{}])[0]
    candles = []
    for i, t in enumerate(ts):
        try:
            c = {"time": int(t), "open": q["open"][i], "high": q["high"][i],
                 "low": q["low"][i], "close": q["close"][i],
                 "volume": q.get("volume", [0]*len(ts))[i] or 0}
        except Exception:
            continue
        if c["close"] is None or c["open"] is None:
            continue
        candles.append({k: (float(v) if k != "time" else v) for k, v in c.items()})
    candles = aggregate(clean(candles), agg)
    meta = r.get("meta") or {}
    exch = meta.get("fullExchangeName") or meta.get("exchangeName") or "Yahoo"
    return clean(candles), "Yahoo Finance", exch, meta.get("currency", "")

def yahoo_quote(symbol):
    r = yahoo_chart(symbol, "1d", "10d")
    q = ((r.get("indicators") or {}).get("quote") or [{}])[0]
    closes = [c for c in (q.get("close") or []) if c is not None]
    if len(closes) < 2:
        raise ValueError("Yahoo quote: insufficient data")
    price, prev = float(closes[-1]), float(closes[-2])
    return {"price": price, "changePct": (price - prev) / prev * 100 if prev else 0.0,
            "high": float(q["high"][-1]) if q.get("high") else price,
            "low": float(q["low"][-1]) if q.get("low") else price,
            "volume": float(q["volume"][-1]) if q.get("volume") and q["volume"][-1] else 0.0}

# ---------------- HistData deep archive (M1 zips, Gold 2009 se / Forex 2000 se) ----------------
# HistData.com free yearly/monthly M1 zip files deta hai (bina login). Timestamps EST (UTC-5,
# bina DST) hote hain. Random/Date window ke liye saal ka ek zip (~4MB) fetch karke slice karte hain.
HD_CACHE = {}
HD_TF_MIN = {"1m": 1, "3m": 3, "5m": 5, "15m": 15, "30m": 30, "45m": 45, "1h": 60, "2h": 120, "3h": 180, "4h": 240}

# Broker-specific XAUUSD feeds (TradingView-style labels). Teeno brokers ka exact
# 2010-2026 5m archive free/bina-login publicly uplabdh nahi hai (OANDA/FOREX.com/FXCM
# sab account ya API token maangte hain), isliye deep history ke liye closest VERIFIED
# free archive — HistData XAUUSD M1 (2009-03 se) — use hota hai, TF par aggregate karke.
# Koi fake candles nahi banti; jahan archive me gap hai wahan gap hi dikhega.
BROKER_GOLD = {"OANDA:XAUUSD": "OANDA", "FOREXCOM:XAUUSD": "FOREX.com", "FXCM:XAUUSD": "FXCM"}

# Section 35 (ADDITIVE): OANDA_LIVE:XAUUSD — ek ALAG test/compare symbol, sirf OANDA Practice se.
# Existing XAUUSD/broker symbols ko bilkul nahi chhedta. Key na ho to clear message deta hai.
OANDA_LIVE_GOLD = "OANDA_LIVE:XAUUSD"
OANDA_LIVE_SRC = "OANDA Live Demo · Gold Spot"
OANDA_NO_KEY_MSG = "Add OANDA_API_KEY to enable live OANDA feed"

def _oanda_live_require_key():
    if not oanda_configured():
        raise ValueError(OANDA_NO_KEY_MSG)

# Section 36 (ADDITIVE): OKX:XAUUSDT — OKX USDT perpetual (XAU-USDT-SWAP), public no-key REST.
# Live test (Dec 2026): last-100 1m par 0 zero-volume / 0 missing Binance XAUTUSDT (3 zero / 10 flat)
# se zyada clean. Existing symbols bilkul untouched; ye sirf ek aur alag selectable symbol hai.
# NOTE: perp price spot se premium par trade hoti hai (~$17-23 test time) — label me "Perp" saaf hai.
OKX_PERP_GOLD = "OKX:XAUUSDT"
OKX_PERP_SRC = "OKX · XAUUSDT Perp"
OKX_BAR = {  # tf -> (OKX bar, aggregate bucket minutes; 1 = native)
    "1m": ("1m", 1), "3m": ("3m", 1), "5m": ("5m", 1), "15m": ("15m", 1), "30m": ("30m", 1),
    "45m": ("15m", 45), "1h": ("1H", 1), "2h": ("2H", 1), "3h": ("1H", 180),
    "4h": ("4H", 1), "1d": ("1Dutc", 1), "1w": ("1Wutc", 1), "1M": ("1Mutc", 1),
}
OKX_BAR_MIN = {"1m": 1, "3m": 3, "5m": 5, "15m": 15, "30m": 30, "1H": 60, "2H": 120, "4H": 240}
OKX_BAR_MS = {"1m": 60000, "3m": 180000, "5m": 300000, "15m": 900000, "30m": 1800000,
              "1H": 3600000, "2H": 7200000, "4H": 14400000, "1Dutc": 86400000,
              "1Wutc": 604800000, "1Mutc": 2592000000}

def _okx_row(r):
    return {"time": int(r[0]) // 1000, "open": float(r[1]), "high": float(r[2]), "low": float(r[3]),
            "close": float(r[4]), "volume": float(r[6]) if len(r) > 6 and r[6] else 0.0}

def okx_fetch(tf, from_ts, to_ts, max_n):
    """OKX history-candles descending pagination (after=cursor -> purane records)."""
    if tf not in OKX_BAR:
        raise ValueError(f"OKX bar {tf} ke liye nahi hai")
    bar, aggmin = OKX_BAR[tf]
    factor = max(1, aggmin // OKX_BAR_MIN[bar]) if aggmin > 1 else 1
    want = max_n * factor
    out = []
    cursor = int(to_ts) * 1000 + OKX_BAR_MS[bar]
    pages = 0
    while len(out) < want and pages < 45:
        url = f"https://www.okx.com/api/v5/market/history-candles?instId=XAU-USDT-SWAP&bar={bar}&after={cursor}&limit=300"
        d = fetch_json(url, timeout=25)
        if str(d.get("code")) != "0":
            raise ValueError(f"OKX API error: {d.get('msg') or d.get('code')}")
        rows = d.get("data") or []
        if not rows:
            break
        out.extend(_okx_row(r) for r in rows)
        oldest = int(rows[-1][0])
        cursor = oldest
        pages += 1
        if oldest <= int(from_ts) * 1000 or len(rows) < 300:
            break
    out = [c for c in clean(out, cap=None) if int(from_ts) <= c["time"] <= int(to_ts)]
    if aggmin > 1:
        out = clean(aggregate(out, aggmin), cap=None)
    return out[:max_n]

def okx_klines(tf, limit=1000):
    cs = okx_fetch(tf, 0, int(time.time()), limit)
    cs = clean(cs, cap=limit)
    if not cs:
        raise ValueError("OKX: empty response")
    return cs

def okx_window(tf, center):
    tf_sec = TF_SEC.get(tf, 900)
    cs = okx_fetch(tf, int(center) - 800 * tf_sec, int(center) + 2200 * tf_sec, 5000)
    if not cs:
        raise ValueError("OKX window: empty response")
    note = ""
    if cs[0]["time"] > int(center) + tf_sec:
        note = "Is date par is symbol ka data available nahi tha — sabse pehle available bar se chart khola gaya hai."
    return cs, note

# Section 37 (ADDITIVE): Gate / Bitget / MEXC gold perpetuals — public no-key REST.
# Live test (Dec 2026, last-100 1m): teeno 0 zero-volume / 0 flat / 0 missing (XAUTUSDT: 3/9/0).
# Existing symbols/routes untouched; har venue apni alag branch me hai.
GATE_PERP_GOLD = "GATE:XAUUSDT"
GATE_PERP_SRC = "Gate.io · XAUUSDT Futures"
GATE_BAR = {  # tf -> (gate interval, aggregate minutes; 1 = native)
    "1m": ("1m", 1), "3m": ("3m", 1), "5m": ("5m", 1), "15m": ("15m", 1), "30m": ("30m", 1),
    "45m": ("15m", 45), "1h": ("1h", 1), "2h": ("1h", 120), "3h": ("1h", 180),
    "4h": ("4h", 1), "1d": ("1d", 1), "1w": ("1d", 10080), "1M": ("30d", 1),
}
GATE_BAR_SEC = {"1m": 60, "3m": 180, "5m": 300, "15m": 900, "30m": 1800, "1h": 3600, "4h": 14400, "1d": 86400, "30d": 2592000}

def gate_fetch(tf, from_ts, to_ts, max_n):
    """Gate futures candlesticks: `to` cursor se peeche pages (ascending rows, count<=1000)."""
    if tf not in GATE_BAR:
        raise ValueError(f"Gate bar {tf} ke liye nahi hai")
    bar, aggmin = GATE_BAR[tf]
    factor = max(1, aggmin // (GATE_BAR_SEC[bar] // 60)) if aggmin > 1 else 1
    want = max_n * factor
    out, cursor, pages = [], min(int(to_ts), int(time.time())), 0  # Gate ko future `to` par khali milta hai
    while len(out) < want and pages < 45:
        url = f"https://api.gateio.ws/api/v4/futures/usdt/candlesticks?contract=XAU_USDT&interval={bar}&to={cursor}&count=1000"
        rows = fetch_json(url, timeout=25)
        if not isinstance(rows, list) or not rows:
            break
        out.extend({"time": int(r["t"]), "open": float(r["o"]), "high": float(r["h"]), "low": float(r["l"]),
                    "close": float(r["c"]), "volume": float(r["v"])} for r in rows)
        oldest = int(rows[0]["t"])
        pages += 1
        if oldest <= int(from_ts) or oldest >= cursor or not rows:
            break
        cursor = oldest - 1
    out = [c for c in clean(out, cap=None) if int(from_ts) <= c["time"] <= int(to_ts)]
    if aggmin > 1:
        out = clean(aggregate(out, aggmin), cap=None)
    return out[:max_n]

def gate_klines(tf, limit=1000):
    tf_sec = TF_SEC.get(tf, 900)
    now = int(time.time())
    cs = clean(gate_fetch(tf, now - (limit + 20) * tf_sec, now, limit), cap=limit)
    if not cs:
        raise ValueError("Gate: empty response")
    return cs

BITGET_PERP_GOLD = "BITGET:XAUUSDT"
BITGET_PERP_SRC = "Bitget · XAUUSDT Perp"
BITGET_GRAN = {
    "1m": ("1m", 1), "3m": ("3m", 1), "5m": ("5m", 1), "15m": ("15m", 1), "30m": ("30m", 1),
    "45m": ("15m", 45), "1h": ("1H", 1), "2h": ("1H", 120), "3h": ("1H", 180),
    "4h": ("4H", 1), "1d": ("1D", 1), "1w": ("1W", 1), "1M": ("1M", 1),
}
BITGET_GRAN_MIN = {"1m": 1, "3m": 3, "5m": 5, "15m": 15, "30m": 30, "1H": 60, "4H": 240}

def bitget_fetch(tf, from_ts, to_ts, max_n):
    """Bitget mix candles: endTime cursor se peeche pages (limit<=200)."""
    if tf not in BITGET_GRAN:
        raise ValueError(f"Bitget granularity {tf} ke liye nahi hai")
    gran, aggmin = BITGET_GRAN[tf]
    factor = max(1, aggmin // BITGET_GRAN_MIN[gran]) if aggmin > 1 else 1
    want = max_n * factor
    out, end_ms, pages = [], int(to_ts) * 1000, 0
    while len(out) < want and pages < 45:
        url = f"https://api.bitget.com/api/v2/mix/market/candles?productType=USDT-FUTURES&symbol=XAUUSDT&granularity={gran}&endTime={end_ms}&limit=200"
        d = fetch_json(url, timeout=25)
        if str(d.get("code")) != "00000":
            raise ValueError(f"Bitget API error: {d.get('msg') or d.get('code')}")
        rows = d.get("data") or []
        if not rows:
            break
        out.extend({"time": int(r[0]) // 1000, "open": float(r[1]), "high": float(r[2]), "low": float(r[3]),
                    "close": float(r[4]), "volume": float(r[5])} for r in rows)
        oldest = min(int(r[0]) for r in rows)
        pages += 1
        if oldest <= int(from_ts) * 1000 or len(rows) < 200:
            break
        end_ms = oldest - 1
    out = [c for c in clean(out, cap=None) if int(from_ts) <= c["time"] <= int(to_ts)]
    if aggmin > 1:
        out = clean(aggregate(out, aggmin), cap=None)
    return out[:max_n]

def bitget_klines(tf, limit=1000):
    tf_sec = TF_SEC.get(tf, 900)
    now = int(time.time())
    cs = clean(bitget_fetch(tf, now - (limit + 20) * tf_sec, now, limit), cap=limit)
    if not cs:
        raise ValueError("Bitget: empty response")
    return cs

MEXC_PERP_GOLD = "MEXC:XAUUSDT"
MEXC_PERP_SRC = "MEXC · XAUUSDT Perp"
MEXC_INT = {  # tf -> (MEXC interval, aggregate minutes; 1 = native). Min3 MEXC par nahi hai -> Min1 se agg.
    "1m": ("Min1", 1), "3m": ("Min1", 3), "5m": ("Min1", 5), "15m": ("Min15", 1), "30m": ("Min30", 1),
    "45m": ("Min15", 45), "1h": ("Min60", 1), "2h": ("Min60", 120), "3h": ("Min60", 180),
    "4h": ("Hour4", 1), "1d": ("Day1", 1), "1w": ("Week1", 1), "1M": ("Month1", 1),
}
MEXC_INT_MIN = {"Min1": 1, "Min15": 15, "Min30": 30, "Min60": 60, "Hour4": 240}
MEXC_INT_SEC = {"Min1": 60, "Min15": 900, "Min30": 1800, "Min60": 3600, "Hour4": 14400,
                "Day1": 86400, "Week1": 604800, "Month1": 2592000}

def mexc_fetch(tf, from_ts, to_ts, max_n):
    """MEXC contract kline: start/end windows aage badhte hue (arrays se)."""
    if tf not in MEXC_INT:
        raise ValueError(f"MEXC interval {tf} ke liye nahi hai")
    intv, aggmin = MEXC_INT[tf]
    factor = max(1, aggmin // MEXC_INT_MIN[intv]) if aggmin > 1 else 1
    want = max_n * factor
    barsec = MEXC_INT_SEC[intv]
    out, cursor, chunks = [], int(from_ts), 0
    while len(out) < want and cursor <= int(to_ts) and chunks < 60:
        chunks += 1
        end = min(int(to_ts), cursor + 200 * barsec)  # MEXC ek response me limited bars deta hai — chhote windows
        d = fetch_json(f"https://contract.mexc.com/api/v1/contract/kline/XAU_USDT?interval={intv}&start={cursor}&end={end}", timeout=25)
        if not d.get("success"):
            raise ValueError(f"MEXC API error: {d.get('message') or d.get('code')}")
        data = d.get("data") or {}
        times = data.get("time") or []
        if not times:
            cursor = end + barsec  # window inception se pehle tha — aage badho
            continue
        for i, t in enumerate(times):
            out.append({"time": int(t), "open": float(data["open"][i]), "high": float(data["high"][i]),
                        "low": float(data["low"][i]), "close": float(data["close"][i]), "volume": float(data["vol"][i])})
        last_t = int(times[-1])
        if last_t < cursor:
            break
        cursor = last_t + barsec
    out = [c for c in clean(out, cap=None) if int(from_ts) <= c["time"] <= int(to_ts)]
    if aggmin > 1:
        out = clean(aggregate(out, aggmin), cap=None)
    return out[:max_n]

def mexc_klines(tf, limit=1000):
    tf_sec = TF_SEC.get(tf, 900)
    now = int(time.time())
    start = max(now - (limit + 20) * tf_sec, now - 5 * 365 * 86400)  # MEXC ko bahut purani start se empty milta hai
    cs = clean(mexc_fetch(tf, start, now, limit), cap=limit)
    if not cs:
        raise ValueError("MEXC: empty response")
    return cs

def _newperp_window(tf, center, fetch_fn, src, exch):
    """Section 37 naye perp venues ke liye shared window: venue pehle, cover na kare to labelled archive."""
    tf_sec = TF_SEC.get(tf, 900)
    try:
        cs = fetch_fn(tf, int(center) - 800 * tf_sec, int(center) + 2200 * tf_sec, 5000)
        if cs and cs[0]["time"] <= int(center) + tf_sec:
            return cs, src, exch, "USD", ""
    except Exception:
        pass
    if tf in HD_TF_MIN:
        try:
            candles, note = histdata_window("XAUUSD", tf, center)
            if candles:
                return candles, "HistData · Gold Spot", "M1 Archive", "USD", note
        except Exception:
            pass
    if tf in ("1d", "1w", "1M"):
        try:
            candles, note, exch2, cur = yahoo_window("GC=F", tf, center)
            if candles:
                return candles, "Yahoo · Gold Futures", exch2, cur, note
        except Exception:
            pass
    raise ValueError("Is date par is feed (ya archive) ka data available nahi tha — dusri date try karo.")

def _newperp_range(tf, from_ts, to_ts, fetch_fn, src, exch):
    """Section 37 naye perp venues ke liye shared range: venue pehle, purani/lambi range par labelled archive."""
    tf_sec = TF_SEC.get(tf, 900)
    cap_note = "Range bahut badi hai — pehle 60000 candles hi load kiye gaye hain. Chhota date range try karo."
    if (to_ts - from_ts) <= 13000 * tf_sec:
        try:
            oc = fetch_fn(tf, from_ts, to_ts, 60000)
            if oc and oc[0]["time"] <= from_ts + tf_sec:
                return oc, src, exch, "USD", cap_note if len(oc) >= 60000 else ""
        except Exception:
            pass
    if tf in HD_TF_MIN:
        try:
            candles, note = histdata_range("XAUUSD", tf, from_ts, to_ts)
            if candles:
                return candles, "HistData · Gold Spot", "M1 Archive", "USD", note
        except Exception:
            pass
    if tf in ("1d", "1w", "1M"):
        try:
            candles, exch2, cur, note = yahoo_range("GC=F", tf, from_ts, to_ts)
            if candles:
                return candles, "Yahoo · Gold Futures", exch2, cur, note
        except Exception:
            pass
    raise ValueError("Is range ka is feed (ya archive) gold data is timeframe me nahi mila — chhota/recent range try karo.")

def broker_gold_note(sym):
    b = BROKER_GOLD.get(sym, sym)
    return (f"{b} feed note: {b} ka exact broker archive free/bina-login uplabdh nahi hai — "
            "closest verified free XAUUSD archive (HistData M1, 2009-03 se) ke real candles "
            "use ho rahe hain, is timeframe par aggregate karke. Koi fake data nahi hai.")

def _hd_parse_zip(content):
    if not zipfile.is_zipfile(io.BytesIO(content)):
        raise ValueError("HistData: invalid zip response")
    zf = zipfile.ZipFile(io.BytesIO(content))
    names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
    if not names:
        raise ValueError("HistData: zip me csv nahi mila")
    out = []
    for line in zf.read(names[0]).decode("utf-8", "ignore").splitlines():
        p = line.split(";")
        if len(p) < 5:
            continue
        try:
            dt = datetime.datetime.strptime(p[0].strip(), "%Y%m%d %H%M%S")
            epoch = calendar.timegm(dt.timetuple()) + 5 * 3600  # EST -> UTC
            out.append({"time": epoch, "open": float(p[1]), "high": float(p[2]),
                        "low": float(p[3]), "close": float(p[4]), "volume": 0.0})
        except Exception:
            continue
    return out

def _hd_fetch(pair, year, month=None):
    key = (pair, year, month)
    if key in HD_CACHE:
        return HD_CACHE[key]
    if month:
        url = f"https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/{pair}/{year}/{month}"
    else:
        url = f"https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/{pair}/{year}"
    body = fetch_bytes(url, timeout=60).decode("utf-8", "ignore")
    fields = {}
    for name in ("tk", "date", "datemonth", "platform", "timeframe", "fxpair"):
        m = re.search(rf'<input[^>]*\bname="{name}"[^>]*>', body, re.I)
        if not m:
            raise ValueError(f"HistData form field missing: {name}")
        v = re.search(r'\bvalue="([^"]*)"', m.group(0))
        fields[name] = v.group(1) if v else ""
    content = fetch_bytes("https://www.histdata.com/get.php",
                          data=urllib.parse.urlencode(fields).encode(),
                          extra_headers={"Referer": url, "Content-Type": "application/x-www-form-urlencoded"},
                          timeout=120)
    candles = _hd_parse_zip(content)
    if len(HD_CACHE) >= 3:
        HD_CACHE.pop(next(iter(HD_CACHE)))
    HD_CACHE[key] = candles
    return candles

def histdata_window(pair, tf, center):
    """M1 archive se center date ke aas-paas ki window (aggregate karke requested TF me)."""
    minutes = HD_TF_MIN.get(tf)
    if not minutes:
        raise ValueError("HistData sirf intraday timeframe ke liye hai")
    tf_sec = minutes * 60
    center = int(center)
    start = center - 800 * tf_sec - 86400
    end = center + 2200 * tf_sec + 86400
    est = lambda t: datetime.datetime.utcfromtimestamp(t - 5 * 3600)
    y1, y2 = est(start).year, est(end).year
    now_est = est(int(time.time()))
    allc = []
    for y in range(y1, y2 + 1):
        if y == now_est.year:  # current year ke files monthly hote hain
            ms = est(start).month if y == y1 else 1
            me = est(end).month if y == y2 else 12
            for m in range(ms, me + 1):
                allc.extend(_hd_fetch(pair, y, m))
        else:
            allc.extend(_hd_fetch(pair, y, None))
    sliced = [c for c in allc if start <= c["time"] <= end]
    candles = clean(aggregate(sliced, minutes) if minutes > 1 else sliced, cap=None)
    if len(candles) < 10:
        raise ValueError("HistData window: empty")
    note = ""
    if candles[0]["time"] > center + tf_sec:
        note = "Is date par is symbol ka data available nahi tha — sabse pehle available bar se chart khola gaya hai."
    return candles, note

# ---------------- Bitstamp deep window (BTCUSD 2011 se) ----------------
BITSTAMP_MAP = {"BTCUSDT": "btcusd", "ETHUSDT": "ethusd", "LTCUSDT": "ltcusd", "XRPUSDT": "xrpusd",
                "SOLUSDT": "solusd", "BCHUSDT": "bchusd", "LINKUSDT": "linkusd", "ADAUSDT": "adausd",
                "DOGEUSDT": "dogeusd", "XLMUSDT": "xlmusd"}

def bitstamp_window(pair, tf, center):
    step_map = {"1m": (60, 1), "3m": (60, 3), "5m": (300, 1), "15m": (900, 1), "30m": (1800, 1),
                "1h": (3600, 1), "2h": (3600, 2), "4h": (3600, 4), "1d": (86400, 1), "1w": (86400, 7)}
    if tf not in step_map:
        raise ValueError("Bitstamp: unsupported timeframe")
    step, agg = step_map[tf]
    tf_sec = TF_SEC.get(tf, 900)
    center = int(center)
    start = center - 800 * tf_sec
    end = center + 2200 * tf_sec
    collected = []
    cur_end = end
    for _ in range(5):
        url = f"https://www.bitstamp.net/api/v2/ohlc/{pair}/?step={step}&limit=1000&end={cur_end}"
        data = fetch_json(url, timeout=30)
        rows = ((data.get("data") or {}).get("ohlc") or [])
        if not rows:
            break
        chunk = [{"time": int(r["timestamp"]), "open": float(r["open"]), "high": float(r["high"]),
                  "low": float(r["low"]), "close": float(r["close"]),
                  "volume": float(r.get("volume", 0) or 0)} for r in rows]
        collected = chunk + collected
        first = chunk[0]["time"]
        if first <= start or len(chunk) < 1000:
            break
        cur_end = first - step
    candles = clean(collected, cap=None)
    sliced = [c for c in candles if start <= c["time"] <= end]
    if agg > 1:
        sliced = aggregate(sliced, agg)
    sliced = clean(sliced, cap=None)
    if len(sliced) < 10:
        raise ValueError("Bitstamp window: empty")
    note = ""
    if sliced[0]["time"] > center + tf_sec:
        note = "Is date par is symbol ka data available nahi tha — sabse pehle available bar se chart khola gaya hai."
    return sliced, note

def histdata_range(pair, tf, from_ts, to_ts):
    """M1 archive se arbitrary date range (Backtest From/To ke liye)."""
    minutes = HD_TF_MIN.get(tf)
    if not minutes:
        raise ValueError("HistData sirf intraday timeframe ke liye hai")
    from_ts, to_ts = int(from_ts), int(to_ts)
    start, end = from_ts - 86400, to_ts + 86400
    est = lambda t: datetime.datetime.utcfromtimestamp(t - 5 * 3600)
    y1, y2 = est(start).year, est(end).year
    now_est = est(int(time.time()))
    allc = []
    for y in range(y1, y2 + 1):
        if y == now_est.year:
            ms = est(start).month if y == y1 else 1
            me = est(end).month if y == y2 else 12
            for m in range(ms, me + 1):
                allc.extend(_hd_fetch(pair, y, m))
        else:
            allc.extend(_hd_fetch(pair, y, None))
    sliced = [c for c in allc if start <= c["time"] <= end]
    candles = clean(aggregate(sliced, minutes) if minutes > 1 else sliced, cap=None)
    candles = [c for c in candles if from_ts <= c["time"] <= to_ts]
    note = ""
    if len(candles) > 60000:
        candles = candles[:60000]
        note = "Range bahut badi hai — pehle 60000 candles hi load kiye gaye hain. Chhota date range try karo."
    if not candles:
        raise ValueError("HistData range: empty")
    return candles, note

def bitstamp_range(pair, tf, from_ts, to_ts):
    step_map = {"1m": (60, 1), "3m": (60, 3), "5m": (300, 1), "15m": (900, 1), "30m": (1800, 1),
                "1h": (3600, 1), "2h": (3600, 2), "4h": (3600, 4), "1d": (86400, 1), "1w": (86400, 7)}
    if tf not in step_map:
        raise ValueError("Bitstamp: unsupported timeframe")
    step, agg = step_map[tf]
    from_ts, to_ts = int(from_ts), int(to_ts)
    collected = []
    cur_end = to_ts
    for _ in range(60):
        url = f"https://www.bitstamp.net/api/v2/ohlc/{pair}/?step={step}&limit=1000&end={cur_end}"
        data = fetch_json(url, timeout=30)
        rows = ((data.get("data") or {}).get("ohlc") or [])
        if not rows:
            break
        chunk = [{"time": int(r["timestamp"]), "open": float(r["open"]), "high": float(r["high"]),
                  "low": float(r["low"]), "close": float(r["close"]),
                  "volume": float(r.get("volume", 0) or 0)} for r in rows]
        collected = chunk + collected
        first = chunk[0]["time"]
        if first <= from_ts or len(chunk) < 1000:
            break
        cur_end = first - step
    candles = clean(collected, cap=None)
    sliced = [c for c in candles if from_ts <= c["time"] <= to_ts]
    if agg > 1:
        sliced = aggregate(sliced, agg)
    sliced = clean(sliced, cap=None)
    note = ""
    if len(sliced) > 60000:
        sliced = sliced[:60000]
        note = "Range bahut badi hai — pehle 60000 candles hi load kiye gaye hain. Chhota date range try karo."
    if not sliced:
        raise ValueError("Bitstamp range: empty")
    return sliced, note

def yahoo_range(symbol, tf, from_ts, to_ts):
    iv, rng, agg = YMAP.get(tf, ("15m", "60d", 1))
    r = yahoo_period(symbol, iv, int(from_ts) - 7200, int(to_ts) + 7200)
    candles = yahoo_candles(r, agg)
    candles = [c for c in candles if int(from_ts) <= c["time"] <= int(to_ts)]
    meta = r.get("meta") or {}
    exch = meta.get("fullExchangeName") or meta.get("exchangeName") or ""
    cur = meta.get("currency", "") or ""
    note = ""
    if len(candles) > 60000:
        candles = candles[:60000]
        note = "Range bahut badi hai — pehle 60000 candles hi load kiye gaye hain. Chhota date range try karo."
    if not candles:
        raise ValueError("Yahoo range: empty")
    return candles, exch, cur, note

def get_klines_range(symbol, tf, from_ts, to_ts):
    """Backtest From/To date range ke liye arbitrary range ka data (max 60000 candles)."""
    symbol = (symbol or "BTCUSDT").strip().upper()
    if symbol in BROKER_GOLD:
        symbol = "XAUUSD"  # verified fallback archive (HistData), handler note/exchange set karta hai
    from_ts, to_ts = int(from_ts), int(to_ts)
    if to_ts <= from_ts:
        raise ValueError("To date, From date ke baad honi chahiye")
    _cb = _custom_tf_bucket(tf)  # Section 40: custom TF range = base-preset range aggregate
    if _cb:
        _base_tf, _total_min = _cb
        _rc, _rs, _re, _rcu, _rn = get_klines_range(symbol, _base_tf, from_ts, to_ts)
        return aggregate(_rc, _total_min), _rs, _re, _rcu, _rn
    cap_note = "Range bahut badi hai — pehle 60000 candles hi load kiye gaye hain. Chhota date range try karo."
    if symbol == GATE_PERP_GOLD:  # Section 37 additive range
        return _newperp_range(tf, from_ts, to_ts, gate_fetch, GATE_PERP_SRC, "GATE")
    if symbol == BITGET_PERP_GOLD:  # Section 37 additive range
        return _newperp_range(tf, from_ts, to_ts, bitget_fetch, BITGET_PERP_SRC, "BITGET")
    if symbol == MEXC_PERP_GOLD:  # Section 37 additive range
        return _newperp_range(tf, from_ts, to_ts, mexc_fetch, MEXC_PERP_SRC, "MEXC")
    if symbol == OKX_PERP_GOLD:  # Section 36 additive: OKX perp range; purani/lambi range par labelled deep archive
        tf_sec = TF_SEC.get(tf, 900)
        if (to_ts - from_ts) <= 13000 * tf_sec:
            try:
                oc = okx_fetch(tf, from_ts, to_ts, 60000)
                if oc and oc[0]["time"] <= from_ts + tf_sec:
                    return oc, OKX_PERP_SRC, "OKX", "USD", cap_note if len(oc) >= 60000 else ""
            except Exception:
                pass
        if tf in HD_TF_MIN:
            try:
                candles, note = histdata_range("XAUUSD", tf, from_ts, to_ts)
                if candles:
                    return candles, "HistData · Gold Spot", "M1 Archive", "USD", note
            except Exception:
                pass
        if tf in ("1d", "1w", "1M"):
            try:
                candles, exch, cur, note = yahoo_range("GC=F", tf, from_ts, to_ts)
                if candles:
                    return candles, "Yahoo · Gold Futures", exch, cur, note
            except Exception:
                pass
        raise ValueError("Is range ka OKX perp (ya archive) gold data is timeframe me nahi mila — chhota/recent range try karo.")
    if symbol == OANDA_LIVE_GOLD:  # Section 35 additive: OANDA pehle; bahut purani/lambi range par labelled deep archive
        _oanda_live_require_key()
        tf_sec = TF_SEC.get(tf, 900)
        if (to_ts - from_ts) <= 60000 * tf_sec + tf_sec * 10:
            try:
                oc = oanda_range(tf, from_ts, to_ts, max_n=60000)
                if oc and oc[0]["time"] <= from_ts + tf_sec:
                    return oc, OANDA_LIVE_SRC, "OANDA", "USD", cap_note if len(oc) >= 60000 else ""
            except Exception:
                pass
        if tf in HD_TF_MIN:
            try:
                candles, note = histdata_range("XAUUSD", tf, from_ts, to_ts)
                if candles:
                    return candles, "HistData · Gold Spot", "M1 Archive", "USD", note
            except Exception:
                pass
        if tf in ("1d", "1w", "1M"):
            try:
                candles, exch, cur, note = yahoo_range("GC=F", tf, from_ts, to_ts)
                if candles:
                    return candles, "Yahoo · Gold Futures", exch, cur, note
            except Exception:
                pass
        raise ValueError("Is range ka OANDA Live (ya archive) gold data is timeframe me nahi mila — chhota/recent range try karo.")
    if symbol == "XAUUSD":
        # Section 32/34: PRIMARY source live jaisa hi (OANDA ya Pax Gold) jab poori
        # range cover ho; listing se pehle ki range par hi deep archive fallback (labelled):
        # intraday HistData spot, daily+ Yahoo GC=F futures. Ek hi request me sources mix nahi.
        tf_sec = TF_SEC.get(tf, 900)
        if oanda_configured():
            try:
                oc = oanda_range(tf, from_ts, to_ts, max_n=60000)
                if oc and oc[0]["time"] <= from_ts + tf_sec:
                    return oc, "OANDA", "OANDA", "USD", cap_note if len(oc) >= 60000 else ""
            except Exception:
                pass
        bin_candles = []
        try:
            bc = binance_range("PAXGUSDT", tf, from_ts * 1000, to_ts * 1000, max_n=60000)
            if bc and bc[0]["time"] <= from_ts + tf_sec:
                return bc, "Binance · Pax Gold", "BINANCE", "USDT", cap_note if len(bc) >= 60000 else ""
            bin_candles = bc or []
        except Exception:
            pass
        if tf in HD_TF_MIN:
            try:
                candles, note = histdata_range("XAUUSD", tf, from_ts, to_ts)
                if candles:
                    return candles, "HistData · Gold Spot", "M1 Archive", "USD", note
            except Exception:
                pass
        if tf in ("1d", "1w", "1M"):
            try:
                candles, exch, cur, note = yahoo_range("GC=F", tf, from_ts, to_ts)
                if candles:
                    return candles, "Yahoo · Gold Futures", exch, cur, note
            except Exception:
                pass
        if bin_candles:
            return bin_candles, "Binance · Pax Gold", "BINANCE", "USDT", cap_note if len(bin_candles) >= 60000 else ""
        raise ValueError("Is range ka gold data free sources par is timeframe me nahi mila")
    if is_crypto_pair(symbol):
        rest = None
        try:
            rest = binance_range(symbol, tf, from_ts * 1000, to_ts * 1000, max_n=60000)
        except Exception:
            rest = None
        pre = (not rest) or rest[0]["time"] > from_ts + TF_SEC.get(tf, 900)
        if pre:
            bs_pair = BITSTAMP_MAP.get(symbol)
            if bs_pair and tf in ("1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "1d", "1w"):
                try:
                    bc, bnote = bitstamp_range(bs_pair, tf, from_ts, to_ts)
                    if bc and (not rest or bc[0]["time"] < rest[0]["time"]):
                        return bc, "Bitstamp", "BITSTAMP", "USD", bnote
                except Exception:
                    pass
        if rest:
            note = cap_note if len(rest) >= 60000 else ""
            if rest[0]["time"] > from_ts + TF_SEC.get(tf, 900) and not note:
                note = "Range ki shuruat ka data is source par available nahi tha — sabse pehle available bar se shuru hai."
            return rest, "Binance", "BINANCE", "USDT", note
        raise ValueError("Is range ka data free sources par available nahi hai")
    hd_pair = None
    if symbol.endswith("=X"):
        hd_pair = symbol[:-2]
    elif symbol in ("SI=F", "XAGUSD"):
        hd_pair = "XAGUSD"
    elif symbol == "GC=F":
        hd_pair = "XAUUSD"
    if hd_pair and tf in HD_TF_MIN:
        try:
            candles, note = histdata_range(hd_pair, tf, from_ts, to_ts)
            return candles, f"HistData · {hd_pair}", "M1 Archive", "USD", note
        except Exception:
            pass
    try:
        candles, exch, cur, note = yahoo_range(symbol, tf, from_ts, to_ts)
        return candles, "Yahoo Finance", exch, cur, note
    except Exception:
        pass
    raise ValueError("Is range ka data free sources par is timeframe me available nahi hai. Daily/Weekly timeframe par purana data milega.")

# ---------------- combined ----------------
def get_klines(symbol, tf):
    symbol = (symbol or "BTCUSDT").strip().upper()
    if symbol in BROKER_GOLD:
        symbol = "XAUUSD"  # recent candles: XAUUSD wala hi live-proxy path (OANDA/PAXG -> GC=F)
    _cb = _custom_tf_bucket(tf)  # Section 40: custom TF live = base range/window se dynamic aggregate
    if _cb:
        _base_tf, _total_min = _cb
        _custom_sec = _total_min * 60
        _base_sec = TF_SEC.get(_base_tf, 60)
        _want = min(1000, max(120, 12000 * _base_sec // _custom_sec))
        _to_ts = int(time.time())
        _agg, _rsrc = [], None
        try:
            _rc, _rs, _re, _rcu, _rn = get_klines_range(symbol, _base_tf, _to_ts - _want * _custom_sec, _to_ts)
            _agg = aggregate(_rc, _total_min)
            if _agg:
                _rsrc = (_rs, _re, _rcu)
        except Exception:
            _agg, _rsrc = [], None
        if len(_agg) < 100:
            try:
                _lc, _ls, _le, _lcu = get_klines(symbol, _base_tf)
                _lagg = aggregate(_lc, _total_min)
                if len(_lagg) > len(_agg):
                    return _lagg, _ls, _le, _lcu
            except Exception:
                if not _agg:
                    raise
        return _agg, _rsrc[0], _rsrc[1], _rsrc[2]
    if symbol == OANDA_LIVE_GOLD:  # Section 35 additive test symbol: SIRF OANDA Practice, koi dusra fallback nahi
        _oanda_live_require_key()
        try:
            candles = oanda_klines(tf)
        except Exception as e:
            raise ValueError(f"OANDA Live feed se data nahi mila — OANDA_API_KEY / connection check karo. ({e})")
        return candles, OANDA_LIVE_SRC, "OANDA", "USD"
    if symbol == OKX_PERP_GOLD:  # Section 36 additive: OKX XAU perp live (public, no key)
        candles = okx_klines(tf)
        return candles, OKX_PERP_SRC, "OKX", "USD"
    if symbol == GATE_PERP_GOLD:  # Section 37 additive: Gate futures live (public, no key)
        candles = gate_klines(tf)
        return candles, GATE_PERP_SRC, "GATE", "USD"
    if symbol == BITGET_PERP_GOLD:  # Section 37 additive: Bitget perp live (public, no key)
        candles = bitget_klines(tf)
        return candles, BITGET_PERP_SRC, "BITGET", "USD"
    if symbol == MEXC_PERP_GOLD:  # Section 37 additive: MEXC perp live (public, no key)
        candles = mexc_klines(tf)
        return candles, MEXC_PERP_SRC, "MEXC", "USD"
    errors = []
    if symbol == "XAUUSD":  # Section 34 routing: OANDA Practice (key set ho to) -> Binance Pax Gold -> Yahoo GC=F
        if oanda_configured():
            try:
                candles = oanda_klines(tf)
                return candles, "OANDA", "OANDA", "USD"
            except Exception as e:
                errors.append(f"OANDA: {e}")
        try:
            candles, src, exch, cur = binance_klines("PAXGUSDT", tf)
            return candles, "Binance · Pax Gold", exch, cur
        except Exception as e:
            errors.append(f"Binance Gold: {e}")
            candles, src, exch, cur = yahoo_klines("GC=F", tf)
            return candles, "Yahoo · Gold Futures", exch, cur
    if is_crypto_pair(symbol):
        try:
            candles, src, exch, cur = binance_klines(symbol, tf)
            return candles, src, exch, cur
        except Exception as e:
            errors.append(f"Binance: {e}")
        ysym = re.sub(r"(USDT|USDC)$", "-USD", symbol)
        try:
            candles, src, exch, cur = yahoo_klines(ysym, tf)
            return candles, src, exch, cur
        except Exception as e:
            errors.append(f"Yahoo: {e}")
    else:
        try:
            candles, src, exch, cur = yahoo_klines(symbol, tf)
            return candles, src, exch, cur
        except Exception as e:
            errors.append(f"Yahoo: {e}")
        if is_crypto_pair(symbol):
            try:
                candles, src, exch, cur = binance_klines(symbol, tf)
                return candles, src, exch, cur
            except Exception as e:
                errors.append(f"Binance: {e}")
    raise ValueError("Data nahi mila (" + "; ".join(errors) + ")")

def get_klines_window(symbol, tf, center):
    """Random Bar ke liye 2015-2026 ke beech ki kisi bhi date ke aas-paas ka historical data.
    Returns (candles, source, exchange, currency, note)."""
    symbol = (symbol or "BTCUSDT").strip().upper()
    if symbol in BROKER_GOLD:
        symbol = "XAUUSD"  # deep window: verified HistData archive (2009 se), handler broker note jodta hai
    center = int(center)
    _cb = _custom_tf_bucket(tf)  # Section 40: custom TF window = base-preset window aggregate
    if _cb:
        _base_tf, _total_min = _cb
        _wc, _ws, _we, _wcu, _wn = get_klines_window(symbol, _base_tf, center)
        _wnote = f"Custom {tf} interval: {_base_tf} candles se aggregate (replay cut-point preserved)."
        return aggregate(_wc, _total_min), _ws, _we, _wcu, ((_wnote + " " + _wn) if _wn else _wnote)
    if symbol == GATE_PERP_GOLD:  # Section 37 additive window
        return _newperp_window(tf, center, gate_fetch, GATE_PERP_SRC, "GATE")
    if symbol == BITGET_PERP_GOLD:  # Section 37 additive window
        return _newperp_window(tf, center, bitget_fetch, BITGET_PERP_SRC, "BITGET")
    if symbol == MEXC_PERP_GOLD:  # Section 37 additive window
        return _newperp_window(tf, center, mexc_fetch, MEXC_PERP_SRC, "MEXC")
    if symbol == OKX_PERP_GOLD:  # Section 36 additive: pehle OKX perp, cover na kare to labelled deep archive
        tf_sec = TF_SEC.get(tf, 900)
        try:
            oc, onote = okx_window(tf, center)
            if oc and not onote:
                return oc, OKX_PERP_SRC, "OKX", "USD", ""
        except Exception:
            pass
        if tf in HD_TF_MIN:
            try:
                candles, note = histdata_window("XAUUSD", tf, center)
                if candles:
                    return candles, "HistData · Gold Spot", "M1 Archive", "USD", note
            except Exception:
                pass
        if tf in ("1d", "1w", "1M"):
            try:
                candles, note, exch, cur = yahoo_window("GC=F", tf, center)
                if candles:
                    return candles, "Yahoo · Gold Futures", exch, cur, note
            except Exception:
                pass
        raise ValueError("Is date par OKX perp (ya archive) data available nahi tha — dusri date try karo.")
    if symbol == OANDA_LIVE_GOLD:  # Section 35 additive: pehle OANDA, cover na kare to labelled deep archive (PAXG kabhi nahi — ye clean-compare symbol hai)
        _oanda_live_require_key()
        tf_sec = TF_SEC.get(tf, 900)
        try:
            oc, onote = oanda_window(tf, center)
            if oc and not onote:
                return oc, OANDA_LIVE_SRC, "OANDA", "USD", ""
        except Exception:
            pass
        if tf in HD_TF_MIN:
            try:
                candles, note = histdata_window("XAUUSD", tf, center)
                if candles:
                    return candles, "HistData · Gold Spot", "M1 Archive", "USD", note
            except Exception:
                pass
        if tf in ("1d", "1w", "1M"):
            try:
                candles, note, exch, cur = yahoo_window("GC=F", tf, center)
                if candles:
                    return candles, "Yahoo · Gold Futures", exch, cur, note
            except Exception:
                pass
        raise ValueError("Is date par OANDA Live data available nahi tha — dusri date try karo, ya OANDA_API_KEY check karo.")
    if symbol == "XAUUSD":  # Section 34: PRIMARY source OANDA (key ho to) warna Binance Pax Gold —
        # live ke saath SAME source, koi mixing nahi. Cover na kare (purani date) tabhi deep
        # archive labelled fallback: intraday HistData spot, daily+ Yahoo GC=F futures.
        tf_sec = TF_SEC.get(tf, 900)
        if oanda_configured():
            try:
                oc, onote = oanda_window(tf, center)
                if oc and not onote:
                    return oc, "OANDA", "OANDA", "USD", ""
            except Exception:
                pass
        bin_candles, bin_note = None, ""
        try:
            bc, bnote = binance_window("PAXGUSDT", tf, center)
            if bc and not bnote:
                return bc, "Binance · Pax Gold", "BINANCE", "USDT", ""
            bin_candles, bin_note = bc, bnote
        except Exception:
            pass
        if tf in HD_TF_MIN:
            try:
                candles, note = histdata_window("XAUUSD", tf, center)
                if candles:
                    return candles, "HistData · Gold Spot", "M1 Archive", "USD", note
            except Exception:
                pass
        if tf in ("1d", "1w", "1M"):
            try:
                candles, note, exch, cur = yahoo_window("GC=F", tf, center)
                if candles:
                    return candles, "Yahoo · Gold Futures", exch, cur, note
            except Exception:
                pass
        if bin_candles:
            return bin_candles, "Binance · Pax Gold", "BINANCE", "USDT", bin_note
        try:
            candles, note, exch, cur = yahoo_window("GC=F", tf, center)
            return candles, "Yahoo · Gold Futures", exch, cur, note
        except Exception:
            pass
        candles, src, exch, cur = yahoo_klines("GC=F", tf)
        return candles, "Yahoo · Gold Futures", exch, cur, "Is symbol ka purana data free source par is timeframe me nahi mila — available data me se hi random bar khola gaya hai. Daily/Weekly timeframe par puraana data milega."
    if is_crypto_pair(symbol):
        rest, rest_note = None, ""
        try:
            rest, rest_note = binance_window(symbol, tf, center)
        except Exception:
            rest = None
        # center Binance listing se pehle hai to Bitstamp me purana data dhoondho (BTCUSD 2011 se)
        pre_listing = bool(rest) and rest[0]["time"] > int(center) + TF_SEC.get(tf, 900)
        if rest is None or pre_listing:
            bs_pair = BITSTAMP_MAP.get(symbol)
            if bs_pair and tf in ("1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "1d", "1w"):
                try:
                    bc, bnote = bitstamp_window(bs_pair, tf, center)
                    if bc and (rest is None or bc[0]["time"] < rest[0]["time"]):
                        return bc, "Bitstamp", "BITSTAMP", "USD", bnote
                except Exception:
                    pass
        if rest is not None:
            return rest, "Binance", "BINANCE", "USDT", rest_note
        ysym = re.sub(r"(USDT|USDC)$", "-USD", symbol)
        try:
            candles, note, exch, cur = yahoo_window(ysym, tf, center)
            return candles, "Yahoo Finance", exch, cur, note
        except Exception:
            pass
    else:
        # Forex / Silver / Gold-Futures ka deep intraday data HistData M1 archive se (2015 se pehle bhi)
        hd_pair = None
        if symbol.endswith("=X"):
            hd_pair = symbol[:-2]  # EURUSD=X -> EURUSD, USDINR=X -> USDINR
        elif symbol in ("SI=F", "XAGUSD"):
            hd_pair = "XAGUSD"
        elif symbol == "GC=F":
            hd_pair = "XAUUSD"
        if hd_pair and tf in HD_TF_MIN:
            try:
                candles, note = histdata_window(hd_pair, tf, center)
                return candles, f"HistData · {hd_pair}", "M1 Archive", "USD", note
            except Exception:
                pass
        try:
            candles, note, exch, cur = yahoo_window(symbol, tf, center)
            return candles, "Yahoo Finance", exch, cur, note
        except Exception:
            pass
    # fallback: normal recent data (frontend isme se hi random bar kholega)
    candles, src, exch, cur = get_klines(symbol, tf)
    return candles, src, exch, cur, "Is symbol ka is date ka data free source par is timeframe me available nahi hai — available data me se hi random bar khola gaya hai. Daily/Weekly timeframe par 2015 se purana data milega."

# ---------------- Gold spot sources (Section 31) ----------------
# Primary: Standard Bullion free JSON feed (no API key required; anonymous limits apply).
# Secondary: Gold-API (api.gold-api.com, free, no key). Tertiary fallback: Binance
# Pax Gold last 1m close (tickers use it for the XAUUSD alias). No exchange-trading API keys are used; nothing secret is
# ever sent to the frontend. Every response carries the source attribution string,
# which must be displayed wherever that source's data is shown in the UI.
SB_BASE = "https://standardbullion.com"
GOLDAPI_BASE = "https://api.gold-api.com"
_sb_hist_cache = {"ts": 0.0, "data": None}

def sb_spot():
    d = fetch_json(SB_BASE + "/api/v1/spot-prices", timeout=12)
    p = (d.get("prices") or {}).get("XAU") or {}
    ask, bid = float(p["ask"]), float(p["bid"])
    return {"price": round((ask + bid) / 2, 2), "bid": bid, "ask": ask, "open": p.get("open"),
            "updated": p.get("updatedAt"), "source": "Standard Bullion",
            "provider": p.get("provider") or "Standard Bullion",
            "attribution": "Data by Standard Bullion — https://standardbullion.com"}

def goldapi_spot():
    d = fetch_json(GOLDAPI_BASE + "/price/XAU", timeout=12)
    return {"price": float(d["price"]), "bid": None, "ask": None, "open": None,
            "updated": d.get("updatedAt"), "source": "Gold-API",
            "attribution": "Data by Gold-API — https://gold-api.com"}

def gold_spot():
    errs = []
    for fn in (sb_spot, goldapi_spot):
        try:
            return fn()
        except Exception as e:
            errs.append(f"{fn.__name__}: {e}")
    cs, _s, _e, _c = binance_klines("PAXGUSDT", "1m", 1)
    last = cs[-1]
    return {"price": float(last["close"]), "bid": None, "ask": None, "open": None,
            "updated": datetime.datetime.fromtimestamp(last["time"], datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source": "Binance Pax Gold (fallback)", "provider": "Binance",
            "attribution": "Binance public data", "fallback_errors": errs}

def sb_history_points():
    # Real historical closes only (grain varies by era: monthly daily etc., back to 1833).
    # Deduplicated by timestamp, sorted, invalid rows dropped — never fabricated.
    now = time.time()
    if _sb_hist_cache["data"] is not None and now - _sb_hist_cache["ts"] < 600:
        return _sb_hist_cache["data"]
    d = fetch_json(SB_BASE + "/api/v1/market/history?metal=XAU&range=max", timeout=25)
    pts, seen = [], set()
    for p in d.get("points") or []:
        try:
            ts = int(datetime.datetime.fromisoformat(str(p["t"]).replace("Z", "+00:00")).timestamp())
            pr = float(p["price"])
        except Exception:
            continue
        if ts in seen or pr <= 0:
            continue
        seen.add(ts)
        pts.append({"time": ts, "close": pr})
    pts.sort(key=lambda x: x["time"])
    _sb_hist_cache["ts"] = now
    _sb_hist_cache["data"] = pts
    return pts

def gold_history(from_ts=0, to_ts=0):
    pts = sb_history_points()
    if from_ts and to_ts and to_ts > from_ts:
        pts = [p for p in pts if from_ts <= p["time"] <= to_ts]
    return {"points": pts, "count": len(pts),
            "source": "Standard Bullion historical closes (grain varies by era; backup/reference series)",
            "attribution": "Data by Standard Bullion — https://standardbullion.com"}

# ---------------- OANDA v20 Practice API (Section 34) ----------------
# Agar OANDA_API_KEY set hai (server env ya local .env file — SIRF backend par,
# frontend me kabhi nahi) to XAUUSD candles OANDA Practice se aati hain: clean real
# spot feed, seedha label "OANDA". Bina key (ya OANDA fail) par routing Binance
# Pax Gold (PAXGUSDT) fallback par jaati hai; deep history labelled archive hi rahega.
def oanda_key():
    return os.environ.get("OANDA_API_KEY", "").strip()

def oanda_configured():
    return bool(oanda_key())

OANDA_GRAN = {  # tf -> (granularity, aggregate-bucket-minutes; 1 = native)
    "1m": ("M1", 1), "3m": ("M1", 3), "5m": ("M5", 1), "15m": ("M15", 1), "30m": ("M30", 1),
    "45m": ("M15", 45), "1h": ("H1", 1), "2h": ("H1", 120), "3h": ("H1", 180),
    "4h": ("H4", 1), "1d": ("D", 1), "1w": ("W", 1), "1M": ("M", 1),
}
OANDA_GRAN_SEC = {"M1": 60, "M5": 300, "M15": 900, "M30": 1800, "H1": 3600,
                  "H4": 14400, "D": 86400, "W": 604800, "M": 2592000}

def _oanda_base():
    return os.environ.get("OANDA_BASE_URL", "https://api-fxpractice.oanda.com").rstrip("/")

def _iso(ts):
    return datetime.datetime.fromtimestamp(int(ts), datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def _parse_oanda_time(s):
    # OANDA timestamps nanosecond precision (9 digits) bhejta hai — microseconds par trim karo.
    s = str(s).strip()
    m = re.match(r"^(.*\.\d{6})\d+(.*)$", s)
    if m:
        s = m.group(1) + m.group(2)
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    return int(datetime.datetime.fromisoformat(s).timestamp())

def oanda_candles(gran, count=None, from_ts=None, to_ts=None):
    key = oanda_key()
    if not key:
        raise ValueError("OANDA_API_KEY set nahi hai")
    qs = [f"granularity={gran}", "price=M"]
    if from_ts:
        qs.append("from=" + urllib.parse.quote(_iso(from_ts)))
    if to_ts:
        qs.append("to=" + urllib.parse.quote(_iso(to_ts)))
    if count:
        qs.append(f"count={int(count)}")
    url = f"{_oanda_base()}/v3/instruments/XAU_USD/candles?" + "&".join(qs)
    body = fetch_bytes(url, extra_headers={"Authorization": "Bearer " + key, "Accept": "application/json"}, timeout=30)
    d = json.loads(body.decode("utf-8", "ignore"))
    out = []
    for c in d.get("candles") or []:
        mid = c.get("mid") or {}
        try:
            out.append({"time": _parse_oanda_time(c["time"]), "open": float(mid["o"]), "high": float(mid["h"]),
                        "low": float(mid["l"]), "close": float(mid["c"]), "volume": float(c.get("volume") or 0)})
        except Exception:
            continue
    return clean(out, cap=None)

def oanda_klines(tf, limit=1000):
    if tf not in OANDA_GRAN:
        raise ValueError(f"OANDA granularity {tf} ke liye nahi hai")
    gran, aggmin = OANDA_GRAN[tf]
    gran_min = OANDA_GRAN_SEC[gran] // 60
    factor = max(1, aggmin // gran_min) if aggmin > 1 else 1
    cs = oanda_candles(gran, count=min(5000, limit * factor))
    if aggmin > 1:
        cs = clean(aggregate(cs, aggmin), cap=None)
    cs = clean(cs, cap=limit)
    if not cs:
        raise ValueError("OANDA: empty response")
    return cs

def oanda_range(tf, from_ts, to_ts, max_n=60000):
    if tf not in OANDA_GRAN:
        raise ValueError(f"OANDA granularity {tf} ke liye nahi hai")
    gran, aggmin = OANDA_GRAN[tf]
    gran_sec = OANDA_GRAN_SEC[gran]
    factor = max(1, aggmin // (gran_sec // 60)) if aggmin > 1 else 1
    out = []
    cursor = int(from_ts)
    while cursor <= int(to_ts) and len(out) < max_n * factor:
        batch = oanda_candles(gran, count=min(5000, max_n * factor - len(out)), from_ts=cursor, to_ts=int(to_ts))
        if not batch:
            break
        out.extend(batch)
        nxt = batch[-1]["time"] + gran_sec
        if nxt <= cursor:
            break
        cursor = nxt
        if len(batch) < 5000:
            break
    out = [c for c in clean(out, cap=None) if c["time"] <= int(to_ts)]
    if aggmin > 1:
        out = clean(aggregate(out, aggmin), cap=None)
    return out[:max_n]

def oanda_window(tf, center):
    tf_sec = TF_SEC.get(tf, 900)
    cs = oanda_range(tf, int(center) - 800 * tf_sec, int(center) + 2200 * tf_sec)
    if not cs:
        raise ValueError("OANDA window: empty response")
    note = ""
    if cs[0]["time"] > int(center) + tf_sec:
        note = "Is date par is symbol ka data available nahi tha — sabse pehle available bar se chart khola gaya hai."
    return cs, note

def get_tickers(symbols):
    out = {}
    crypto = [s for s in symbols if is_crypto_pair(s) or s == "XAUUSD" or s in BROKER_GOLD or s == OANDA_LIVE_GOLD]
    other = [s for s in symbols if not (is_crypto_pair(s) or s == "XAUUSD" or s in BROKER_GOLD or s == OKX_PERP_GOLD or s in (GATE_PERP_GOLD, BITGET_PERP_GOLD, MEXC_PERP_GOLD))]
    if crypto:
        try:
            out.update(binance_ticker_map(crypto))
        except Exception:
            pass
        missing = [s for s in crypto if s not in out]
        for s in missing:  # per-symbol fallback
            try:
                rows = fetch_json(f"{BINANCE_BASE}/api/v3/ticker/24hr?symbol={urllib.parse.quote({'XAUUSD': 'PAXGUSDT'}.get(s, s))}", timeout=10)
                r = rows[0] if isinstance(rows, list) else rows
                out[s] = {"price": float(r["lastPrice"]), "changePct": float(r["priceChangePercent"]),
                          "high": float(r["highPrice"]), "low": float(r["lowPrice"]), "volume": float(r["volume"])}
            except Exception:
                pass
    if other:
        with ThreadPoolExecutor(max_workers=8) as ex:
            for s, res in zip(other, ex.map(lambda x: _safe_quote(x), other)):
                if res:
                    out[s] = res
    if OKX_PERP_GOLD in symbols:  # Section 36: watchlist price bhi OKX perp ka hi (public ticker, no key)
        try:
            d = fetch_json("https://www.okx.com/api/v5/market/ticker?instId=XAU-USDT-SWAP", timeout=15)
            t = (d.get("data") or [{}])[0]
            last = float(t["last"]); op = float(t.get("open24h") or last)
            out[OKX_PERP_GOLD] = {"price": last, "changePct": (last / op - 1) * 100 if op else 0.0,
                                  "high": float(t.get("high24h") or last), "low": float(t.get("low24h") or last),
                                  "volume": float(t.get("volCcy24h") or 0)}
        except Exception:
            pass
    if GATE_PERP_GOLD in symbols:  # Section 37: Gate futures ticker (public)
        try:
            d = fetch_json("https://api.gateio.ws/api/v4/futures/usdt/tickers?contract=XAU_USDT", timeout=15)
            t = d[0] if isinstance(d, list) and d else {}
            last = float(t["last"])
            out[GATE_PERP_GOLD] = {"price": last, "changePct": float(t.get("change_percentage") or 0),
                                   "high": float(t.get("high_24h") or last), "low": float(t.get("low_24h") or last),
                                   "volume": float(t.get("volume_24h_base") or 0)}
        except Exception:
            pass
    if BITGET_PERP_GOLD in symbols:  # Section 37: Bitget ticker (public)
        try:
            d = fetch_json("https://api.bitget.com/api/v2/mix/market/ticker?productType=USDT-FUTURES&symbol=XAUUSDT", timeout=15)
            t = (d.get("data") or [{}])[0]
            last = float(t["lastPr"])
            out[BITGET_PERP_GOLD] = {"price": last, "changePct": float(t.get("change24h") or 0) * 100,
                                     "high": float(t.get("high24h") or last), "low": float(t.get("low24h") or last),
                                     "volume": float(t.get("baseVolume") or 0)}
        except Exception:
            pass
    if MEXC_PERP_GOLD in symbols:  # Section 37: MEXC ticker (public)
        try:
            d = fetch_json("https://contract.mexc.com/api/v1/contract/ticker?symbol=XAU_USDT", timeout=15)
            t = (d.get("data") or {})
            last = float(t["lastPrice"])
            out[MEXC_PERP_GOLD] = {"price": last, "changePct": float(t.get("riseFallRate") or 0) * 100,
                                   "high": float(t.get("high24Price") or last), "low": float(t.get("lower24Price") or last),
                                   "volume": float(t.get("volume24") or 0)}
        except Exception:
            pass
    return out

def _safe_quote(s):
    try:
        return yahoo_quote(s)
    except Exception:
        return None

# ---------------- HTTP server ----------------
# ---------------- Section 76 (M2): Cloud Sync lite — apna khud ka key-based sync (koi TV infra nahi) ----------------
# User apna sync key (jaise TRADE-XXXX-XXXX) banata hai; usi key se uska tv_* state is server
# ki sync_data.json file me save/load hota hai. Key = bearer secret (UI me warning ke saath).
# Note: Render free tier par redeploy/restart se file reset ho sakti hai — UI me honestly likha hai.
SYNC_FILE = os.path.join(ROOT, "sync_data.json")
SYNC_MAX_KEYS = 200
SYNC_MAX_BYTES = 512 * 1024

def _sync_load():
    try:
        with open(SYNC_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
            return d if isinstance(d, dict) else {}
    except Exception:
        return {}

def _sync_save(store):
    try:
        tmp = SYNC_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(store, f)
        os.replace(tmp, SYNC_FILE)
    except Exception:
        pass

def sync_validate_key(k):
    return isinstance(k, str) and 4 <= len(k) <= 64 and all(c.isalnum() or c in "-_" for c in k)

def sync_push(key, state):
    if not sync_validate_key(key):
        return {"ok": False, "error": "invalid key"}, 400
    if not isinstance(state, dict):
        return {"ok": False, "error": "state must be an object"}, 400
    if len(json.dumps(state).encode("utf-8")) > SYNC_MAX_BYTES:
        return {"ok": False, "error": "state too large (max 512KB)"}, 413
    store = _sync_load()
    store[key] = {"state": state, "updatedAt": int(time.time())}
    if len(store) > SYNC_MAX_KEYS:  # sabse purane keys prune (cap)
        for old in sorted(store.keys(), key=lambda kk: store[kk].get("updatedAt", 0))[:len(store) - SYNC_MAX_KEYS]:
            store.pop(old, None)
    _sync_save(store)
    return {"ok": True, "updatedAt": store[key]["updatedAt"]}, 200

def sync_pull(key):
    if not sync_validate_key(key):
        return {"ok": False, "error": "invalid key"}, 400
    ent = _sync_load().get(key)
    if not ent:
        return {"ok": False, "error": "key not found on server"}, 404
    return {"ok": True, "state": ent.get("state", {}), "updatedAt": ent.get("updatedAt", 0)}, 200

# ---------------- Section 77 (M3): Screener lite — Binance public 24hr ticker + 1h klines (RSI/MA) ----------------
# Sirf public no-key Binance endpoints (data-api.binance.vision, pehle se use ho raha hai): ticker/24hr
# (saare pairs ek call) -> top-30 USDT by quoteVolume; phir 1h klines se RSI(14)+MA20. 60s cache.
_SCR_CACHE = {"ts": 0, "data": None}

def _scr_rsi(closes, period=14):
    if len(closes) < period + 1:
        return None
    gains = 0.0
    losses = 0.0
    for i in range(1, period + 1):
        d = closes[i] - closes[i - 1]
        if d > 0:
            gains += d
        else:
            losses -= d
    avg_g = gains / period
    avg_l = losses / period
    for i in range(period + 1, len(closes)):
        d = closes[i] - closes[i - 1]
        avg_g = (avg_g * (period - 1) + (d if d > 0 else 0)) / period
        avg_l = (avg_l * (period - 1) + (-d if d < 0 else 0)) / period
    if avg_l == 0:
        return 100.0
    return round(100 - 100 / (1 + avg_g / avg_l), 1)

def _scr_enrich(sym):
    try:
        kl = fetch_json(BINANCE_BASE + "/api/v3/klines?symbol=" + urllib.parse.quote(sym) + "&interval=1h&limit=100", timeout=12)
        closes = [float(c[4]) for c in kl]
        ma20 = round(sum(closes[-20:]) / 20, 8) if len(closes) >= 20 else None
        return sym, _scr_rsi(closes), ma20
    except Exception:
        return sym, None, None

def get_screener():
    now = time.time()
    if _SCR_CACHE["data"] is not None and now - _SCR_CACHE["ts"] < 60:
        return _SCR_CACHE["data"]
    all_t = fetch_json(BINANCE_BASE + "/api/v3/ticker/24hr", timeout=20)
    bad = ("UPUSDT", "DOWNUSDT", "BULLUSDT", "BEARUSDT")
    stable_bases = ("USDC", "USD1", "FDUSD", "TUSD", "DAI", "USDP")  # stablecoin-vs-USDT pairs screener me bekaar jagah lete hain
    cands = []
    for t in (all_t or []):
        s = str(t.get("symbol") or "")
        if not s.endswith("USDT") or s.endswith(bad) or s[:-4] in stable_bases:
            continue
        try:
            qv = float(t.get("quoteVolume") or 0)
        except Exception:
            continue
        cands.append((qv, t))
    cands.sort(key=lambda x: -x[0])
    top = cands[:30]
    enr = {}
    with ThreadPoolExecutor(max_workers=8) as ex:
        for sym, rsi, ma20 in ex.map(_scr_enrich, [t["symbol"] for _, t in top]):
            enr[sym] = (rsi, ma20)
    rows = []
    for qv, t in top:
        s = t["symbol"]
        rsi, ma20 = enr.get(s, (None, None))
        price = float(t.get("lastPrice") or 0)
        rows.append({
            "symbol": s, "market": "BINANCE", "price": price,
            "changePct": round(float(t.get("priceChangePercent") or 0), 2),
            "quoteVolume": qv, "rsi": rsi, "ma20": ma20,
            "aboveMA": (price >= ma20) if ma20 else None,
        })
    data = {"ok": True, "source": "Binance Spot public API (lagbhag live)", "updatedAt": int(now), "rows": rows}
    _SCR_CACHE["ts"] = now
    _SCR_CACHE["data"] = data
    return data

# ---------------- Section 81 (items 26-28): Futures public data (Binance USD-M fapi, no key) ----------------
FAPI_BASE = "https://fapi.binance.com"
_PERP_CACHE = {}

def get_perpdata(base):
    now = time.time()
    ent = _PERP_CACHE.get(base)
    if ent and now - ent[0] < 30:
        return ent[1]
    sym = (base or "BTCUSDT").upper()
    out = {"ok": True, "symbol": sym, "source": "Binance Futures (public fapi)", "updatedAt": int(now),
           "fundingRate": None, "markPrice": None, "indexPrice": None, "openInterest": None, "longShortRatio": None}
    try:
        pi = fetch_json(FAPI_BASE + "/fapi/v1/premiumIndex?symbol=" + urllib.parse.quote(sym), timeout=12)
        out["fundingRate"] = float(pi.get("lastFundingRate"))
        out["markPrice"] = float(pi.get("markPrice"))
        out["indexPrice"] = float(pi.get("indexPrice"))
    except Exception:
        pass
    try:
        oi = fetch_json(FAPI_BASE + "/fapi/v1/openInterest?symbol=" + urllib.parse.quote(sym), timeout=12)
        out["openInterest"] = float(oi.get("openInterest"))
    except Exception:
        pass
    try:
        ls = fetch_json(FAPI_BASE + "/futures/data/globalLongShortAccountRatio?symbol=" + urllib.parse.quote(sym) + "&period=5m&limit=1", timeout=12)
        if ls:
            out["longShortRatio"] = float(ls[0].get("longShortRatio"))
    except Exception:
        pass
    if out["markPrice"] is None and out["openInterest"] is None:
        out = {"ok": False, "error": "futures data nahi mila (upstream unreachable ho sakta hai)", "symbol": sym}
    _PERP_CACHE[base] = (now, out)
    return out

class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def send_json(self, obj, status=200):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)
        try:
            if path in ("/", "/index.html"):
                return self.serve_file(os.path.join(STATIC, "index.html"), "text/html; charset=utf-8")
            if path.startswith("/static/"):
                rel = path[len("/static/"):]
                fp = os.path.normpath(os.path.join(STATIC, rel))
                if os.path.commonpath([fp, STATIC]) != STATIC or not os.path.isfile(fp):
                    return self.send_json({"error": "not found"}, 404)
                ctype = _mt.guess_type(fp)[0] or "text/html; charset=utf-8"
                if fp.endswith(".js") and ctype == "text/html; charset=utf-8": ctype = "application/javascript"
                return self.serve_file(fp, ctype)
            if path == "/api/klines":
                symbol = (qs.get("symbol") or ["BTCUSDT"])[0]
                tf = (qs.get("interval") or ["15m"])[0]
                if (qs.get("range") or [""])[0] == "1":
                    try:
                        from_ts = int(float((qs.get("from") or ["0"])[0] or 0))
                        to_ts = int(float((qs.get("to") or ["0"])[0] or 0))
                    except Exception:
                        from_ts = to_ts = 0
                    if from_ts <= 0 or to_ts <= 0:
                        raise ValueError("from/to timestamp missing")
                    candles, src, exch, cur, note = get_klines_range(symbol, tf, from_ts, to_ts)
                    if symbol.upper() in BROKER_GOLD and src != "OANDA":
                        exch = BROKER_GOLD[symbol.upper()]
                        if "HistData" in src:
                            src = src + " (verified fallback)"
                        note = broker_gold_note(symbol.upper()) + ((" " + note) if note else "")
                    return self.send_json({"symbol": symbol.upper(), "interval": tf, "source": src,
                                           "exchange": exch, "currency": cur, "candles": candles,
                                           "from": from_ts, "to": to_ts, "note": note})
                if (qs.get("window") or [""])[0] == "1":
                    try:
                        center = int(float((qs.get("center") or ["0"])[0] or 0))
                    except Exception:
                        center = 0
                    if center <= 0:
                        raise ValueError("center timestamp missing")
                    candles, src, exch, cur, note = get_klines_window(symbol, tf, center)
                    if symbol.upper() in BROKER_GOLD and src != "OANDA":
                        exch = BROKER_GOLD[symbol.upper()]
                        if "HistData" in src:
                            src = src + " (verified fallback)"
                        note = broker_gold_note(symbol.upper()) + ((" " + note) if note else "")
                    wresp = {"symbol": symbol.upper(), "interval": tf, "source": src,
                             "exchange": exch, "currency": cur, "candles": candles,
                             "center": center, "note": note}
                    if _sym24(symbol):
                        wresp["quality"] = quality_of(candles, tf)
                    return self.send_json(wresp)
                candles, src, exch, cur = get_klines(symbol, tf)
                if symbol.upper() in BROKER_GOLD and src != "OANDA":
                    # Broker feed par display naam wahi broker ka ho — koi BINANCE/Tether label nahi
                    exch = BROKER_GOLD[symbol.upper()]
                    src = "Gold Spot (XAU/USD)"
                resp = {"symbol": symbol.upper(), "interval": tf, "source": src,
                        "exchange": exch, "currency": cur, "candles": candles}
                if _sym24(symbol):
                    resp["quality"] = quality_of(candles, tf)
                return self.send_json(resp)
            if path == "/api/tickers":
                raw = (qs.get("symbols") or ["BTCUSDT"])[0]
                symbols = [s.strip().upper() for s in raw.split(",") if s.strip()]
                return self.send_json(get_tickers(symbols))
            if path == "/api/goldspot":
                return self.send_json({"symbol": "XAU/USD", "unit": "USD per troy ounce", **gold_spot()})
            if path == "/api/goldhist":
                try:
                    from_ts = int(float((qs.get("from") or ["0"])[0] or 0))
                    to_ts = int(float((qs.get("to") or ["0"])[0] or 0))
                except Exception:
                    from_ts = to_ts = 0
                return self.send_json({"symbol": "XAU/USD", **gold_history(from_ts, to_ts)})
            if path == "/api/sync/pull":  # Section 76 (M2)
                _obj, _st = sync_pull((qs.get("key") or [""])[0])
                return self.send_json(_obj, _st)
            if path == "/api/perpdata":  # Section 81 (items 26-28)
                return self.send_json(get_perpdata((qs.get("symbol") or ["BTCUSDT"])[0]))
            if path == "/api/screener":  # Section 77 (M3)
                return self.send_json(get_screener())
            if path == "/health":
                return self.send_json({"ok": True})
            return self.send_json({"error": "not found"}, 404)
        except Exception as e:
            return self.send_json({"error": str(e)}, 502)

    def do_POST(self):  # Section 76 (M2): sync push — baaki sab GET hi hai, kuch aur POST nahi
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            if path == "/api/sync/push":
                try:
                    n = int(self.headers.get("Content-Length") or 0)
                except Exception:
                    n = 0
                if n <= 0 or n > 1024 * 1024:
                    return self.send_json({"error": "bad body length"}, 400)
                body = json.loads(self.rfile.read(n).decode("utf-8"))
                _obj, _st = sync_push(body.get("key"), body.get("state"))
                return self.send_json(_obj, _st)
            return self.send_json({"error": "not found"}, 404)
        except Exception as e:
            return self.send_json({"error": str(e)}, 502)

    def serve_file(self, fp, ctype):
        with open(fp, "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"TradeView server running on port {PORT}", flush=True)
    srv.serve_forever()
