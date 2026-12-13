import yfinance as yf
import pandas as pd


TICKERS = [
    "NVDA",
    "MU",
    "SNDK",
    "AMD",
    "AVGO",
    "MSFT",
    "AMZN",
    "META",
    "GOOGL",
    "PLTR",
    "TSLA",
    "AAPL",
]


def get_financials(ticker):

    stock = yf.Ticker(ticker)

    info = stock.info

    revenue_growth = info.get(
        "revenueGrowth"
    )

    earnings_growth = info.get(
        "earningsGrowth"
    )

    profit_margin = info.get(
        "profitMargins"
    )

    debt_to_equity = info.get(
        "debtToEquity"
    )

    forward_pe = info.get(
        "forwardPE"
    )

    market_cap = info.get(
        "marketCap"
    )

    return {
        "Revenue Growth": revenue_growth,
        "Earnings Growth": earnings_growth,
        "Profit Margin": profit_margin,
        "Debt/Equity": debt_to_equity,
        "Forward PE": forward_pe,
        "Market Cap": market_cap,
    }


def calculate_score(data):

    score = 0

    reasons = []

    revenue_growth = data[
        "Revenue Growth"
    ]

    earnings_growth = data[
        "Earnings Growth"
    ]

    profit_margin = data[
        "Profit Margin"
    ]

    debt = data[
        "Debt/Equity"
    ]

    pe = data[
        "Forward PE"
    ]

    # Revenue growth

    if revenue_growth is not None:

        if revenue_growth > 0.25:

            score += 20

            reasons.append(
                "Strong revenue growth"
            )

        elif revenue_growth > 0.10:

            score += 10

            reasons.append(
                "Positive revenue growth"
            )

    # Earnings growth

    if earnings_growth is not None:

        if earnings_growth > 0.25:

            score += 20

            reasons.append(
                "Strong earnings growth"
            )

        elif earnings_growth > 0.10:

            score += 10

            reasons.append(
                "Positive earnings growth"
            )

    # Profitability

    if profit_margin is not None:

        if profit_margin > 0.20:

            score += 15

            reasons.append(
                "High profit margin"
            )

        elif profit_margin > 0.10:

            score += 8

            reasons.append(
                "Positive profitability"
            )

    # Debt

    if debt is not None:

        if debt < 50:

            score += 15

            reasons.append(
                "Low debt"
            )

        elif debt < 100:

            score += 8

            reasons.append(
                "Moderate debt"
            )

    # Valuation

    if pe is not None:

        if 10 < pe < 30:

            score += 15

            reasons.append(
                "Reasonable valuation"
            )

        elif pe < 40:

            score += 8

            reasons.append(
                "Moderate valuation"
            )

    # Growth premium

    if (
        revenue_growth is not None
        and earnings_growth is not None
    ):

        if (
            revenue_growth > 0.20
            and earnings_growth > 0.20
        ):

            score += 15

            reasons.append(
                "High-growth company"
            )

    return min(score, 100), reasons


def analyze_stock(ticker):

    print(
        f"Analyzing {ticker}..."
    )

    try:

        data = get_financials(
            ticker
        )

        score, reasons = (
            calculate_score(data)
        )

        return {
            "Ticker": ticker,
            "Score": score,
            "Revenue Growth": data[
                "Revenue Growth"
            ],
            "Earnings Growth": data[
                "Earnings Growth"
            ],
            "Profit Margin": data[
                "Profit Margin"
            ],
            "Debt/Equity": data[
                "Debt/Equity"
            ],
            "Forward PE": data[
                "Forward PE"
            ],
            "Reasons": ", ".join(
                reasons
            )
        }

    except Exception as error:

        print(
            f"Error analyzing {ticker}:"
            f" {error}"
        )

        return None


def main():

    print()

    print("=" * 100)

    print(
        "              J A R V I S"
    )

    print(
        "             INVESTING AGENT"
    )

    print("=" * 100)

    print()

    results = []

    for ticker in TICKERS:

        result = analyze_stock(
            ticker
        )

        if result:

            results.append(result)

    if not results:

        print(
            "No results available."
        )

        return

    df = pd.DataFrame(results)

    df = df.sort_values(
        by="Score",
        ascending=False
    )

    print()

    print("=" * 100)

    print(
        "             INVESTMENT RANKING"
    )

    print("=" * 100)

    print()

    for _, row in df.iterrows():

        print(
            f"{row['Ticker']:6} "
            f"| Score: "
            f"{row['Score']:3}/100"
        )

        print(
            f"       Revenue Growth: "
            f"{row['Revenue Growth']}"
        )

        print(
            f"       Earnings Growth: "
            f"{row['Earnings Growth']}"
        )

        print(
            f"       Profit Margin: "
            f"{row['Profit Margin']}"
        )

        print(
            f"       Debt/Equity: "
            f"{row['Debt/Equity']}"
        )

        print(
            f"       Forward PE: "
            f"{row['Forward PE']}"
        )

        print(
            f"       Reasons: "
            f"{row['Reasons']}"
        )

        print()

    print("=" * 100)

    print(
        "MODE: RESEARCH / PAPER ONLY"
    )

    print(
        "NO REAL TRADES EXECUTED"
    )

    print("=" * 100)


if __name__ == "__main__":

    main()