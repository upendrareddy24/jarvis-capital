import sqlite3
from datetime import datetime, timedelta

from data_provider import get_history
from config import DATABASE_FILE


# ============================================================
# JARVIS PERFORMANCE TRACKER
# ============================================================


def connect():

    return sqlite3.connect(
        DATABASE_FILE
    )


# ============================================================
# CREATE PERFORMANCE TABLE
# ============================================================

def initialize():

    connection = connect()

    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS
        performance_tracking (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            created_at TEXT,

            ticker TEXT,

            strategy TEXT,

            entry_price REAL,

            score REAL,

            target_days INTEGER,

            target_price REAL,

            return_percent REAL,

            max_price REAL,

            max_return_percent REAL,

            status TEXT
        )
    """)

    connection.commit()

    connection.close()


# ============================================================
# RECORD PAPER SIGNAL
# ============================================================

def record_signal(
    ticker,
    strategy,
    score,
    target_days=30
):

    data = get_history(
        ticker,
        period="5d"
    )

    if data is None:

        print(
            f"Could not get price for {ticker}"
        )

        return

    entry_price = float(
        data["Close"].iloc[-1]
    )

    connection = connect()

    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO performance_tracking
        (
            created_at,
            ticker,
            strategy,
            entry_price,
            score,
            target_days,
            status
        )

        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (

        datetime.now().isoformat(),

        ticker,

        strategy,

        entry_price,

        score,

        target_days,

        "OPEN"

    ))

    connection.commit()

    connection.close()

    print()

    print(
        f"Recorded paper signal:"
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
        f"Entry: ${entry_price:.2f}"
    )


# ============================================================
# UPDATE OPEN SIGNALS
# ============================================================

def update_signals():

    connection = connect()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            id,
            ticker,
            entry_price,
            target_days,
            created_at
        FROM performance_tracking
        WHERE status = 'OPEN'
    """)

    rows = cursor.fetchall()

    connection.close()

    if not rows:

        print(
            "No open paper signals."
        )

        return

    print()

    print(
        "Updating paper signals..."
    )

    for row in rows:

        record_id = row[0]

        ticker = row[1]

        entry_price = row[2]

        target_days = row[3]

        created_at = (
            datetime.fromisoformat(
                row[4]
            )
        )

        data = get_history(
            ticker,
            period="6mo"
        )

        if data is None:

            continue

        current_price = float(
            data["Close"].iloc[-1]
        )

        return_percent = (
            current_price
            / entry_price
            - 1
        ) * 100

        max_price = float(
            data["High"].max()
        )

        max_return = (
            max_price
            / entry_price
            - 1
        ) * 100

        days_open = (
            datetime.now()
            - created_at
        ).days

        status = "OPEN"

        if days_open >= target_days:

            status = "CLOSED"

        connection = connect()

        cursor = connection.cursor()

        cursor.execute("""
            UPDATE performance_tracking

            SET
                target_price = ?,
                return_percent = ?,
                max_price = ?,
                max_return_percent = ?,
                status = ?

            WHERE id = ?
        """, (

            current_price,

            return_percent,

            max_price,

            max_return,

            status,

            record_id

        ))

        connection.commit()

        connection.close()

        print()

        print(
            f"{ticker}: "
            f"{return_percent:+.2f}%"
        )

        print(
            f"Maximum observed return: "
            f"{max_return:+.2f}%"
        )


# ============================================================
# PERFORMANCE REPORT
# ============================================================

def performance_report():

    connection = connect()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            strategy,
            COUNT(*),
            AVG(return_percent),
            AVG(max_return_percent)
        FROM performance_tracking
        WHERE return_percent IS NOT NULL
        GROUP BY strategy
    """)

    rows = cursor.fetchall()

    connection.close()

    print()

    print("=" * 90)

    print(
        "          JARVIS PERFORMANCE REPORT"
    )

    print("=" * 90)

    print()

    if not rows:

        print(
            "No completed observations yet."
        )

        print()

        print(
            "JARVIS needs paper signals before"
        )

        print(
            "it can measure strategy performance."
        )

        return

    for row in rows:

        strategy = row[0]

        count = row[1]

        avg_return = row[2]

        avg_max_return = row[3]

        print(
            f"{strategy:20} | "
            f"Signals: {count:4} | "
            f"Avg return: "
            f"{avg_return:+7.2f}% | "
            f"Avg max: "
            f"{avg_max_return:+7.2f}%"
        )

    print()

    print("=" * 90)


# ============================================================
# MAIN
# ============================================================

def main():

    initialize()

    print()

    print("=" * 90)

    print(
        "        J A R V I S PERFORMANCE TRACKER"
    )

    print("=" * 90)

    print()

    print(
        "1. Updating existing paper signals..."
    )

    update_signals()

    print()

    print(
        "2. Performance report..."
    )

    performance_report()

    print()

    print(
        "PAPER MODE ONLY"
    )

    print(
        "No real trades are executed."
    )

    print("=" * 90)


if __name__ == "__main__":

    main()