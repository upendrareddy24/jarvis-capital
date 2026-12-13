import sqlite3
import pandas as pd

from config import DATABASE_FILE


# ============================================================
# JARVIS SCORE CALIBRATION
# ============================================================


def load_data():

    connection = sqlite3.connect(
        DATABASE_FILE
    )

    query = """
        SELECT
            ticker,
            strategy,
            score,
            return_percent,
            max_return_percent
        FROM performance_tracking
        WHERE return_percent IS NOT NULL
    """

    df = pd.read_sql_query(
        query,
        connection
    )

    connection.close()

    return df


# ============================================================
# SCORE BUCKET
# ============================================================

def score_bucket(score):

    if score >= 90:
        return "90-100"

    if score >= 80:
        return "80-89"

    if score >= 70:
        return "70-79"

    if score >= 60:
        return "60-69"

    if score >= 50:
        return "50-59"

    return "<50"


# ============================================================
# CALIBRATION
# ============================================================

def calibrate(df):

    if df.empty:

        print()
        print(
            "No completed observations yet."
        )

        print(
            "JARVIS needs more paper-trade history."
        )

        return

    df["Bucket"] = (
        df["score"]
        .apply(score_bucket)
    )

    print()

    print("=" * 110)

    print(
        "              J A R V I S"
    )

    print(
        "              SCORE CALIBRATION"
    )

    print("=" * 110)

    print()

    buckets = [
        "90-100",
        "80-89",
        "70-79",
        "60-69",
        "50-59",
        "<50"
    ]

    for bucket in buckets:

        group = df[
            df["Bucket"] == bucket
        ]

        if group.empty:

            continue

        count = len(group)

        avg_return = (
            group["return_percent"]
            .mean()
        )

        median_return = (
            group["return_percent"]
            .median()
        )

        positive_rate = (
            (
                group["return_percent"]
                > 0
            )
            .mean()
            * 100
        )

        best_return = (
            group["return_percent"]
            .max()
        )

        worst_return = (
            group["return_percent"]
            .min()
        )

        avg_max_return = (
            group["max_return_percent"]
            .mean()
        )

        print(
            f"SCORE {bucket}"
        )

        print(
            f"  Observations: "
            f"{count}"
        )

        print(
            f"  Positive return: "
            f"{positive_rate:.2f}%"
        )

        print(
            f"  Average return: "
            f"{avg_return:+.2f}%"
        )

        print(
            f"  Median return: "
            f"{median_return:+.2f}%"
        )

        print(
            f"  Best return: "
            f"{best_return:+.2f}%"
        )

        print(
            f"  Worst return: "
            f"{worst_return:+.2f}%"
        )

        print(
            f"  Average max return: "
            f"{avg_max_return:+.2f}%"
        )

        print()

    print("=" * 110)


# ============================================================
# STRATEGY CALIBRATION
# ============================================================

def strategy_calibration(df):

    if df.empty:

        return

    print()

    print("=" * 110)

    print(
        "             STRATEGY PERFORMANCE"
    )

    print("=" * 110)

    print()

    grouped = (
        df
        .groupby("strategy")
    )

    for strategy, group in grouped:

        count = len(group)

        avg_return = (
            group["return_percent"]
            .mean()
        )

        median_return = (
            group["return_percent"]
            .median()
        )

        positive_rate = (
            (
                group["return_percent"]
                > 0
            )
            .mean()
            * 100
        )

        print(
            f"{strategy:25}"
            f" Signals: {count:4} |"
            f" Positive: {positive_rate:6.2f}% |"
            f" Avg: {avg_return:+7.2f}% |"
            f" Median: {median_return:+7.2f}%"
        )

    print()

    print("=" * 110)


# ============================================================
# MAIN
# ============================================================

def main():

    df = load_data()

    calibrate(df)

    strategy_calibration(df)


if __name__ == "__main__":

    main()