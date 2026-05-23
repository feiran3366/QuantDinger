---
name: mootdx-data
category: data-source
description: Mootdx (通达信) — free A-share data via Tongdaxin HQ protocol. No API key. Default source for China A-shares OHLCV, real-time quotes, finance, and xdxr data. Fallback is akshare.
---

## Overview

Mootdx is a free, open-source Python library that connects to Tongdaxin (通达信) HQ servers via their native protocol. No registration, no API key, no rate limits. It is the **default data source** for all China A-share backtests in Axi Quant.

- GitHub: https://github.com/mootdx/mootdx
- Install: `pip install mootdx`
- Version: 0.9.11+

## Quick Start

```python
from mootdx.quotes import Quotes

client = Quotes.factory(market="std")

# Daily bars (frequency=9)
df = client.bars(symbol="000001", frequency=9, start=0, offset=800)

# Real-time quotes (multiple symbols)
df = client.quotes(symbol=["000001", "600519"])

# Finance info (basic fundamentals)
df = client.finance(symbol="000001")

# Ex-dividend / rights info
df = client.xdxr(symbol="000001")
```

## API Reference

### bars — K线数据

```python
client.bars(symbol="000001", frequency=9, start=0, offset=800)
```

| Param | Type | Description |
|-------|------|-------------|
| symbol | str | 6-digit code, no suffix (e.g. `"000001"`) |
| frequency | int | Bar frequency code (see table below) |
| start | int | Start position (0 = most recent) |
| offset | int | Number of bars to fetch (max 800) |

**Frequency codes:**

| Code | Interval |
|------|----------|
| 0 | 5 min |
| 1 | 15 min |
| 2 | 30 min |
| 3 | 1 hour |
| 7 | 1 min |
| 8 | 1 min (tdx format) |
| 9 | Daily (tdx format) — **default** |
| 5 | Weekly |
| 6 | Monthly |

**Output columns:** `open, close, high, low, vol, amount, year, month, day, hour, minute, datetime, volume`

### quotes — 实时行情

```python
client.quotes(symbol=["000001", "600519"])
```

Returns real-time tick data with bid/ask 5 levels. Key columns: `code, price, last_close, open, high, low, vol, amount, bid1-5, ask1-5, bid_vol1-5, ask_vol1-5`.

### index_bars — 指数K线

```python
client.index_bars(symbol="999999", frequency=9, start=0, offset=800)
```

Same interface as `bars()` but for index data. Common index symbols:
- `999999` — 上证指数
- `399001` — 深证成指
- `399006` — 创业板指
- `399005` — 中小板指

### finance — 财务数据

```python
client.finance(symbol="000001")
```

Returns basic financial info: `liutongguben` (流通股本), `zongguben` (总股本), `zongzichan` (总资产), `liudongzichan` (流动资产), `gudingzichan` (固定资产), `gudongrenshu` (股东人数), `meigujingzichan` (每股净资产), etc.

### xdxr — 除权除息

```python
client.xdxr(symbol="000001")
```

Returns ex-dividend and rights issue history: `fenhong` (分红), `songzhuangu` (送转股), `peigu` (配股), `peigujia` (配股价).

### stocks — 股票列表

```python
client.stocks(market=0)  # 0=SZ, 1=SH
```

Returns all listed codes with `code, name, pre_close`.

### minute — 分时数据

```python
client.minute(symbol="000001")
```

Returns today's minute-level tick data.

### transaction — 分笔成交

```python
client.transaction(symbol="000001", start=0, offset=10)
```

Returns tick-by-tick transaction records.

## Symbol Format

- A-shares: pure 6-digit code, **no suffix** (e.g. `"000001"`, not `"000001.SZ"`)
- Market detection: codes starting with `6` are SH (market=1), others are SZ (market=0)

## Column Names

`bars()` output uses English column names directly:

| Column | Description |
|--------|-------------|
| open | Open price |
| close | Close price |
| high | High price |
| low | Low price |
| vol | Volume (shares) |
| amount | Turnover (CNY) |
| volume | Volume (alias) |
| datetime | Bar timestamp |

## Pagination

The server returns at most 800 bars per call. To fetch longer history, paginate:

```python
frames = []
for page in range(12):  # 12 pages × 800 = ~9600 bars (~38 years daily)
    df = client.bars(symbol="000001", frequency=9, start=page * 800, offset=800)
    if df is None or df.empty:
        break
    frames.append(df)
    if len(df) < 800:
        break

full = pd.concat(frames, ignore_index=True)
```

## Limitations

- **OHLCV only**: mootdx does not provide PE/PB/ROE daily valuation fields. For fundamental fields, fall back to akshare.
- **No adjusted prices**: raw prices only. The backtest engine handles adjustment via `xdxr` data if needed.
- **China network**: connects to Tongdaxin servers in mainland China. Works best from China network; may be slow or unreliable from overseas.
- **No historical fundamental data**: `finance()` returns only the latest snapshot, not time-series.

## When to Use

- **Default** for all A-share OHLCV backtests (daily and intraday)
- Real-time quotes during market hours
- Stock list enumeration
- Ex-dividend/rights data for adjustment

## When NOT to Use (use akshare instead)

- PE/PB/ROE daily valuation fields → akshare `stock_zh_a_hist()` or `daily_basic`
- Financial statements (income, balance sheet) → akshare
- Macro data, fund NAV, bond data → akshare
- US/HK markets → yfinance