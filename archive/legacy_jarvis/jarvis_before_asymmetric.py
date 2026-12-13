"""
JARVIS MASTER ORCHESTRATOR V3

One command runs the complete research pipeline.

Pipeline:

    Rotation Engine
          ↓
    Market Scanner
          ↓
    Early Move Engine
          ↓
    Catalyst Agent
          ↓
    Decision Engine
          ↓
    JARVIS Final Ranking

PAPER / RESEARCH MODE ONLY.
No trades are submitted.
"""

import sys
import os
import traceback
from datetime import datetime


# ============================================================
# PATH
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

if BASE_DIR not in sys.path:

    sys.path.insert(
        0,
        BASE_DIR
    )


# ============================================================
# IMPORT EXISTING JARVIS COMPONENTS
# ============================================================

try:

    import market_scanner

except Exception as error:

    print(
        f"ERROR loading market_scanner.py: {error}"
    )

    market_scanner = None


try:

    import early_move_engine

except Exception as error:

    print(
        f"ERROR loading early_move_engine.py: {error}"
    )

    early_move_engine = None


try:

    import catalyst_agent

except Exception as error:

    print(
        f"ERROR loading catalyst_agent.py: {error}"
    )

    catalyst_agent = None


try:

    import decision_engine

except Exception as error:

    print(
        f"ERROR loading decision_engine.py: {error}"
    )

    decision_engine = None


try:

    import rotation_engine

except Exception as error:

    print(
        f"ERROR loading rotation_engine.py: {error}"
    )

    rotation_engine = None


# ============================================================
# HEADER
# ============================================================

def print_header():

    print()

    print(
        "=" * 110
    )

    print(
        "                         J A R V I S"
    )

    print(
        "                 MARKET INTELLIGENCE HUB"
    )

    print(
        "                     MASTER ORCHESTRATOR"
    )

    print(
        "=" * 110
    )

    print()

    print(
        f"Started: {datetime.now()}"
    )

    print(
        "Mode: PAPER / RESEARCH"
    )

    print(
        "Live trading: DISABLED"
    )

    print()


# ============================================================
# 1. ROTATION ENGINE
# ============================================================

def run_rotation_engine():

    print()

    print(
        "=" * 110
    )

    print(
        "1/5  JARVIS ROTATION ENGINE"
    )

    print(
        "=" * 110
    )

    print()

    if rotation_engine is None:

        print(
            "Rotation engine unavailable."
        )

        return {
            "themes": [],
            "rotations": [],
            "early_themes": [],
        }

    try:

        result = (
            rotation_engine.run()
        )

        if result is None:

            return {
                "themes": [],
                "rotations": [],
                "early_themes": [],
            }

        return result

    except Exception as error:

        print()

        print(
            "Rotation engine error:"
        )

        print(
            error
        )

        traceback.print_exc()

        return {
            "themes": [],
            "rotations": [],
            "early_themes": [],
        }


# ============================================================
# 2. MARKET SCANNER
# ============================================================

def run_market_scanner():

    print()

    print(
        "=" * 110
    )

    print(
        "2/5  MARKET SCANNER"
    )

    print(
        "=" * 110
    )

    print()

    results = {}

    if market_scanner is None:

        print(
            "Market scanner unavailable."
        )

        return results

    try:

        tickers = getattr(
            market_scanner,
            "TICKERS",
            []
        )

        for ticker in tickers:

            print(
                f"Market scan: {ticker}..."
            )

            result = (
                market_scanner
                .analyze_stock(
                    ticker
                )
            )

            if not result:

                continue

            normalized = {

                "score":
                    float(
                        result.get(
                            "Score",
                            0
                        )
                    ),

                "price":
                    float(
                        result.get(
                            "Price",
                            0
                        )
                    ),

                "return_5d":
                    float(
                        result.get(
                            "5D %",
                            0
                        )
                    ),

                "return_20d":
                    float(
                        result.get(
                            "20D %",
                            0
                        )
                    ),

                "rsi":
                    float(
                        result.get(
                            "RSI",
                            0
                        )
                    ),

                "volume_ratio":
                    float(
                        result.get(
                            "Vol Ratio",
                            0
                        )
                    ),

                "above_ma200":
                    (
                        "Above MA200"
                        in result.get(
                            "Reasons",
                            ""
                        )
                    ),

                "reasons":
                    result.get(
                        "Reasons",
                        ""
                    ),

            }

            results[
                ticker
            ] = normalized

        print()

        print(
            f"Market scanner completed: "
            f"{len(results)} stocks."
        )

    except Exception as error:

        print()

        print(
            "Market scanner error:"
        )

        print(
            error
        )

        traceback.print_exc()

    return results


# ============================================================
# 3. EARLY MOVE ENGINE
# ============================================================

def run_early_move():

    print()

    print(
        "=" * 110
    )

    print(
        "3/5  EARLY-MOVE ENGINE"
    )

    print(
        "=" * 110
    )

    print()

    results = {}

    if early_move_engine is None:

        print(
            "Early-move engine unavailable."
        )

        return results

    try:

        df = (
            early_move_engine
            .scan_market()
        )

        if df is None:

            return results

        if df.empty:

            print(
                "No early-move results."
            )

            return results

        for _, row in df.iterrows():

            ticker = str(
                row["Ticker"]
            ).upper()

            results[ticker] = {

                "score":
                    float(
                        row["Score"]
                    ),

                "price":
                    float(
                        row["Price"]
                    ),

                "return_5d":
                    float(
                        row["5D"]
                    ),

                "return_20d":
                    float(
                        row["20D"]
                    ),

                "return_60d":
                    float(
                        row["60D"]
                    ),

                "volume_ratio":
                    float(
                        row["Volume"]
                    ),

                "volatility":
                    float(
                        row["Volatility"]
                    ),

                "signals":
                    str(
                        row["Signals"]
                    ),

            }

        print()

        print(
            f"Early-move engine completed: "
            f"{len(results)} stocks."
        )

    except Exception as error:

        print()

        print(
            "Early-move engine error:"
        )

        print(
            error
        )

        traceback.print_exc()

    return results


# ============================================================
# 4. CATALYST ENGINE
# ============================================================

def run_catalyst_engine():

    print()

    print(
        "=" * 110
    )

    print(
        "4/5  CATALYST ENGINE"
    )

    print(
        "=" * 110
    )

    print()

    results = {}

    if catalyst_agent is None:

        print(
            "Catalyst agent unavailable."
        )

        return results

    try:

        tickers = getattr(
            catalyst_agent,
            "TICKERS",
            []
        )

        for ticker in tickers:

            print(
                f"Catalyst scan: {ticker}..."
            )

            articles = (
                catalyst_agent
                .research_ticker(
                    ticker
                )
            )

            if not articles:

                continue

            articles = sorted(

                articles,

                key=lambda x: float(
                    x.get(
                        "Score",
                        0
                    )
                ),

                reverse=True

            )

            strongest = articles[0]

            raw_score = float(
                strongest.get(
                    "Score",
                    0
                )
            )

            if raw_score <= 35:

                normalized_score = (
                    raw_score
                    / 35
                    * 100
                )

            else:

                normalized_score = min(
                    raw_score,
                    100
                )

            results[ticker] = {

                "score":
                    normalized_score,

                "raw_score":
                    raw_score,

                "headline":
                    strongest.get(
                        "Title",
                        ""
                    ),

                "types":
                    strongest.get(
                        "Types",
                        ""
                    ),

                "published":
                    strongest.get(
                        "Published",
                        ""
                    ),

                "link":
                    strongest.get(
                        "Link",
                        ""
                    ),

                "article_count":
                    len(
                        articles
                    ),

            }

        print()

        print(
            f"Catalyst engine completed: "
            f"{len(results)} stocks with catalysts."
        )

    except Exception as error:

        print()

        print(
            "Catalyst engine error:"
        )

        print(
            error
        )

        traceback.print_exc()

    return results


# ============================================================
# THEME NAME MAPPING
# ============================================================

THEME_NAME_MAP = {

    "AI Infrastructure":
        "AI",

    "AI":
        "AI",

    "Copper / Metals":
        "Copper",

    "Copper":
        "Copper",

    "Aerospace / Defense":
        "Defense",

    "Defense":
        "Defense",

    "Power / Grid":
        "Power / Grid",

    "Energy":
        "Energy",

    "Nuclear":
        "Nuclear",

    "Critical Minerals":
        "Critical Minerals",

    "Robotics":
        "Robotics",

    "Semiconductors":
        "Semiconductors",

    "Energy Storage":
        "Energy Storage",

    "eVTOL / Air Taxi":
        "eVTOL / Air Taxi",

    "Space":
        "Space",

    "Biotech":
        "Biotech",

    "Quantum":
        "Quantum",

}


# ============================================================
# BUILD THEME SCORES FROM ROTATION ENGINE
# ============================================================

def build_rotation_theme_scores(
    rotation_data
):

    theme_scores = {}

    if not rotation_data:

        return theme_scores

    themes = rotation_data.get(
        "themes",
        []
    )

    for theme in themes:

        if not isinstance(
            theme,
            dict
        ):

            continue

        theme_name = theme.get(
            "theme",
            ""
        )

        opportunity = theme.get(
            "opportunity",
            0
        )

        if not theme_name:

            continue

        mapped_name = (
            THEME_NAME_MAP.get(
                theme_name,
                theme_name
            )
        )

        try:

            score = float(
                opportunity
            )

        except Exception:

            score = 0.0

        # ----------------------------------------------------
        # If several research names map to the same
        # decision-engine theme, retain the strongest score.
        # ----------------------------------------------------

        existing = theme_scores.get(
            mapped_name,
            0
        )

        theme_scores[
            mapped_name
        ] = max(
            existing,
            score
        )

    return theme_scores


# ============================================================
# ADD ROTATION CONTEXT TO CANDIDATES
# ============================================================

def add_rotation_context(
    candidates,
    rotation_data
):

    if not candidates:

        return candidates

    if not rotation_data:

        return candidates

    theme_records = rotation_data.get(
        "themes",
        []
    )

    theme_lookup = {}

    for record in theme_records:

        if not isinstance(
            record,
            dict
        ):

            continue

        theme_name = record.get(
            "theme",
            ""
        )

        mapped_name = (
            THEME_NAME_MAP.get(
                theme_name,
                theme_name
            )
        )

        if mapped_name:

            theme_lookup[
                mapped_name
            ] = record

    rotations = rotation_data.get(
        "rotations",
        []
    )

    rotation_lookup = {}

    for rotation in rotations:

        if not isinstance(
            rotation,
            dict
        ):

            continue

        target = rotation.get(
            "target",
            ""
        )

        mapped_target = (
            THEME_NAME_MAP.get(
                target,
                target
            )
        )

        if mapped_target:

            current = rotation_lookup.get(
                mapped_target,
                0
            )

            rotation_lookup[
                mapped_target
            ] = max(

                current,

                float(
                    rotation.get(
                        "rotation_score",
                        0
                    )
                )

            )

    for candidate in candidates:

        candidate_themes = (
            candidate.get(
                "themes",
                []
            )
        )

        if isinstance(
            candidate_themes,
            str
        ):

            candidate_themes = [
                candidate_themes
            ]

        best_theme_score = 0.0
        best_theme = ""
        best_phase = ""

        best_rotation = 0.0

        for theme_name in candidate_themes:

            mapped_name = (
                THEME_NAME_MAP.get(
                    theme_name,
                    theme_name
                )
            )

            record = theme_lookup.get(
                mapped_name
            )

            if record:

                opportunity = float(
                    record.get(
                        "opportunity",
                        0
                    )
                )

                if opportunity > best_theme_score:

                    best_theme_score = (
                        opportunity
                    )

                    best_theme = (
                        mapped_name
                    )

                    best_phase = (
                        record.get(
                            "phase",
                            ""
                        )
                    )

            rotation_score = (
                rotation_lookup.get(
                    mapped_name,
                    0
                )
            )

            best_rotation = max(
                best_rotation,
                rotation_score
            )

        candidate[
            "rotation_theme_score"
        ] = round(
            best_theme_score,
            2
        )

        candidate[
            "rotation_theme"
        ] = best_theme

        candidate[
            "rotation_phase"
        ] = best_phase

        candidate[
            "rotation_score"
        ] = round(
            best_rotation,
            2
        )

    return candidates


# ============================================================
# DECISION ENGINE
# ============================================================

def run_decision_engine(
    market_data,
    early_data,
    catalyst_data,
    rotation_data
):

    print()

    print(
        "=" * 110
    )

    print(
        "5/5  JARVIS DECISION ENGINE"
    )

    print(
        "=" * 110
    )

    print()

    if decision_engine is None:

        print(
            "Decision engine unavailable."
        )

        return []

    # --------------------------------------------------------
    # Use the REAL rotation engine scores.
    # --------------------------------------------------------

    theme_scores = (
        build_rotation_theme_scores(
            rotation_data
        )
    )

    # --------------------------------------------------------
    # Fallback if rotation engine has no data.
    # --------------------------------------------------------

    if not theme_scores:

        print(
            "WARNING: Rotation theme scores "
            "are unavailable."
        )

        print(
            "Using zero theme scores rather "
            "than synthetic theme data."
        )

    # --------------------------------------------------------
    # Rank candidates using the actual Decision Engine.
    #
    # IMPORTANT:
    # Do NOT call run_decision_engine() here.
    # That would recursively call this function.
    # --------------------------------------------------------

    try:

        candidates = (
            decision_engine
            .rank_candidates(

                theme_scores,

                early_data,

                catalyst_data,

                market_data

            )
        )

    except Exception as error:

        print()

        print(
            "Decision ranking error:"
        )

        print(
            error
        )

        traceback.print_exc()

        return []

    # --------------------------------------------------------
    # Add rotation context to every candidate.
    # --------------------------------------------------------

    candidates = (
        add_rotation_context(

            candidates,

            rotation_data

        )
    )

    # --------------------------------------------------------
    # Display final report.
    # --------------------------------------------------------

    try:

        decision_engine.display_report(

            candidates,

            theme_scores

        )

    except Exception as error:

        print()

        print(
            "Decision report error:"
        )

        print(
            error
        )

        traceback.print_exc()

    return candidates


# ============================================================
# FINAL SUMMARY
# ============================================================

def print_final_summary(
    candidates
):

    print()

    print(
        "=" * 110
    )

    print(
        "                 JARVIS FINAL SUMMARY"
    )

    print(
        "=" * 110
    )

    print()

    qualifying = [

        candidate

        for candidate in candidates

        if candidate.get(
            "score",
            0
        ) >= 60

    ]

    if not qualifying:

        print(
            "No candidates passed the "
            "research threshold."
        )

    else:

        print(
            "TOP RESEARCH CANDIDATES"
        )

        print()

        for index, candidate in enumerate(

            qualifying[:10],

            start=1

        ):

            ticker = candidate.get(
                "ticker",
                "UNKNOWN"
            )

            score = float(
                candidate.get(
                    "score",
                    0
                )
            )

            style = candidate.get(
                "style",
                "WATCH"
            )

            rotation_theme = candidate.get(
                "rotation_theme",
                ""
            )

            rotation_phase = candidate.get(
                "rotation_phase",
                ""
            )

            print(

                f"{index:2}. "

                f"{ticker:<6}"

                f" | "

                f"{score:>6.2f}"

                f"/100"

                f" | "

                f"{style}"

            )

            if rotation_theme:

                print(

                    f"     Rotation Theme: "
                    f"{rotation_theme}"

                )

            if rotation_phase:

                print(

                    f"     Rotation Phase: "
                    f"{rotation_phase}"

                )

    print()

    print(
        "IMPORTANT:"
    )

    print(
        "These are research candidates, "
        "not trade instructions."
    )

    print(
        "Options are NOT recommended unless "
        "the underlying passes the research stage."
    )

    print()

    print(
        f"Finished: {datetime.now()}"
    )

    print()

    print(
        "=" * 110
    )


# ============================================================
# MAIN
# ============================================================

def main():

    print_header()

    start_time = datetime.now()

    # ========================================================
    # 1. ROTATION ENGINE
    # ========================================================

    rotation_data = (
        run_rotation_engine()
    )

    # ========================================================
    # 2. MARKET SCANNER
    # ========================================================

    market_data = (
        run_market_scanner()
    )

    # ========================================================
    # 3. EARLY MOVE ENGINE
    # ========================================================

    early_data = (
        run_early_move()
    )

    # ========================================================
    # 4. CATALYST ENGINE
    # ========================================================

    catalyst_data = (
        run_catalyst_engine()
    )

    # ========================================================
    # 5. DECISION ENGINE
    # ========================================================

    candidates = (
        run_decision_engine(

            market_data,

            early_data,

            catalyst_data,

            rotation_data

        )
    )

    # ========================================================
    # FINAL SUMMARY
    # ========================================================

    print_final_summary(
        candidates
    )

    # ========================================================
    # RUNTIME
    # ========================================================

    elapsed = (
        datetime.now()
        - start_time
    )

    print()

    print(
        "=" * 110
    )

    print(
        f"Total runtime: {elapsed}"
    )

    print(
        "=" * 110
    )

    print()


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    main()