import yfinance as yf
import pandas as pd


TICKERS = [
    "AAPL",
    "MSFT",
    "NVDA",
    "AMZN",
    "META",
    "GOOGL",
    "TSLA",
    "AVGO",
    "AMD",
    "MU",
    "SNDK",
    "PLTR",
    "ARM",
    "MRVL",
    "AMAT",
    "LRCX",
    "COIN",
    "NFLX",
    "ORCL",
    "CRWD",
]


def calculate_atr(data, period=14):

    high_low = data["High"] - data["Low"]

    high_close = (
        data["High"] -
        data["Close"].shift(1)
    ).abs()

    low_close = (
        data["Low"] -
        data["Close"].shift(1)
    ).abs()

    true_range = pd.concat(
        [
            high_low,
            high_close,
            low_close
        ],
        axis=1
    ).max(axis=1)

    return true_range.rolling(period).mean()


def calculate_rsi(prices, period=14):

    delta = prices.diff()

    gains = delta.clip(lower=0)

    losses = -delta.clip(upper=0)

    avg_gain = gains.rolling(period).mean()

    avg_loss = losses.rolling(period).mean()

    rs = avg_gain / avg_loss

    return 100 - (
        100 / (1 + rs)
    )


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

        if isinstance(
            data.columns,
            pd.MultiIndex
        ):

            data.columns = (
                data.columns
                .get_level_values(0)
            )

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

        data["MA200"] = (
            data["Close"]
            .rolling(200)
            .mean()
        )

        data["RSI"] = calculate_rsi(
            data["Close"]
        )

        data["ATR"] = calculate_atr(
            data
        )

        data["AvgVolume"] = (
            data["Volume"]
            .rolling(20)
            .mean()
        )

        data["VolumeRatio"] = (
            data["Volume"] /
            data["AvgVolume"]
        )

        data["20DayHigh"] = (
            data["High"]
            .rolling(20)
            .max()
            .shift(1)
        )

        data = data.dropna()

        if len(data) < 50:

            return None

        current = data.iloc[-1]

        price = float(
            current["Close"]
        )

        ma20 = float(
            current["MA20"]
        )

        ma50 = float(
            current["MA50"]
        )

        ma200 = float(
            current["MA200"]
        )

        rsi = float(
            current["RSI"]
        )

        atr = float(
            current["ATR"]
        )

        volume_ratio = float(
            current["VolumeRatio"]
        )

        high20 = float(
            current["20DayHigh"]
        )

        score = 0

        reasons = []

        # --------------------------------
        # TREND
        # --------------------------------

        if price > ma20:

            score += 10

            reasons.append(
                "Price above MA20"
            )

        if price > ma50:

            score += 15

            reasons.append(
                "Price above MA50"
            )

        if ma50 > ma200:

            score += 15

            reasons.append(
                "MA50 above MA200"
            )

        # --------------------------------
        # MOMENTUM
        # --------------------------------

        if 50 <= rsi <= 70:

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
        # VOLUME
        # --------------------------------

        if volume_ratio >= 2:

            score += 20

            reasons.append(
                "Volume >2x average"
            )

        elif volume_ratio >= 1.5:

            score += 10

            reasons.append(
                "High volume"
            )

        # --------------------------------
        # BREAKOUT
        # --------------------------------

        if price >= high20:

            score += 15

            reasons.append(
                "20-day breakout"
            )

        elif price >= high20 * 0.98:

            score += 8

            reasons.append(
                "Near 20-day breakout"
            )

        # --------------------------------
        # RISK / REWARD
        # --------------------------------

        entry = price

        stop = price - (
            1.5 * atr
        )

        target = price + (
            3.0 * atr
        )

        risk = entry - stop

        reward = target - entry

        risk_reward = (
            reward / risk
            if risk > 0
            else 0
        )

        if risk_reward >= 2:

            score += 10

            reasons.append(
                "R:R >= 2"
            )

        return {

            "Ticker": ticker,

            "Price": round(
                price, 2
            ),

            "Score": min(
                score, 100
            ),

            "RSI": round(
                rsi, 2
            ),

            "Volume": round(
                volume_ratio, 2
            ),

            "ATR": round(
                atr, 2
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
                risk_reward, 2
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
        "                SWING AGENT"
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

        print(
            "No setups found."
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
        "                 TOP SWING SETUPS"
    )

    print("=" * 100)

    print()

    for _, row in df.head(10).iterrows():

        print(
            f"{row['Ticker']:6} | "
            f"Score: {row['Score']:3}/100 | "
            f"Price: ${row['Price']:8.2f}"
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
        "MODE: PAPER TRADING"
    )

    print(
        "NO REAL MONEY IS BEING TRADED"
    )

    print("=" * 100)


if __name__ == "__main__":

    main()