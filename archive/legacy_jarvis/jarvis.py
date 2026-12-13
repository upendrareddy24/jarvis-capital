"""
JARVIS MASTER ORCHESTRATOR V4

Pipeline:

    1. Rotation Engine
    2. Market Scanner
    3. Early Move Engine
    4. Catalyst Engine
    5. Asymmetric Opportunity Engine
    6. Decision Engine

PAPER / RESEARCH MODE ONLY.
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
    sys.path.insert(0, BASE_DIR)


# ============================================================
# IMPORTS
# ============================================================

try:
    import rotation_engine
except Exception as error:
    print(f"ERROR loading rotation_engine.py: {error}")
    rotation_engine = None


try:
    import market_scanner
except Exception as error:
    print(f"ERROR loading market_scanner.py: {error}")
    market_scanner = None


try:
    import early_move_engine
except Exception as error:
    print(f"ERROR loading early_move_engine.py: {error}")
    early_move_engine = None


try:
    import catalyst_agent
except Exception as error:
    print(f"ERROR loading catalyst_agent.py: {error}")
    catalyst_agent = None


try:
    import asymmetric_engine
except Exception as error:
    print(f"ERROR loading asymmetric_engine.py: {error}")
    asymmetric_engine = None

try:
    import research_gate
except Exception as error:
    print(f"ERROR loading research_gate.py: {error}")
    research_gate = None


try:
    import decision_engine
except Exception as error:
    print(f"ERROR loading decision_engine.py: {error}")
    decision_engine = None


# ============================================================
# HEADER
# ============================================================

def print_header():

    print()

    print("=" * 110)

    print(
        "                         J A R V I S"
    )

    print(
        "                 MARKET INTELLIGENCE HUB"
    )

    print(
        "                  MASTER ORCHESTRATOR V4"
    )

    print("=" * 110)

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

    print("=" * 110)

    print(
        "1/6  JARVIS ROTATION ENGINE"
    )

    print("=" * 110)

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

        result = rotation_engine.run()

        if result is None:

            return {
                "themes": [],
                "rotations": [],
                "early_themes": [],
            }

        return result

    except Exception as error:

        print(
            f"Rotation engine error: {error}"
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

    print("=" * 110)

    print(
        "2/6  MARKET SCANNER"
    )

    print("=" * 110)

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

            results[ticker] = {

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

        print()

        print(
            f"Market scanner completed: "
            f"{len(results)} stocks."
        )

    except Exception as error:

        print(
            f"Market scanner error: {error}"
        )

        traceback.print_exc()

    return results


# ============================================================
# 3. EARLY MOVE ENGINE
# ============================================================

def run_early_move():

    print()

    print("=" * 110)

    print(
        "3/6  EARLY-MOVE ENGINE"
    )

    print("=" * 110)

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

        if df is None or df.empty:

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

        print(
            f"Early-move engine error: {error}"
        )

        traceback.print_exc()

    return results


# ============================================================
# 4. CATALYST ENGINE
# ============================================================

def run_catalyst_engine():

    print()

    print("=" * 110)

    print(
        "4/6  CATALYST ENGINE"
    )

    print("=" * 110)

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

                key=lambda x:
                    float(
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

            normalized_score = min(
                raw_score / 35 * 100,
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
            f"{len(results)} stocks."
        )

    except Exception as error:

        print(
            f"Catalyst engine error: {error}"
        )

        traceback.print_exc()

    return results


# ============================================================
# 5. DECISION ENGINE
# ============================================================

def run_decision_engine(
    market_data,
    early_data,
    catalyst_data,
    rotation_data
):

    print()

    print("=" * 110)

    print(
        "5/6  JARVIS DECISION ENGINE"
    )

    print("=" * 110)

    print()

    if decision_engine is None:

        print(
            "Decision engine unavailable."
        )

        return []

    # --------------------------------------------------------
    # Rotation theme scores
    # --------------------------------------------------------

    theme_scores = {}

    for theme in rotation_data.get(
        "themes",
        []
    ):

        if not isinstance(
            theme,
            dict
        ):
            continue

        theme_name = theme.get(
            "theme",
            ""
        )

        score = float(
            theme.get(
                "opportunity",
                0
            )
        )

        if theme_name:

            theme_scores[
                theme_name
            ] = score

    # --------------------------------------------------------
    # Map research names to decision names
    # --------------------------------------------------------

    aliases = {

        "AI Infrastructure":
            "AI",

        "Copper / Metals":
            "Copper",

        "Aerospace / Defense":
            "Defense",

    }

    normalized_theme_scores = {}

    for theme, score in (
        theme_scores.items()
    ):

        mapped = aliases.get(
            theme,
            theme
        )

        normalized_theme_scores[
            mapped
        ] = max(

            normalized_theme_scores.get(
                mapped,
                0
            ),

            score

        )

    # --------------------------------------------------------
    # REAL decision engine call
    # --------------------------------------------------------

    try:

        candidates = (
            decision_engine
            .rank_candidates(

                normalized_theme_scores,

                early_data,

                catalyst_data,

                market_data

            )
        )

    except Exception as error:

        print(
            f"Decision engine error: {error}"
        )

        traceback.print_exc()

        return []

    # --------------------------------------------------------
    # Add rotation information
    # --------------------------------------------------------

    theme_lookup = {}

    for theme in rotation_data.get(
        "themes",
        []
    ):

        if not isinstance(
            theme,
            dict
        ):
            continue

        theme_name = theme.get(
            "theme",
            ""
        )

        mapped = aliases.get(
            theme_name,
            theme_name
        )

        theme_lookup[
            mapped
        ] = theme

    for candidate in candidates:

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

        best_theme = None

        best_score = 0

        for theme_name in candidate_themes:

            mapped = aliases.get(
                theme_name,
                theme_name
            )

            record = theme_lookup.get(
                mapped
            )

            if record:

                opportunity = float(
                    record.get(
                        "opportunity",
                        0
                    )
                )

                if opportunity > best_score:

                    best_score = opportunity

                    best_theme = record

        if best_theme:

            candidate[
                "rotation_theme"
            ] = best_theme.get(
                "theme",
                ""
            )

            candidate[
                "rotation_phase"
            ] = best_theme.get(
                "phase",
                ""
            )

            candidate[
                "rotation_score"
            ] = best_score

    # --------------------------------------------------------
    # Display standard decision report
    # --------------------------------------------------------

    try:

        decision_engine.display_report(

            candidates,

            normalized_theme_scores

        )

    except Exception as error:

        print(
            f"Decision report error: {error}"
        )

    return candidates


# ============================================================
# 6. ASYMMETRIC ENGINE
# ============================================================

def run_asymmetric_engine(
    candidates,
    rotation_data,
    early_data,
    catalyst_data,
    market_data
):

    print()

    print("=" * 110)

    print(
        "6/6  JARVIS ASYMMETRIC OPPORTUNITY ENGINE"
    )

    print("=" * 110)

    print()

    if asymmetric_engine is None:

        print(
            "Asymmetric engine unavailable."
        )

        return []

    try:

        results = (
            asymmetric_engine.run(

                candidates,

                rotation_data,

                early_data,

                catalyst_data,

                market_data

            )
        )

        return results or []

    except Exception as error:

        print(
            f"Asymmetric engine error: {error}"
        )

        traceback.print_exc()

        return []


# ============================================================
# 7. RESEARCH GATE
# ============================================================

def run_research_gate(asymmetric_results):

    print()

    print("=" * 110)

    print(
        "7/7  JARVIS RESEARCH GATE"
    )

    print("=" * 110)

    print()

    if research_gate is None:

        print(
            "Research Gate unavailable."
        )

        return {
            "tier_a": [],
            "tier_b": [],
            "tier_c": []
        }

    try:

        results = research_gate.run(
            asymmetric_results
        )

        return results or {
            "tier_a": [],
            "tier_b": [],
            "tier_c": []
        }

    except Exception as error:

        print(
            f"Research Gate error: {error}"
        )

        traceback.print_exc()

        return {
            "tier_a": [],
            "tier_b": [],
            "tier_c": []
        }

# ============================================================
# FINAL SUMMARY
# ============================================================

def print_final_summary(
    candidates,
    asymmetric_results
):

    print()

    print("=" * 110)

    print(
        "                 JARVIS FINAL SUMMARY"
    )

    print("=" * 110)

    print()

    # ========================================================
    # STANDARD CONVICTION
    # ========================================================

    print(
        "TOP JARVIS CONVICTION"
    )

    print()

    for index, candidate in enumerate(
        candidates[:10],
        start=1
    ):

        ticker = candidate.get(
            "ticker",
            "UNKNOWN"
        )

        score = candidate.get(
            "score"
        )

        if score is None:
            score_text = "N/A"
        else:
            try:
                score_text = f"{float(score):.2f}"
            except Exception:
                score_text = "N/A"

        style = candidate.get(
            "style",
            "WATCH"
        )

        print(
            f"{index:2}. "
            f"{ticker:<6}"
            f" | "
            f"{score_text:>6}/100"
            f" | "
            f"{style}"
        )

        rotation_theme = candidate.get(
            "rotation_theme"
        )

        if rotation_theme:

            print(
                f"     Rotation Theme: "
                f"{rotation_theme}"
            )

        rotation_phase = candidate.get(
            "rotation_phase"
        )

        if rotation_phase:

            print(
                f"     Rotation Phase: "
                f"{rotation_phase}"
            )

    # ========================================================
    # ASYMMETRIC OPPORTUNITIES
    # ========================================================

    print()

    print("=" * 110)

    print(
        "             JARVIS ASYMMETRIC OPPORTUNITIES V2"
    )

    print("=" * 110)

    print()

    if not asymmetric_results:

        print(
            "No asymmetric research candidates."
        )

    else:

        for index, item in enumerate(
            asymmetric_results[:10],
            start=1
        ):

            ticker = item.get(
                "ticker",
                "UNKNOWN"
            )

            score = item.get(
                "asymmetric_score"
            )

            if score is None:

                score_text = "N/A"

            else:

                try:

                    score_text = (
                        f"{float(score):.2f}"
                    )

                except Exception:

                    score_text = "N/A"

            classification = item.get(
                "classification",
                "⚪ RESEARCH"
            )

            print(
                f"{index:2}. "
                f"{ticker:<6}"
                f" | "
                f"{score_text:>6}/100"
                f" | "
                f"{classification}"
            )

            # ------------------------------------------------
            # SAFE FORMATTER
            # ------------------------------------------------

            def safe_display(
                value,
                decimals=1,
                suffix=""
            ):

                if value is None:

                    return "N/A"

                try:

                    return (
                        f"{float(value):.{decimals}f}"
                        f"{suffix}"
                    )

                except Exception:

                    return "N/A"

            # ------------------------------------------------
            # THEME
            # ------------------------------------------------

            theme = item.get(
                "theme"
            )

            if not theme:

                theme = "N/A"

            print(
                f"     Theme: "
                f"{theme}"
                f" | Theme: "
                f"{safe_display(item.get('theme_score'))}"
                f" | Earlyness: "
                f"{safe_display(item.get('earliness_score'))}"
            )

            # ------------------------------------------------
            # EXTENSION / CATALYST / MARKET
            # ------------------------------------------------

            print(
                f"     Extension: "
                f"{safe_display(item.get('extension_score'))}"
                f" | Catalyst: "
                f"{safe_display(item.get('catalyst_score'))}"
                f" | Market: "
                f"{safe_display(item.get('market_score'))}"
            )

            # ------------------------------------------------
            # DATA QUALITY
            # ------------------------------------------------

            print(
                f"     Data Quality: "
                f"{safe_display(item.get('data_quality'), 0)}%"
            )

            # ------------------------------------------------
            # PRICE / RSI / RETURNS
            # ------------------------------------------------

            print(
                f"     Price: "
                f"{safe_display(item.get('price'), 2)}"
                f" | RSI: "
                f"{safe_display(item.get('rsi'), 2)}"
            )

            print(
                f"     5D: "
                f"{safe_display(item.get('return_5d'), 2, '%')}"
                f" | 20D: "
                f"{safe_display(item.get('return_20d'), 2, '%')}"
            )

            # ------------------------------------------------
            # ROTATION
            # ------------------------------------------------

            rotation_phase = item.get(
                "rotation_phase"
            )

            if rotation_phase:

                print(
                    f"     Rotation Phase: "
                    f"{rotation_phase}"
                )

            # ------------------------------------------------
            # CATALYST
            # ------------------------------------------------

            catalyst = item.get(
                "catalyst"
            )

            if catalyst:

                print(
                    f"     Catalyst: "
                    f"{str(catalyst)[:140]}"
                )

            print()

    # ========================================================
    # MODE
    # ========================================================

    print("=" * 110)

    print(
        "PAPER / RESEARCH MODE"
    )

    print(
        "Missing data is not treated as bullish evidence."
    )

    print(
        "These rankings are research signals."
    )

    print(
        "They do not predict future returns."
    )

    print(
        "They do not submit orders."
    )

    print(
        "Options can lose 100% of premium."
    )

    print("=" * 110)

    print()

    print(
        f"Finished: {datetime.now()}"
    )

# ============================================================
# MAIN
# ============================================================

def main():

    print_header()

    start_time = datetime.now()

    # ========================================================
    # 1. ROTATION
    # ========================================================

    rotation_data = (
        run_rotation_engine()
    )

    # ========================================================
    # 2. MARKET
    # ========================================================

    market_data = (
        run_market_scanner()
    )

    # ========================================================
    # 3. EARLY MOVE
    # ========================================================

    early_data = (
        run_early_move()
    )

    # ========================================================
    # 4. CATALYST
    # ========================================================

    catalyst_data = (
        run_catalyst_engine()
    )

    # ========================================================
    # 5. DECISION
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
    # 6. ASYMMETRIC
    # ========================================================

    asymmetric_results = (
        run_asymmetric_engine(

            candidates,

            rotation_data,

            early_data,

            catalyst_data,

            market_data

        )
    )

    # ========================================================
    # 7. RESEARCH GATE
    # ========================================================

    research_gate_results = (
        run_research_gate(
            asymmetric_results
        )
    )

    tier_a = research_gate_results.get(
        "tier_a",
        []
    )

    tier_b = research_gate_results.get(
        "tier_b",
        []
    )

    tier_c = research_gate_results.get(
        "tier_c",
        []
    )

    # ========================================================
    # FINAL
    # ========================================================

    print_final_summary(

        candidates,

        asymmetric_results

    )

    # ========================================================
    # RUNTIME
    # ========================================================

    elapsed = (
        datetime.now()
        - start_time
    )

    print()

    print("=" * 110)

    print(
        f"Total runtime: {elapsed}"
    )

    print("=" * 110)

    print()


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    main()