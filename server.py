#!/usr/bin/env python3
"""TradeView backend: free market data proxy (Binance Vision + Yahoo Finance).
Serves the frontend and proxies public data APIs (no API key needed)."""
import os, re, json, time, io, zipfile, calendar, datetime, urllib.request, urllib.parse, urllib.error
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from concurrent.futures import ThreadPoolExecutor

PORT = int(os.environ.get("PORT", "8000"))
ROOT = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(ROOT, "static")
BINANCE_BASE = "https://data-api.binance.vision"   # public market-data endpoint (no geo-block, no key)
YAHOO_BASE = "https://query2.finance.yahoo.com"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"}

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
    if minutes <= 1:
        return candles
    buckets = {}
    order = []
    for c in candles:
        b = (c["time"] // (minutes * 60)) * (minutes * 60)
        if b not in buckets:
            buckets[b] = {"time": b, "open": c["open"], "high": c["high"],
                          "low": c["low"], "close": c["close"], "volume": c["volume"]}
            order.append(b)
        else:
            g = buckets[b]
            g["high"] = max(g["high"], c["high"]); g["low"] = min(g["low"], c["low"])
            g["close"] = c["close"]; g["volume"] += c["volume"]
    return [buckets[b] for b in order]

def clean(candles, cap=1500):
    seen = {}
    for c in candles:
        if c.get("close") is None or c.get("open") is None:
            continue
        seen[int(c["time"])] = c
    out = [seen[t] for t in sorted(seen)]
    return out[-cap:] if cap else out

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
        r = m.get({"XAUUSD": "XAUTUSDT", **{b: "XAUTUSDT" for b in BROKER_GOLD}}.get(s, s))  # XAUUSD/broker gold = spot gold alias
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
    cap_note = "Range bahut badi hai — pehle 60000 candles hi load kiye gaye hain. Chhota date range try karo."
    if symbol == "XAUUSD":
        if tf in HD_TF_MIN:
            try:
                candles, note = histdata_range("XAUUSD", tf, from_ts, to_ts)
                return candles, "HistData · Gold Spot", "M1 Archive", "USD", note
            except Exception:
                pass
        if tf in ("1d", "1w", "1M"):
            try:
                candles, exch, cur, note = yahoo_range("GC=F", tf, from_ts, to_ts)
                return candles, "Yahoo · Gold Futures", exch, cur, note
            except Exception:
                pass
        try:
            candles = binance_range("PAXGUSDT", tf, from_ts * 1000, to_ts * 1000, max_n=60000)
            if candles:
                return candles, "Binance · Pax Gold", "BINANCE", "USDT", cap_note if len(candles) >= 60000 else ""
        except Exception:
            pass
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
        symbol = "XAUUSD"  # recent candles: XAUUSD wala hi live-proxy path (Binance Tether Gold -> GC=F)
    errors = []
    if symbol == "XAUUSD":  # spot gold ($/oz): Tether Gold on Binance tracks it; fallback COMEX futures
        try:
            candles, src, exch, cur = binance_klines("XAUTUSDT", tf)
            return candles, "Binance · Tether Gold", exch, cur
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
    if symbol == "XAUUSD":  # spot gold: intraday deep (2009 se) HistData, daily+ COMEX futures, phir Pax Gold
        if tf in HD_TF_MIN:
            try:
                candles, note = histdata_window("XAUUSD", tf, center)
                return candles, "HistData · Gold Spot", "M1 Archive", "USD", note
            except Exception:
                pass
        if tf in ("1d", "1w", "1M"):
            try:
                candles, note, exch, cur = yahoo_window("GC=F", tf, center)
                return candles, "Yahoo · Gold Futures", exch, cur, note
            except Exception:
                pass
        try:
            candles, note = binance_window("PAXGUSDT", tf, center)
            return candles, "Binance · Pax Gold", "BINANCE", "USDT", note
        except Exception:
            pass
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

def get_tickers(symbols):
    out = {}
    crypto = [s for s in symbols if is_crypto_pair(s) or s == "XAUUSD" or s in BROKER_GOLD]
    other = [s for s in symbols if not (is_crypto_pair(s) or s == "XAUUSD" or s in BROKER_GOLD)]
    if crypto:
        try:
            out.update(binance_ticker_map(crypto))
        except Exception:
            pass
        missing = [s for s in crypto if s not in out]
        for s in missing:  # per-symbol fallback
            try:
                rows = fetch_json(f"{BINANCE_BASE}/api/v3/ticker/24hr?symbol={urllib.parse.quote({'XAUUSD': 'XAUTUSDT'}.get(s, s))}", timeout=10)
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
    return out

def _safe_quote(s):
    try:
        return yahoo_quote(s)
    except Exception:
        return None

# ---------------- HTTP server ----------------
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
                ctype = "application/javascript" if fp.endswith(".js") else "text/html; charset=utf-8"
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
                    if symbol.upper() in BROKER_GOLD:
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
                    if symbol.upper() in BROKER_GOLD:
                        exch = BROKER_GOLD[symbol.upper()]
                        if "HistData" in src:
                            src = src + " (verified fallback)"
                        note = broker_gold_note(symbol.upper()) + ((" " + note) if note else "")
                    return self.send_json({"symbol": symbol.upper(), "interval": tf, "source": src,
                                           "exchange": exch, "currency": cur, "candles": candles,
                                           "center": center, "note": note})
                candles, src, exch, cur = get_klines(symbol, tf)
                if symbol.upper() in BROKER_GOLD:
                    # Broker feed par display naam wahi broker ka ho — koi BINANCE/Tether label nahi
                    exch = BROKER_GOLD[symbol.upper()]
                    src = "Gold Spot (XAU/USD)"
                return self.send_json({"symbol": symbol.upper(), "interval": tf, "source": src,
                                       "exchange": exch, "currency": cur, "candles": candles})
            if path == "/api/tickers":
                raw = (qs.get("symbols") or ["BTCUSDT"])[0]
                symbols = [s.strip().upper() for s in raw.split(",") if s.strip()]
                return self.send_json(get_tickers(symbols))
            if path == "/health":
                return self.send_json({"ok": True})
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
