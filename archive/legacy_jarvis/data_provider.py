import yfinance as yf
import pandas as pd


# ============================================================
# JARVIS DATA PROVIDER
# ============================================================


def get_history(
    ticker,
    period="1y",
    interval="1d"
):

    """
    Get historical OHLCV data.

    Centralized wrapper around yfinance.
    """

    try:

        stock = yf.Ticker(
            ticker
        )

        data = stock.history(
            period=period,
            interval=interval,
            auto_adjust=True
        )

        if data.empty:

            print(
                f"No historical data: {ticker}"
            )

            return None

        return data

    except Exception as error:

        print(
            f"History error {ticker}: "
            f"{error}"
        )

        return None


def get_info(ticker):

    """
    Get company information.
    """

    try:

        stock = yf.Ticker(
            ticker
        )

        return stock.info

    except Exception as error:

        print(
            f"Info error {ticker}: "
            f"{error}"
        )

        return {}


def get_options(
    ticker,
    expiration=None
):

    """
    Get options chain.
    """

    try:

        stock = yf.Ticker(
            ticker
        )

        expirations = (
            stock.options
        )

        if not expirations:

            return None

        if expiration is None:

            expiration = (
                expirations[0]
            )

        if expiration not in expirations:

            print(
                f"Invalid expiration: "
                f"{expiration}"
            )

            return None

        return stock.option_chain(
            expiration
        )

    except Exception as error:

        print(
            f"Options error {ticker}: "
            f"{error}"
        )

        return None


def get_current_price(ticker):

    """
    Get latest available price.
    """

    data = get_history(
        ticker,
        period="5d",
        interval="1d"
    )

    if data is None:

        return None

    try:

        return float(
            data["Close"].iloc[-1]
        )

    except Exception:

        return None


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    ticker = "MU"

    print()
    print("=" * 70)
    print("       JARVIS DATA PROVIDER TEST")
    print("=" * 70)

    print()

    print(
        f"Testing {ticker}..."
    )

    data = get_history(
        ticker,
        period="5d"
    )

    if data is not None:

        print()
        print(data)

        print()

        print(
            f"Current price: "
            f"${get_current_price(ticker):.2f}"
        )

    else:

        print(
            "Could not retrieve data."
        )

    print()

    print("=" * 70)