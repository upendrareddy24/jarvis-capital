import yfinance as yf
import pandas as pd
import numpy as np


# ============================================================
# JARVIS EARLY-MOVE ENGINE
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
    "ASTS",
    "PLTR",
    "CRWD",
    "TSLA",
    "COIN",
    "SMCI",
    "APP",
    "MSTR",
    "IONQ",
    "SOUN",
]


# ============================================================
# DATA
# ============================================================

def load_data(ticker):

    try:

        data = yf.download(
            ticker,
            period="1y",
            interval="1d",
            auto_adjust=True,
            progress=False
        )

        if data.empty:

            return None

        if isinstance(
            data.columns,
            pd.MultiIndex
        ):

            data.columns = (
                data.columns
                .get_level_values(0)
            )

        data = data.dropna()

        if len(data) < 100:

            return None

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

        data["Return5"] = (
            data["Close"]
            .pct_change(5)
            * 100
        )

        data["Return20"] = (
            data["Close"]
            .pct_change(20)
            * 100
        )

        data["Return60"] = (
            data["Close"]
            .pct_change(60)
            * 100
        )

        data["Volatility20"] = (
            data["Close"]
            .pct_change()
            .rolling(20)
            .std()
            * 100
        )

        data["High20"] = (
            data["High"]
            .rolling(20)
            .max()
        )

        return data.dropna()

    except Exception as error:

        print(
            f"{ticker}: {error}"
        )

        return None


# ============================================================
# EARLY-MOVE SCORE
# ============================================================

def calculate_score(data):

    row = data.iloc[-1]

    price = float(
        row["Close"]
    )

    ma20 = float(
        row["MA20"]
    )

    ma50 = float(
        row["MA50"]
    )

    volume = float(
        row["Volume"]
    )

    avg_volume = float(
        row["AvgVolume20"]
    )

    volume_ratio = (
        volume / avg_volume
        if avg_volume > 0
        else 0
    )

    return5 = float(
        row["Return5"]
    )

    return20 = float(
        row["Return20"]
    )

    return60 = float(
        row["Return60"]
    )

    volatility = float(
        row["Volatility20"]
    )

    high20 = float(
        row["High20"]
    )

    score = 0

    signals = []

    # --------------------------------------------------------
    # TREND
    # --------------------------------------------------------

    if price > ma20:

        score += 8

        signals.append(
            "Above MA20"
        )

    if price > ma50:

        score += 8

        signals.append(
            "Above MA50"
        )

    # --------------------------------------------------------
    # SHORT MOMENTUM
    # --------------------------------------------------------

    if return5 > 5:

        score += 12

        signals.append(
            "5D momentum"
        )

    elif return5 > 2:

        score += 6

        signals.append(
            "Positive 5D"
        )

    # --------------------------------------------------------
    # MEDIUM MOMENTUM
    # --------------------------------------------------------

    if return20 > 10:

        score += 15

        signals.append(
            "Strong 20D momentum"
        )

    elif return20 > 5:

        score += 8

        signals.append(
            "Positive 20D momentum"
        )

    # --------------------------------------------------------
    # LONGER TREND
    # --------------------------------------------------------

    if return60 > 25:

        score += 12

        signals.append(
            "Strong 60D trend"
        )

    elif return60 > 10:

        score += 6

        signals.append(
            "Positive 60D trend"
        )

    # --------------------------------------------------------
    # VOLUME
    # --------------------------------------------------------

    if volume_ratio > 3:

        score += 15

        signals.append(
            "Extreme volume"
        )

    elif volume_ratio > 2:

        score += 12

        signals.append(
            "High volume"
        )

    elif volume_ratio > 1.5:

        score += 7

        signals.append(
            "Elevated volume"
        )

    # --------------------------------------------------------
    # BREAKOUT PROXIMITY
    # --------------------------------------------------------

    distance_from_high = (
        price / high20
    )

    if distance_from_high >= 0.98:

        score += 12

        signals.append(
            "Near 20D high"
        )

    elif distance_from_high >= 0.95:

        score += 6

        signals.append(
            "Approaching breakout"
        )

    # --------------------------------------------------------
    # VOLATILITY
    # --------------------------------------------------------

    if 2 < volatility < 6:

        score += 8

        signals.append(
            "Tradable volatility"
        )

    elif volatility >= 6:

        score += 4

        signals.append(
            "Very high volatility"
        )

    return min(
        score,
        100
    ), signals, {

        "Price": price,

        "5D": return5,

        "20D": return20,

        "60D": return60,

        "Volume": volume_ratio,

        "Volatility": volatility,

    }


# ============================================================
# ANALYZE MARKET
# ============================================================

def scan_market():

    results = []

    print()

    print(
        "Scanning for early-move signatures..."
    )

    print()

    for ticker in TICKERS:

        print(
            f"Scanning {ticker}..."
        )

        data = load_data(
            ticker
        )

        if data is None:

            continue

        score, signals, metrics = (
            calculate_score(
                data
            )
        )

        results.append({

            "Ticker":
                ticker,

            "Score":
                score,

            "Price":
                round(
                    metrics["Price"],
                    2
                ),

            "5D":
                round(
                    metrics["5D"],
                    2
                ),

            "20D":
                round(
                    metrics["20D"],
                    2
                ),

            "60D":
                round(
                    metrics["60D"],
                    2
                ),

            "Volume":
                round(
                    metrics["Volume"],
                    2
                ),

            "Volatility":
                round(
                    metrics["Volatility"],
                    2
                ),

            "Signals":
                ", ".join(
                    signals
                )

        })

    return pd.DataFrame(
        results
    )


# ============================================================
# REPORT
# ============================================================

def report(df):

    if df.empty:

        print(
            "No candidates."
        )

        return

    df = df.sort_values(
        "Score",
        ascending=False
    )

    print()

    print("=" * 115)

    print(
        "             🚨 JARVIS EARLY-MOVE CANDIDATES"
    )

    print("=" * 115)

    print()

    for rank, (_, row) in enumerate(
        df.head(20).iterrows(),
        start=1
    ):

        print(
            f"{rank:2}. "
            f"{row['Ticker']:6} | "
            f"Score {row['Score']:3}/100 | "
            f"${row['Price']:9.2f}"
        )

        print(
            f"    5D: "
            f"{row['5D']:7.2f}% | "
            f"20D: "
            f"{row['20D']:7.2f}% | "
            f"60D: "
            f"{row['60D']:7.2f}%"
        )

        print(
            f"    Volume: "
            f"{row['Volume']:.2f}x | "
            f"Volatility: "
            f"{row['Volatility']:.2f}%"
        )

        print(
            f"    Signals: "
            f"{row['Signals']}"
        )

        print()

    print("=" * 115)

    print(
        "RESEARCH / PAPER MODE"
    )

    print(
        "A high score identifies a candidate for"
    )

    print(
        "deeper research; it is not a trade instruction."
    )

    print("=" * 115)


# ============================================================
# MAIN
# ============================================================

def main():

    print()

    print("=" * 115)

    print(
        "                  J A R V I S"
    )

    print(
        "              EARLY-MOVE ENGINE"
    )

    print("=" * 115)

    df = scan_market()

    report(df)


if __name__ == "__main__":

    main()