"""
Service / business-logic layer.

The GUI talks to these functions, never to the repository directly.
Services are responsible for:

* Generating unique notice numbers.
* Validating user input via :mod:`gas_sales.utils`.
* Orchestrating the repository calls.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional

from . import repository
from .config import (
    DELIVERY_METHODS,
    GAS_TYPES,
    PRODUCT_NUMBERS,
    SALES_NOTICE_PREFIX,
    TRANSFER_NOTICE_PREFIX,
    TRANSPORT_METHODS,
)
from .models import DailySale, Transfer
from .utils import (
    ValidationError,
    now_date,
    now_time,
    parse_date,
    parse_time,
    require_in,
    require_non_empty,
    require_positive_int,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Notice-number generation
# ---------------------------------------------------------------------------
def generate_notice_number(prefix: str, *, when: Optional[datetime] = None) -> str:
    """
    Build a unique notice number of the form ``<PREFIX>-YYYYMMDD-NNNN``.

    The NNNN counter resets every day and is tracked in SQLite so two
    concurrent inserts cannot collide.
    """
    when = when or datetime.now()
    seq_date = when.strftime("%Y%m%d")
    seq_value = repository.next_sequence_value(prefix, seq_date)
    return f"{prefix}-{seq_date}-{seq_value:04d}"


# ---------------------------------------------------------------------------
# Daily sales
# ---------------------------------------------------------------------------
def create_daily_sale(
    *,
    gas_type: int,
    quantity,
    delivery_method: str,
    tank_count,
    sale_date: Optional[str] = None,
    sale_time: Optional[str] = None,
    notes: str = "",
) -> DailySale:
    """Validate input, persist a sale, and return the saved row."""
    gas_type = int(gas_type)
    require_in(gas_type, GAS_TYPES, "نوع الاسطوانة (كجم)")
    quantity = require_positive_int(quantity, "الكمية")
    require_in(delivery_method, DELIVERY_METHODS, "طريقة التوصيل")
    tank_count = require_positive_int(tank_count, "عدد الخزانات")

    sale_date = parse_date(sale_date) if sale_date else now_date()
    sale_time = parse_time(sale_time) if sale_time else now_time()

    sale = DailySale(
        notice_number=generate_notice_number(SALES_NOTICE_PREFIX),
        sale_date=sale_date,
        sale_time=sale_time,
        gas_type=gas_type,
        quantity=quantity,
        delivery_method=delivery_method,
        tank_count=tank_count,
        notes=notes or "",
    )
    sale.id = repository.insert_sale(sale)
    logger.info("Created sale %s", sale.notice_number)
    return sale


# ---------------------------------------------------------------------------
# Transfers
# ---------------------------------------------------------------------------
def create_transfer(
    *,
    transport_method: str,
    quantity,
    product_number: str,
    from_tank: str,
    to_tank: str,
    from_warehouse: str,
    to_warehouse: str,
    transfer_date: Optional[str] = None,
    transfer_time: Optional[str] = None,
    notes: str = "",
) -> Transfer:
    """Validate input, persist a transfer, and return the saved row."""
    require_in(transport_method, TRANSPORT_METHODS, "طريقة النقل")
    quantity = require_positive_int(quantity, "الكمية")
    require_in(str(product_number), PRODUCT_NUMBERS, "رقم المنتج")
    from_tank = require_non_empty(from_tank, "خزان المصدر")
    to_tank = require_non_empty(to_tank, "خزان الوجهة")
    from_warehouse = require_non_empty(from_warehouse, "المستودع المصدر")
    to_warehouse = require_non_empty(to_warehouse, "المستودع الوجهة")

    transfer_date = parse_date(transfer_date) if transfer_date else now_date()
    transfer_time = parse_time(transfer_time) if transfer_time else now_time()

    transfer = Transfer(
        notice_number=generate_notice_number(TRANSFER_NOTICE_PREFIX),
        transfer_date=transfer_date,
        transfer_time=transfer_time,
        transport_method=transport_method,
        quantity=quantity,
        product_number=str(product_number),
        from_tank=from_tank,
        to_tank=to_tank,
        from_warehouse=from_warehouse,
        to_warehouse=to_warehouse,
        notes=notes or "",
    )
    transfer.id = repository.insert_transfer(transfer)
    logger.info("Created transfer %s", transfer.notice_number)
    return transfer


# ---------------------------------------------------------------------------
# Re-exports so GUI code only needs to import from services.
# ---------------------------------------------------------------------------
list_sales = repository.list_sales
list_transfers = repository.list_transfers
delete_sale = repository.delete_sale
delete_transfer = repository.delete_transfer

__all__ = [
    "ValidationError",
    "create_daily_sale",
    "create_transfer",
    "delete_sale",
    "delete_transfer",
    "generate_notice_number",
    "list_sales",
    "list_transfers",
]
