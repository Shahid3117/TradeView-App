#!/usr/bin/env python3
"""TradeView backend: free market data proxy (Binance Vision + Yahoo Finance).
Serves the frontend and proxies public data APIs (no API key needed)."""
import os, re, json, urllib.request, urllib.parse, urllib.error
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

def clean(candles):
    seen = {}
    for c in candles:
        if c.get("close") is None or c.get("open") is None:
            continue
        seen[int(c["time"])] = c
    out = [seen[t] for t in sorted(seen)]
    return out[-1500:]

# ---------------- Binance ----------------
def binance_klines(symbol, interval, limit=1000):
    url = f"{BINANCE_BASE}/api/v3/klines?symbol={urllib.parse.quote(symbol)}&interval={interval}&limit={limit}"
    rows = fetch_json(url)
    if not isinstance(rows, list) or not rows:
        raise ValueError("Binance: empty response")
    candles = [{"time": int(r[0] // 1000), "open": float(r[1]), "high": float(r[2]),
                "low": float(r[3]), "close": float(r[4]), "volume": float(r[5])} for r in rows]
    return clean(candles), "Binance", "BINANCE", "USDT"

def binance_ticker_map(symbols):
    """One call for all 24h tickers, filtered locally."""
    rows = fetch_json(f"{BINANCE_BASE}/api/v3/ticker/24hr", timeout=20)
    m = {r["symbol"]: r for r in rows if isinstance(r, dict) and "symbol" in r}
    out = {}
    for s in symbols:
        r = m.get({"XAUUSD": "XAUTUSDT"}.get(s, s))  # XAUUSD = spot gold alias
        if r:
            out[s] = {"price": float(r["lastPrice"]),
                      "changePct": float(r["priceChangePercent"]),
                      "high": float(r["highPrice"]), "low": float(r["lowPrice"]),
                      "volume": float(r["volume"])}
    return out

# ---------------- Yahoo ----------------
YMAP = {  # our timeframe -> (yahoo interval, range, aggregate minutes)
    "1m": ("1m", "7d", 1), "3m": ("1m", "7d", 3), "5m": ("5m", "60d", 1),
    "15m": ("15m", "60d", 1), "30m": ("30m", "60d", 1), "1h": ("60m", "180d", 1),
    "2h": ("60m", "180d", 120), "4h": ("60m", "365d", 240),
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

# ---------------- combined ----------------
def get_klines(symbol, tf):
    symbol = (symbol or "BTCUSDT").strip().upper()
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

def get_tickers(symbols):
    out = {}
    crypto = [s for s in symbols if is_crypto_pair(s) or s == "XAUUSD"]
    other = [s for s in symbols if not (is_crypto_pair(s) or s == "XAUUSD")]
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
                candles, src, exch, cur = get_klines(symbol, tf)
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
