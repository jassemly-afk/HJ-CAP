"""Typed data models used across the application."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class DailySale:
    """A single daily-sales notice row."""

    notice_number: str
    sale_date: str          # ISO YYYY-MM-DD
    sale_time: str          # HH:MM
    gas_type: int           # 11 or 15
    quantity: int
    delivery_method: str
    tank_count: int
    notes: str = ""
    id: Optional[int] = None
    created_at: Optional[str] = None


@dataclass
class Transfer:
    """A single transfer notice row."""

    notice_number: str
    transfer_date: str
    transfer_time: str
    transport_method: str
    quantity: int
    product_number: str
    from_tank: str
    to_tank: str
    from_warehouse: str
    to_warehouse: str
    notes: str = ""
    id: Optional[int] = None
    created_at: Optional[str] = None
