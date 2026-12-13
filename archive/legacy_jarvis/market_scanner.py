import yfinance as yf
import pandas as pd
import numpy as np


TICKERS = [
    "AAPL", "MSFT", "NVDA", "AMZN", "META",
    "GOOGL", "GOOG", "TSLA", "AVGO", "AMD",
    "MU", "SNDK", "INTC", "QCOM", "ARM",
    "MRVL", "AMAT", "LRCX", "KLAC", "ASML",
    "NFLX", "PLTR", "ORCL", "CRM", "ADBE",
    "NOW", "PANW", "CRWD", "SNOW", "NET",
    "JPM", "BAC", "GS", "MS", "V", "MA",
    "LLY", "NVO", "UNH", "JNJ",
    "XOM", "CVX", "COP",
    "COST", "WMT", "HD", "LOW",
    "UBER", "ABNB", "COIN"
]


def calculate_rsi(prices, period=14):

    delta = prices.diff()

    gains = delta.clip(lower=0)
    losses = -delta.clip(upper=0)

    average_gain = gains.rolling(period).mean()
    average_loss = losses.rolling(period).mean()

    rs = average_gain / average_loss

    return 100 - (100 / (1 + rs))


def analyze_stock(ticker):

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

        if isinstance(data.columns, pd.MultiIndex):
            close = data["Close"][ticker]
            volume = data["Volume"][ticker]
        else:
            close = data["Close"]
            volume = data["Volume"]

        close = close.dropna()
        volume = volume.dropna()

        if len(close) < 200:
            return None

        current_price = float(close.iloc[-1])

        ma20 = float(close.rolling(20).mean().iloc[-1])
        ma50 = float(close.rolling(50).mean().iloc[-1])
        ma200 = float(close.rolling(200).mean().iloc[-1])

        price_5d = float(close.iloc[-6])
        price_20d = float(close.iloc[-21])

        return_5d = ((current_price / price_5d) - 1) * 100
        return_20d = ((current_price / price_20d) - 1) * 100

        avg_volume = float(volume.rolling(20).mean().iloc[-1])
        current_volume = float(volume.iloc[-1])

        volume_ratio = current_volume / avg_volume

        rsi = float(
            calculate_rsi(close).iloc[-1]
        )

        high_20 = float(
            close.iloc[-21:].max()
        )

        score = 0

        reasons = []

        # --------------------------------
        # TREND
        # --------------------------------

        if current_price > ma50:

            score += 10
            reasons.append("Above MA50")

        if current_price > ma200:

            score += 10
            reasons.append("Above MA200")

        # --------------------------------
        # MOMENTUM
        # --------------------------------

        if return_5d > 5:

            score += 10
            reasons.append("Strong 5D momentum")

        elif return_5d > 2:

            score += 5
            reasons.append("Positive 5D momentum")

        if return_20d > 10:

            score += 15
            reasons.append("Strong 20D momentum")

        elif return_20d > 5:

            score += 8
            reasons.append("Positive 20D momentum")

        # --------------------------------
        # VOLUME
        # --------------------------------

        if volume_ratio >= 2:

            score += 15
            reasons.append("Volume >2x normal")

        elif volume_ratio >= 1.5:

            score += 10
            reasons.append("High volume")

        # --------------------------------
        # RSI
        # --------------------------------

        if 50 <= rsi <= 70:

            score += 10
            reasons.append("Healthy RSI")

        elif 70 < rsi <= 80:

            score += 5
            reasons.append("Strong RSI")

        # --------------------------------
        # BREAKOUT
        # --------------------------------

        if current_price >= high_20 * 0.99:

            score += 15
            reasons.append("20D breakout")

        # --------------------------------
        # ACCELERATION
        # --------------------------------

        if return_20d > return_5d * 2:

            score += 15
            reasons.append("Momentum acceleration")

        # --------------------------------
        # RESULT
        # --------------------------------

        return {
            "Ticker": ticker,
            "Price": round(current_price, 2),
            "5D %": round(return_5d, 2),
            "20D %": round(return_20d, 2),
            "RSI": round(rsi, 2),
            "Vol Ratio": round(volume_ratio, 2),
            "Score": min(score, 100),
            "Reasons": ", ".join(reasons)
        }

    except Exception as error:

        print(f"Error: {ticker} -> {error}")

        return None


def main():

    print()
    print("=" * 100)
    print("                 J A R V I S")
    print("             OPPORTUNITY ENGINE")
    print("=" * 100)

    results = []

    for ticker in TICKERS:

        print(f"Scanning {ticker}...")

        result = analyze_stock(ticker)

        if result:

            results.append(result)

    if not results:

        print("No results found.")

        return

    df = pd.DataFrame(results)

    df = df.sort_values(
        by="Score",
        ascending=False
    )

    print()
    print("=" * 100)
    print("                    TOP OPPORTUNITIES")
    print("=" * 100)

    print()

    for _, row in df.head(10).iterrows():

        print(
            f"{row['Ticker']:6} | "
            f"Score: {row['Score']:3}/100 | "
            f"Price: ${row['Price']:8.2f} | "
            f"5D: {row['5D %']:7.2f}% | "
            f"20D: {row['20D %']:7.2f}% | "
            f"RSI: {row['RSI']:6.2f}"
        )

        print(
            f"       Reasons: {row['Reasons']}"
        )

        print()

    print("=" * 100)

    best = df.iloc[0]

    print()
    print(
        f"🔥 TOP JARVIS OPPORTUNITY: "
        f"{best['Ticker']}"
    )

    print(
        f"Score: {best['Score']}/100"
    )

    print(
        f"Reasons: {best['Reasons']}"
    )

    print()
    print("MODE: PAPER TRADING")
    print("NO REAL MONEY IS BEING TRADED")
    print("=" * 100)


if __name__ == "__main__":

    main()