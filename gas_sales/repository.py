"""
Repository layer - all CRUD operations against the SQLite database.

Each function accepts a connection or opens its own, returning dataclass
instances (see :mod:`gas_sales.models`) rather than raw rows so the rest
of the code never depends on sqlite3 directly.
"""

from __future__ import annotations

import logging
from typing import List, Optional

from .database import get_connection
from .models import DailySale, Transfer

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Row -> model helpers
# ---------------------------------------------------------------------------
def _row_to_sale(row) -> DailySale:
    return DailySale(
        id=row["id"],
        notice_number=row["notice_number"],
        sale_date=row["sale_date"],
        sale_time=row["sale_time"],
        gas_type=row["gas_type"],
        quantity=row["quantity"],
        delivery_method=row["delivery_method"],
        tank_count=row["tank_count"],
        notes=row["notes"] or "",
        created_at=row["created_at"],
    )


def _row_to_transfer(row) -> Transfer:
    return Transfer(
        id=row["id"],
        notice_number=row["notice_number"],
        transfer_date=row["transfer_date"],
        transfer_time=row["transfer_time"],
        transport_method=row["transport_method"],
        quantity=row["quantity"],
        product_number=row["product_number"],
        from_tank=row["from_tank"],
        to_tank=row["to_tank"],
        from_warehouse=row["from_warehouse"],
        to_warehouse=row["to_warehouse"],
        notes=row["notes"] or "",
        created_at=row["created_at"],
    )


# ---------------------------------------------------------------------------
# Daily sales
# ---------------------------------------------------------------------------
def insert_sale(sale: DailySale) -> int:
    """Persist a :class:`DailySale` and return its new primary key."""
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO daily_sales
              (notice_number, sale_date, sale_time, gas_type, quantity,
               delivery_method, tank_count, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sale.notice_number,
                sale.sale_date,
                sale.sale_time,
                sale.gas_type,
                sale.quantity,
                sale.delivery_method,
                sale.tank_count,
                sale.notes,
            ),
        )
        return cur.lastrowid


def list_sales(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    limit: int = 500,
) -> List[DailySale]:
    """Return sales rows, optionally filtered by a date range."""
    clauses: list[str] = []
    params: list = []
    if date_from:
        clauses.append("sale_date >= ?")
        params.append(date_from)
    if date_to:
        clauses.append("sale_date <= ?")
        params.append(date_to)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(limit)

    with get_connection() as conn:
        rows = conn.execute(
            f"""
            SELECT * FROM daily_sales
            {where}
            ORDER BY sale_date DESC, sale_time DESC, id DESC
            LIMIT ?
            """,
            params,
        ).fetchall()
    return [_row_to_sale(r) for r in rows]


def delete_sale(sale_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM daily_sales WHERE id = ?", (sale_id,))


# ---------------------------------------------------------------------------
# Transfers
# ---------------------------------------------------------------------------
def insert_transfer(transfer: Transfer) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO transfers
              (notice_number, transfer_date, transfer_time, transport_method,
               quantity, product_number, from_tank, to_tank,
               from_warehouse, to_warehouse, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                transfer.notice_number,
                transfer.transfer_date,
                transfer.transfer_time,
                transfer.transport_method,
                transfer.quantity,
                transfer.product_number,
                transfer.from_tank,
                transfer.to_tank,
                transfer.from_warehouse,
                transfer.to_warehouse,
                transfer.notes,
            ),
        )
        return cur.lastrowid


def list_transfers(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    limit: int = 500,
) -> List[Transfer]:
    clauses: list[str] = []
    params: list = []
    if date_from:
        clauses.append("transfer_date >= ?")
        params.append(date_from)
    if date_to:
        clauses.append("transfer_date <= ?")
        params.append(date_to)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(limit)

    with get_connection() as conn:
        rows = conn.execute(
            f"""
            SELECT * FROM transfers
            {where}
            ORDER BY transfer_date DESC, transfer_time DESC, id DESC
            LIMIT ?
            """,
            params,
        ).fetchall()
    return [_row_to_transfer(r) for r in rows]


def delete_transfer(transfer_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM transfers WHERE id = ?", (transfer_id,))


# ---------------------------------------------------------------------------
# Notice-number sequence
# ---------------------------------------------------------------------------
def next_sequence_value(prefix: str, seq_date: str) -> int:
    """
    Atomically increment and return the next sequence number for
    ``(prefix, seq_date)``. A row is inserted on first use.
    """
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO notice_sequences(prefix, seq_date, last_value)
            VALUES (?, ?, 0)
            ON CONFLICT(prefix, seq_date) DO NOTHING
            """,
            (prefix, seq_date),
        )
        conn.execute(
            """
            UPDATE notice_sequences
               SET last_value = last_value + 1
             WHERE prefix = ? AND seq_date = ?
            """,
            (prefix, seq_date),
        )
        row = conn.execute(
            """
            SELECT last_value FROM notice_sequences
            WHERE prefix = ? AND seq_date = ?
            """,
            (prefix, seq_date),
        ).fetchone()
        return int(row["last_value"])
