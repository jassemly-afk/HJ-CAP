"""
SQLite database access layer.

Exposes a single ``get_connection`` helper plus ``init_db`` which creates
the schema on first run. The rest of the application never touches
sqlite3 directly - it goes through :mod:`gas_sales.repository`.
"""

from __future__ import annotations

import logging
import sqlite3
from contextlib import contextmanager
from typing import Iterator

from .config import DATABASE_PATH

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# DDL - the schema is created with IF NOT EXISTS so init_db is idempotent.
# ---------------------------------------------------------------------------
_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS daily_sales (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    notice_number   TEXT    NOT NULL UNIQUE,
    sale_date       TEXT    NOT NULL,     -- ISO YYYY-MM-DD
    sale_time       TEXT    NOT NULL,     -- HH:MM
    gas_type        INTEGER NOT NULL,     -- 11 or 15 (kg)
    quantity        INTEGER NOT NULL CHECK (quantity >= 0),
    delivery_method TEXT    NOT NULL,
    tank_count      INTEGER NOT NULL CHECK (tank_count >= 0),
    notes           TEXT    DEFAULT '',
    created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS transfers (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    notice_number     TEXT    NOT NULL UNIQUE,
    transfer_date     TEXT    NOT NULL,
    transfer_time     TEXT    NOT NULL,
    transport_method  TEXT    NOT NULL,
    quantity          INTEGER NOT NULL CHECK (quantity >= 0),
    product_number    TEXT    NOT NULL,
    from_tank         TEXT    NOT NULL,
    to_tank           TEXT    NOT NULL,
    from_warehouse    TEXT    NOT NULL,
    to_warehouse      TEXT    NOT NULL,
    notes             TEXT    DEFAULT '',
    created_at        TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- Simple per-day counter used to generate unique notice numbers
-- without having to SELECT MAX(...) on every insert.
CREATE TABLE IF NOT EXISTS notice_sequences (
    prefix      TEXT NOT NULL,
    seq_date    TEXT NOT NULL,     -- YYYYMMDD
    last_value  INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (prefix, seq_date)
);

CREATE INDEX IF NOT EXISTS idx_sales_date    ON daily_sales(sale_date);
CREATE INDEX IF NOT EXISTS idx_transfers_date ON transfers(transfer_date);
"""


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Yield a sqlite3 connection with sensible defaults.

    * ``row_factory`` is set to :class:`sqlite3.Row` so query results
      can be accessed by column name.
    * Foreign keys are enabled (future-proofing).
    * WAL mode is enabled so partially-written transactions can be
      recovered after an unexpected shutdown.
    * On success Python's implicit transaction is committed; on
      exception it is rolled back.
    """
    conn = sqlite3.connect(DATABASE_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        # PRAGMA statements run outside the implicit transaction.
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        yield conn
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except sqlite3.Error:
            pass
        logger.exception("Database operation failed; rolled back.")
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create the database schema if it does not already exist."""
    logger.info("Initializing database at %s", DATABASE_PATH)
    # executescript opens its own transaction, so we bypass the
    # context manager's commit to avoid double-commit warnings.
    conn = sqlite3.connect(DATABASE_PATH, timeout=10)
    try:
        conn.executescript(_SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()
