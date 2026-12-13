from performance_tracker import record_signal


# ============================================================
# JARVIS PAPER SIGNAL AGENT
# ============================================================


def create_signal(
    ticker,
    strategy,
    score
):

    if score < 70:

        print(
            f"{ticker}: "
            f"score {score} "
            f"below paper threshold"
        )

        return

    print()

    print(
        "----------------------------------------"
    )

    print(
        "JARVIS PAPER SIGNAL"
    )

    print(
        "----------------------------------------"
    )

    print(
        f"Ticker: {ticker}"
    )

    print(
        f"Strategy: {strategy}"
    )

    print(
        f"Score: {score}"
    )

    print(
        "Action: PAPER TRACK ONLY"
    )

    print(
        "No order submitted."
    )

    print(
        "----------------------------------------"
    )

    record_signal(
        ticker,
        strategy,
        score,
        target_days=30
    )


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    create_signal(
        "MU",
        "EARLY_MOVE",
        85
    )