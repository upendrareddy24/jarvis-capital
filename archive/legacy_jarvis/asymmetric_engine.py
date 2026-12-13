"""
JARVIS ASYMMETRIC OPPORTUNITY ENGINE V3

Separates:

    Opportunity
    Confidence
    Timing
    Chasing Risk

Also maintains backward compatibility with jarvis.py.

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


def clamp(value, minimum=0, maximum=100):

    if value is None:
        return None

    return max(
        minimum,
        min(maximum, value)
    )


def fmt(value, decimals=1):

    if value is None:
        return "N/A"

    try:
        return f"{float(value):.{decimals}f}"

    except Exception:
        return "N/A"


# ============================================================
# CONFIDENCE
# ============================================================

def calculate_confidence(
    theme_score,
    early_score,
    catalyst_score,
    market_score,
    extension_score
):

    values = [
        theme_score,
        early_score,
        catalyst_score,
        market_score,
        extension_score
    ]

    available = sum(
        1
        for value in values
        if value is not None
    )

    confidence = (
        available / 5.0
    ) * 100

    # Market evidence is particularly important.
    if market_score is not None:
        confidence += 5

    # Catalyst evidence is also valuable.
    if catalyst_score is not None:
        confidence += 5

    return round(
        clamp(confidence),
        2
    )


# ============================================================
# EXTENSION
# ============================================================

def calculate_extension(
    market,
    early
):

    rsi = safe_float(
        market.get("rsi")
    )

    return_5d = safe_float(
        market.get("return_5d")
    )

    if return_5d is None:

        return_5d = safe_float(
            early.get("return_5d")
        )

    return_20d = safe_float(
        market.get("return_20d")
    )

    if return_20d is None:

        return_20d = safe_float(
            early.get("return_20d")
        )

    volatility = safe_float(
        early.get("volatility")
    )

    # No evidence = unknown.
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
    # 5 DAY RETURN
    # --------------------------------------------------------

    if return_5d is not None:

        if return_5d >= 30:
            score -= 35

        elif return_5d >= 20:
            score -= 25

        elif return_5d >= 10:
            score -= 15

        elif 2 <= return_5d <= 8:
            score += 8

    # --------------------------------------------------------
    # 20 DAY RETURN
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

    return round(
        clamp(score),
        2
    )


# ============================================================
# EARLINESS
# ============================================================

def calculate_earliness(
    theme_record,
    early,
    market
):

    theme_early = safe_float(
        theme_record.get("early_stage")
    )

    early_score = safe_float(
        early.get("score")
    )

    market_score = safe_float(
        market.get("score")
    )

    return_5d = safe_float(
        early.get("return_5d")
    )

    return_20d = safe_float(
        early.get("return_20d")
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

    total_weight = sum(
        weight
        for _, weight in components
    )

    score = sum(
        value * weight
        for value, weight in components
    ) / total_weight

    # Reward early confirmation.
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

    return round(
        clamp(score),
        2
    )


# ============================================================
# TIMING
# ============================================================

def calculate_timing(
    earliness,
    extension
):

    if (
        earliness is None
        and extension is None
    ):

        return None

    if earliness is None:
        return extension

    if extension is None:
        return earliness

    return round(
        earliness * 0.60
        + extension * 0.40,
        2
    )


# ============================================================
# TIMING PROFILE
# ============================================================

def classify_timing(
    earliness,
    extension
):

    if (
        earliness is None
        and extension is None
    ):

        return "⚪ UNKNOWN"

    if extension is not None:

        if extension < 35:
            return "🔴 EXTENDED"

        if extension < 50:
            return "🟠 MATURE / MOMENTUM"

    if earliness is not None:

        if earliness >= 72:
            return "🔥 EARLY"

        if earliness >= 58:
            return "🟢 DEVELOPING"

        if earliness >= 45:
            return "🟡 WATCH"

    return "⚪ UNKNOWN"


# ============================================================
# CHASING RISK
# ============================================================

def calculate_chasing_risk(
    extension,
    rsi,
    return_5d,
    return_20d
):

    risk = 0

    if extension is not None:

        if extension < 35:
            risk += 50

        elif extension < 50:
            risk += 30

        elif extension < 65:
            risk += 10

    if rsi is not None:

        if rsi >= 80:
            risk += 30

        elif rsi >= 75:
            risk += 20

        elif rsi >= 70:
            risk += 10

    if return_5d is not None:

        if return_5d >= 20:
            risk += 25

        elif return_5d >= 10:
            risk += 15

    if return_20d is not None:

        if return_20d >= 30:
            risk += 20

        elif return_20d >= 20:
            risk += 10

    return int(
        clamp(risk)
    )


# ============================================================
# OPPORTUNITY SCORE
# ============================================================

def calculate_opportunity(
    theme_score,
    earliness,
    catalyst_score,
    market_score,
    extension
):

    components = []

    if theme_score is not None:

        components.append(
            (
                theme_score,
                0.25
            )
        )

    if earliness is not None:

        components.append(
            (
                earliness,
                0.25
            )
        )

    if catalyst_score is not None:

        components.append(
            (
                catalyst_score,
                0.15
            )
        )

    if market_score is not None:

        components.append(
            (
                market_score,
                0.15
            )
        )

    if extension is not None:

        components.append(
            (
                extension,
                0.10
            )
        )

    if not components:
        return 0.0

    total_weight = sum(
        weight
        for _, weight in components
    )

    raw_score = sum(
        value * weight
        for value, weight in components
    ) / total_weight

    return round(
        clamp(raw_score),
        2
    )


# ============================================================
# CONFIDENCE ADJUSTMENT
# ============================================================

def calculate_adjusted_score(
    opportunity,
    confidence
):

    if opportunity is None:
        return 0.0

    if confidence is None:
        return 0.0

    if confidence >= 90:
        multiplier = 1.00

    elif confidence >= 80:
        multiplier = 0.90

    elif confidence >= 60:
        multiplier = 0.80

    elif confidence >= 40:
        multiplier = 0.65

    else:
        multiplier = 0.50

    return round(
        opportunity * multiplier,
        2
    )


# ============================================================
# PROFILE
# ============================================================

def classify_opportunity(
    adjusted_score,
    confidence,
    timing_profile,
    chasing_risk
):

    if confidence < 60:

        return "⚪ INSUFFICIENT DATA"

    if chasing_risk >= 60:

        return "🔴 CHASING RISK"

    if (
        adjusted_score >= 72
        and timing_profile == "🔥 EARLY"
    ):

        return "🔥 EARLY ASYMMETRIC"

    if (
        adjusted_score >= 65
        and timing_profile == "🟢 DEVELOPING"
    ):

        return "🟢 DEVELOPING"

    if timing_profile == "🟠 MATURE / MOMENTUM":

        return "🟠 MATURE / MOMENTUM"

    if timing_profile == "🔴 EXTENDED":

        return "🔴 EXTENDED"

    if adjusted_score >= 55:

        return "🟡 WATCH"

    return "⚪ RESEARCH"


# ============================================================
# THEME MATCH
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

        name = record.get(
            "theme",
            ""
        )

        mapped = aliases.get(
            name,
            name
        )

        if (
            name not in candidate_themes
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
            best_name = name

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

    extension = calculate_extension(
        market,
        early
    )

    earliness = calculate_earliness(
        theme_record,
        early,
        market
    )

    timing = calculate_timing(
        earliness,
        extension
    )

    timing_profile = classify_timing(
        earliness,
        extension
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

    chasing_risk = calculate_chasing_risk(
        extension,
        rsi,
        return_5d,
        return_20d
    )

    opportunity = calculate_opportunity(
        theme_score,
        earliness,
        catalyst_score,
        market_score,
        extension
    )

    confidence = calculate_confidence(
        theme_score,
        early_score,
        catalyst_score,
        market_score,
        extension
    )

    adjusted_score = calculate_adjusted_score(
        opportunity,
        confidence
    )

    profile = classify_opportunity(
        adjusted_score,
        confidence,
        timing_profile,
        chasing_risk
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

    volatility = safe_float(
        early.get(
            "volatility"
        )
    )

    # ========================================================
    # RETURN RESULT
    #
    # Both V3 names and old jarvis.py names are returned.
    # ========================================================

    return {

        "ticker":
            ticker,

        # V3
        "opportunity_score":
            opportunity,

        "confidence_score":
            confidence,

        "adjusted_score":
            adjusted_score,

        "timing_score":
            timing,

        "timing_profile":
            timing_profile,

        "profile":
            profile,

        "chasing_risk":
            chasing_risk,

        # Backward compatibility
        "asymmetric_score":
            adjusted_score,

        "classification":
            profile,

        "data_quality":
            confidence,

        # Evidence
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

        # Market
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

        # Rotation
        "rotation_phase":
            theme_record.get(
                "phase",
                ""
            ),

        # Catalyst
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
        "             JARVIS ASYMMETRIC OPPORTUNITY ENGINE V3"
    )

    print(
        "=" * 110
    )

    print()

    for index, item in enumerate(
        results[:15],
        start=1
    ):

        print(
            f"{index:2}. "
            f"{item['ticker']:<6}"
            f" | Adjusted: "
            f"{fmt(item['adjusted_score'], 2):>6}"
            f" | "
            f"{item['profile']}"
        )

        print(
            f"     Opportunity: "
            f"{fmt(item['opportunity_score'])}"
            f" | Confidence: "
            f"{fmt(item['confidence_score'], 0)}%"
        )

        print(
            f"     Timing: "
            f"{item['timing_profile']}"
            f" | Timing Score: "
            f"{fmt(item['timing_score'])}"
        )

        print(
            f"     Chasing Risk: "
            f"{item['chasing_risk']}%"
        )

        print(
            f"     Theme: "
            f"{item['theme'] or 'N/A'}"
            f" | Theme Strength: "
            f"{fmt(item['theme_score'])}"
        )

        print(
            f"     Earlyness: "
            f"{fmt(item['earliness_score'])}"
            f" | Extension: "
            f"{fmt(item['extension_score'])}"
        )

        print(
            f"     Catalyst: "
            f"{fmt(item['catalyst_score'])}"
            f" | Market: "
            f"{fmt(item['market_score'])}"
        )

        print(
            f"     Price: "
            f"{fmt(item['price'], 2)}"
            f" | RSI: "
            f"{fmt(item['rsi'], 2)}"
        )

        print(
            f"     5D: "
            f"{fmt(item['return_5d'], 2)}%"
            f" | 20D: "
            f"{fmt(item['return_20d'], 2)}%"
            f" | Vol: "
            f"{fmt(item['volatility'], 2)}%"
        )

        if item["rotation_phase"]:

            print(
                f"     Rotation Phase: "
                f"{item['rotation_phase']}"
            )

        if item["catalyst"]:

            print(
                f"     Catalyst: "
                f"{str(item['catalyst'])[:140]}"
            )

        print()

    print(
        "=" * 110
    )

    print(
        "PAPER / RESEARCH MODE"
    )

    print(
        "Opportunity = setup attractiveness."
    )

    print(
        "Confidence = evidence completeness."
    )

    print(
        "Timing = early/developing/mature/extended."
    )

    print(
        "Missing evidence reduces confidence."
    )

    print(
        "No orders are submitted."
    )

    print(
        "=" * 110
    )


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
        "             JARVIS ASYMMETRIC OPPORTUNITY ENGINE V3"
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

            result = analyze_candidate(
                candidate,
                rotation_data,
                early_data,
                catalyst_data,
                market_data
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

    results.sort(
        key=lambda item:
            item["adjusted_score"],
        reverse=True
    )

    display_results(
        results
    )

    return results


# ============================================================
# STANDALONE
# ============================================================

if __name__ == "__main__":

    print(
        "JARVIS Asymmetric Opportunity Engine V3"
    )

    print(
        "Use jarvis.py to run the complete pipeline."
    )