import yfinance as yf
import pandas as pd


TICKERS = [
    "MU",
    "SNDK",
    "NVDA",
    "AMD",
    "AVGO",
    "PLTR",
    "TSLA",
    "COIN",
    "ARM",
    "MRVL",
    "CRWD",
    "NET",
    "SOFI",
    "RKLB",
]


MAX_RISK = 1000


def analyze_stock(ticker):

    try:

        stock = yf.Ticker(ticker)

        history = stock.history(
            period="6mo"
        )

        if history.empty:

            return None

        close = history["Close"]

        volume = history["Volume"]

        current_price = float(
            close.iloc[-1]
        )

        price_20d = float(
            close.iloc[-21]
        )

        price_60d = float(
            close.iloc[-61]
        )

        return_20d = (
            current_price
            / price_20d
            - 1
        ) * 100

        return_60d = (
            current_price
            / price_60d
            - 1
        ) * 100

        average_volume = float(
            volume.tail(20).mean()
        )

        current_volume = float(
            volume.iloc[-1]
        )

        volume_ratio = (
            current_volume
            / average_volume
            if average_volume > 0
            else 0
        )

        high_6m = float(
            close.max()
        )

        distance_from_high = (
            current_price
            / high_6m
        )

        score = 0

        reasons = []

        # --------------------------------
        # MOMENTUM
        # --------------------------------

        if return_20d > 15:

            score += 20

            reasons.append(
                "Strong 20D momentum"
            )

        elif return_20d > 8:

            score += 10

            reasons.append(
                "Positive momentum"
            )

        # --------------------------------
        # LONGER MOMENTUM
        # --------------------------------

        if return_60d > 30:

            score += 20

            reasons.append(
                "Strong 60D momentum"
            )

        elif return_60d > 15:

            score += 10

            reasons.append(
                "Positive 60D momentum"
            )

        # --------------------------------
        # VOLUME
        # --------------------------------

        if volume_ratio > 3:

            score += 20

            reasons.append(
                "Extreme volume"
            )

        elif volume_ratio > 2:

            score += 10

            reasons.append(
                "High volume"
            )

        # --------------------------------
        # NEAR HIGH
        # --------------------------------

        if distance_from_high > 0.90:

            score += 15

            reasons.append(
                "Near 6M high"
            )

        # --------------------------------
        # VOLATILITY
        # --------------------------------

        daily_returns = (
            close.pct_change()
            .dropna()
        )

        volatility = (
            daily_returns.std()
            * 100
        )

        if volatility > 5:

            score += 15

            reasons.append(
                "High volatility"
            )

        elif volatility > 3:

            score += 8

            reasons.append(
                "Elevated volatility"
            )

        return {

            "Ticker": ticker,

            "Price": round(
                current_price,
                2
            ),

            "20D Return": round(
                return_20d,
                2
            ),

            "60D Return": round(
                return_60d,
                2
            ),

            "Volume Ratio": round(
                volume_ratio,
                2
            ),

            "Volatility": round(
                volatility,
                2
            ),

            "Score": min(
                score,
                100
            ),

            "Reasons":
                ", ".join(reasons)
        }

    except Exception as error:

        print(
            f"Error {ticker}: {error}"
        )

        return None


def main():

    print()

    print("=" * 100)

    print(
        "             J A R V I S"
    )

    print(
        "          ASYMMETRIC / LOTTO AGENT"
    )

    print("=" * 100)

    print()

    results = []

    for ticker in TICKERS:

        print(
            f"Analyzing {ticker}..."
        )

        result = analyze_stock(
            ticker
        )

        if result:

            results.append(result)

    if not results:

        print(
            "No candidates found."
        )

        return

    df = pd.DataFrame(
        results
    )

    df = df.sort_values(
        by="Score",
        ascending=False
    )

    print()

    print("=" * 100)

    print(
        "             ASYMMETRIC CANDIDATES"
    )

    print("=" * 100)

    print()

    for _, row in df.iterrows():

        print(
            f"{row['Ticker']:6} | "
            f"Score: {row['Score']:3}/100 | "
            f"Price: ${row['Price']:8.2f}"
        )

        print(
            f"       20D Return: "
            f"{row['20D Return']:.2f}%"
        )

        print(
            f"       60D Return: "
            f"{row['60D Return']:.2f}%"
        )

        print(
            f"       Volume: "
            f"{row['Volume Ratio']:.2f}x"
        )

        print(
            f"       Volatility: "
            f"{row['Volatility']:.2f}%"
        )

        print(
            f"       Why: "
            f"{row['Reasons']}"
        )

        print()

    print("=" * 100)

    print(
        "LOTTO CAPITAL LIMIT:"
        f" ${MAX_RISK:,.0f}"
    )

    print()

    print(
        "This agent identifies speculative"
    )

    print(
        "research candidates only."
    )

    print(
        "It does NOT recommend risking"
    )

    print(
        "the entire $1,000."
    )

    print()

    print(
        "PAPER / RESEARCH MODE"
    )

    print("=" * 100)


if __name__ == "__main__":

    main()