// ============================================================================
// Next.js (App Router) catch-all API route — FREE data proxy (no API key).
// Save this file as:  app/api/[...all]/route.ts
// It serves the same JSON shapes the frontend expects:
//   GET /api/klines?symbol=BTCUSDT&interval=15m
//   GET /api/yahoo?symbol=XAUUSD=X&interval=15m&range=5d
//   GET /api/tickers?symbols=BTCUSDT,XAUUSD,RELIANCE.NS
// Data sources: Binance public market data (data-api.binance.vision) for
// crypto + spot gold (Tether Gold), Yahoo Finance chart API for everything
// else (stocks, indices, futures, forex). No keys, no database, no cost.
// ============================================================================

import { NextResponse } from "next/server";

interface Candle {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

const BINANCE_BASE = "https://data-api.binance.vision";
const YAHOO_BASE = "https://query2.finance.yahoo.com";
const UA = {
  "User-Agent":
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36",
};

async function fetchJson(url: string): Promise<any> {
  const res = await fetch(url, { headers: UA, cache: "no-store" });
  if (!res.ok) throw new Error(`Upstream ${res.status}: ${url}`);
  return res.json();
}

function clean(candles: Candle[]): Candle[] {
  const seen = new Map<number, Candle>();
  for (const c of candles) {
    if (c.close == null || c.open == null) continue;
    seen.set(c.time, c);
  }
  return [...seen.entries()]
    .sort((a, b) => a[0] - b[0])
    .map(([, c]) => c)
    .slice(-1500);
}

function aggregate(candles: Candle[], minutes: number): Candle[] {
  if (minutes <= 1) return candles;
  const buckets = new Map<number, Candle>();
  for (const c of candles) {
    const b = Math.floor(c.time / (minutes * 60)) * (minutes * 60);
    const g = buckets.get(b);
    if (!g) {
      buckets.set(b, { time: b, open: c.open, high: c.high, low: c.low, close: c.close, volume: c.volume });
    } else {
      g.high = Math.max(g.high, c.high);
      g.low = Math.min(g.low, c.low);
      g.close = c.close;
      g.volume += c.volume;
    }
  }
  return [...buckets.values()].sort((a, b) => a.time - b.time);
}

async function binanceCandles(symbol: string, interval: string): Promise<Candle[]> {
  const url = `${BINANCE_BASE}/api/v3/klines?symbol=${encodeURIComponent(symbol)}&interval=${interval}&limit=1000`;
  const rows: any[] = await fetchJson(url);
  if (!Array.isArray(rows) || !rows.length) throw new Error("Binance: empty response");
  return clean(
    rows.map((r) => ({
      time: Math.floor(Number(r[0]) / 1000),
      open: Number(r[1]),
      high: Number(r[2]),
      low: Number(r[3]),
      close: Number(r[4]),
      volume: Number(r[5]),
    })),
  );
}

const YMAP: Record<string, [string, string, number]> = {
  "1m": ["1m", "7d", 1],
  "3m": ["1m", "7d", 3],
  "5m": ["5m", "60d", 1],
  "15m": ["15m", "60d", 1],
  "30m": ["30m", "60d", 1],
  "1h": ["60m", "180d", 1],
  "2h": ["60m", "180d", 120],
  "4h": ["60m", "365d", 240],
  "60m": ["60m", "180d", 1],
  "1d": ["1d", "730d", 1],
  "1w": ["1wk", "1825d", 1],
  "1wk": ["1wk", "1825d", 1],
  "1M": ["1mo", "3650d", 1],
  "1mo": ["1mo", "3650d", 1],
};

async function yahooChart(symbol: string, interval: string, range: string): Promise<any> {
  const url = `${YAHOO_BASE}/v8/finance/chart/${encodeURIComponent(symbol)}?interval=${interval}&range=${range}&includePrePost=false`;
  const data = await fetchJson(url);
  const result = data?.chart?.result;
  if (!result || !result.length) {
    throw new Error(data?.chart?.error?.description || "Yahoo: no result");
  }
  return result[0];
}

async function yahooCandles(
  symbol: string,
  tf: string,
): Promise<{ candles: Candle[]; exchange: string; currency: string }> {
  const [iv, rng, agg] = YMAP[tf] || ["15m", "60d", 1];
  const r = await yahooChart(symbol, iv, rng);
  const ts: number[] = r.timestamp || [];
  const q = r.indicators?.quote?.[0] || {};
  const candles: Candle[] = [];
  ts.forEach((t: number, i: number) => {
    if (q.close?.[i] == null || q.open?.[i] == null) return;
    candles.push({
      time: t,
      open: Number(q.open[i]),
      high: Number(q.high[i]),
      low: Number(q.low[i]),
      close: Number(q.close[i]),
      volume: Number(q.volume?.[i] || 0),
    });
  });
  const meta = r.meta || {};
  return {
    candles: aggregate(clean(candles), agg),
    exchange: meta.fullExchangeName || meta.exchangeName || "Yahoo",
    currency: meta.currency || "",
  };
}

const isCryptoPair = (s: string): boolean => /^[A-Z0-9]{2,15}(USDT|USDC)$/.test(s);

async function getKlines(symbolRaw: string, tf: string) {
  const symbol = (symbolRaw || "BTCUSDT").toUpperCase().trim();
  // Spot gold: Yahoo has no working XAUUSD spot feed (404 in tests) — Binance Tether Gold tracks $/oz gold.
  if (symbol === "XAUUSD" || symbol === "XAUUSD=X") {
    try {
      const candles = await binanceCandles("XAUTUSDT", tf === "60m" ? "1h" : tf);
      return { symbol, interval: tf, source: "Binance · Tether Gold", exchange: "BINANCE", currency: "USDT", candles };
    } catch {
      const y = await yahooCandles("GC=F", tf);
      return { symbol, interval: tf, source: "Yahoo · Gold Futures", exchange: y.exchange, currency: y.currency, candles: y.candles };
    }
  }
  if (isCryptoPair(symbol)) {
    try {
      const candles = await binanceCandles(symbol, tf);
      return { symbol, interval: tf, source: "Binance", exchange: "BINANCE", currency: "USDT", candles };
    } catch {
      const y = await yahooCandles(symbol.replace(/(USDT|USDC)$/, "-USD"), tf);
      return { symbol, interval: tf, source: "Yahoo Finance", exchange: y.exchange, currency: y.currency, candles: y.candles };
    }
  }
  const y = await yahooCandles(symbol, tf);
  return { symbol, interval: tf, source: "Yahoo Finance", exchange: y.exchange, currency: y.currency, candles: y.candles };
}

interface Ticker { price: number; changePct: number; high: number; low: number; volume: number }

async function getTickers(symbols: string[]): Promise<Record<string, Ticker>> {
  const out: Record<string, Ticker> = {};
  const alias: Record<string, string> = { XAUUSD: "XAUTUSDT" };
  const crypto = symbols.filter((s) => isCryptoPair(s) || s === "XAUUSD");
  const other = symbols.filter((s) => !crypto.includes(s));

  if (crypto.length) {
    try {
      const rows: any[] = await fetchJson(`${BINANCE_BASE}/api/v3/ticker/24hr`);
      const map = new Map(rows.filter((r) => r && r.symbol).map((r) => [r.symbol, r]));
      for (const s of crypto) {
        const r = map.get(alias[s] || s);
        if (r) {
          out[s] = {
            price: Number(r.lastPrice),
            changePct: Number(r.priceChangePercent),
            high: Number(r.highPrice),
            low: Number(r.lowPrice),
            volume: Number(r.volume),
          };
        }
      }
    } catch {
      /* per-symbol fallback below */
    }
  }

  await Promise.all(
    other.map(async (s) => {
      try {
        const r = await yahooChart(s, "1d", "10d");
        const q = r.indicators?.quote?.[0] || {};
        const closes: number[] = (q.close || []).filter((c: any) => c != null);
        if (closes.length >= 2) {
          const price = Number(closes[closes.length - 1]);
          const prev = Number(closes[closes.length - 2]);
          out[s] = {
            price,
            changePct: prev ? ((price - prev) / prev) * 100 : 0,
            high: Number(q.high?.[q.high.length - 1] ?? price),
            low: Number(q.low?.[q.low.length - 1] ?? price),
            volume: Number(q.volume?.[q.volume.length - 1] || 0),
          };
        }
      } catch {
        /* ignore single-symbol failures */
      }
    }),
  );
  return out;
}

export async function GET(req: Request) {
  try {
    const url = new URL(req.url);
    const seg = url.pathname.split("/").filter(Boolean);
    const route = seg[seg.length - 1] || "";
    const q = url.searchParams;

    if (route === "klines") {
      const symbol = q.get("symbol") || "BTCUSDT";
      const tf = q.get("interval") || "15m";
      return NextResponse.json(await getKlines(symbol, tf), {
        headers: { "Cache-Control": "no-store" },
      });
    }

    if (route === "yahoo") {
      const symbol = q.get("symbol") || "GC=F";
      const tf = q.get("interval") || "15m";
      const data = await getKlines(symbol, tf);
      return NextResponse.json(
        { symbol: data.symbol, source: data.source, exchange: data.exchange, currency: data.currency, candles: data.candles },
        { headers: { "Cache-Control": "no-store" } },
      );
    }

    if (route === "tickers") {
      const symbols = (q.get("symbols") || "BTCUSDT")
        .split(",")
        .map((s) => s.trim().toUpperCase())
        .filter(Boolean);
      return NextResponse.json(await getTickers(symbols), {
        headers: { "Cache-Control": "no-store" },
      });
    }

    return NextResponse.json({ error: "not found" }, { status: 404 });
  } catch (err: any) {
    return NextResponse.json({ error: String(err?.message || err) }, { status: 502 });
  }
}
