---
name: us-stock-analysis
category: analysis
description: US stock analysis framework covering major indices, sector rotation, earnings cycles, Fed policy impact, and comparison with China A-share market dynamics.
---

# US Stock Analysis

## Purpose

Provide a structured analysis framework for US-listed stocks. Covers major indices, sector rotation, earnings cycle dynamics, Federal Reserve policy impact, and cross-market comparison with China A-share markets.

## Major Indices and Market Structure

| Index | Ticker | Description |
|-------|--------|-------------|
| S&P 500 | ^GSPC / SPY | US benchmark, ~500 large-cap stocks |
| NASDAQ Composite | ^IXIC / QQQ | Tech-heavy, ~3000+ stocks |
| Dow Jones | ^DJI / DIA | 30 blue-chip industrial stocks |
| Russell 2000 | ^RUT | Small-cap benchmark |
| VIX | ^VIX | Volatility index (fear gauge) |

### Market Characteristics

- Trading hours: 9:30-16:00 ET (23.5-30.5 Beijing time)
- Currency: USD
- Settlement: T+1 for stocks, T+2 for options
- No price limits (unlike A-share 10% daily limit)

### Sector ETFs

| Sector | ETF Ticker | Key Holdings |
|--------|-----------|--------------|
| Technology | XLK | AAPL, MSFT, NVDA, GOOGL, META |
| Financials | XLF | JPM, BAC, GS, MS, V |
| Healthcare | XLV | JNJ, UNH, PFE, ABT, LLY |
| Consumer Discretionary | XLY | AMZN, TSLA, HD, NKE, MCD |
| Consumer Staples | XLP | PG, KO, PEP, COST, CL |
| Energy | XLE | XOM, CVX, SLB, COP, EOG |
| Industrials | XLI | CAT, HON, GE, MMM, BA |
| Utilities | XLU | NEE, DUK, SO, AEP, XEL |
| Real Estate | XLRE | AMT, PLD, O, WELL, EQIX |

## Fed Policy Impact Framework

### Rate Decision Chain

```
FOMC meeting → Rate decision → Market reaction

Key reaction patterns:
- Rate hike: equity selloff, bond rally, USD strength, yield curve steepening
- Rate cut: equity rally, bond selloff, USD weakness, yield curve flattening
- Hold: market continues existing trend direction
```

### Policy Transmission to Equities

| Fed Action | Equity Impact | Sector Impact | Duration |
|------|------|------|------|
| Rate hike | Negative (short-term) | Financials benefit, Industrials hurt | 1-3 months |
| Rate cut | Positive (short-term) | Growth stocks benefit, Utilities stable | 1-3 months |
| QT continuation | Mixed | Tech resilient, Financials pressured | 6-12 months |

### Fed Rate vs Equity Valuation

| Rate Level | S&P 500 PE | Growth Stock PE | Dividend Yield |
|------|------|------|------|
| 0-2% | 22-25x | 35-45x | 1.5-2.0% |
| 2-4% | 18-22x | 25-35x | 2.0-3.0% |
| 4-6% | 15-18x | 20-25x | 3.0-4.0% |
| >6% | 12-15x | 15-20x | >4.0% |

## Earnings Cycle Framework

### Quarterly Earnings Flow

```
Q1 (Jan-Apr): Banks report first, Consumer discretionary follows
Q2 (Apr-Jul): Tech reports mid-quarter, Industrials report Q2
Q3 (Jul-Oct): Healthcare reports, Consumer staples report
Q4 (Oct-Jan): Holiday season, all sectors report annual guidance
```

### Earnings Reaction Patterns

| Earnings Type | Typical Reaction | Duration |
|------|------|------|
| Beat (>5%) | +2-5% immediate, +5-10% drift | 20-40 days |
| Meet (±5%) | ±1% neutral | 5-10 days |
| Miss (<-5%) | -3-8% immediate, mean reversion in 20 days | 20-40 days |

### SUE Signal Integration

```python
SUE = (actual_EPS - consensus_EPS) / std(historical_surprises)
# SUE > 2: strong buy signal
# SUE 0-2: neutral
# SUE < -2: strong sell signal
```

## Sector Rotation Framework

### Economic Cycle → Sector Performance

| Cycle Stage | Leading Sector | Lagging Sector | Rotation Signal |
|------|------|------|------|
| Early recovery | Technology, Consumer discretionary | Utilities, Staples | Buy growth, sell defensive |
| Mid-cycle | Financials, Industrials | Technology (maturing) | Buy cyclicals, trim growth |
| Late cycle | Energy, Utilities | Consumer discretionary | Buy defensive, sell cyclicals |
| Recession | Staples, Healthcare | Financials, Industrials | Maximum defensive positioning |

### Sector Rotation Signals

| Signal | Action | Timing |
|------|------|------|
| PMI > 50 rising | Increase cyclicals | Early cycle |
| Yield curve steepening | Increase financials | Mid cycle |
| VIX > 25 | Increase defensive | Late cycle / crisis |
| Consumer confidence rising | Increase discretionary | Recovery phase |

## Cross-Market Comparison (US vs China A-Share)

### Valuation Comparison

| Metric | US Market | China A-Share | Implication |
|------|-----------|--------------|-------------|
| Average PE | 18-22x | 20-25x | US slightly cheaper on earnings basis |
| Growth rate | 5-8% revenue | 10-15% revenue | China higher growth premium |
| Dividend yield | 1.5-2.5% | 1-2% | US higher income yield |
| Market cap concentration | Top 10 = 25% | Top 10 = 15% | US more concentrated |

### Correlation Patterns

| Scenario | US-China Correlation | Key Driver |
|------|------|------|
| Fed easing + China stimulus | Positive (both rally) | Global liquidity expansion |
| Fed tightening + China tightening | Negative (both sell) | Global liquidity contraction |
| Fed easing + China tightening | Mixed (US up, China down) | Policy divergence |
| Tech sector | High positive | Global tech cycle alignment |

### Investment Implications

- **When US-China correlation is positive**: Consider dual-market strategies (both US and A-share exposure)
- **When correlation is negative**: Focus on the stronger market (US during global easing, A-share during China stimulus)
- **When correlation is mixed**: Select sector-specific exposure based on local policy direction

## Analysis Output Template

```markdown
## US Stock Analysis: [Company Name] ([Ticker])

### Market Context
- S&P 500 trend: [bullish/bearish/neutral]
- VIX level: [<15 calm / 15-25 moderate / >25 stressed]
- Fed stance: [easing/neutral/tightening]

### Valuation Assessment
| Metric | Value | Sector Median | Assessment |
|------|------|---------------|------------|
| PE(TTM) | Xx | Yx | [under/fair/over] |
| PEG | Xx | Yx | [growth discount/premium] |
| Dividend yield | X% | Y% | [income assessment] |
| ROE | X% | Y% | [profitability assessment] |

### Earnings Outlook
- Next earnings: [date]
- Consensus EPS: $X
- SUE signal: [strong buy / neutral / strong sell]

### Investment Decision
- **Recommendation**: [Buy / Hold / Sell]
- **Target allocation**: [percentage]
- **Key catalysts**: [upcoming events to monitor]

### Cross-Market Comparison
- China A-share counterpart: [name/code]
- Relative valuation: [HK/A-share cheaper or more expensive]
- Correlation outlook: [aligned/diverging]
```

## Notes

1. US market has no daily price limit mechanism, creating different momentum dynamics
2. USD is the global anchor currency, Fed policy affects all markets
3. US earnings season creates global sector rotation signals
4. US-China correlation varies by sector (tech highly correlated, financials less)
5. This framework is for research reference only, not investment advice