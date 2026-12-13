import yfinance as yf
import pandas as pd


def research_company(ticker):

    try:

        stock = yf.Ticker(ticker)

        data = stock.history(
            period="6mo",
            interval="1d",
            auto_adjust=True
        )

        if data.empty:

            return None

        close = data["Close"]

        volume = data["Volume"]

        if len(close) < 30:

            return None

        price = float(
            close.iloc[-1]
        )

        price_5d = float(
            close.iloc[-6]
        )

        price_20d = float(
            close.iloc[-21]
        )

        price_60d = float(
            close.iloc[0]
        )

        return_5d = (
            price / price_5d - 1
        ) * 100

        return_20d = (
            price / price_20d - 1
        ) * 100

        return_6m = (
            price / price_60d - 1
        ) * 100

        ma20 = float(
            close.rolling(20).mean().iloc[-1]
        )

        ma50 = float(
            close.rolling(50).mean().iloc[-1]
        )

        avg_volume = float(
            volume.tail(20).mean()
        )

        current_volume = float(
            volume.iloc[-1]
        )

        volume_ratio = (
            current_volume
            / avg_volume
            if avg_volume > 0
            else 0
        )

        info = stock.info

        market_cap = info.get(
            "marketCap"
        )

        revenue_growth = info.get(
            "revenueGrowth"
        )

        earnings_growth = info.get(
            "earningsGrowth"
        )

        profit_margin = info.get(
            "profitMargins"
        )

        forward_pe = info.get(
            "forwardPE"
        )

        score = 0

        reasons = []

        # ==========================
        # PRICE MOMENTUM
        # ==========================

        if return_5d > 3:

            score += 10

            reasons.append(
                "Short-term momentum"
            )

        if return_20d > 8:

            score += 15

            reasons.append(
                "Strong 20D momentum"
            )

        if return_6m > 20:

            score += 15

            reasons.append(
                "Strong 6M trend"
            )

        # ==========================
        # TREND
        # ==========================

        if price > ma20:

            score += 5

            reasons.append(
                "Above MA20"
            )

        if price > ma50:

            score += 5

            reasons.append(
                "Above MA50"
            )

        # ==========================
        # VOLUME
        # ==========================

        if volume_ratio > 2:

            score += 15

            reasons.append(
                "Volume surge"
            )

        elif volume_ratio > 1.3:

            score += 8

            reasons.append(
                "Elevated volume"
            )

        # ==========================
        # FUNDAMENTALS
        # ==========================

        if (
            revenue_growth is not None
            and revenue_growth > 0.15
        ):

            score += 10

            reasons.append(
                "Revenue growth"
            )

        if (
            earnings_growth is not None
            and earnings_growth > 0.15
        ):

            score += 10

            reasons.append(
                "Earnings growth"
            )

        if (
            profit_margin is not None
            and profit_margin > 0.15
        ):

            score += 5

            reasons.append(
                "Profitability"
            )

        return {

            "Ticker": ticker,

            "Price": round(
                price,
                2
            ),

            "5D": round(
                return_5d,
                2
            ),

            "20D": round(
                return_20d,
                2
            ),

            "6M": round(
                return_6m,
                2
            ),

            "Volume": round(
                volume_ratio,
                2
            ),

            "Revenue Growth":
                revenue_growth,

            "Earnings Growth":
                earnings_growth,

            "Margin":
                profit_margin,

            "Forward PE":
                forward_pe,

            "Market Cap":
                market_cap,

            "Score":
                min(
                    score,
                    100
                ),

            "Reasons":
                ", ".join(
                    reasons
                )
        }

    except Exception as error:

        print(
            f"{ticker}: {error}"
        )

        return None