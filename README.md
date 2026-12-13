# JARVIS Capital — Institutional Equity & Derivatives Intelligence

An institutional equity and options research platform built on top of **JARVIS V5**, combining the analytical frameworks of **Warren Buffett**, **Charlie Munger**, and **Bill Ackman** with **Kev / Jev System One** calibrated decision probabilities and a **100% free-tier ($0/mo)** market data pipeline.

## Three Core Research Boards (Strictly Finalized Top 5 Each)

1. **Top 5 Best Value Stocks to Buy** (*Buffett × Munger × Ackman Value Council*)
   - Conservative 10-year two-stage Owner-Earnings DCF using live FRED 10Y Treasury yields for WACC.
   - Economic moat durability (ROE, operating & gross margins, conservative Debt/Equity).
   - Charlie Munger's *"Invert, Always Invert"* risk checklist and *"Too-Hard Pile"* gate (blocks incomplete evidence).
2. **Top 5 Stocks to Trade (3–6 Months)** (*Ackman Catalyst × Minervini × O'Neil × Weinstein*)
   - SEC EDGAR Form 4 open-market insider buying detection + News RSS catalyst materiality.
   - Mark Minervini Trend Template (`Price > SMA50 > SMA150 > SMA200`) + Volatility Contraction + O'Neil 63D Relative Strength.
   - Defined ATR/SMA50 Entry Zone, Stop Loss, 3–6M Target, and Reward-to-Risk Ratio.
3. **Top 5 Options (3–12 Months / 90–365 DTE)** (*Asymmetric Long Calls & LEAPS*)
   - Evaluates liquid 90–180 DTE swing calls and 180–365 DTE LEAPS only on underlyings that pass institutional quality gates.
   - Black-Scholes modeled Greeks ($\Delta$, $\Gamma$, $\Theta$/day, $\mathcal{V}$) and interactive Expiration + Mid-Horizon P&L payoff curves.
   - Transparent honesty boundary: current IV vs 63D Realized Volatility (`IV/RV`), never fabricating historical IV Rank or exchange-transmitted Greeks.

## Free-Tier Data Pipeline ($0.00 / month, Zero API Keys Required)

| Domain | Primary Free Source | Automatic Fallback |
| :--- | :--- | :--- |
| Daily Price History & Technicals | Yahoo Finance (`yfinance`) | Yahoo Direct Chart v8 → Nasdaq Public Chart API |
| Company Fundamentals | TradingView Public Scanner (1-call batch) | Yahoo Finance → FMP (if key configured) |
| SEC Filings & Insider Buys | SEC EDGAR Submissions & Form 4 XML | Direct CIK Filing Links (`10-K`, `10-Q`, `8-K`) |
| Macro Yields & VIX | FRED Public CSV (`DGS10`, `DGS2`, `DTB3`, `VIXCLS`) | Yahoo Finance (`^TNX`, `^IRX`, `^VIX`) |
| 3–12M Option Chains | Yahoo Finance Options | Nasdaq Option-Chain API (with BS IV solver) |
| Decision Calibration | Local Kev-Compatible System One Engine | Live `jaredpalmer/kev` server (`KEV_BASE_URL`) |

## Paid Data Upgrade Guide (Pre-Wired Adapter Slots)

| Provider | Monthly Cost | Affordability | Overall Value | Best For |
| :--- | :--- | :--- | :--- | :--- |
| **Financial Modeling Prep (FMP)** *(Recommended)* | $0 free (250/day) · **~$19–$29/mo Starter** | 9 / 10 | **10 / 10** | 30+ yrs statements, ROIC, Owner-Earnings DCF, analyst estimates (300 calls/min) |
| **Polygon.io / Massive** | $0 free (5/min) · **$29/mo Stocks** (Options separate) | 7 / 10 | 8 / 10 | Live & historical options chains, exchange Greeks, tick aggregates (siloed by asset class) |
| **Tradier Market API** | $0–$10/mo | 9 / 10 | 8 / 10 | Live ORATS options Greeks & chains |

Paste `FMP_API_KEY` or `POLYGON_API_KEY` directly in the **Data & Paid Upgrade** tab (saved locally to `backend/.env.local`, gitignored).

## Quick Start

```bash
# 1. Backend setup (Python 3.12)
cd backend
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python -m pytest -q

# 2. Frontend setup (Node 20+)
cd ../frontend
npm install
npm run build

# 3. Launch both backend (port 8000) and frontend (port 3000)
cd ..
chmod +x start.sh
./start.sh
```

Then open **http://localhost:3000**.

## Assimilated Open-Source Foundations

- Base engine: `JARVIS V5` (`jarvis_core` 10-framework scorecard & SQLite ledger)
- [`jaredpalmer/kev`](https://github.com/jaredpalmer/kev) — `/v1/systemone` calibrated decision schema (`noul`, `choice`, `score`)
- [`virattt/ai-hedge-fund`](https://github.com/virattt/ai-hedge-fund) — Warren Buffett, Charlie Munger, and Graham investor checklists
- [`ErTasselli/OpenTerminal`](https://github.com/ErTasselli/OpenTerminal) — Free zero-key multi-provider fallback architecture (Nasdaq, TradingView, FRED, SEC EDGAR)
- [`dgunning/edgartools`](https://github.com/dgunning/edgartools) — SEC EDGAR primary filing structure

> **Research Boundary**: JARVIS Capital is an institutional research and screening terminal. It does not place trades or provide personalized investment advice.
