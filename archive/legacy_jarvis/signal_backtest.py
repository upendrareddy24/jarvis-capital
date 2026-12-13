import yfinance as yf
import pandas as pd
import numpy as np


# ============================================================
# JARVIS SIGNAL BACKTEST
# ============================================================

TICKERS = [
    "MU",
    "SNDK",
    "NVDA",
    "AMD",
    "AVGO",
    "MRVL",
    "VRT",
    "GEV",
    "ETN",
    "PWR",
    "CCJ",
    "UEC",
    "FCX",
    "MP",
    "JOBY",
    "ACHR",
    "RKLB",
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


FORWARD_DAYS = 60

EXPLOSIVE_THRESHOLD = 50


# ============================================================
# LOAD DATA
# ============================================================

def load_data(ticker):

    try:

        data = yf.download(
            ticker,
            period="5y",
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

        if len(data) < 300:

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

        data["Return5"] = (
            data["Close"]
            .pct_change(5)
            * 100
        )

        return data.dropna()

    except Exception as error:

        print(
            f"Error loading {ticker}: {error}"
        )

        return None


# ============================================================
# CREATE OBSERVATIONS
# ============================================================

def create_observations(
    ticker,
    data
):

    observations = []

    for i in range(
        60,
        len(data) - FORWARD_DAYS
    ):

        price = float(
            data["Close"].iloc[i]
        )

        future_price = float(
            data["Close"]
            .iloc[i + FORWARD_DAYS]
        )

        forward_return = (
            future_price
            / price
            - 1
        ) * 100

        ma20 = float(
            data["MA20"].iloc[i]
        )

        ma50 = float(
            data["MA50"].iloc[i]
        )

        volume = float(
            data["Volume"].iloc[i]
        )

        average_volume = float(
            data["AvgVolume20"].iloc[i]
        )

        volume_ratio = (
            volume
            / average_volume
            if average_volume > 0
            else 0
        )

        return20 = float(
            data["Return20"].iloc[i]
        )

        return5 = float(
            data["Return5"].iloc[i]
        )

        volatility = float(
            data["Volatility20"].iloc[i]
        )

        observations.append({

            "Ticker":
                ticker,

            "Date":
                data.index[i],

            "ForwardReturn":
                forward_return,

            "VolumeRatio":
                volume_ratio,

            "Return5":
                return5,

            "Return20":
                return20,

            "Volatility":
                volatility,

            "AboveMA20":
                price > ma20,

            "AboveMA50":
                price > ma50,

        })

    return observations


# ============================================================
# TEST SIGNAL
# ============================================================

def test_signal(
    df,
    column,
    condition
):

    explosive = df[
        df["ForwardReturn"]
        >= EXPLOSIVE_THRESHOLD
    ]

    normal = df[
        df["ForwardReturn"]
        < EXPLOSIVE_THRESHOLD
    ]

    explosive_signal = condition(
        explosive[column]
    )

    normal_signal = condition(
        normal[column]
    )

    explosive_rate = (
        explosive_signal.mean()
        * 100
    )

    normal_rate = (
        normal_signal.mean()
        * 100
    )

    difference = (
        explosive_rate
        - normal_rate
    )

    return (
        explosive_rate,
        normal_rate,
        difference
    )


# ============================================================
# MAIN ANALYSIS
# ============================================================

def main():

    print()

    print("=" * 110)

    print(
        "          J A R V I S SIGNAL VALIDATION"
    )

    print(
        "          EXPLOSIVE VS NORMAL MOVES"
    )

    print("=" * 110)

    print()

    observations = []

    for ticker in TICKERS:

        print(
            f"Processing {ticker}..."
        )

        data = load_data(
            ticker
        )

        if data is None:

            continue

        observations.extend(
            create_observations(
                ticker,
                data
            )
        )

    if not observations:

        print(
            "No observations available."
        )

        return

    df = pd.DataFrame(
        observations
    )

    print()

    print(
        f"Total observations: "
        f"{len(df):,}"
    )

    explosive_count = (
        df["ForwardReturn"]
        >= EXPLOSIVE_THRESHOLD
    ).sum()

    print(
        f"Explosive observations: "
        f"{explosive_count:,}"
    )

    print()

    print("=" * 110)

    print(
        "             SIGNAL COMPARISON"
    )

    print("=" * 110)

    print()

    signals = [

        (
            "Volume > 1.5x",
            "VolumeRatio",
            lambda x: x > 1.5
        ),

        (
            "Volume > 2x",
            "VolumeRatio",
            lambda x: x > 2
        ),

        (
            "Volume > 3x",
            "VolumeRatio",
            lambda x: x > 3
        ),

        (
            "5D return > 5%",
            "Return5",
            lambda x: x > 5
        ),

        (
            "20D return > 5%",
            "Return20",
            lambda x: x > 5
        ),

        (
            "20D return > 10%",
            "Return20",
            lambda x: x > 10
        ),

        (
            "Volatility > 3%",
            "Volatility",
            lambda x: x > 3
        ),

        (
            "Volatility > 5%",
            "Volatility",
            lambda x: x > 5
        ),

        (
            "Above MA20",
            "AboveMA20",
            lambda x: x == True
        ),

        (
            "Above MA50",
            "AboveMA50",
            lambda x: x == True
        ),
    ]

    results = []

    for name, column, condition in signals:

        explosive_rate, normal_rate, difference = (
            test_signal(
                df,
                column,
                condition
            )
        )

        results.append({

            "Signal":
                name,

            "Explosive %":
                explosive_rate,

            "Normal %":
                normal_rate,

            "Difference":
                difference
        })

    results_df = pd.DataFrame(
        results
    )

    results_df = results_df.sort_values(
        "Difference",
        ascending=False
    )

    for _, row in results_df.iterrows():

        print(
            f"{row['Signal']:25} | "
            f"Explosive: "
            f"{row['Explosive %']:6.2f}% | "
            f"Normal: "
            f"{row['Normal %']:6.2f}% | "
            f"Edge: "
            f"{row['Difference']:+6.2f}%"
        )

    print()

    print("=" * 110)

    print(
        "INTERPRETATION"
    )

    print("=" * 110)

    print()

    print(
        "Positive Edge means the signal appeared"
    )

    print(
        "more frequently before explosive moves."
    )

    print()

    print(
        "This does NOT establish causation or"
    )

    print(
        "guarantee future performance."
    )

    print()

    print(
        "Next step: combine independent signals"
    )

    print(
        "and perform out-of-sample testing."
    )

    print("=" * 110)


if __name__ == "__main__":

    main()