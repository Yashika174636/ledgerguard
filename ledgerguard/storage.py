"""SQLite persistence for transaction audit records."""

import json
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from ledgerguard.models import Transaction, ValidationResult


def database_path() -> Path:
    """Return the configured database path, creating its parent directory."""
    path = Path(os.getenv("LEDGERGUARD_DB_PATH", "data/ledgerguard.db"))
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(database_path(), timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database() -> None:
    """Create the audit table and its lookup indexes when needed."""
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id TEXT NOT NULL,
                account_id TEXT NOT NULL,
                amount REAL NOT NULL,
                timestamp TEXT NOT NULL,
                status TEXT NOT NULL,
                risk_score REAL NOT NULL,
                flags TEXT NOT NULL,
                payload TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_audit_transaction_id "
            "ON audit_logs (transaction_id)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_audit_account_timestamp "
            "ON audit_logs (account_id, created_at)"
        )


def get_transaction_context(
    transaction: Transaction,
) -> tuple[bool, int, list[float]]:
    """Look up duplicate IDs and recent account activity for rule checks."""
    one_hour_ago = (
        datetime.now(timezone.utc) - timedelta(hours=1)
    ).isoformat()
    with get_connection() as connection:
        duplicate = connection.execute(
            "SELECT 1 FROM audit_logs WHERE transaction_id = ? LIMIT 1",
            (transaction.transaction_id,),
        ).fetchone()
        recent_count = connection.execute(
            """
            SELECT COUNT(*) AS count FROM audit_logs
            WHERE account_id = ? AND created_at >= ?
            """,
            (transaction.account_id, one_hour_ago),
        ).fetchone()["count"]
        rows = connection.execute(
            """
            SELECT amount FROM audit_logs
            WHERE account_id = ? ORDER BY id DESC LIMIT 100
            """,
            (transaction.account_id,),
        ).fetchall()
    return bool(duplicate), int(recent_count), [float(row["amount"]) for row in rows]


def write_audit_record(
    transaction: Transaction, result: ValidationResult
) -> None:
    """Write every evaluated transaction, including rejected attempts."""
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO audit_logs (
                transaction_id, account_id, amount, timestamp, status,
                risk_score, flags, payload, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                transaction.transaction_id,
                transaction.account_id,
                transaction.amount,
                transaction.timestamp.isoformat(),
                "valid" if result.valid else "rejected",
                result.risk_score,
                json.dumps(result.flags),
                transaction.model_dump_json(),
                datetime.now(timezone.utc).isoformat(),
            ),
        )


def list_audit_records(
    *, limit: int = 100, offset: int = 0, account_id: str | None = None
) -> list[dict]:
    """Return audit records newest-first, optionally filtered by account."""
    query = "SELECT * FROM audit_logs"
    parameters: list = []
    if account_id:
        query += " WHERE account_id = ?"
        parameters.append(account_id)
    query += " ORDER BY id DESC LIMIT ? OFFSET ?"
    parameters.extend([limit, offset])

    with get_connection() as connection:
        rows = connection.execute(query, parameters).fetchall()
    records: list[dict] = []
    for row in rows:
        record = dict(row)
        record["flags"] = json.loads(record["flags"])
        record["payload"] = json.loads(record["payload"])
        records.append(record)
    return records
