import yfinance as yf
import pandas as pd


# ============================================================
# JARVIS CAPITAL ROTATION RESEARCH ENGINE
# ============================================================

THEMES = {

    "AI Infrastructure": {
        "etf": "AIQ",
        "description": "AI, compute, software and infrastructure"
    },

    "Semiconductors": {
        "etf": "SOXX",
        "description": "Chips, memory, equipment and semiconductor infrastructure"
    },

    "Power / Grid": {
        "etf": "GRID",
        "description": "Electric grid, transmission and power infrastructure"
    },

    "Energy": {
        "etf": "XLE",
        "description": "Traditional energy and energy infrastructure"
    },

    "Nuclear": {
        "etf": "URA",
        "description": "Uranium and nuclear ecosystem"
    },

    "Copper / Metals": {
        "etf": "COPX",
        "description": "Copper miners and copper ecosystem"
    },

    "Critical Minerals": {
        "etf": "REMX",
        "description": "Rare earths and strategic minerals"
    },

    "Robotics": {
        "etf": "BOTZ",
        "description": "Robotics and automation"
    },

    "Aerospace / Defense": {
        "etf": "ITA",
        "description": "Defense and aerospace"
    },

    "Biotech": {
        "etf": "XBI",
        "description": "Biotechnology"
    },

    "Clean Energy": {
        "etf": "ICLN",
        "description": "Renewables and clean energy"
    },

    "Energy Storage": {
        "etf": "LIT",
        "description": "Batteries and energy storage"
    },

    "Water Infrastructure": {
        "etf": "PHO",
        "description": "Water infrastructure"
    },
}


# ============================================================
# SECOND-ORDER BENEFICIARY MAP
# ============================================================

ROTATION_MAP = {

    "AI Infrastructure": [
        "Power / Grid",
        "Energy",
        "Nuclear",
        "Copper / Metals",
        "Critical Minerals",
        "Energy Storage",
    ],

    "Semiconductors": [
        "AI Infrastructure",
        "Power / Grid",
        "Copper / Metals",
        "Critical Minerals",
    ],

    "Power / Grid": [
        "Copper / Metals",
        "Energy",
        "Nuclear",
        "Energy Storage",
    ],

    "Nuclear": [
        "Uranium",
        "Power / Grid",
        "Energy",
    ],

    "Copper / Metals": [
        "Power / Grid",
        "AI Infrastructure",
        "Defense",
        "Energy",
    ],

    "Robotics": [
        "Semiconductors",
        "AI Infrastructure",
        "Critical Minerals",
    ],

    "Aerospace / Defense": [
        "Critical Minerals",
        "Energy",
        "Semiconductors",
    ],
}


# ============================================================
# GET ETF DATA
# ============================================================

def get_theme_data(ticker):

    try:

        data = yf.download(
            ticker,
            period="6mo",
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

        close = data["Close"]

        volume = data["Volume"]

        if len(close) < 30:

            return None

        current = float(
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
            current / price_5d - 1
        ) * 100

        return_20d = (
            current / price_20d - 1
        ) * 100

        return_60d = (
            current / price_60d - 1
        ) * 100

        ma20 = float(
            close.rolling(20).mean().iloc[-1]
        )

        ma50 = float(
            close.rolling(50).mean().iloc[-1]
        )

        average_volume = float(
            volume.tail(20).mean()
        )

        current_volume = float(
            volume.iloc[-1]
        )

        volume_ratio = (
            current_volume
            / average_volume
            if average_volume > 0
            else 0
        )

        return {
            "price": current,
            "return_5d": return_5d,
            "return_20d": return_20d,
            "return_60d": return_60d,
            "ma20": ma20,
            "ma50": ma50,
            "volume_ratio": volume_ratio,
        }

    except Exception as error:

        print(
            f"Error loading {ticker}: {error}"
        )

        return None


# ============================================================
# CALCULATE ROTATION SCORE
# ============================================================

def calculate_rotation_score(data):

    score = 0

    reasons = []

    # ----------------------------------------
    # SHORT TERM MOMENTUM
    # ----------------------------------------

    if data["return_5d"] > 3:

        score += 10

        reasons.append(
            "5D momentum accelerating"
        )

    elif data["return_5d"] > 1:

        score += 5

        reasons.append(
            "Positive short-term momentum"
        )

    # ----------------------------------------
    # MEDIUM TERM MOMENTUM
    # ----------------------------------------

    if data["return_20d"] > 8:

        score += 20

        reasons.append(
            "Strong 20D momentum"
        )

    elif data["return_20d"] > 3:

        score += 10

        reasons.append(
            "Positive 20D momentum"
        )

    # ----------------------------------------
    # LONGER TREND
    # ----------------------------------------

    if data["return_60d"] > 15:

        score += 20

        reasons.append(
            "Strong 6M trend"
        )

    elif data["return_60d"] > 5:

        score += 10

        reasons.append(
            "Positive 6M trend"
        )

    # ----------------------------------------
    # MOVING AVERAGES
    # ----------------------------------------

    if data["price"] > data["ma20"]:

        score += 10

        reasons.append(
            "Above MA20"
        )

    if data["price"] > data["ma50"]:

        score += 10

        reasons.append(
            "Above MA50"
        )

    # ----------------------------------------
    # CAPITAL / VOLUME SIGNAL
    # ----------------------------------------

    if data["volume_ratio"] > 2:

        score += 20

        reasons.append(
            "Capital/volume surge"
        )

    elif data["volume_ratio"] > 1.3:

        score += 10

        reasons.append(
            "Elevated volume"
        )

    return min(score, 100), reasons


# ============================================================
# RESEARCH THEMES
# ============================================================

def research_themes():

    results = []

    print()
    print(
        "Scanning capital rotation..."
    )
    print()

    for theme, info in THEMES.items():

        print(
            f"Researching {theme}..."
        )

        data = get_theme_data(
            info["etf"]
        )

        if data is None:

            continue

        score, reasons = (
            calculate_rotation_score(
                data
            )
        )

        results.append({

            "Theme": theme,

            "ETF": info["etf"],

            "Score": score,

            "5D": round(
                data["return_5d"],
                2
            ),

            "20D": round(
                data["return_20d"],
                2
            ),

            "6M": round(
                data["return_60d"],
                2
            ),

            "Volume": round(
                data["volume_ratio"],
                2
            ),

            "Reasons":
                ", ".join(reasons)

        })

    return pd.DataFrame(
        results
    )


# ============================================================
# FIND NEXT ROTATION
# ============================================================

def find_next_rotation(df):

    print()
    print("=" * 100)

    print(
        "             JARVIS NEXT ROTATION"
    )

    print("=" * 100)

    print()

    df = df.sort_values(
        by="Score",
        ascending=False
    )

    for rank, (_, row) in enumerate(
        df.iterrows(),
        start=1
    ):

        print(
            f"{rank:2}. "
            f"{row['Theme']:25} "
            f"{row['Score']:3}/100"
        )

        print(
            f"    5D: {row['5D']:7.2f}% | "
            f"20D: {row['20D']:7.2f}% | "
            f"6M: {row['6M']:7.2f}% | "
            f"Volume: {row['Volume']:.2f}x"
        )

        print(
            f"    Signals: {row['Reasons']}"
        )

        print()

    # ------------------------------------------------
    # FIND STRONG THEMES
    # ------------------------------------------------

    strong = df[
        df["Score"] >= 70
    ]

    print("=" * 100)

    print(
        "POTENTIAL CAPITAL ROTATION THEMES"
    )

    print("=" * 100)

    print()

    for _, row in strong.iterrows():

        theme = row["Theme"]

        print(
            f"🔥 {theme}"
        )

        print(
            f"   Score: {row['Score']}/100"
        )

        if theme in ROTATION_MAP:

            print(
                "   Possible next beneficiaries:"
            )

            for beneficiary in (
                ROTATION_MAP[theme]
            ):

                print(
                    f"      → {beneficiary}"
                )

        print()


# ============================================================
# MAIN
# ============================================================

def main():

    print()
    print("=" * 100)
    print(
        "       J A R V I S  RESEARCH ENGINE V2"
    )
    print(
        "          CAPITAL ROTATION DETECTOR"
    )
    print("=" * 100)

    df = research_themes()

    if df.empty:

        print(
            "No theme data available."
        )

        return

    find_next_rotation(df)

    print("=" * 100)

    print(
        "RESEARCH MODE"
    )

    print(
        "No investment orders are generated."
    )

    print("=" * 100)


if __name__ == "__main__":

    main()