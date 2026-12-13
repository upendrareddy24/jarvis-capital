import yfinance as yf
import pandas as pd


# ============================================================
# JARVIS UNIFIED OPPORTUNITY ENGINE
# ============================================================

TICKERS = [
    "NVDA",
    "AMD",
    "MU",
    "SNDK",
    "AVGO",
    "MRVL",
    "VRT",
    "GEV",
    "ETN",
    "PWR",
    "CCJ",
    "UEC",
    "OKLO",
    "SMR",
    "FCX",
    "MP",
    "JOBY",
    "ACHR",
    "RKLB",
    "PLTR",
    "CRWD",
]


# ============================================================
# MARKET ANALYSIS
# ============================================================

def get_market_score(ticker):

    try:

        data = yf.download(
            ticker,
            period="6mo",
            interval="1d",
            auto_adjust=True,
            progress=False
        )

        if data.empty:

            return 0, []

        if isinstance(
            data.columns,
            pd.MultiIndex
        ):

            data.columns = (
                data.columns
                .get_level_values(0)
            )

        close = data["Close"]

        volume = data["Volume"]

        if len(close) < 50:

            return 0, []

        price = float(
            close.iloc[-1]
        )

        price_20 = float(
            close.iloc[-21]
        )

        price_60 = float(
            close.iloc[0]
        )

        ma20 = float(
            close.rolling(20).mean().iloc[-1]
        )

        ma50 = float(
            close.rolling(50).mean().iloc[-1]
        )

        return_20 = (
            price / price_20 - 1
        ) * 100

        return_60 = (
            price / price_60 - 1
        ) * 100

        avg_volume = float(
            volume.tail(20).mean()
        )

        volume_ratio = (
            float(volume.iloc[-1])
            / avg_volume
            if avg_volume > 0
            else 0
        )

        score = 0

        reasons = []

        if return_20 > 10:

            score += 20

            reasons.append(
                "Strong 20D momentum"
            )

        elif return_20 > 5:

            score += 10

            reasons.append(
                "Positive 20D momentum"
            )

        if return_60 > 20:

            score += 20

            reasons.append(
                "Strong 6M trend"
            )

        elif return_60 > 10:

            score += 10

            reasons.append(
                "Positive 6M trend"
            )

        if price > ma20:

            score += 10

            reasons.append(
                "Above MA20"
            )

        if price > ma50:

            score += 10

            reasons.append(
                "Above MA50"
            )

        if volume_ratio > 2:

            score += 20

            reasons.append(
                "Volume surge"
            )

        elif volume_ratio > 1.3:

            score += 10

            reasons.append(
                "Elevated volume"
            )

        return min(score, 100), reasons

    except Exception:

        return 0, []


# ============================================================
# FUNDAMENTAL ANALYSIS
# ============================================================

def get_fundamental_score(ticker):

    try:

        stock = yf.Ticker(ticker)

        info = stock.info

        score = 0

        reasons = []

        revenue_growth = info.get(
            "revenueGrowth"
        )

        earnings_growth = info.get(
            "earningsGrowth"
        )

        margin = info.get(
            "profitMargins"
        )

        if (
            revenue_growth is not None
            and revenue_growth > 0.20
        ):

            score += 25

            reasons.append(
                "Strong revenue growth"
            )

        elif (
            revenue_growth is not None
            and revenue_growth > 0.10
        ):

            score += 12

            reasons.append(
                "Positive revenue growth"
            )

        if (
            earnings_growth is not None
            and earnings_growth > 0.20
        ):

            score += 25

            reasons.append(
                "Strong earnings growth"
            )

        elif (
            earnings_growth is not None
            and earnings_growth > 0.10
        ):

            score += 12

            reasons.append(
                "Positive earnings growth"
            )

        if (
            margin is not None
            and margin > 0.15
        ):

            score += 15

            reasons.append(
                "Healthy margin"
            )

        return min(score, 100), reasons

    except Exception:

        return 0, []


# ============================================================
# THEME CLASSIFICATION
# ============================================================

THEME_MAP = {

    "NVDA": "AI / Semiconductors",
    "AMD": "AI / Semiconductors",
    "MU": "AI / Memory",
    "SNDK": "AI / Memory",
    "AVGO": "AI / Networking",
    "MRVL": "AI / Networking",

    "VRT": "Power / Data Centers",
    "GEV": "Power / Grid",
    "ETN": "Power / Grid",
    "PWR": "Power / Grid",

    "CCJ": "Nuclear / Uranium",
    "UEC": "Nuclear / Uranium",
    "OKLO": "Nuclear",
    "SMR": "Nuclear",

    "FCX": "Copper",
    "MP": "Critical Minerals",

    "JOBY": "eVTOL / Air Taxi",
    "ACHR": "eVTOL / Air Taxi",

    "RKLB": "Space",

    "PLTR": "AI Software",
    "CRWD": "Cybersecurity",
}


# ============================================================
# OPPORTUNITY SCORE
# ============================================================

def calculate_opportunity_score(
    market,
    fundamental
):

    # Market behavior matters more
    # for short/medium-term opportunities.

    score = (
        market * 0.60
        + fundamental * 0.40
    )

    return round(
        score,
        2
    )


# ============================================================
# MAIN
# ============================================================

def main():

    print()

    print("=" * 110)

    print(
        "             J A R V I S"
    )

    print(
        "          UNIFIED OPPORTUNITY ENGINE"
    )

    print("=" * 110)

    print()

    results = []

    for ticker in TICKERS:

        print(
            f"Analyzing {ticker}..."
        )

        market_score, market_reasons = (
            get_market_score(
                ticker
            )
        )

        fundamental_score, fundamental_reasons = (
            get_fundamental_score(
                ticker
            )
        )

        final_score = (
            calculate_opportunity_score(
                market_score,
                fundamental_score
            )
        )

        results.append({

            "Ticker": ticker,

            "Theme":
                THEME_MAP.get(
                    ticker,
                    "Other"
                ),

            "Market":
                market_score,

            "Fundamental":
                fundamental_score,

            "JARVIS":
                final_score,

            "Reasons":
                ", ".join(
                    market_reasons
                    + fundamental_reasons
                )

        })

    df = pd.DataFrame(
        results
    )

    df = df.sort_values(
        by="JARVIS",
        ascending=False
    )

    print()

    print("=" * 110)

    print(
        "              JARVIS OPPORTUNITY RANKING"
    )

    print("=" * 110)

    print()

    for rank, (_, row) in enumerate(
        df.iterrows(),
        start=1
    ):

        print(
            f"{rank:2}. "
            f"{row['Ticker']:6} | "
            f"{row['Theme']:25} | "
            f"JARVIS: {row['JARVIS']:6.2f}"
        )

        print(
            f"    Market: "
            f"{row['Market']:3}/100 | "
            f"Fundamental: "
            f"{row['Fundamental']:3}/100"
        )

        print(
            f"    Signals: "
            f"{row['Reasons']}"
        )

        print()

    print("=" * 110)

    print(
        "RESEARCH / PAPER-TRADING MODE"
    )

    print(
        "No real orders are generated."
    )

    print("=" * 110)


if __name__ == "__main__":

    main()