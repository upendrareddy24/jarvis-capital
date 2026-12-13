import yfinance as yf
import pandas as pd
from datetime import datetime


# ============================================================
# JARVIS EVIDENCE ENGINE
# ============================================================

TICKERS = [
    "MU",
    "SNDK",
    "NVDA",
    "AMD",
    "VRT",
    "GEV",
    "ETN",
    "PWR",
    "CCJ",
    "FCX",
    "MP",
    "JOBY",
    "ACHR",
    "RKLB",
]


THEMES = {

    "MU": "AI / Memory",

    "SNDK": "AI / Memory",

    "NVDA": "AI / Semiconductors",

    "AMD": "AI / Semiconductors",

    "VRT": "AI / Data Center Power",

    "GEV": "Power / Grid",

    "ETN": "Power / Grid",

    "PWR": "Power / Grid",

    "CCJ": "Nuclear / Uranium",

    "FCX": "Copper",

    "MP": "Critical Minerals",

    "JOBY": "eVTOL / Air Taxi",

    "ACHR": "eVTOL / Air Taxi",

    "RKLB": "Space",
}


# ============================================================
# COMPANY DATA
# ============================================================

def get_company_data(ticker):

    try:

        stock = yf.Ticker(ticker)

        info = stock.info

        history = stock.history(
            period="1y",
            interval="1d",
            auto_adjust=True,
            
        )

        if history.empty:

            return None

        close = history["Close"]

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

        return {

            "name":
                info.get(
                    "longName",
                    ticker
                ),

            "sector":
                info.get(
                    "sector",
                    "Unknown"
                ),

            "industry":
                info.get(
                    "industry",
                    "Unknown"
                ),

            "market_cap":
                info.get(
                    "marketCap"
                ),

            "revenue_growth":
                info.get(
                    "revenueGrowth"
                ),

            "earnings_growth":
                info.get(
                    "earningsGrowth"
                ),

            "profit_margin":
                info.get(
                    "profitMargins"
                ),

            "forward_pe":
                info.get(
                    "forwardPE"
                ),

            "price":
                current_price,

            "return_20d":
                return_20d,

            "return_60d":
                return_60d,

        }

    except Exception as error:

        print(
            f"Company data error "
            f"{ticker}: {error}"
        )

        return None


# ============================================================
# SCORE COMPANY
# ============================================================

def calculate_company_score(data):

    score = 0

    if (
        data["revenue_growth"]
        is not None
        and data["revenue_growth"] > 0.20
    ):

        score += 25

    elif (
        data["revenue_growth"]
        is not None
        and data["revenue_growth"] > 0.10
    ):

        score += 12

    if (
        data["earnings_growth"]
        is not None
        and data["earnings_growth"] > 0.20
    ):

        score += 25

    elif (
        data["earnings_growth"]
        is not None
        and data["earnings_growth"] > 0.10
    ):

        score += 12

    if (
        data["profit_margin"]
        is not None
        and data["profit_margin"] > 0.15
    ):

        score += 15

    if data["return_20d"] > 10:

        score += 15

    elif data["return_20d"] > 5:

        score += 8

    if data["return_60d"] > 20:

        score += 20

    elif data["return_60d"] > 10:

        score += 10

    return min(
        score,
        100
    )


# ============================================================
# GENERATE DOSSIER
# ============================================================

def generate_dossier(
    ticker,
    data,
    score
):

    theme = THEMES.get(
        ticker,
        "Unknown"
    )

    print()

    print("=" * 100)

    print(
        f"                 JARVIS RESEARCH DOSSIER"
    )

    print("=" * 100)

    print()

    print(
        f"Ticker:       {ticker}"
    )

    print(
        f"Company:      {data['name']}"
    )

    print(
        f"Theme:        {theme}"
    )

    print(
        f"Sector:       {data['sector']}"
    )

    print(
        f"Industry:     {data['industry']}"
    )

    print()

    print(
        "---------------- COMPANY ----------------"
    )

    print()

    print(
        f"Price:        "
        f"${data['price']:.2f}"
    )

    print(
        f"20D return:   "
        f"{data['return_20d']:.2f}%"
    )

    print(
        f"60D return:   "
        f"{data['return_60d']:.2f}%"
    )

    if data["market_cap"]:

        print(
            f"Market cap:   "
            f"${data['market_cap']:,.0f}"
        )

    print()

    print(
        "---------------- FUNDAMENTALS ----------------"
    )

    print()

    if data["revenue_growth"] is not None:

        print(
            f"Revenue growth: "
            f"{data['revenue_growth'] * 100:.2f}%"
        )

    else:

        print(
            "Revenue growth: N/A"
        )

    if data["earnings_growth"] is not None:

        print(
            f"Earnings growth: "
            f"{data['earnings_growth'] * 100:.2f}%"
        )

    else:

        print(
            "Earnings growth: N/A"
        )

    if data["profit_margin"] is not None:

        print(
            f"Profit margin: "
            f"{data['profit_margin'] * 100:.2f}%"
        )

    else:

        print(
            "Profit margin: N/A"
        )

    if data["forward_pe"]:

        print(
            f"Forward P/E: "
            f"{data['forward_pe']:.2f}"
        )

    else:

        print(
            "Forward P/E: N/A"
        )

    print()

    print(
        "---------------- JARVIS SCORE ----------------"
    )

    print()

    print(
        f"Company score: "
        f"{score}/100"
    )

    print()

    print(
        "---------------- RESEARCH QUESTIONS ----------------"
    )

    print()

    print(
        "1. Why is capital entering this theme?"
    )

    print(
        "2. What bottleneck is being created?"
    )

    print(
        "3. Is this company a first-order or"
        " second-order beneficiary?"
    )

    print(
        "4. What changed recently?"
    )

    print(
        "5. What catalyst could accelerate the move?"
    )

    print(
        "6. What would invalidate the thesis?"
    )

    print(
        "7. Are expectations already priced in?"
    )

    print(
        "8. Are options liquid enough for an"
        " asymmetric strategy?"
    )

    print()

    print(
        "---------------- STATUS ----------------"
    )

    if score >= 80:

        status = (
            "HIGH PRIORITY RESEARCH"
        )

    elif score >= 65:

        status = (
            "WATCHLIST"
        )

    else:

        status = (
            "LOW PRIORITY"
        )

    print(
        status
    )

    print()

    print(
        "Research date:"
        f" {datetime.now()}"
    )

    print()

    print(
        "PAPER / RESEARCH MODE"
    )

    print("=" * 100)


# ============================================================
# MAIN
# ============================================================

def main():

    print()

    print(
        "JARVIS Evidence Engine"
    )

    print()

    for ticker in TICKERS:

        print(
            f"Researching {ticker}..."
        )

        data = get_company_data(
            ticker
        )

        if data is None:

            continue

        score = calculate_company_score(
            data
        )

        generate_dossier(
            ticker,
            data,
            score
        )


if __name__ == "__main__":

    main()