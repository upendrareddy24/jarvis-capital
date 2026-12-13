"""
JARVIS ASYMMETRIC OPPORTUNITY ENGINE V2

Purpose:
    Identify potentially asymmetric research opportunities
    while explicitly distinguishing:

        - Strong evidence
        - Weak evidence
        - Missing data
        - Extended setups
        - Early setups

PAPER / RESEARCH MODE ONLY.
"""

# ============================================================
# HELPERS
# ============================================================

def safe_float(value, default=None):

    try:

        if value is None:
            return default

        if isinstance(value, str):

            if value.strip() == "":
                return default

        return float(value)

    except Exception:

        return default


def clamp(
    value,
    minimum=0,
    maximum=100
):

    if value is None:
        return None

    return max(
        minimum,
        min(
            maximum,
            value
        )
    )


def available(value):

    return value is not None


# ============================================================
# DATA QUALITY
# ============================================================

def calculate_data_quality(
    theme_score,
    early_score,
    catalyst_score,
    market_score,
    extension_score
):

    available_fields = 0

    total_fields = 5

    for value in [

        theme_score,
        early_score,
        catalyst_score,
        market_score,
        extension_score

    ]:

        if available(value):

            available_fields += 1

    return round(

        available_fields
        / total_fields
        * 100,

        2

    )


# ============================================================
# EXTENSION SCORE
# ============================================================

def calculate_extension_score(
    market,
    early
):

    rsi = safe_float(
        market.get(
            "rsi"
        )
    )

    return_5d = safe_float(
        market.get(
            "return_5d"
        )
    )

    if return_5d is None:

        return_5d = safe_float(
            early.get(
                "return_5d"
            )
        )

    return_20d = safe_float(
        market.get(
            "return_20d"
        )
    )

    if return_20d is None:

        return_20d = safe_float(
            early.get(
                "return_20d"
            )
        )

    volatility = safe_float(
        early.get(
            "volatility"
        )
    )

    # --------------------------------------------------------
    # IMPORTANT:
    # If we don't have enough information,
    # return None rather than 100.
    # --------------------------------------------------------

    if (

        rsi is None
        and return_5d is None
        and return_20d is None

    ):

        return None

    score = 70.0

    # --------------------------------------------------------
    # RSI
    # --------------------------------------------------------

    if rsi is not None:

        if rsi >= 85:

            score -= 45

        elif rsi >= 80:

            score -= 35

        elif rsi >= 75:

            score -= 25

        elif rsi >= 70:

            score -= 12

        elif 45 <= rsi <= 65:

            score += 8

    # --------------------------------------------------------
    # 5D MOVE
    # --------------------------------------------------------

    if return_5d is not None:

        if return_5d >= 30:

            score -= 35

        elif return_5d >= 20:

            score -= 25

        elif return_5d >= 10:

            score -= 12

        elif 2 <= return_5d <= 8:

            score += 8

    # --------------------------------------------------------
    # 20D MOVE
    # --------------------------------------------------------

    if return_20d is not None:

        if return_20d >= 50:

            score -= 35

        elif return_20d >= 30:

            score -= 25

        elif return_20d >= 20:

            score -= 15

        elif 5 <= return_20d <= 15:

            score += 8

    # --------------------------------------------------------
    # VOLATILITY
    # --------------------------------------------------------

    if volatility is not None:

        if volatility >= 12:

            score -= 15

        elif volatility >= 9:

            score -= 8

        elif volatility <= 5:

            score += 5

    return clamp(
        score
    )


# ============================================================
# EARLINESS SCORE
# ============================================================

def calculate_earliness_score(
    theme_record,
    early,
    market
):

    theme_early = safe_float(
        theme_record.get(
            "early_stage"
        )
    )

    early_score = safe_float(
        early.get(
            "score"
        )
    )

    market_score = safe_float(
        market.get(
            "score"
        )
    )

    return_5d = safe_float(
        early.get(
            "return_5d"
        )
    )

    return_20d = safe_float(
        early.get(
            "return_20d"
        )
    )

    components = []

    if theme_early is not None:

        components.append(
            (
                theme_early,
                0.45
            )
        )

    if early_score is not None:

        components.append(
            (
                early_score,
                0.30
            )
        )

    if market_score is not None:

        components.append(
            (
                market_score,
                0.25
            )
        )

    if not components:

        return None

    weight_sum = sum(

        weight

        for _, weight in components

    )

    score = sum(

        value * weight

        for value, weight in components

    ) / weight_sum

    # --------------------------------------------------------
    # Reward initial movement.
    # --------------------------------------------------------

    if return_5d is not None:

        if 1 <= return_5d <= 8:

            score += 8

        elif return_5d > 15:

            score -= 10

    if return_20d is not None:

        if 3 <= return_20d <= 15:

            score += 8

        elif return_20d > 25:

            score -= 12

    return clamp(
        score
    )


# ============================================================
# ASYMMETRIC SCORE
# ============================================================

def calculate_asymmetric_score(
    theme_score,
    earliness,
    catalyst_score,
    market_score,
    extension_score
):

    components = []

    # Theme = 25%
    if theme_score is not None:

        components.append(
            (
                theme_score,
                0.25
            )
        )

    # Earliness = 25%
    if earliness is not None:

        components.append(
            (
                earliness,
                0.25
            )
        )

    # Catalyst = 15%
    if catalyst_score is not None:

        components.append(
            (
                catalyst_score,
                0.15
            )
        )

    # Market = 15%
    if market_score is not None:

        components.append(
            (
                market_score,
                0.15
            )
        )

    # Extension = 10%
    if extension_score is not None:

        components.append(
            (
                extension_score,
                0.10
            )
        )

    if not components:

        return 0.0

    weight_sum = sum(

        weight

        for _, weight in components

    )

    score = sum(

        value * weight

        for value, weight in components

    ) / weight_sum

    return round(
        clamp(score),
        2
    )


# ============================================================
# CLASSIFICATION
# ============================================================

def classify(
    score,
    earliness,
    extension_score,
    theme_score,
    catalyst_score,
    market_score,
    data_quality
):

    # --------------------------------------------------------
    # Missing evidence takes priority.
    # --------------------------------------------------------

    if data_quality < 60:

        return (
            "⚪ INSUFFICIENT DATA"
        )

    # --------------------------------------------------------
    # EARLY ASYMMETRIC
    # --------------------------------------------------------

    if (

        score >= 72

        and earliness is not None
        and earliness >= 68

        and extension_score is not None
        and extension_score >= 60

        and theme_score is not None
        and theme_score >= 70

        and catalyst_score is not None
        and catalyst_score >= 50

        and market_score is not None
        and market_score >= 45

    ):

        return (
            "🔥 EARLY ASYMMETRIC"
        )

    # --------------------------------------------------------
    # DEVELOPING
    # --------------------------------------------------------

    if (

        score >= 64

        and earliness is not None
        and earliness >= 58

    ):

        return (
            "🟢 DEVELOPING"
        )

    # --------------------------------------------------------
    # MATURE MOMENTUM
    # --------------------------------------------------------

    if (

        score >= 60

        and extension_score is not None
        and extension_score < 50

    ):

        return (
            "🟠 MATURE / MOMENTUM"
        )

    # --------------------------------------------------------
    # WATCH
    # --------------------------------------------------------

    if score >= 55:

        return (
            "🟡 WATCH"
        )

    # --------------------------------------------------------
    # RESEARCH
    # --------------------------------------------------------

    return (
        "⚪ RESEARCH"
    )


# ============================================================
# FIND BEST THEME
# ============================================================

def find_best_theme(
    candidate,
    rotation_data
):

    candidate_themes = candidate.get(
        "themes",
        []
    )

    if isinstance(
        candidate_themes,
        str
    ):

        candidate_themes = [
            candidate_themes
        ]

    aliases = {

        "AI Infrastructure":
            "AI",

        "Copper / Metals":
            "Copper",

        "Aerospace / Defense":
            "Defense",

    }

    best_record = {}

    best_score = None

    best_name = ""

    for record in rotation_data.get(
        "themes",
        []
    ):

        if not isinstance(
            record,
            dict
        ):

            continue

        theme_name = record.get(
            "theme",
            ""
        )

        mapped = aliases.get(
            theme_name,
            theme_name
        )

        if (

            theme_name not in candidate_themes
            and mapped not in candidate_themes

        ):

            continue

        score = safe_float(
            record.get(
                "opportunity"
            )
        )

        if score is None:

            continue

        if (

            best_score is None
            or score > best_score

        ):

            best_score = score

            best_record = record

            best_name = theme_name

    return (
        best_record,
        best_name
    )


# ============================================================
# ANALYZE CANDIDATE
# ============================================================

def analyze_candidate(
    candidate,
    rotation_data,
    early_data,
    catalyst_data,
    market_data
):

    ticker = str(
        candidate.get(
            "ticker",
            ""
        )
    ).upper()

    early = early_data.get(
        ticker,
        {}
    )

    market = market_data.get(
        ticker,
        {}
    )

    catalyst = catalyst_data.get(
        ticker,
        {}
    )

    theme_record, theme_name = (
        find_best_theme(

            candidate,

            rotation_data

        )
    )

    theme_score = safe_float(
        theme_record.get(
            "opportunity"
        )
    )

    early_score = safe_float(
        early.get(
            "score"
        )
    )

    catalyst_score = safe_float(
        catalyst.get(
            "score"
        )
    )

    market_score = safe_float(
        market.get(
            "score"
        )
    )

    earliness = (
        calculate_earliness_score(

            theme_record,

            early,

            market

        )
    )

    extension = (
        calculate_extension_score(

            market,

            early

        )
    )

    asymmetric_score = (
        calculate_asymmetric_score(

            theme_score,

            earliness,

            catalyst_score,

            market_score,

            extension

        )
    )

    data_quality = (
        calculate_data_quality(

            theme_score,

            early_score,

            catalyst_score,

            market_score,

            extension

        )
    )

    classification = (
        classify(

            asymmetric_score,

            earliness,

            extension,

            theme_score,

            catalyst_score,

            market_score,

            data_quality

        )
    )

    price = safe_float(
        market.get(
            "price"
        )
    )

    if price is None:

        price = safe_float(
            early.get(
                "price"
            )
        )

    rsi = safe_float(
        market.get(
            "rsi"
        )
    )

    return_5d = safe_float(
        early.get(
            "return_5d"
        )
    )

    return_20d = safe_float(
        early.get(
            "return_20d"
        )
    )

    volatility = safe_float(
        early.get(
            "volatility"
        )
    )

    return {

        "ticker":
            ticker,

        "asymmetric_score":
            asymmetric_score,

        "classification":
            classification,

        "data_quality":
            data_quality,

        "theme":
            theme_name,

        "theme_score":
            theme_score,

        "earliness_score":
            earliness,

        "extension_score":
            extension,

        "early_move_score":
            early_score,

        "catalyst_score":
            catalyst_score,

        "market_score":
            market_score,

        "price":
            price,

        "rsi":
            rsi,

        "return_5d":
            return_5d,

        "return_20d":
            return_20d,

        "volatility":
            volatility,

        "rotation_phase":
            theme_record.get(
                "phase",
                ""
            ),

        "catalyst":
            catalyst.get(
                "headline",
                ""
            ),

    }


# ============================================================
# DISPLAY
# ============================================================

def display_results(
    results
):

    print()

    print(
        "=" * 110
    )

    print(
        "             JARVIS ASYMMETRIC OPPORTUNITIES V2"
    )

    print(
        "=" * 110
    )

    print()

    for index, item in enumerate(

        results[:15],

        start=1

    ):

        score = item[
            "asymmetric_score"
        ]

        def fmt(value):

            if value is None:

                return "N/A"

            return f"{value:.1f}"

        print(

            f"{index:2}. "

            f"{item['ticker']:<6}"

            f" | "

            f"{score:>6.2f}/100"

            f" | "

            f"{item['classification']}"

        )

        print(

            f"     Theme: "
            f"{item['theme'] or 'N/A'}"

            f" | Theme: "
            f"{fmt(item['theme_score'])}"

            f" | Earlyness: "
            f"{fmt(item['earliness_score'])}"

        )

        print(

            f"     Extension: "
            f"{fmt(item['extension_score'])}"

            f" | Catalyst: "
            f"{fmt(item['catalyst_score'])}"

            f" | Market: "
            f"{fmt(item['market_score'])}"

        )

        print(

            f"     Data Quality: "
            f"{item['data_quality']:.0f}%"

        )

        print(

            f"     RSI: "
            f"{fmt(item['rsi'])}"

            f" | 5D: "
            f"{fmt(item['return_5d'])}%"

            f" | 20D: "
            f"{fmt(item['return_20d'])}%"

        )

        if item["rotation_phase"]:

            print(

                f"     Rotation Phase: "
                f"{item['rotation_phase']}"

            )

        if item["catalyst"]:

            print(

                f"     Catalyst: "
                f"{item['catalyst'][:140]}"

            )

        print()


# ============================================================
# RUN
# ============================================================

def run(
    candidates,
    rotation_data,
    early_data,
    catalyst_data,
    market_data
):

    print()

    print(
        "=" * 110
    )

    print(
        "             JARVIS ASYMMETRIC OPPORTUNITY ENGINE V2"
    )

    print(
        "=" * 110
    )

    print()

    if not candidates:

        print(
            "No candidates available."
        )

        return []

    results = []

    for candidate in candidates:

        try:

            result = (
                analyze_candidate(

                    candidate,

                    rotation_data,

                    early_data,

                    catalyst_data,

                    market_data

                )
            )

            results.append(
                result
            )

        except Exception as error:

            print(

                f"Error analyzing "
                f"{candidate.get('ticker', '?')}: "
                f"{error}"

            )

    # --------------------------------------------------------
    # Sort by score
    # --------------------------------------------------------

    results.sort(

        key=lambda item:
            item["asymmetric_score"],

        reverse=True

    )

    display_results(
        results
    )

    print(
        "=" * 110
    )

    print(
        "PAPER / RESEARCH MODE"
    )

    print(
        "Missing data is NOT treated as bullish evidence."
    )

    print(
        "These scores do not predict future returns."
    )

    print(
        "No orders are submitted."
    )

    print(
        "=" * 110
    )

    return results


# ============================================================
# STANDALONE
# ============================================================

if __name__ == "__main__":

    print(
        "Asymmetric Engine V2"
    )

    print(
        "Use jarvis.py to execute the complete pipeline."
    )