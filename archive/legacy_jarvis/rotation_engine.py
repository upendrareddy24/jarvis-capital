"""
JARVIS ROTATION ENGINE V1

Purpose:
    Combine fundamental theme research with live ETF rotation
    data to identify:

    1. Strong themes
    2. Themes receiving capital
    3. Early-stage themes
    4. Potential next rotations
    5. Second-order beneficiaries

PAPER / RESEARCH MODE ONLY.
"""

from datetime import datetime

import pandas as pd


# ============================================================
# IMPORT EXISTING RESEARCH
# ============================================================

try:

    from research_agent import (
        THEMES as FUNDAMENTAL_THEMES,
        calculate_score as calculate_fundamental_score,
    )

except Exception as error:

    print(
        f"Research agent import error: {error}"
    )

    FUNDAMENTAL_THEMES = {}


try:

    import research_engine

except Exception as error:

    print(
        f"Research engine import error: {error}"
    )

    research_engine = None


try:

    from theme_universe import (
        THEME_UNIVERSE
    )

except Exception as error:

    print(
        f"Theme universe import error: {error}"
    )

    THEME_UNIVERSE = {}


# ============================================================
# THEME NAME NORMALIZATION
# ============================================================

THEME_ALIASES = {

    "AI":
        "AI Infrastructure",

    "AI Infrastructure":
        "AI Infrastructure",

    "Semiconductors":
        "Semiconductors",

    "Power / Grid":
        "Power / Grid",

    "Energy":
        "Energy",

    "Nuclear":
        "Nuclear",

    "Copper":
        "Copper / Metals",

    "Copper / Metals":
        "Copper / Metals",

    "Critical Minerals":
        "Critical Minerals",

    "Robotics":
        "Robotics",

    "Defense":
        "Aerospace / Defense",

    "Aerospace / Defense":
        "Aerospace / Defense",

    "Space":
        "Space",

    "eVTOL / Air Taxi":
        "eVTOL / Air Taxi",

    "Biotech":
        "Biotech",

    "Energy Storage":
        "Energy Storage",

    "Water Infrastructure":
        "Water Infrastructure",

}


# ============================================================
# SECOND-ORDER ROTATION MAP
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

    "Energy": [
        "Power / Grid",
        "Nuclear",
        "Copper / Metals",
        "Critical Minerals",
    ],

    "Nuclear": [
        "Power / Grid",
        "Energy",
        "Critical Minerals",
    ],

    "Copper / Metals": [
        "Power / Grid",
        "AI Infrastructure",
        "Defense",
        "Energy",
    ],

    "Critical Minerals": [
        "Semiconductors",
        "Defense",
        "Energy",
        "Power / Grid",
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

    "Space": [
        "Semiconductors",
        "Defense",
        "Critical Minerals",
    ],

    "Energy Storage": [
        "Copper / Metals",
        "Critical Minerals",
        "Power / Grid",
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
# FUNDAMENTAL RESEARCH
# ============================================================

def get_fundamental_scores():

    results = {}

    for original_name, data in (
        FUNDAMENTAL_THEMES.items()
    ):

        normalized_name = (
            THEME_ALIASES.get(
                original_name,
                original_name
            )
        )

        try:

            score = (
                calculate_fundamental_score(
                    data
                )
            )

        except Exception:

            score = 0

        results[
            normalized_name
        ] = {

            "score":
                safe_float(
                    score
                ),

            "demand":
                safe_float(
                    data.get(
                        "demand",
                        0
                    )
                ),

            "capital":
                safe_float(
                    data.get(
                        "capital",
                        0
                    )
                ),

            "bottleneck":
                safe_float(
                    data.get(
                        "bottleneck",
                        0
                    )
                ),

            "catalyst":
                safe_float(
                    data.get(
                        "catalyst",
                        0
                    )
                ),

            "early_stage":
                safe_float(
                    data.get(
                        "early_stage",
                        0
                    )
                ),

        }

    return results


# ============================================================
# LIVE ETF RESEARCH
# ============================================================

def get_live_rotation_data():

    if research_engine is None:

        return pd.DataFrame()

    try:

        df = (
            research_engine
            .research_themes()
        )

        if df is None:

            return pd.DataFrame()

        if df.empty:

            return pd.DataFrame()

        return df

    except Exception as error:

        print(
            f"Live rotation research error: {error}"
        )

        return pd.DataFrame()


# ============================================================
# NORMALIZE LIVE THEME NAMES
# ============================================================

def normalize_live_theme(
    theme
):

    return THEME_ALIASES.get(
        theme,
        theme
    )


# ============================================================
# LIVE THEME LOOKUP
# ============================================================

def build_live_lookup(
    df
):

    lookup = {}

    if df.empty:

        return lookup

    for _, row in df.iterrows():

        original_theme = str(
            row.get(
                "Theme",
                ""
            )
        )

        theme = normalize_live_theme(
            original_theme
        )

        lookup[theme] = {

            "etf":
                str(
                    row.get(
                        "ETF",
                        ""
                    )
                ),

            "score":
                safe_float(
                    row.get(
                        "Score",
                        0
                    )
                ),

            "5d":
                safe_float(
                    row.get(
                        "5D",
                        0
                    )
                ),

            "20d":
                safe_float(
                    row.get(
                        "20D",
                        0
                    )
                ),

            "6m":
                safe_float(
                    row.get(
                        "6M",
                        0
                    )
                ),

            "volume":
                safe_float(
                    row.get(
                        "Volume",
                        0
                    )
                ),

            "reasons":
                str(
                    row.get(
                        "Reasons",
                        ""
                    )
                ),

        }

    return lookup


# ============================================================
# LIVE ROTATION SCORE
# ============================================================

def calculate_live_score(
    live
):

    if not live:

        return 0

    raw_score = safe_float(
        live.get(
            "score",
            0
        )
    )

    # Existing research engine is already 0-100.
    return clamp(
        raw_score
    )


# ============================================================
# EARLYNESS SCORE
# ============================================================

def calculate_earliness(
    fundamental,
    live
):

    fundamental_early = safe_float(
        fundamental.get(
            "early_stage",
            0
        )
    )

    live_score = safe_float(
        live.get(
            "score",
            0
        )
    )

    momentum_5d = safe_float(
        live.get(
            "5d",
            0
        )
    )

    momentum_20d = safe_float(
        live.get(
            "20d",
            0
        )
    )

    volume = safe_float(
        live.get(
            "volume",
            0
        )
    )

    # --------------------------------------------------------
    # We want themes that are:
    #
    # fundamentally early
    # + beginning to move
    #
    # but not already extremely extended.
    # --------------------------------------------------------

    score = (
        fundamental_early * 0.45
        + live_score * 0.25
    )

    # Early positive momentum
    if 0 < momentum_5d <= 5:

        score += 8

    elif momentum_5d > 8:

        # Very strong move may indicate later-stage chasing.
        score -= 5

    # Medium-term confirmation
    if 0 < momentum_20d <= 10:

        score += 8

    elif momentum_20d > 20:

        score -= 8

    # Volume confirmation
    if volume >= 1.3:

        score += 5

    if volume >= 2:

        score += 5

    return clamp(
        score
    )


# ============================================================
# ROTATION PHASE
# ============================================================

def determine_phase(
    fundamental,
    live,
    earliness
):

    fundamental_score = safe_float(
        fundamental.get(
            "score",
            0
        )
    )

    early_stage = safe_float(
        fundamental.get(
            "early_stage",
            0
        )
    )

    live_score = safe_float(
        live.get(
            "score",
            0
        )
    )

    momentum_20d = safe_float(
        live.get(
            "20d",
            0
        )
    )

    volume = safe_float(
        live.get(
            "volume",
            0
        )
    )

    # --------------------------------------------------------
    # EARLY
    # --------------------------------------------------------

    if (
        fundamental_score >= 80
        and early_stage >= 80
        and live_score < 50
    ):

        return "🟢 EARLY / WATCH"

    # --------------------------------------------------------
    # DEVELOPING
    # --------------------------------------------------------

    if (
        fundamental_score >= 80
        and earliness >= 65
        and live_score >= 50
    ):

        return "🔥 DEVELOPING"

    # --------------------------------------------------------
    # ACTIVE
    # --------------------------------------------------------

    if (
        live_score >= 70
        and momentum_20d >= 10
        and volume >= 1.3
    ):

        return "🚀 ACTIVE / MOVING"

    # --------------------------------------------------------
    # EXTENDED
    # --------------------------------------------------------

    if (
        momentum_20d >= 20
        or live_score >= 85
    ):

        return "⚠️ EXTENDED"

    # --------------------------------------------------------
    # WATCH
    # --------------------------------------------------------

    if fundamental_score >= 70:

        return "🟡 WATCH"

    return "⚪ EARLY"


# ============================================================
# THEME OPPORTUNITY SCORE
# ============================================================

def calculate_opportunity_score(
    fundamental,
    live,
    earliness
):

    fundamental_score = safe_float(
        fundamental.get(
            "score",
            0
        )
    )

    live_score = safe_float(
        live.get(
            "score",
            0
        )
    )

    catalyst = safe_float(
        fundamental.get(
            "catalyst",
            0
        )
    )

    bottleneck = safe_float(
        fundamental.get(
            "bottleneck",
            0
        )
    )

    early_stage = safe_float(
        fundamental.get(
            "early_stage",
            0
        )
    )

    score = (

        fundamental_score * 0.30

        + live_score * 0.20

        + bottleneck * 0.15

        + catalyst * 0.10

        + early_stage * 0.10

        + earliness * 0.15

    )

    return round(
        clamp(score),
        2
    )


# ============================================================
# BUILD THEME RECORD
# ============================================================

def build_theme_record(
    theme,
    fundamental,
    live
):

    earliness = calculate_earliness(
        fundamental,
        live
    )

    phase = determine_phase(
        fundamental,
        live,
        earliness
    )

    opportunity = (
        calculate_opportunity_score(
            fundamental,
            live,
            earliness
        )
    )

    return {

        "theme":
            theme,

        "fundamental_score":
            round(
                safe_float(
                    fundamental.get(
                        "score",
                        0
                    )
                ),
                2
            ),

        "demand":
            safe_float(
                fundamental.get(
                    "demand",
                    0
                )
            ),

        "capital":
            safe_float(
                fundamental.get(
                    "capital",
                    0
                )
            ),

        "bottleneck":
            safe_float(
                fundamental.get(
                    "bottleneck",
                    0
                )
            ),

        "catalyst":
            safe_float(
                fundamental.get(
                    "catalyst",
                    0
                )
            ),

        "early_stage":
            safe_float(
                fundamental.get(
                    "early_stage",
                    0
                )
            ),

        "live_score":
            round(
                safe_float(
                    live.get(
                        "score",
                        0
                    )
                ),
                2
            ),

        "5d":
            safe_float(
                live.get(
                    "5d",
                    0
                )
            ),

        "20d":
            safe_float(
                live.get(
                    "20d",
                    0
                )
            ),

        "6m":
            safe_float(
                live.get(
                    "6m",
                    0
                )
            ),

        "volume":
            safe_float(
                live.get(
                    "volume",
                    0
                )
            ),

        "earliness":
            round(
                earliness,
                2
            ),

        "opportunity":
            opportunity,

        "phase":
            phase,

        "etf":
            live.get(
                "etf",
                ""
            ),

        "reasons":
            live.get(
                "reasons",
                ""
            ),

    }


# ============================================================
# BUILD ALL THEMES
# ============================================================

def build_rotation_report():

    fundamental_scores = (
        get_fundamental_scores()
    )

    live_df = (
        get_live_rotation_data()
    )

    live_lookup = (
        build_live_lookup(
            live_df
        )
    )

    all_themes = set()

    all_themes.update(
        fundamental_scores.keys()
    )

    all_themes.update(
        live_lookup.keys()
    )

    results = []

    for theme in all_themes:

        fundamental = (
            fundamental_scores.get(
                theme,
                {}
            )
        )

        live = (
            live_lookup.get(
                theme,
                {}
            )
        )

        result = build_theme_record(

            theme,

            fundamental,

            live

        )

        results.append(
            result
        )

    results.sort(
        key=lambda x:
            x["opportunity"],
        reverse=True
    )

    return results


# ============================================================
# NEXT ROTATIONS
# ============================================================

def find_next_rotations(
    results
):

    lookup = {

        item["theme"]:
            item

        for item in results

    }

    rotations = []

    for source_theme, downstream_themes in (
        ROTATION_MAP.items()
    ):

        source = lookup.get(
            source_theme
        )

        if not source:

            continue

        # Source needs to be meaningful.
        if source["opportunity"] < 60:

            continue

        for downstream_theme in (
            downstream_themes
        ):

            downstream = lookup.get(
                downstream_theme
            )

            if not downstream:

                continue

            # ------------------------------------------------
            # We are looking for a downstream theme that is:
            #
            # 1. Fundamentally strong
            # 2. Relatively early
            # 3. Not already extremely extended
            # 4. Starting to receive confirmation
            # ------------------------------------------------

            if (
                downstream["fundamental_score"]
                < 70
            ):

                continue

            if (
                downstream["early_stage"]
                < 60
            ):

                continue

            rotation_score = (

                downstream[
                    "fundamental_score"
                ] * 0.30

                + downstream[
                    "earliness"
                ] * 0.30

                + downstream[
                    "live_score"
                ] * 0.15

                + downstream[
                    "bottleneck"
                ] * 0.10

                + downstream[
                    "catalyst"
                ] * 0.10

                + downstream[
                    "volume"
                ] * 2.5

            )

            # Penalize very extended themes.
            if downstream["20d"] > 20:

                rotation_score -= 10

            rotations.append({

                "source":
                    source_theme,

                "target":
                    downstream_theme,

                "source_score":
                    source[
                        "opportunity"
                    ],

                "target_score":
                    downstream[
                        "opportunity"
                    ],

                "rotation_score":
                    round(
                        clamp(
                            rotation_score
                        ),
                        2
                    ),

                "target_phase":
                    downstream[
                        "phase"
                    ],

                "target_earliness":
                    downstream[
                        "earliness"
                    ],

                "target_20d":
                    downstream[
                        "20d"
                    ],

                "target_volume":
                    downstream[
                        "volume"
                    ],

            })

    rotations.sort(
        key=lambda x:
            x["rotation_score"],
        reverse=True
    )

    return rotations


# ============================================================
# COMPANY UNIVERSE
# ============================================================

def get_theme_companies(
    theme
):

    if theme in THEME_UNIVERSE:

        return list(
            THEME_UNIVERSE[
                theme
            ]
        )

    # Try aliases.
    for original_theme, tickers in (
        THEME_UNIVERSE.items()
    ):

        normalized = (
            THEME_ALIASES.get(
                original_theme,
                original_theme
            )
        )

        if normalized == theme:

            return list(
                tickers
            )

    return []


# ============================================================
# DISPLAY THEMES
# ============================================================

def display_themes(
    results
):

    print()

    print(
        "=" * 110
    )

    print(
        "              JARVIS THEME ROTATION"
    )

    print(
        "=" * 110
    )

    print()

    print(
        f"{'Rank':<5}"
        f"{'Theme':<25}"
        f"{'Opportunity':>12}"
        f"{'Fundamental':>13}"
        f"{'Live':>9}"
        f"{'Early':>9}"
        f"{'20D':>9}"
        f"{'Phase'}"
    )

    print(
        "-" * 110
    )

    for rank, item in enumerate(
        results,
        start=1
    ):

        print(

            f"{rank:<5}"

            f"{item['theme']:<25}"

            f"{item['opportunity']:>10.2f}  "

            f"{item['fundamental_score']:>10.2f}  "

            f"{item['live_score']:>7.2f}  "

            f"{item['earliness']:>7.2f}  "

            f"{item['20d']:>7.2f}%  "

            f"{item['phase']}"

        )

    print()


# ============================================================
# DISPLAY NEXT ROTATIONS
# ============================================================

def display_next_rotations(
    rotations
):

    print()

    print(
        "=" * 110
    )

    print(
        "              JARVIS NEXT MONEY ROTATION"
    )

    print(
        "=" * 110
    )

    print()

    if not rotations:

        print(
            "No strong second-order rotations "
            "identified."
        )

        print()

        return

    for rank, item in enumerate(
        rotations[:15],
        start=1
    ):

        print(

            f"#{rank:<2} "

            f"{item['source']}"

            f"  →  "

            f"{item['target']}"

        )

        print(

            f"    Rotation score: "
            f"{item['rotation_score']:.2f}"

        )

        print(

            f"    Target opportunity: "
            f"{item['target_score']:.2f}"

        )

        print(

            f"    Target phase: "
            f"{item['target_phase']}"

        )

        print(

            f"    Early-stage: "
            f"{item['target_earliness']:.2f}"

        )

        print(

            f"    20D: "
            f"{item['target_20d']:.2f}%"

        )

        print(

            f"    Volume: "
            f"{item['target_volume']:.2f}x"

        )

        companies = (
            get_theme_companies(
                item["target"]
            )
        )

        if companies:

            print(
                "    Companies: "
                + ", ".join(
                    companies[:12]
                )
            )

        print()


# ============================================================
# DISPLAY EARLY THEMES
# ============================================================

def display_early_themes(
    results
):

    early = [

        item

        for item in results

        if (
            item["early_stage"] >= 75
            and item["fundamental_score"] >= 75
        )

    ]

    early.sort(
        key=lambda x:
            x["earliness"],
        reverse=True
    )

    print()

    print(
        "=" * 110
    )

    print(
        "              EARLY-STAGE THEME WATCHLIST"
    )

    print(
        "=" * 110
    )

    print()

    if not early:

        print(
            "No themes currently meet "
            "the early-stage criteria."
        )

        return

    for item in early[:10]:

        print(

            f"🔥 {item['theme']:<25}"

            f" Opportunity: "
            f"{item['opportunity']:>6.2f}"

        )

        print(

            f"   Fundamental: "
            f"{item['fundamental_score']:.2f}"

            f" | Early-stage: "
            f"{item['early_stage']:.2f}"

            f" | Live: "
            f"{item['live_score']:.2f}"

        )

        print(

            f"   Phase: "
            f"{item['phase']}"

        )

        print()


# ============================================================
# MAIN FUNCTION FOR JARVIS
# ============================================================

def run():

    print()

    print(
        "=" * 110
    )

    print(
        "             JARVIS ROTATION ENGINE"
    )

    print(
        "       FUNDAMENTAL + CAPITAL FLOW + EARLYNESS"
    )

    print(
        "=" * 110
    )

    print()

    results = (
        build_rotation_report()
    )

    if not results:

        print(
            "No rotation data available."
        )

        return {

            "themes":
                [],

            "rotations":
                [],

            "early_themes":
                [],

        }

    rotations = (
        find_next_rotations(
            results
        )
    )

    early_themes = [

        item

        for item in results

        if (
            item["early_stage"] >= 75
            and item["fundamental_score"] >= 75
        )

    ]

    display_themes(
        results
    )

    display_next_rotations(
        rotations
    )

    display_early_themes(
        results
    )

    return {

        "themes":
            results,

        "rotations":
            rotations,

        "early_themes":
            early_themes,

    }


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    print(
        f"Started: {datetime.now()}"
    )

    run()

    print()

    print(
        "Rotation research complete."
    )

    print(
        "Research / paper mode only."
    )