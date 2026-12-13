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
    "AMZN",
    "META",
    "AAPL",
    "MSFT",
    "COIN",
]

START_DATE = "2023-01-01"

HOLD_DAYS = 5


def calculate_rsi(prices, period=14):

    delta = prices.diff()

    gains = delta.clip(lower=0)

    losses = -delta.clip(upper=0)

    average_gain = gains.rolling(period).mean()

    average_loss = losses.rolling(period).mean()

    rs = average_gain / average_loss

    return 100 - (100 / (1 + rs))


def load_data(ticker):

    data = yf.download(
        ticker,
        start=START_DATE,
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

    df = pd.DataFrame({
        "Close": close,
        "Volume": volume
    })

    df["MA50"] = df["Close"].rolling(50).mean()

    df["MA200"] = df["Close"].rolling(200).mean()

    df["RSI"] = calculate_rsi(df["Close"])

    df["AvgVolume20"] = (
        df["Volume"].rolling(20).mean()
    )

    df["VolumeRatio"] = (
        df["Volume"] /
        df["AvgVolume20"]
    )

    df["20DHigh"] = (
        df["Close"].rolling(20).max()
    )

    df = df.dropna()

    return df


def generate_score(df, i):

    row = df.iloc[i]

    price = float(row["Close"])

    ma50 = float(row["MA50"])

    ma200 = float(row["MA200"])

    rsi = float(row["RSI"])

    volume_ratio = float(
        row["VolumeRatio"]
    )

    high20 = float(
        row["20DHigh"]
    )

    score = 0

    # Trend

    if price > ma50:
        score += 10

    if price > ma200:
        score += 10

    # RSI

    if 50 <= rsi <= 70:
        score += 10

    # Volume

    if volume_ratio >= 1.5:
        score += 15

    # Breakout

    if price >= high20 * 0.99:
        score += 15

    # Momentum

    if i >= 20:

        price_20d = float(
            df.iloc[i - 20]["Close"]
        )

        return_20d = (
            price / price_20d - 1
        ) * 100

        if return_20d > 10:

            score += 20

        elif return_20d > 5:

            score += 10

    return score


def backtest(ticker):

    print(f"Testing {ticker}...")

    df = load_data(ticker)

    if df is None or len(df) < 250:

        return None

    trades = []

    for i in range(
        200,
        len(df) - HOLD_DAYS
    ):

        score = generate_score(
            df,
            i
        )

        if score < 60:
            continue

        entry = float(
            df.iloc[i]["Close"]
        )

        exit_price = float(
            df.iloc[
                i + HOLD_DAYS
            ]["Close"]
        )

        return_pct = (
            exit_price / entry - 1
        ) * 100

        trades.append(return_pct)

    if not trades:

        return None

    winners = [
        x for x in trades
        if x > 0
    ]

    losers = [
        x for x in trades
        if x <= 0
    ]

    win_rate = (
        len(winners) /
        len(trades)
    ) * 100

    average_return = (
        sum(trades) /
        len(trades)
    )

    average_winner = (
        sum(winners) /
        len(winners)
        if winners else 0
    )

    average_loser = (
        sum(losers) /
        len(losers)
        if losers else 0
    )

    return {
        "Ticker": ticker,
        "Signals": len(trades),
        "Win Rate": round(win_rate, 2),
        "Avg Return": round(
            average_return, 2
        ),
        "Avg Winner": round(
            average_winner, 2
        ),
        "Avg Loser": round(
            average_loser, 2
        ),
        "Total Return": round(
            sum(trades), 2
        )
    }


def main():

    print()
    print("=" * 100)
    print("             J A R V I S  MULTI-STOCK BACKTEST")
    print("=" * 100)
    print()

    results = []

    for ticker in TICKERS:

        try:

            result = backtest(ticker)

            if result:

                results.append(result)

        except Exception as error:

            print(
                f"Error with {ticker}: {error}"
            )

    if not results:

        print("No results.")

        return

    df = pd.DataFrame(results)

    df = df.sort_values(
        by="Avg Return",
        ascending=False
    )

    print()
    print("=" * 100)
    print("                  STRATEGY RESULTS")
    print("=" * 100)
    print()

    print(
        df.to_string(index=False)
    )

    print()
    print("=" * 100)

    best = df.iloc[0]

    print(
        f"🏆 BEST STOCK: {best['Ticker']}"
    )

    print(
        f"Average Return: "
        f"{best['Avg Return']}%"
    )

    print(
        f"Win Rate: "
        f"{best['Win Rate']}%"
    )

    print()
    print(
        "IMPORTANT: This is research only."
    )

    print(
        "Past performance does not guarantee"
        " future results."
    )

    print("=" * 100)


if __name__ == "__main__":

    main()