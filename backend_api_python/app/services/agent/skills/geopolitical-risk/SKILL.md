---
name: geopolitical-risk
description: "Geopolitical risk analysis: quantify crisis signals, identify precursors, and build event-driven strategies for war, sanctions, and supply disruption scenarios."
category: analysis
---

# Geopolitical Risk Analysis

## Overview

Quantify geopolitical risk signals, identify crisis precursors, and build event-driven strategies that convert narratives such as "war / conflict / sanctions / supply disruption" into actionable multi-asset allocation decisions.

---

## Core Analytical Framework

### 1. Risk Layering Model

```
Layer 1: Structural risk (long-lasting, slow-moving)
  └── Great-power rivalry, alliance structures, nuclear deterrence balance

Layer 2: Situational risk (cyclical escalation, monthly / quarterly scale)
  └── Military exercises, election cycles, sanctions escalation, diplomatic friction

Layer 3: Event risk (sudden shocks, daily / hourly scale)
  └── Military action, assassination, sanctions announcements, nuclear tests
```

### 2. Five Dimensions of Risk Assessment

| Dimension | Description | Quantitative Proxy |
|------|------|-------------|
| **Intensity** | Severity of conflict / sanctions | GPR Index percentile |
| **Persistence** | Expected duration of the crisis | Futures curve contango / backwardation |
| **Transmission** | Spillover into supply chains / finance | CDS spread widening, VIX jump magnitude |
| **Predictability** | Whether the event is already priced in | Option implied volatility skew |
| **Reversibility** | Whether the situation can be resolved through negotiation | Speed of reversal in news sentiment |

---

## Monitoring the Six Major Global Geopolitical Hotspots

### 1. Strait of Hormuz — Oil Transport Chokepoint

**Strategic significance**
- Roughly 20% of global oil supply (about 17 million barrels/day) and 20% of LNG passes through it
- Iran has the ability to disrupt the strait through mines, naval assets, and shore-based missiles
- It is the only export route for Gulf states such as Saudi Arabia, the UAE, Kuwait, and Iraq

**Risk triggers**
- Escalation in U.S.-Iran tensions, such as failed nuclear talks or tighter sanctions
- Tankers being seized or attacked
- Iranian blockade drills during military exercises

**Key monitoring indicators**
```python
# Proxy indicators
- Brent-WTI spread widening (signal of regional supply stress)
- Persian Gulf tanker insurance rates (Lloyd's H&M quotes)
- UAE dirham NDF (depreciates under stress)
- Israeli shekel volatility
- Relative strength of VanEck Oil Services ETF (OIH) vs XLE
```

**Asset impact direction**
- Bullish: crude oil, LNG, shipping stocks (BDRY/FRO), defense stocks (LMT/RTX)
- Bearish: airlines (DAL/UAL), petrochemical refiners, emerging-market importers such as INR and KRW

---

### 2. Taiwan Strait — Core of the Semiconductor Supply Chain

**Strategic significance**
- TSMC accounts for roughly 90% of global advanced-node capacity below 5nm
- Taiwan produces about 65% of the world's semiconductors
- It sits on the main southbound route linking Northeast Asia and Southeast Asia

**Risk triggers**
- Larger-scale Chinese military exercises, especially blockade drills
- U.S. arms sales to Taiwan or high-level official visits
- Major policy changes in cross-strait relations

**Key monitoring indicators**
```python
# Proxy indicators
- Abnormal weakness in the Philadelphia Semiconductor Index (SOX)
- TSM ADR (TSM) premium / discount in the U.S. market
- Taiwan CDS spreads
- TWD NDF depreciation under stress
- KOSPI, given Korea's semiconductor linkage
- U.S.-listed Chinese ADRs / Hong Kong Hang Seng Tech Index
```

**Asset impact direction**
- Bullish: Intel / GlobalFoundries as substitute capacity providers, defense stocks, JPY as a haven
- Bearish: Apple / NVIDIA / AMD / Qualcomm as TSMC clients, TSM ADR, Samsung Electronics

---

### 3. Red Sea / Suez Canal — Europe-Asia Trade Artery

**Strategic significance**
- The Suez Canal carries about 12% of global trade volume and 30% of container shipping
- The alternative route around the Cape of Good Hope adds 10-14 days and raises cost by 15-25%
- Houthi forces in Yemen threaten the Bab el-Mandeb chokepoint

**Risk triggers**
- Intensified attacks on merchant vessels by Houthi forces
- Israel-Gaza escalation spilling across the region
- Political instability in Eritrea or Somalia

**Key monitoring indicators**
```python
# Proxy indicators
- Daily changes in the Baltic Dry Index (BDI)
- SCFI Shanghai Containerized Freight Index
- Share prices of Maersk and other container shipping companies
- Share of AIS-tracked vessels rerouting via the Cape of Good Hope (>30% is high alert)
- European TTF natural gas prices, given Red Sea LNG exposure
```

---

### 4. Russia-Ukraine Conflict — Energy and Food Security

**Strategic significance**
- Russia is the world's largest natural gas exporter and second-largest crude exporter
- Ukraine is a major global grain exporter (wheat / corn / sunflower oil)
- The war has already driven a permanent restructuring of Europe's energy mix

**Ongoing risk points**
- Escalation in nuclear rhetoric, a major tail-risk driver
- Sanctions expanding to third parties, forcing countries like China and India to choose sides
- Continued attacks on Ukrainian infrastructure such as the power grid and ports

**Key monitoring indicators**
```python
# Proxy indicators
- European TTF natural gas futures
- Ukrainian sovereign CDS spreads
- RUB/USD exchange rate under sanctions pressure
- Chicago wheat futures (ZW)
- European power prices, e.g. Germany EEX Baseload
```

**Sanctions transmission-chain analysis**
```
Sanctions announcement
  ├── Financial sanctions → SWIFT cutoff → cross-border settlement disruption → emerging-market debt crisis
  ├── Energy sanctions → European gas spike → industrial energy costs → eurozone recession
  ├── Export controls → Russia semiconductor / military shortages → weaker war sustainability
  └── Grain blockade → Middle East / Africa food stress → political instability → migration pressure
```

---

### 5. South China Sea — Shipping Lanes and Rare-Earth Competition

**Strategic significance**
- Around one-third of global trade value, roughly USD 3.4 trillion annually, passes through the South China Sea
- China controls about 60% of global rare-earth supply, even more in refining
- Territorial frictions between China and the Philippines / Vietnam persist

**Risk triggers**
- China declaring an Air Defense Identification Zone (ADIZ)
- Clashes around flashpoints such as Sabina Shoal or Scarborough Shoal
- Rare-earth export bans or quota cuts as a technology retaliation tool against the U.S.

**Asset impact direction**
- Bullish: rare-earth miners such as MP Materials and Australia's Lynas, Japanese trading houses with inventories
- Bearish: EV / permanent-magnet motor supply chains, Chinese ADRs

---

### 6. Korean Peninsula — Regional Security Shock Source

**Strategic significance**
- North Korea possesses nuclear weapons and ICBMs, making it a non-trivial tail risk
- Strategic cooperation among China, Russia, and North Korea has deepened
- South Korea is a major global exporter of semiconductors, shipbuilding, and autos

**Key monitoring indicators**
```python
# Proxy indicators
- KRW/USD volatility spike
- KOSPI decline
- South Korean CDS spreads
- JPY safe-haven inflows (JPY/USD strength)
- ADR prices of Samsung / SK Hynix
```

---

## Quantitative Framework for Geopolitical Risk

### GPR Index (Caldara & Iacoviello)

**Definition and source**
- Built by Fed economists Dario Caldara and Matteo Iacoviello
- Computed from war / terror / military-related word frequency in major newspapers globally
- Monthly data back to 1900, covering global and country-specific series
- Official data: https://www.matteoiacoviello.com/gpr.htm

**Python example**
```python
import pandas as pd

def load_gpr_index():
    """Load the official GPR Index data."""
    url = "https://www.matteoiacoviello.com/gpr_files/data_gpr_export.xls"
    df = pd.read_excel(url, index_col=0, parse_dates=True)
    return df

def gpr_signal(df, window=12, threshold=1.5):
    """Generate abnormal GPR signals."""
    gpr = df["GPR"]
    rolling_mean = gpr.rolling(window).mean()
    rolling_std = gpr.rolling(window).std()
    z_score = (gpr - rolling_mean) / rolling_std
    return z_score > threshold
```

### Calculating War Risk Premiums

```python
def oil_war_premium(spot_price, mean_5y_price, supply_disruption_prob,
                    disruption_magnitude_pct):
    """Estimate the war-risk premium embedded in crude oil."""
    expected_disruption_premium = (
        mean_5y_price * disruption_magnitude_pct * supply_disruption_prob
    )
    observed_premium = spot_price - mean_5y_price
    return max(0, min(observed_premium, expected_disruption_premium))

def gold_geopolitical_premium(gold_price, real_yield_10y, usd_index):
    """Decompose the geopolitical premium component in gold prices."""
    # Gold fundamentals: real rates (negative) + USD (negative)
    fundamental_value = 2000 - 800 * real_yield_10y - 15 * (usd_index - 100)
    return gold_price - fundamental_value
```

### Supply-Chain Disruption Probability Assessment

```python
def update_disruption_probability(prior_prob, new_event_severity, base_rate=0.05):
    """Update supply-chain disruption probability using Bayesian update."""
    likelihood_ratio = 1 + 9 * new_event_severity  # 1x ~ 10x
    posterior = (prior_prob * likelihood_ratio) / (
        prior_prob * likelihood_ratio + (1 - prior_prob)
    )
    return posterior
```

---

## Asset-Class Impact Mapping

### Energy

| Asset | Hormuz | Russia-Ukraine | Red Sea | Notes |
|------|---------|------|------|------|
| Brent crude | +++ shock | ++ persistent | + mild | Primary geopolitical-risk asset |
| WTI crude | ++ shock | ++ persistent | + mild | Widens against Brent |
| Europe TTF gas | ++ | +++ | + | Cost of replacing Russian gas |
| LNG futures | +++ | ++ | ++ | Red Sea disruption matters for Asian LNG |

### Precious Metals (Safe Haven Function)

Gold (GLD/GC): geopolitical shock → immediate rally, but persistence depends on real-rate direction.

**Empirical patterns (2001-2024)**
- A 1-standard-deviation rise in GPR implies about +1.2% expected gold return over a 1-month window
- On day one of major shocks, gold rose roughly 3-8%
- Within 60 days, around 50-70% of the geopolitical premium mean-reverts

### Agriculture

| Asset | Russia-Ukraine Conflict | South China Sea Blockade | Driver |
|------|---------|---------|---------|
| Wheat (ZW) | +++ | + | Russia + Ukraine account for about 30% of exports |
| Corn (ZC) | ++ | + | Ukraine is a major exporter |
| Soybeans (ZS) | + | + | China import demand |

### Semiconductors / Technology

```
Estimated impact under a Taiwan Strait crisis:
- Mild military tension (drills): SOX -5% to -10%
- Blockade drill (1 month): SOX -15% to -25%
- Actual military conflict: SOX -40% to -60% (no true historical analogue)
```

### FX (Safe-Haven Currencies)

```
Capital flows during crises:
Risk currencies (AUD/NZD/MXN/KRW/BRL) → outflows
Safe-haven currencies (JPY/CHF/USD) ← inflows
```

---

## Event-Driven Strategy Framework

### Phase 1: Positioning Before the Crisis (Early-Warning Signal Detection)

```python
SIGNAL_LEVELS = {
    "GREEN": {
        "desc": "Normal geopolitical risk level",
        "gpr_percentile": (0, 50),
        "action": "Standard allocation, no special hedge required"
    },
    "YELLOW": {
        "desc": "Risk rising, watch for escalation",
        "gpr_percentile": (50, 75),
        "action": "Small long-gold position, reduce high-risk asset exposure by 10%"
    },
    "ORANGE": {
        "desc": "High-risk state, potential shock approaching",
        "gpr_percentile": (75, 90),
        "action": "Add safe-haven assets, buy OTM protective options, bullish on oil"
    },
    "RED": {
        "desc": "Extreme risk, crisis may break out",
        "gpr_percentile": (90, 100),
        "action": "Maximize defensive positioning, hold cash / gold / Treasuries"
    }
}
```

**Early-warning checklist**
```
Diplomatic:
  [ ] Embassy closures / downgrades
  [ ] Diplomat expulsions
  [ ] UN emergency meeting called

Military:
  [ ] Large-scale exercises (>50,000 personnel)
  [ ] Carrier strike group forward deployment
  [ ] Higher readiness announcements

Financial:
  [ ] Target-country CDS spread breaks historical highs
  [ ] Exchange rate devaluation >3% in one week
  [ ] Accelerating capital flight
```

---

### Phase 2: Crisis Allocation Matrix

```
Crisis type        | Gold | Oil | Defense | JPY | Treasuries | EM
Energy conflict    | ++   | +++ | ++      | +   | +          | ---
Nuclear escalation | +++  | +   | +       | +++ | +++        | ---
Sanctions / trade  | +    | +   | +       | +   | +          | --
Food crisis        | +    | 0   | 0       | 0   | +          | -- (importers)
Sea blockade       | +    | ++  | +       | +   | +          | -
```

---

### Phase 3: Mean Reversion After the Crisis

**Recovery time of historical events**

| Event | S&P 500 Max Drawdown | Days to Recover | Max Oil Rally | Max Gold Rally |
|------|----------------|--------------|-------------|-------------|
| 9/11 attacks (2001) | -11.6% | 31 days | -35% | +5% |
| Iraq War (2003) | -3% | <30 days | +40% | +15% |
| Full invasion of Ukraine (2022) | -3% briefly | <20 days | +40% | +5% |

**Core patterns**
```
1. The initial equity shock from geopolitical events usually recovers within 30 days unless recession hits simultaneously
2. Energy / commodities effects last longer because supply-side changes are structural
3. Go long the most damaged assets once the crisis de-escalates and mean reversion starts
```

**Mean-reversion signals**
```python
REVERSION_SIGNALS = [
    "Ceasefire agreement signed / negotiations announced",
    "Energy / grain exports resume, confirmed by shipping data",
    "Target-country CDS spreads retrace >20% from the peak",
    "GPR Index falls >30% from the peak",
    "VIX drops below 20 after peaking",
]
```

---

## Data Sources

### 1. GPR Index (Most Important Quantitative Dataset)

```python
GPR_DATA_URL = "https://www.matteoiacoviello.com/gpr_files/data_gpr_export.xls"
# High-frequency daily GPR: https://www.policyuncertainty.com/gpr_daily.html
```

### 2. GDELT Global Event Database (Free)

GDELT 2.0 provides global news-event data updated every 15 minutes with CAMEO event codes for military / diplomatic / conflict classification.

### 3. ACLED Armed Conflict Location & Event Data

https://acleddata.com/ — Covers 100+ countries, free for approved academic access.

### 4. Other Practical Data Sources

- Oil tanker tracking: MarineTraffic API / VesselFinder
- UN voting records: UN Data API (free)
- Arms transfers: SIPRI Arms Transfers Database (free)
- Nuclear risk: Bulletin of the Atomic Scientists Doomsday Clock
- Commodity futures: akshare futures data / yfinance commodity data

---

## References

```
Academic papers:
- Caldara & Iacoviello (2022), "Measuring Geopolitical Risk", AER
- Apergis et al. (2021), "Geopolitical Risks and Asset Prices"

Data resources:
- GPR Index: https://www.matteoiacoviello.com/gpr.htm
- GDELT: https://www.gdeltproject.org/
- ACLED: https://acleddata.com/
- SIPRI: https://www.sipri.org/databases
```