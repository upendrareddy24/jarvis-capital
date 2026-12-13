import yfinance as yf
import pandas as pd


# ============================================================
# JARVIS HISTORICAL EXPLOSIVE-MOVE DETECTOR
# ============================================================

TICKERS = [
    "MU",
    "SNDK",
    "NVDA",
    "AMD",
    "AVGO",
    "PLTR",
    "TSLA",
    "SMCI",
    "MSTR",
    "COIN",
    "RKLB",
    "ASTS",
    "JOBY",
    "ACHR",
    "IONQ",
    "RGTI",
    "SOUN",
    "APP",
]


FORWARD_DAYS = 60

EXPLOSIVE_RETURN = 50


def analyze_ticker(ticker):

    print(
        f"Analyzing history: {ticker}..."
    )

    try:

        data = yf.download(
            ticker,
            period="5y",
            interval="1d",
            auto_adjust=True,
            progress=False
        )

        if data.empty:

            return []

        if isinstance(
            data.columns,
            pd.MultiIndex
        ):

            data.columns = (
                data.columns
                .get_level_values(0)
            )

        data = data.dropna()

        if len(data) < 300:

            return []

        data["MA20"] = (
            data["Close"]
            .rolling(20)
            .mean()
        )

        data["MA50"] = (
            data["Close"]
            .rolling(50)
            .mean()
        )

        data["AvgVolume20"] = (
            data["Volume"]
            .rolling(20)
            .mean()
        )

        data["Return20"] = (
            data["Close"]
            .pct_change(20)
            * 100
        )

        data["Volatility20"] = (
            data["Close"]
            .pct_change()
            .rolling(20)
            .std()
            * 100
        )

        events = []

        for i in range(
            60,
            len(data) - FORWARD_DAYS
        ):

            entry_price = float(
                data["Close"].iloc[i]
            )

            future_price = float(
                data["Close"]
                .iloc[
                    i + FORWARD_DAYS
                ]
            )

            forward_return = (
                future_price
                / entry_price
                - 1
            ) * 100

            if forward_return < EXPLOSIVE_RETURN:

                continue

            ma20 = float(
                data["MA20"].iloc[i]
            )

            ma50 = float(
                data["MA50"].iloc[i]
            )

            volume = float(
                data["Volume"].iloc[i]
            )

            avg_volume = float(
                data["AvgVolume20"]
                .iloc[i]
            )

            volume_ratio = (
                volume
                / avg_volume
                if avg_volume > 0
                else 0
            )

            return20 = float(
                data["Return20"]
                .iloc[i]
            )

            volatility = float(
                data["Volatility20"]
                .iloc[i]
            )

            score = 0

            signatures = []

            # -----------------------------------------
            # TREND
            # -----------------------------------------

            if entry_price > ma20:

                score += 10

                signatures.append(
                    "Above MA20"
                )

            if entry_price > ma50:

                score += 10

                signatures.append(
                    "Above MA50"
                )

            # -----------------------------------------
            # MOMENTUM
            # -----------------------------------------

            if return20 > 10:

                score += 20

                signatures.append(
                    "Strong momentum"
                )

            elif return20 > 5:

                score += 10

                signatures.append(
                    "Positive momentum"
                )

            # -----------------------------------------
            # VOLUME
            # -----------------------------------------

            if volume_ratio > 3:

                score += 20

                signatures.append(
                    "Extreme volume"
                )

            elif volume_ratio > 2:

                score += 15

                signatures.append(
                    "High volume"
                )

            elif volume_ratio > 1.5:

                score += 8

                signatures.append(
                    "Elevated volume"
                )

            # -----------------------------------------
            # VOLATILITY
            # -----------------------------------------

            if volatility > 5:

                score += 15

                signatures.append(
                    "High volatility"
                )

            elif volatility > 3:

                score += 8

                signatures.append(
                    "Elevated volatility"
                )

            events.append({

                "Ticker":
                    ticker,

                "Date":
                    data.index[i],

                "Entry":
                    round(
                        entry_price,
                        2
                    ),

                "Forward Return":
                    round(
                        forward_return,
                        2
                    ),

                "Volume Ratio":
                    round(
                        volume_ratio,
                        2
                    ),

                "20D Return":
                    round(
                        return20,
                        2
                    ),

                "Volatility":
                    round(
                        volatility,
                        2
                    ),

                "Signature Score":
                    score,

                "Signatures":
                    ", ".join(
                        signatures
                    )

            })

        return events

    except Exception as error:

        print(
            f"Error {ticker}: {error}"
        )

        return []


def summarize(events):

    if not events:

        print(
            "No explosive events found."
        )

        return

    df = pd.DataFrame(
        events
    )

    print()
    print("=" * 110)

    print(
        "          HISTORICAL EXPLOSIVE MOVES"
    )

    print("=" * 110)

    print()

    print(
        f"Total events found: {len(df)}"
    )

    print()

    # --------------------------------------------------------
    # MOST COMMON SIGNATURES
    # --------------------------------------------------------

    signature_counts = {}

    for signature_list in (
        df["Signatures"]
    ):

        for signature in (
            signature_list.split(", ")
        ):

            if not signature:

                continue

            signature_counts[
                signature
            ] = (
                signature_counts.get(
                    signature,
                    0
                ) + 1
            )

    print(
        "MOST COMMON PRE-MOVE SIGNATURES"
    )

    print(
        "-" * 60
    )

    sorted_signatures = sorted(
        signature_counts.items(),
        key=lambda x: x[1],
        reverse=True
    )

    for signature, count in (
        sorted_signatures
    ):

        percentage = (
            count
            / len(df)
            * 100
        )

        print(
            f"{signature:30} "
            f"{count:4} events "
            f"({percentage:5.1f}%)"
        )

    print()

    # --------------------------------------------------------
    # TOP EVENTS
    # --------------------------------------------------------

    print(
        "LARGEST HISTORICAL EVENTS"
    )

    print(
        "-" * 80
    )

    top = df.sort_values(
        "Forward Return",
        ascending=False
    ).head(20)

    for _, row in top.iterrows():

        print(
            f"{row['Ticker']:6} | "
            f"{str(row['Date'])[:10]} | "
            f"+{row['Forward Return']:7.2f}% | "
            f"Volume {row['Volume Ratio']:5.2f}x | "
            f"Score {row['Signature Score']:2}"
        )

    print()

    print("=" * 110)


def main():

    print()
    print("=" * 110)

    print(
        "       J A R V I S"
    )

    print(
        "       HISTORICAL EXPLOSIVE-MOVE DETECTOR"
    )

    print("=" * 110)

    print()

    all_events = []

    for ticker in TICKERS:

        events = analyze_ticker(
            ticker
        )

        all_events.extend(
            events
        )

    summarize(
        all_events
    )

    print()

    print(
        "RESEARCH ONLY"
    )

    print(
        "Historical patterns do not guarantee future results."
    )

    print("=" * 110)


if __name__ == "__main__":

    main()