import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime


TICKERS = [
    "NVDA",
    "AMD",
    "MU",
    "SNDK",
    "TSLA",
    "PLTR",
    "AAPL",
    "AMZN",
    "META",
    "AVGO",
    "COIN",
]


def calculate_rsi(prices, period=14):

    delta = prices.diff()

    gains = delta.clip(lower=0)

    losses = -delta.clip(upper=0)

    avg_gain = gains.rolling(period).mean()

    avg_loss = losses.rolling(period).mean()

    rs = avg_gain / avg_loss

    return 100 - (100 / (1 + rs))


def analyze_stock(ticker):

    try:

        data = yf.download(
            ticker,
            period="5d",
            interval="5m",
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

        data["VWAP"] = (
            (
                data["High"]
                + data["Low"]
                + data["Close"]
            ) / 3
            * data["Volume"]
        ).cumsum() / data["Volume"].cumsum()

        data["RSI"] = calculate_rsi(
            data["Close"]
        )

        data["AvgVolume"] = (
            data["Volume"]
            .rolling(20)
            .mean()
        )

        data["VolumeRatio"] = (
            data["Volume"]
            / data["AvgVolume"]
        )

        data["ATR"] = (
            data["High"]
            - data["Low"]
        ).rolling(14).mean()

        data = data.dropna()

        if len(data) < 30:

            return None

        # Today's data

        latest_date = (
            data.index[-1].date()
        )

        today = data[
            data.index.date
            == latest_date
        ]

        if len(today) < 10:

            return None

        current = today.iloc[-1]

        price = float(
            current["Close"]
        )

        vwap = float(
            current["VWAP"]
        )

        rsi = float(
            current["RSI"]
        )

        volume_ratio = float(
            current["VolumeRatio"]
        )

        atr = float(
            current["ATR"]
        )

        # Opening range:
        # First 6 five-minute candles
        # = approximately 30 minutes

        opening = today.iloc[:6]

        opening_high = float(
            opening["High"].max()
        )

        opening_low = float(
            opening["Low"].min()
        )

        score = 0

        reasons = []

        # --------------------------------
        # PRICE VS VWAP
        # --------------------------------

        if price > vwap:

            score += 20

            reasons.append(
                "Above VWAP"
            )

        # --------------------------------
        # OPENING RANGE
        # --------------------------------

        if price > opening_high:

            score += 25

            reasons.append(
                "Opening range breakout"
            )

        elif price > opening_high * 0.995:

            score += 10

            reasons.append(
                "Near opening breakout"
            )

        # --------------------------------
        # VOLUME
        # --------------------------------

        if volume_ratio >= 3:

            score += 25

            reasons.append(
                "Extreme volume"
            )

        elif volume_ratio >= 2:

            score += 15

            reasons.append(
                "High relative volume"
            )

        elif volume_ratio >= 1.5:

            score += 8

            reasons.append(
                "Elevated volume"
            )

        # --------------------------------
        # RSI
        # --------------------------------

        if 55 <= rsi <= 70:

            score += 15

            reasons.append(
                "Healthy momentum"
            )

        elif 70 < rsi <= 80:

            score += 8

            reasons.append(
                "Strong momentum"
            )

        # --------------------------------
        # ATR / RISK
        # --------------------------------

        entry = price

        stop = price - (
            1.0 * atr
        )

        target = price + (
            2.0 * atr
        )

        risk = entry - stop

        reward = target - entry

        rr = (
            reward / risk
            if risk > 0
            else 0
        )

        if rr >= 2:

            score += 15

            reasons.append(
                "R:R >= 2"
            )

        score = min(
            score,
            100
        )

        return {

            "Ticker": ticker,

            "Price": round(
                price, 2
            ),

            "Score": score,

            "VWAP": round(
                vwap, 2
            ),

            "RSI": round(
                rsi, 2
            ),

            "Volume": round(
                volume_ratio, 2
            ),

            "Entry": round(
                entry, 2
            ),

            "Stop": round(
                stop, 2
            ),

            "Target": round(
                target, 2
            ),

            "R:R": round(
                rr, 2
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
        "              J A R V I S"
    )

    print(
        "              SCALPING AGENT"
    )

    print("=" * 100)

    print()

    results = []

    for ticker in TICKERS:

        print(
            f"Scanning {ticker}..."
        )

        result = analyze_stock(
            ticker
        )

        if result:

            results.append(result)

    if not results:

        print()
        print(
            "No intraday setups found."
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
        "                  SCALP SETUPS"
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
            f"       VWAP:   ${row['VWAP']:.2f}"
        )

        print(
            f"       Entry:  ${row['Entry']:.2f}"
        )

        print(
            f"       Stop:   ${row['Stop']:.2f}"
        )

        print(
            f"       Target: ${row['Target']:.2f}"
        )

        print(
            f"       R:R:    {row['R:R']:.2f}"
        )

        print(
            f"       RSI:    {row['RSI']:.2f}"
        )

        print(
            f"       Volume: {row['Volume']:.2f}x"
        )

        print(
            f"       Why:    {row['Reasons']}"
        )

        print()

    print("=" * 100)

    print(
        "PAPER TRADING / RESEARCH MODE"
    )

    print(
        "NO REAL ORDERS ARE BEING SENT"
    )

    print("=" * 100)


if __name__ == "__main__":

    main()