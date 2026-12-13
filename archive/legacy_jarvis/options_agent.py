import pandas as pd
import numpy as np

from data_provider import (
    get_current_price,
    get_options
)


# ============================================================
# JARVIS OPTIONS INTELLIGENCE AGENT V3
# ============================================================

TICKERS = [
    "MU",
    "SNDK",
    "NVDA",
    "AMD",
    "AVGO",
    "PLTR",
    "TSLA",
    "COIN",
]

MAX_BUDGET = 1000

EXPIRATIONS_TO_SCAN = 6

CONTRACTS_TO_SHOW = 15

MIN_DELTA = 0.10

MAX_DELTA = 0.90


# ============================================================
# SAFE NUMBER
# ============================================================

def safe_float(value, default=0.0):

    try:

        if value is None:
            return default

        if pd.isna(value):
            return default

        value = float(value)

        if np.isnan(value):
            return default

        return value

    except Exception:

        return default


# ============================================================
# SAFE INTEGER
# ============================================================

def safe_int(value, default=0):

    try:

        if value is None:
            return default

        if pd.isna(value):
            return default

        return int(float(value))

    except Exception:

        return default


# ============================================================
# CURRENT STOCK PRICE
# ============================================================

def get_stock_price(ticker):

    price = get_current_price(
        ticker
    )

    if price is None:

        return None

    return safe_float(
        price
    )


# ============================================================
# BID / ASK SPREAD
# ============================================================

def calculate_spread(
    bid,
    ask
):

    if bid <= 0 or ask <= 0:

        return None

    midpoint = (
        bid + ask
    ) / 2

    if midpoint <= 0:

        return None

    return (
        (ask - bid)
        / midpoint
        * 100
    )


# ============================================================
# DAYS TO EXPIRATION
# ============================================================

def calculate_days(
    expiration
):

    try:

        today = pd.Timestamp.today().normalize()

        exp = pd.Timestamp(
            expiration
        )

        return max(
            (exp - today).days,
            0
        )

    except Exception:

        return 0


# ============================================================
# QUALITY SCORE
# ============================================================

def calculate_quality(
    stock_price,
    strike,
    bid,
    ask,
    volume,
    open_interest,
    iv,
    delta,
    days
):

    score = 0

    reasons = []

    # --------------------------------------------------------
    # DELTA
    # --------------------------------------------------------

    abs_delta = abs(
        delta
    )

    if 0.40 <= abs_delta <= 0.65:

        score += 20

        reasons.append(
            "Useful delta"
        )

    elif 0.25 <= abs_delta <= 0.75:

        score += 12

        reasons.append(
            "Moderate delta"
        )

    elif (
        MIN_DELTA
        <= abs_delta
        <= MAX_DELTA
    ):

        score += 5

        reasons.append(
            "Low/high delta"
        )

    else:

        reasons.append(
            "Delta unavailable"
        )

    # --------------------------------------------------------
    # OPEN INTEREST
    # --------------------------------------------------------

    if open_interest >= 1000:

        score += 15

        reasons.append(
            "Very high OI"
        )

    elif open_interest >= 500:

        score += 12

        reasons.append(
            "High OI"
        )

    elif open_interest >= 100:

        score += 8

        reasons.append(
            "Good OI"
        )

    elif open_interest > 0:

        score += 4

        reasons.append(
            "Some OI"
        )

    else:

        reasons.append(
            "OI unavailable"
        )

    # --------------------------------------------------------
    # VOLUME
    # --------------------------------------------------------

    if volume >= 1000:

        score += 15

        reasons.append(
            "Very high volume"
        )

    elif volume >= 500:

        score += 12

        reasons.append(
            "High volume"
        )

    elif volume >= 100:

        score += 8

        reasons.append(
            "Good volume"
        )

    elif volume > 0:

        score += 4

        reasons.append(
            "Some volume"
        )

    else:

        reasons.append(
            "Volume unavailable"
        )

    # --------------------------------------------------------
    # SPREAD
    # --------------------------------------------------------

    spread = calculate_spread(
        bid,
        ask
    )

    if spread is not None:

        if spread <= 5:

            score += 15

            reasons.append(
                "Tight spread"
            )

        elif spread <= 10:

            score += 10

            reasons.append(
                "Reasonable spread"
            )

        elif spread <= 20:

            score += 5

            reasons.append(
                "Wide spread"
            )

        else:

            reasons.append(
                "Very wide spread"
            )

    else:

        reasons.append(
            "Spread unavailable"
        )

    # --------------------------------------------------------
    # IV
    # --------------------------------------------------------

    if iv > 0:

        if iv <= 0.50:

            score += 15

            reasons.append(
                "Moderate IV"
            )

        elif iv <= 0.80:

            score += 10

            reasons.append(
                "Elevated IV"
            )

        elif iv <= 1.20:

            score += 5

            reasons.append(
                "High IV"
            )

        else:

            reasons.append(
                "Extreme IV"
            )

    else:

        reasons.append(
            "IV unavailable"
        )

    # --------------------------------------------------------
    # TIME
    # --------------------------------------------------------

    if 45 <= days <= 180:

        score += 10

        reasons.append(
            "Useful time"
        )

    elif 21 <= days < 45:

        score += 7

        reasons.append(
            "Moderate time"
        )

    elif days > 180:

        score += 5

        reasons.append(
            "Long dated"
        )

    elif days > 0:

        score += 2

        reasons.append(
            "Short dated"
        )

    return min(
        score,
        100
    ), reasons


# ============================================================
# BREAKEVEN
# ============================================================

def calculate_breakeven(
    strike,
    premium,
    option_type
):

    if option_type == "CALL":

        return (
            strike + premium
        )

    return (
        strike - premium
    )


# ============================================================
# EXPIRATION PAYOFF
# ============================================================

def calculate_expiration_profit(
    option_type,
    strike,
    premium,
    future_price,
    contracts
):

    if option_type == "CALL":

        intrinsic = max(
            future_price - strike,
            0
        )

    else:

        intrinsic = max(
            strike - future_price,
            0
        )

    profit_per_share = (
        intrinsic - premium
    )

    return (
        profit_per_share
        * 100
        * contracts
    )


# ============================================================
# STOCK PRICE SCENARIOS
# ============================================================

def generate_scenarios(
    option_type,
    stock_price,
    strike,
    premium,
    contracts
):

    moves = [
        -50,
        -25,
        -10,
        0,
        10,
        25,
        50,
        100
    ]

    scenarios = {}

    for move in moves:

        future_price = (
            stock_price
            * (
                1
                + move / 100
            )
        )

        profit = (
            calculate_expiration_profit(
                option_type,
                strike,
                premium,
                future_price,
                contracts
            )
        )

        scenarios[
            f"{move:+d}%"
        ] = round(
            profit,
            2
        )

    return scenarios


# ============================================================
# PREMIUM MULTIPLE SCENARIOS
# ============================================================

def premium_scenarios(
    premium,
    contracts
):

    initial_cost = (
        premium
        * 100
        * contracts
    )

    scenarios = {}

    for multiple in [
        2,
        3,
        5,
        10
    ]:

        future_value = (
            initial_cost
            * multiple
        )

        profit = (
            future_value
            - initial_cost
        )

        scenarios[
            f"{multiple}x"
        ] = round(
            profit,
            2
        )

    return scenarios


# ============================================================
# SELECT RELEVANT STRIKES
# ============================================================

def select_strikes(
    chain,
    stock_price
):

    if chain is None:

        return pd.DataFrame()

    if "strike" not in chain.columns:

        return pd.DataFrame()

    data = chain.copy()

    data["strike_distance"] = (
        (
            data["strike"]
            - stock_price
        ).abs()
        / stock_price
        * 100
    )

    # Keep strikes reasonably close to current price.
    data = data[
        data["strike_distance"]
        <= 30
    ]

    data = data.sort_values(
        "strike_distance"
    )

    return data.head(
        40
    )


# ============================================================
# ANALYZE TICKER
# ============================================================

def analyze_ticker(
    ticker
):

    print(
        f"Checking options: {ticker}..."
    )

    stock_price = get_stock_price(
        ticker
    )

    if stock_price is None:

        print(
            f"  Could not get price."
        )

        return []

    opportunities = []

    # --------------------------------------------------------
    # TRY MULTIPLE EXPIRATIONS
    # --------------------------------------------------------

    # We obtain the option chain by asking the data provider
    # for expiration=None first.
    #
    # The provider returns the first available expiration.
    #
    # We therefore also try to discover additional expirations
    # from the ticker only if necessary.
    # --------------------------------------------------------

    try:

        import yfinance as yf

        stock = yf.Ticker(
            ticker
        )

        expirations = list(
            stock.options
        )

    except Exception as error:

        print(
            f"  Could not read expirations: "
            f"{error}"
        )

        expirations = []

    if not expirations:

        print(
            f"  No expirations available."
        )

        return []

    expirations = expirations[
        :EXPIRATIONS_TO_SCAN
    ]

    for expiration in expirations:

        days = calculate_days(
            expiration
        )

        try:

            chain = get_options(
                ticker,
                expiration
            )

            if chain is None:

                continue

            # ------------------------------------------------
            # CALLS
            # ------------------------------------------------

            calls = select_strikes(
                chain.calls,
                stock_price
            )

            # ------------------------------------------------
            # PUTS
            # ------------------------------------------------

            puts = select_strikes(
                chain.puts,
                stock_price
            )

            combined = []

            if not calls.empty:

                calls = calls.copy()

                calls["option_type"] = (
                    "CALL"
                )

                combined.append(
                    calls
                )

            if not puts.empty:

                puts = puts.copy()

                puts["option_type"] = (
                    "PUT"
                )

                combined.append(
                    puts
                )

            if not combined:

                continue

            options = pd.concat(
                combined,
                ignore_index=True
            )

            # ------------------------------------------------
            # PROCESS CONTRACTS
            # ------------------------------------------------

            for _, row in options.iterrows():

                strike = safe_float(
                    row.get(
                        "strike"
                    )
                )

                bid = safe_float(
                    row.get(
                        "bid"
                    )
                )

                ask = safe_float(
                    row.get(
                        "ask"
                    )
                )

                volume = safe_int(
                    row.get(
                        "volume"
                    )
                )

                open_interest = safe_int(
                    row.get(
                        "openInterest"
                    )
                )

                iv = safe_float(
                    row.get(
                        "impliedVolatility"
                    )
                )

                delta = safe_float(
                    row.get(
                        "delta"
                    )
                )

                gamma = safe_float(
                    row.get(
                        "gamma"
                    )
                )

                theta = safe_float(
                    row.get(
                        "theta"
                    )
                )

                vega = safe_float(
                    row.get(
                        "vega"
                    )
                )

                option_type = (
                    row["option_type"]
                )

                # ------------------------------------------------
                # PRICE FALLBACK
                # ------------------------------------------------

                if ask <= 0 and bid > 0:

                    ask = bid

                if ask <= 0:

                    continue

                premium = ask

                contract_cost = (
                    premium * 100
                )

                # ------------------------------------------------
                # $1,000 BUDGET
                # ------------------------------------------------

                if contract_cost > MAX_BUDGET:

                    continue

                contracts = int(
                    MAX_BUDGET
                    // contract_cost
                )

                if contracts < 1:

                    continue

                total_cost = (
                    contract_cost
                    * contracts
                )

                # ------------------------------------------------
                # QUALITY
                # ------------------------------------------------

                quality, reasons = (
                    calculate_quality(
                        stock_price,
                        strike,
                        bid,
                        ask,
                        volume,
                        open_interest,
                        iv,
                        delta,
                        days
                    )
                )

                breakeven = (
                    calculate_breakeven(
                        strike,
                        premium,
                        option_type
                    )
                )

                scenarios = (
                    generate_scenarios(
                        option_type,
                        stock_price,
                        strike,
                        premium,
                        contracts
                    )
                )

                premium_multiples = (
                    premium_scenarios(
                        premium,
                        contracts
                    )
                )

                spread = (
                    calculate_spread(
                        bid,
                        ask
                    )
                )

                distance = (
                    (
                        strike
                        / stock_price
                    ) - 1
                ) * 100

                opportunities.append({

                    "Ticker":
                        ticker,

                    "Type":
                        option_type,

                    "Expiration":
                        expiration,

                    "Days":
                        days,

                    "Stock Price":
                        stock_price,

                    "Strike":
                        strike,

                    "Premium":
                        premium,

                    "Contracts":
                        contracts,

                    "Capital":
                        total_cost,

                    "Max Loss":
                        total_cost,

                    "Breakeven":
                        breakeven,

                    "Bid":
                        bid,

                    "Ask":
                        ask,

                    "Spread":
                        spread,

                    "Volume":
                        volume,

                    "Open Interest":
                        open_interest,

                    "IV":
                        iv,

                    "Delta":
                        delta,

                    "Gamma":
                        gamma,

                    "Theta":
                        theta,

                    "Vega":
                        vega,

                    "Distance %":
                        distance,

                    "Quality":
                        quality,

                    "Reasons":
                        reasons,

                    "Stock Scenarios":
                        scenarios,

                    "Premium Scenarios":
                        premium_multiples
                })

        except Exception as error:

            print(
                f"  Expiration "
                f"{expiration}: "
                f"{error}"
            )

    return opportunities


# ============================================================
# DISPLAY
# ============================================================

def display_results(
    results
):

    print()

    if not results:

        print(
            "=" * 110
        )

        print(
            "NO OPTIONS CANDIDATES FOUND"
        )

        print(
            "=" * 110
        )

        print()

        print(
            "The option chain was reachable, "
            "but no contracts fit the $1,000 "
            "paper budget."
        )

        return

    results = sorted(
        results,
        key=lambda x: x["Quality"],
        reverse=True
    )

    print()

    print("=" * 120)

    print(
        "             J A R V I S"
    )

    print(
        "          OPTIONS INTELLIGENCE V3"
    )

    print("=" * 120)

    print()

    print(
        f"Paper budget: ${MAX_BUDGET:,.2f}"
    )

    print(
        f"Candidates found: {len(results)}"
    )

    print()

    for number, item in enumerate(
        results[
            :CONTRACTS_TO_SHOW
        ],
        start=1
    ):

        print(
            "-" * 120
        )

        print(
            f"#{number} "
            f"{item['Ticker']} "
            f"{item['Type']} "
            f"${item['Strike']:.2f} "
            f"| Exp {item['Expiration']} "
            f"| {item['Days']} days"
        )

        print()

        print(
            f"Stock: "
            f"${item['Stock Price']:.2f}"
        )

        print(
            f"Premium: "
            f"${item['Premium']:.2f}"
        )

        print(
            f"Contracts: "
            f"{item['Contracts']}"
        )

        print(
            f"Paper capital: "
            f"${item['Capital']:,.2f}"
        )

        print(
            f"Maximum loss: "
            f"${item['Max Loss']:,.2f}"
        )

        print(
            f"Breakeven: "
            f"${item['Breakeven']:.2f}"
        )

        print()

        spread_text = (
            "N/A"
            if item["Spread"] is None
            else f"{item['Spread']:.2f}%"
        )

        print(
            f"Bid/Ask: "
            f"${item['Bid']:.2f} / "
            f"${item['Ask']:.2f}"
        )

        print(
            f"Spread: {spread_text}"
        )

        print(
            f"Volume: "
            f"{item['Volume']}"
        )

        print(
            f"Open Interest: "
            f"{item['Open Interest']}"
        )

        print()

        print(
            f"Delta: "
            f"{item['Delta']:.4f}"
        )

        print(
            f"Gamma: "
            f"{item['Gamma']:.5f}"
        )

        print(
            f"Theta: "
            f"{item['Theta']:.5f}"
        )

        print(
            f"Vega: "
            f"{item['Vega']:.5f}"
        )

        print(
            f"IV: "
            f"{item['IV'] * 100:.2f}%"
        )

        print()

        print(
            f"Quality: "
            f"{item['Quality']}/100"
        )

        print(
            "Signals: "
            + ", ".join(
                item["Reasons"]
            )
        )

        print()

        print(
            "STOCK MOVE → PAPER P&L"
        )

        scenarios = (
            item["Stock Scenarios"]
        )

        for move in [
            "-25%",
            "-10%",
            "+0%",
            "+10%",
            "+25%",
            "+50%",
            "+100%"
        ]:

            value = scenarios.get(
                move,
                0
            )

            print(
                f"  {move:>5}: "
                f"${value:+,.2f}"
            )

        print()

        print(
            "OPTION PREMIUM MULTIPLES"
        )

        multiples = (
            item["Premium Scenarios"]
        )

        print(
            f"  2x  → "
            f"${multiples['2x']:+,.2f}"
        )

        print(
            f"  3x  → "
            f"${multiples['3x']:+,.2f}"
        )

        print(
            f"  5x  → "
            f"${multiples['5x']:+,.2f}"
        )

        print(
            f"  10x → "
            f"${multiples['10x']:+,.2f}"
        )

        print()

    print("=" * 120)

    print(
        "PAPER / RESEARCH MODE"
    )

    print(
        "No real orders are submitted."
    )

    print(
        "The maximum loss shown is the premium "
        "paid for the paper position."
    )

    print("=" * 120)


# ============================================================
# MAIN
# ============================================================

def main():

    print()

    print("=" * 120)

    print(
        "                 J A R V I S"
    )

    print(
        "             OPTIONS AGENT V3"
    )

    print("=" * 120)

    print()

    all_results = []

    for ticker in TICKERS:

        results = analyze_ticker(
            ticker
        )

        all_results.extend(
            results
        )

    display_results(
        all_results
    )


if __name__ == "__main__":

    main()