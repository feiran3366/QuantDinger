# ETF Watchlist Support — Design Spec

**Date**: 2026-05-31
**Status**: Approved

## Summary

Add ETF (Exchange-Traded Fund) support to the Indicator IDE watchlist symbol picker. ETFs appear alongside A-share stocks in search results under the existing CNStock market tab, distinguished by a small "ETF" type tag. No new market type is introduced — ETFs are stored as `market=CNStock`.

## Scope

- **In**: CN ETF search (Tencent smartbox), type tags in AddSymbolModal & WatchlistPanel, normalize_cn_code fix for ETF prefixes, i18n keys
- **Out**: Open-end funds (no K-line data), HK/US ETFs, new `CNFund` market type, DB schema changes, separate ETF search tab

## Backend Changes

### 1. `_tencent_smartbox_search()` — accept ETF stype

File: `backend_api_python/app/routes/market.py` (lines 306-362)

Current filter for CNStock:
```python
if stype != 'GP-A':
    continue
```

Change to:
```python
if stype not in ('GP-A', 'ETF'):
    continue
```

Each result item includes a new `stype` field:
```python
results.append({
    'market': market,
    'symbol': code,
    'name': name,
    'stype': stype,  # NEW — 'GP-A' or 'ETF'
})
```

`_persist_search_result()` stores `stype` in the existing `exchange` column of `qd_market_symbols` (currently empty for CNStock entries).

### 2. `normalize_cn_code()` — fix ETF prefix mapping

File: `backend_api_python/app/data_sources/tencent.py` (lines 24-47)

Current logic maps all non-6-starting 6-digit codes to SZ, which incorrectly sends Shanghai ETF `510300` to `SZ510300`.

Fix:
```python
if s.isdigit() and len(s) == 6:
    # 6xxxxx: Shanghai A-share, 5xxxxx: Shanghai ETF → SH
    # 0xxxxx/3xxxxx: Shenzhen A-share, 1xxxxx: Shenzhen ETF → SZ
    if s.startswith(('6', '5')):
        return "SH" + s
    return "SZ" + s
```

This ensures `fetch_quote('sh510300')` and K-line data work correctly for Shanghai ETFs.

### 3. `_validate_watchlist_pair()` — no change needed

The regex `^\d{6}$` already matches ETF codes, and they are stored as `market=CNStock`, so existing validation passes correctly.

### 4. `resolve_symbol_name()` — no change needed

The CNStock resolution path uses `normalize_cn_code()` → `fetch_quote()` → yfinance. After the normalize fix above, ETFs will resolve names through Tencent quote (same as A-shares).

### 5. `_NAME_REQUIRED_MARKETS` — no change needed

ETFs are stored under `CNStock`, which is already in `_NAME_REQUIRED_MARKETS`, so existence checks apply correctly.

### 6. `VALID_MARKETS` — no change needed

No new market type. ETFs use `CNStock`.

## Frontend Changes

### 1. AddSymbolModal.vue — type tags in results

File: `AxiQuant-Vue3/src/views/indicator-ide/components/AddSymbolModal.vue`

- `SymbolItem` interface gains optional `stype?: string` field
- Each result row renders a type badge before `.symbol-code`:
  - `stype === 'ETF'` → gold/green badge labeled "ETF"
  - Otherwise → "A" badge (matches existing market tag style)
- Badge style: compact (4px padding, 10px font-size, rounded)
- `handleSelect()` unchanged — `{ symbol, market: 'CNStock', name }`

### 2. WatchlistPanel.vue — ETF tag inference

File: `AxiQuant-Vue3/src/views/indicator-ide/components/WatchlistPanel.vue`

- `marketLabel()` extended: for `market='CNStock'` items, infer ETF from symbol pattern:
  - 6-digit code starting with `'5'` (Shanghai ETF) or `'1'` (Shenzhen ETF) → label `'ETF'`
  - Otherwise → label `'A'` (existing)
- Add `.wl-mkt-ETF` CSS class with distinct color (`#10b981` green)
- No `stype` field in `WatchlistItem` — inferred at display time from code pattern

### 3. useWatchlist.ts — marketLabel ETF detection

File: `AxiQuant-Vue3/src/views/indicator-ide/composables/useWatchlist.ts`

- `marketLabel()` gains same ETF inference logic as WatchlistPanel

## i18n Changes

### zh-CN.ts

Add key under `indicatorIde`:
```typescript
marketETF: '基金',
```

Existing `marketAStock: 'A 股'` unchanged.

### en-US.ts (and other locales)

```typescript
marketETF: 'ETF',
```

## Data Flow

1. User types keyword in AddSymbolModal (CNStock tab)
2. Backend `/api/market/symbols/search?market=CNStock&keyword=xxx` returns results with `stype` field
3. Frontend renders each result with type badge (A / ETF)
4. User clicks ETF result → `addToWatchlist({ symbol: '510300', market: 'CNStock', name: '沪深300ETF' })`
5. Backend validates (6-digit CNStock → passes), resolves name via Tencent, persists to `qd_watchlist`
6. WatchlistPanel displays item with inferred "ETF" tag
7. KlineChart fetches K-line via `sh510300` — Tencent fqkline returns ETF OHLCV data

## ETF Code Patterns

| Prefix | Market | Example | Tencent Code |
|--------|--------|---------|--------------|
| 5xxxxx | Shanghai ETF | 510300 | sh510300 |
| 1xxxxx | Shenzhen ETF | 159915 | sz159915 |

Note: `1xxxxx` also overlaps with old Shenzhen A-share codes (pre-2000), but those are delisted — no practical conflict.

## Testing

- Backend: test `_tencent_smartbox_search` returns ETFs with `stype='ETF'`
- Backend: test `normalize_cn_code('510300')` returns `'SH510300'`
- Backend: test `normalize_cn_code('159915')` returns `'SZ159915'`
- Backend: test `add_watchlist` for ETF symbol passes validation and resolves name
- Frontend: verify type badge renders correctly for GP-A vs ETF results
- Frontend: verify WatchlistPanel shows "ETF" tag for 5/1-prefix CNStock symbols
- Integration: search "300" → returns both 300750 (A-share) and 510300 (ETF) with correct type tags