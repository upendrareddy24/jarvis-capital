import sqlite3
from datetime import datetime

from config import DATABASE_FILE


def connect():

    return sqlite3.connect(
        DATABASE_FILE
    )


def initialize():

    connection = connect()

    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS
        research_snapshots (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            timestamp TEXT,

            ticker TEXT,

            theme TEXT,

            score REAL,

            market_score REAL,

            fundamental_score REAL,

            catalyst_score REAL,

            early_move_score REAL,

            status TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS
        theme_snapshots (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            timestamp TEXT,

            theme TEXT,

            score REAL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS
        alerts (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            timestamp TEXT,

            ticker TEXT,

            alert_type TEXT,

            message TEXT
        )
    """)

    connection.commit()

    connection.close()


def save_research(
    ticker,
    theme,
    score,
    market_score,
    fundamental_score,
    catalyst_score,
    early_move_score,
    status
):

    connection = connect()

    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO research_snapshots
        (
            timestamp,
            ticker,
            theme,
            score,
            market_score,
            fundamental_score,
            catalyst_score,
            early_move_score,
            status
        )

        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (

        datetime.now().isoformat(),

        ticker,

        theme,

        score,

        market_score,

        fundamental_score,

        catalyst_score,

        early_move_score,

        status

    ))

    connection.commit()

    connection.close()


def save_theme(
    theme,
    score
):

    connection = connect()

    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO theme_snapshots
        (
            timestamp,
            theme,
            score
        )

        VALUES (?, ?, ?)
    """, (

        datetime.now().isoformat(),

        theme,

        score

    ))

    connection.commit()

    connection.close()


def save_alert(
    ticker,
    alert_type,
    message
):

    connection = connect()

    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO alerts
        (
            timestamp,
            ticker,
            alert_type,
            message
        )

        VALUES (?, ?, ?, ?)
    """, (

        datetime.now().isoformat(),

        ticker,

        alert_type,

        message

    ))

    connection.commit()

    connection.close()


if __name__ == "__main__":

    initialize()

    print(
        "JARVIS memory initialized."
    )