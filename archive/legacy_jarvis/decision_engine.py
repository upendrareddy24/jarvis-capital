"""
JARVIS DECISION ENGINE V2

Purpose:
    Combine theme, early-move, catalyst, market and risk signals
    into one normalized opportunity score.

Mode:
    PAPER / RESEARCH ONLY

This module does NOT place trades.
"""

from datetime import datetime


# ============================================================
# CONFIGURATION
# ============================================================

TOP_CANDIDATES = 20

MIN_RESEARCH_SCORE = 60


# ============================================================
# THEME -> STOCK MAPPING
# ============================================================

THEME_MAP = {

    "Power / Grid": [
        "GEV",
        "ETN",
        "PWR",
        "VRT",
    ],

    "Data Centers": [
        "NVDA",
        "VRT",
        "ETN",
        "GEV",
        "PWR",
        "MRVL",
        "AVGO",
    ],

    "Nuclear": [
        "CCJ",
        "UEC",
        "OKLO",
        "SMR",
    ],

    "Copper": [
        "FCX",
        "COPX",
    ],

    "Semiconductors": [
        "NVDA",
        "AMD",
        "AVGO",
        "MU",
        "SNDK",
        "MRVL",
        "AMAT",
        "LRCX",
        "KLAC",
    ],

    "Energy Storage": [
        "TSLA",
    ],

    "Critical Minerals": [
        "MP",
        "FCX",
        "UEC",
    ],

    "AI": [
        "NVDA",
        "AMD",
        "AVGO",
        "PLTR",
        "MRVL",
        "CRWD",
    ],

    "Defense": [
        "RKLB",
        "GEV",
    ],

    "Space": [
        "RKLB",
        "ASTS",
    ],

    "Robotics": [
        "TSLA",
        "PLTR",
    ],

    "Biotech": [
        "LLY",
        "NVO",
    ],

    "Quantum": [
        "IONQ",
    ],

    "eVTOL / Air Taxi": [
        "JOBY",
        "ACHR",
    ],

}


# ============================================================
# HELPERS
# ============================================================

def safe_float(
    value,
    default=0.0
):

    try:

        if value is None:

            return default

        return float(value)

    except Exception:

        return default


def clamp(
    value,
    minimum=0,
    maximum=100
):

    return max(
        minimum,
        min(
            maximum,
            value
        )
    )


# ============================================================
# THEME LOOKUP
# ============================================================

def get_themes(
    ticker
):

    ticker = ticker.upper()

    themes = []

    for theme, tickers in THEME_MAP.items():

        if ticker in tickers:

            themes.append(
                theme
            )

    return themes


# ============================================================
# THEME SCORE
# ============================================================

def get_theme_score(
    ticker,
    theme_scores
):

    themes = get_themes(
        ticker
    )

    if not themes:

        return 0

    scores = []

    for theme in themes:

        scores.append(
            safe_float(
                theme_scores.get(
                    theme,
                    0
                )
            )
        )

    if not scores:

        return 0

    return max(
        scores
    )


# ============================================================
# CATALYST NORMALIZATION
# ============================================================

def calculate_catalyst_score(
    catalyst
):

    if not catalyst:

        return 0

    raw_score = safe_float(
        catalyst.get(
            "score",
            0
        )
    )

    # --------------------------------------------------------
    # Your catalyst agent currently produces a smaller
    # score range than the 0-100 scale used by the
    # Decision Engine.
    #
    # Normalize approximately:
    #
    # 0  -> 0
    # 16 -> 45.7
    # 23 -> 65.7
    # 28 -> 80.0
    # 31 -> 88.6
    # 35 -> 100
    # --------------------------------------------------------

    if raw_score <= 35:

        normalized = (
            raw_score
            / 35
            * 100
        )

    else:

        normalized = 100

    return clamp(
        normalized
    )


# ============================================================
# EARLY MOVE SCORE
# ============================================================

def calculate_early_score(
    early
):

    if not early:

        return 0

    return clamp(
        safe_float(
            early.get(
                "score",
                0
            )
        )
    )


# ============================================================
# MARKET SCORE
# ============================================================

def calculate_market_score(
    market
):

    if not market:

        return 0

    return clamp(
        safe_float(
            market.get(
                "score",
                0
            )
        )
    )


# ============================================================
# RISK QUALITY
# ============================================================

def calculate_risk_quality(
    early,
    market
):

    score = 50.0

    # --------------------------------------------------------
    # LONG-TERM TREND
    # --------------------------------------------------------

    if market:

        if market.get(
            "above_ma200",
            False
        ):

            score += 15

    # --------------------------------------------------------
    # RSI
    # --------------------------------------------------------

    rsi = safe_float(
        market.get(
            "rsi",
            0
        )
    )

    if rsi:

        if rsi >= 85:

            score -= 25

        elif rsi >= 80:

            score -= 18

        elif rsi >= 75:

            score -= 10

        elif 45 <= rsi <= 65:

            score += 10

    # --------------------------------------------------------
    # VOLATILITY
    # --------------------------------------------------------

    volatility = safe_float(
        early.get(
            "volatility",
            0
        )
    )

    if volatility >= 10:

        score -= 20

    elif volatility >= 8:

        score -= 12

    elif volatility >= 6:

        score -= 5

    elif 2 <= volatility <= 5:

        score += 5

    return clamp(
        score
    )


# ============================================================
# CONVERGENCE
# ============================================================

def calculate_convergence(
    theme_score,
    early_score,
    catalyst_score,
    market_score
):

    active_agents = 0

    # Theme confirmation

    if theme_score >= 70:

        active_agents += 1

    # Early-move confirmation

    if early_score >= 50:

        active_agents += 1

    # Catalyst confirmation

    if catalyst_score >= 50:

        active_agents += 1

    # Market confirmation

    if market_score >= 60:

        active_agents += 1

    # --------------------------------------------------------
    # CONVERGENCE BONUS
    # --------------------------------------------------------

    bonus_map = {

        0: 0,

        1: 0,

        2: 5,

        3: 10,

        4: 15,

    }

    bonus = bonus_map.get(
        active_agents,
        15
    )

    return (
        bonus,
        active_agents
    )


# ============================================================
# FINAL SCORE
# ============================================================

def calculate_final_score(
    theme_score,
    early_score,
    catalyst_score,
    market_score,
    convergence_bonus,
    risk_score
):

    # --------------------------------------------------------
    # WEIGHTS
    #
    # Theme          25%
    # Early Move     20%
    # Catalyst       20%
    # Market         15%
    # Convergence    10%
    # Risk           10%
    # --------------------------------------------------------

    score = (

        theme_score * 0.25

        + early_score * 0.20

        + catalyst_score * 0.20

        + market_score * 0.15

        + convergence_bonus * 0.10

        + risk_score * 0.10

    )

    return round(
        clamp(score),
        2
    )


# ============================================================
# CLASSIFICATION
# ============================================================

def classify(
    score
):

    if score >= 85:

        return (
            "🔥 EXCEPTIONAL CONVERGENCE"
        )

    elif score >= 75:

        return (
            "🟢 STRONG CANDIDATE"
        )

    elif score >= 65:

        return (
            "🟡 RESEARCH CANDIDATE"
        )

    elif score >= 55:

        return (
            "⚪ WATCH"
        )

    else:

        return (
            "🔴 LOW PRIORITY"
        )


# ============================================================
# STYLE
# ============================================================

def determine_style(
    score,
    volatility,
    catalyst_score,
    early_score
):

    volatility = safe_float(
        volatility
    )

    # Very strong convergence + high volatility
    if score >= 85:

        if volatility >= 6:

            return (
                "EXPLOSIVE / SPECULATIVE"
            )

        return (
            "SWING / INVESTING"
        )

    # Strong early move
    if early_score >= 65:

        return "SWING"

    # Strong catalyst
    if catalyst_score >= 70:

        return "EVENT / CATALYST"

    # High volatility
    if volatility >= 6:

        return "SPECULATIVE"

    return "WATCH"


# ============================================================
# BUILD ONE CANDIDATE
# ============================================================

def build_candidate(
    ticker,
    theme_scores,
    early_data,
    catalyst_data,
    market_data
):

    ticker = ticker.upper()

    early = early_data.get(
        ticker,
        {}
    )

    catalyst = catalyst_data.get(
        ticker,
        {}
    )

    market = market_data.get(
        ticker,
        {}
    )

    # --------------------------------------------------------
    # COMPONENT SCORES
    # --------------------------------------------------------

    theme_score = (
        get_theme_score(
            ticker,
            theme_scores
        )
    )

    early_score = (
        calculate_early_score(
            early
        )
    )

    catalyst_score = (
        calculate_catalyst_score(
            catalyst
        )
    )

    market_score = (
        calculate_market_score(
            market
        )
    )

    # --------------------------------------------------------
    # CONVERGENCE
    # --------------------------------------------------------

    convergence_bonus, agent_count = (
        calculate_convergence(
            theme_score,
            early_score,
            catalyst_score,
            market_score
        )
    )

    # --------------------------------------------------------
    # RISK
    # --------------------------------------------------------

    risk_score = (
        calculate_risk_quality(
            early,
            market
        )
    )

    # --------------------------------------------------------
    # FINAL SCORE
    # --------------------------------------------------------

    final_score = (
        calculate_final_score(
            theme_score,
            early_score,
            catalyst_score,
            market_score,
            convergence_bonus,
            risk_score
        )
    )

    # --------------------------------------------------------
    # STYLE
    # --------------------------------------------------------

    volatility = safe_float(
        early.get(
            "volatility",
            0
        )
    )

    style = determine_style(
        final_score,
        volatility,
        catalyst_score,
        early_score
    )

    # --------------------------------------------------------
    # PRICE
    # --------------------------------------------------------

    price = market.get(
        "price",
        early.get(
            "price",
            0
        )
    )

    # --------------------------------------------------------
    # RESULT
    # --------------------------------------------------------

    return {

        "ticker":
            ticker,

        "score":
            final_score,

        "classification":
            classify(
                final_score
            ),

        "style":
            style,

        "themes":
            get_themes(
                ticker
            ),

        "theme_score":
            round(
                theme_score,
                2
            ),

        "early_score":
            round(
                early_score,
                2
            ),

        "catalyst_score":
            round(
                catalyst_score,
                2
            ),

        "market_score":
            round(
                market_score,
                2
            ),

        "risk_score":
            round(
                risk_score,
                2
            ),

        "convergence_bonus":
            convergence_bonus,

        "agent_count":
            agent_count,

        "price":
            safe_float(
                price
            ),

        "rsi":
            safe_float(
                market.get(
                    "rsi",
                    0
                )
            ),

        "volatility":
            volatility,

        "catalyst":
            catalyst.get(
                "headline",
                ""
            ),

    }


# ============================================================
# RANK CANDIDATES
# ============================================================

def rank_candidates(
    theme_scores,
    early_data,
    catalyst_data,
    market_data
):

    all_tickers = set()

    # Theme universe
    for tickers in THEME_MAP.values():

        all_tickers.update(
            tickers
        )

    # Dynamic agent outputs
    all_tickers.update(
        early_data.keys()
    )

    all_tickers.update(
        catalyst_data.keys()
    )

    all_tickers.update(
        market_data.keys()
    )

    candidates = []

    for ticker in all_tickers:

        candidate = build_candidate(

            ticker,

            theme_scores,

            early_data,

            catalyst_data,

            market_data

        )

        candidates.append(
            candidate
        )

    candidates.sort(
        key=lambda x: x["score"],
        reverse=True
    )

    return candidates


# ============================================================
# NEXT ROTATION ANALYSIS
# ============================================================

def analyze_rotation(
    candidates,
    theme_scores
):

    rotation = []

    sorted_themes = sorted(
        theme_scores.items(),
        key=lambda x: x[1],
        reverse=True
    )

    for theme, theme_score in sorted_themes:

        if theme_score < 70:

            continue

        theme_tickers = (
            THEME_MAP.get(
                theme,
                []
            )
        )

        theme_candidates = [

            candidate

            for candidate in candidates

            if candidate["ticker"]
            in theme_tickers

        ]

        if not theme_candidates:

            continue

        theme_candidates.sort(
            key=lambda x: x["score"],
            reverse=True
        )

        leaders = theme_candidates[:3]

        # Average early-move score
        avg_early = sum(
            c["early_score"]
            for c in leaders
        ) / len(
            leaders
        )

        # Average market score
        avg_market = sum(
            c["market_score"]
            for c in leaders
        ) / len(
            leaders
        )

        # Determine rotation phase
        if avg_early >= 70:

            phase = (
                "🔥 ACTIVE / MOVING"
            )

        elif avg_early >= 45:

            phase = (
                "🟢 DEVELOPING"
            )

        elif avg_market >= 60:

            phase = (
                "🟡 EARLY / WATCH"
            )

        else:

            phase = (
                "⚪ THEME ONLY"
            )

        rotation.append({

            "theme":
                theme,

            "theme_score":
                theme_score,

            "phase":
                phase,

            "leaders":
                leaders,

            "avg_early":
                round(
                    avg_early,
                    2
                ),

            "avg_market":
                round(
                    avg_market,
                    2
                ),

        })

    return rotation


# ============================================================
# DISPLAY ROTATION
# ============================================================

def display_rotation(
    rotation
):

    print()

    print(
        "=" * 110
    )

    print(
        "             JARVIS NEXT MONEY ROTATION"
    )

    print(
        "=" * 110
    )

    print()

    for item in rotation[:10]:

        print(
            f"{item['theme']:<25}"
            f" | Theme "
            f"{item['theme_score']:>6.2f}"
            f" | Early "
            f"{item['avg_early']:>6.2f}"
            f" | Market "
            f"{item['avg_market']:>6.2f}"
        )

        print(
            f"    Phase: "
            f"{item['phase']}"
        )

        print(
            "    Candidates: "
            + ", ".join(
                c["ticker"]
                for c in item["leaders"]
            )
        )

        print()


# ============================================================
# DISPLAY MAIN REPORT
# ============================================================

def display_report(
    candidates,
    theme_scores
):

    print()

    print(
        "=" * 110
    )

    print(
        "                  J A R V I S"
    )

    print(
        "              DECISION ENGINE V2"
    )

    print(
        "=" * 110
    )

    print()

    print(
        f"Generated: {datetime.now()}"
    )

    print(
        "Mode: PAPER / RESEARCH"
    )

    print()

    # --------------------------------------------------------
    # THEMES
    # --------------------------------------------------------

    print(
        "TOP CAPITAL ROTATION THEMES"
    )

    print()

    sorted_themes = sorted(
        theme_scores.items(),
        key=lambda x: x[1],
        reverse=True
    )

    for index, (
        theme,
        score
    ) in enumerate(
        sorted_themes[:10],
        start=1
    ):

        print(
            f"{index:2}. "
            f"{theme:<25}"
            f"{score:>7.2f}/100"
        )

    # --------------------------------------------------------
    # ROTATION
    # --------------------------------------------------------

    rotation = analyze_rotation(
        candidates,
        theme_scores
    )

    display_rotation(
        rotation
    )

    # --------------------------------------------------------
    # OPPORTUNITIES
    # --------------------------------------------------------

    print()

    print(
        "=" * 110
    )

    print(
        "                 TOP JARVIS OPPORTUNITIES"
    )

    print(
        "=" * 110
    )

    print()

    displayed = 0

    for index, candidate in enumerate(
        candidates,
        start=1
    ):

        if (
            candidate["score"]
            < MIN_RESEARCH_SCORE
        ):

            continue

        if displayed >= TOP_CANDIDATES:

            break

        displayed += 1

        print(
            f"#{displayed:<2} "
            f"{candidate['ticker']:<6}"
            f" | "
            f"{candidate['score']:>6.2f}/100"
            f" | "
            f"{candidate['classification']}"
        )

        print(
            f"     Style: "
            f"{candidate['style']}"
        )

        print(
            f"     Themes: "
            f"{', '.join(candidate['themes'])}"
        )

        print(
            f"     Theme: "
            f"{candidate['theme_score']:.1f}"
            f" | Early: "
            f"{candidate['early_score']:.1f}"
            f" | Catalyst: "
            f"{candidate['catalyst_score']:.1f}"
            f" | Market: "
            f"{candidate['market_score']:.1f}"
        )

        print(
            f"     Convergence: "
            f"{candidate['agent_count']}/4"
            f" agents"
            f" | Bonus +"
            f"{candidate['convergence_bonus']}"
        )

        print(
            f"     Risk quality: "
            f"{candidate['risk_score']:.1f}"
        )

        if candidate["price"]:

            print(
                f"     Price: "
                f"${candidate['price']:.2f}"
            )

        if candidate["rsi"]:

            print(
                f"     RSI: "
                f"{candidate['rsi']:.2f}"
            )

        if candidate["volatility"]:

            print(
                f"     Volatility: "
                f"{candidate['volatility']:.2f}%"
            )

        if candidate["catalyst"]:

            print(
                f"     Catalyst: "
                f"{candidate['catalyst'][:160]}"
            )

        print()

    # --------------------------------------------------------
    # TOP CONVICTION
    # --------------------------------------------------------

    print(
        "=" * 110
    )

    print(
        "                 JARVIS CONVICTION"
    )

    print(
        "=" * 110
    )

    qualifying = [

        candidate

        for candidate in candidates

        if candidate["score"]
        >= MIN_RESEARCH_SCORE

    ]

    if qualifying:

        top = qualifying[0]

        print()

        print(
            f"TOP CANDIDATE: "
            f"{top['ticker']}"
        )

        print(
            f"CONVICTION: "
            f"{top['score']}/100"
        )

        print(
            f"STYLE: "
            f"{top['style']}"
        )

        print(
            f"THEMES: "
            f"{', '.join(top['themes'])}"
        )

        print(
            f"AGENT CONVERGENCE: "
            f"{top['agent_count']}/4"
        )

        print()

    else:

        print()

        print(
            "NO HIGH-CONFIDENCE OPPORTUNITY."
        )

        print(
            "JARVIS recommends continued observation."
        )

        print()

    # --------------------------------------------------------
    # DISCLAIMER
    # --------------------------------------------------------

    print(
        "=" * 110
    )

    print(
        "PAPER / RESEARCH MODE"
    )

    print(
        "This engine ranks research opportunities."
    )

    print(
        "It does not predict future prices."
    )

    print(
        "It does not submit orders."
    )

    print(
        "Options can lose 100% of premium."
    )

    print(
        "=" * 110
    )


# ============================================================
# DEMO DATA
# ============================================================

def demo_run():

    # --------------------------------------------------------
    # THEME DATA FROM YOUR CURRENT JARVIS RUN
    # --------------------------------------------------------

    theme_scores = {

        "Power / Grid":
            91.80,

        "Data Centers":
            88.40,

        "Nuclear":
            88.00,

        "Copper":
            87.80,

        "Semiconductors":
            87.25,

        "Energy Storage":
            86.90,

        "Critical Minerals":
            86.35,

        "AI":
            85.80,

        "Defense":
            83.80,

        "Space":
            83.80,

        "Robotics":
            83.60,

        "Biotech":
            81.35,

        "Quantum":
            80.70,

        "eVTOL / Air Taxi":
            79.65,

    }

    # --------------------------------------------------------
    # EARLY MOVE DATA
    # --------------------------------------------------------

    early_data = {

        "FCX": {
            "score": 81,
            "price": 76.66,
            "volatility": 3.22,
        },

        "UEC": {
            "score": 75,
            "price": 12.76,
            "volatility": 4.65,
        },

        "COIN": {
            "score": 69,
            "price": 186.49,
            "volatility": 4.94,
        },

        "MSTR": {
            "score": 69,
            "price": 450,
            "volatility": 5.0,
        },

        "PLTR": {
            "score": 65,
            "price": 179.94,
            "volatility": 7.39,
        },

        "TSLA": {
            "score": 62,
            "price": 340,
            "volatility": 4.5,
        },

        "CCJ": {
            "score": 57,
            "price": 102.51,
            "volatility": 2.80,
        },

        "MP": {
            "score": 57,
            "price": 60.05,
            "volatility": 4.93,
        },

        "MRVL": {
            "score": 53,
            "price": 237.04,
            "volatility": 6.17,
        },

        "NVDA": {
            "score": 24,
            "price": 214.72,
            "volatility": 2.40,
        },

        "MU": {
            "score": 20,
            "price": 966.78,
            "volatility": 6.26,
        },

        "SNDK": {
            "score": 27,
            "price": 1596.08,
            "volatility": 9.64,
        },

        "RKLB": {
            "score": 23,
            "price": 72.57,
            "volatility": 4.97,
        },

        "JOBY": {
            "score": 20,
            "price": 7.72,
            "volatility": 4.72,
        },

        "ACHR": {
            "score": 18,
            "price": 3.50,
            "volatility": 5.0,
        },

    }

    # --------------------------------------------------------
    # CATALYST DATA
    # --------------------------------------------------------

    catalyst_data = {

        "GEV": {
            "score": 31,
            "headline":
                "Large backlog and AI / energy catalyst",
        },

        "RKLB": {
            "score": 31,
            "headline":
                "Space Force / defense catalyst",
        },

        "UEC": {
            "score": 28,
            "headline":
                "Uranium supply and energy catalyst",
        },

        "AVGO": {
            "score": 23,
            "headline":
                "AI infrastructure expansion",
        },

        "JOBY": {
            "score": 23,
            "headline":
                "Air taxi regulatory catalyst",
        },

        "ACHR": {
            "score": 23,
            "headline":
                "Air taxi partnership catalyst",
        },

        "NVDA": {
            "score": 18,
            "headline":
                "Earnings and AI demand catalyst",
        },

        "FCX": {
            "score": 16,
            "headline":
                "Copper outlook catalyst",
        },

    }

    # --------------------------------------------------------
    # MARKET DATA
    # --------------------------------------------------------

    market_data = {

        "FCX": {
            "score": 60,
            "price": 76.66,
            "rsi": 68,
            "above_ma200": True,
        },

        "UEC": {
            "score": 55,
            "price": 12.76,
            "rsi": 70,
            "above_ma200": False,
        },

        "COIN": {
            "score": 70,
            "price": 186.49,
            "rsi": 74.94,
            "above_ma200": True,
        },

        "PLTR": {
            "score": 75,
            "price": 179.94,
            "rsi": 79.02,
            "above_ma200": True,
        },

        "CCJ": {
            "score": 55,
            "price": 102.51,
            "rsi": 65,
            "above_ma200": False,
        },

        "MP": {
            "score": 55,
            "price": 60.05,
            "rsi": 65,
            "above_ma200": False,
        },

        "MRVL": {
            "score": 70,
            "price": 237.04,
            "rsi": 64.96,
            "above_ma200": True,
        },

        "NVDA": {
            "score": 50,
            "price": 214.72,
            "rsi": 55,
            "above_ma200": True,
        },

        "MU": {
            "score": 40,
            "price": 966.78,
            "rsi": 50,
            "above_ma200": True,
        },

        "SNDK": {
            "score": 35,
            "price": 1596.08,
            "rsi": 55,
            "above_ma200": False,
        },

        "RKLB": {
            "score": 35,
            "price": 72.57,
            "rsi": 50,
            "above_ma200": False,
        },

    }

    # --------------------------------------------------------
    # RANK
    # --------------------------------------------------------

    candidates = rank_candidates(

        theme_scores,

        early_data,

        catalyst_data,

        market_data

    )

    # --------------------------------------------------------
    # DISPLAY
    # --------------------------------------------------------

    display_report(

        candidates,

        theme_scores

    )


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    demo_run()