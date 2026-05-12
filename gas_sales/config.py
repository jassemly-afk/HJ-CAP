"""
Global configuration: paths, constants, and domain enumerations.

All business-level constants (allowed gas types, delivery methods,
product numbers, etc.) live here so they can be reused across the
data layer, services, and the GUI without duplication.
"""

from __future__ import annotations

from pathlib import Path

# ---------------------------------------------------------------------------
# Filesystem layout
# ---------------------------------------------------------------------------
BASE_DIR: Path = Path(__file__).resolve().parent.parent
DATA_DIR: Path = BASE_DIR / "data"
ASSETS_DIR: Path = BASE_DIR / "assets"
REPORTS_DIR: Path = DATA_DIR / "reports"

DATABASE_PATH: Path = DATA_DIR / "hjcap.db"
LOGO_PATH: Path = ASSETS_DIR / "logo.png"  # optional; PDF still works without it

# Ensure required directories always exist at import time.
for _p in (DATA_DIR, ASSETS_DIR, REPORTS_DIR):
    _p.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Company branding (shown on PDFs and the GUI header)
# ---------------------------------------------------------------------------
COMPANY_NAME_AR = "شركة HJ-CAP لتوزيع الغاز"
COMPANY_NAME_EN = "HJ-CAP Gas Distribution"
COMPANY_TAGLINE = "نظام إدارة مبيعات الغاز"


# ---------------------------------------------------------------------------
# Domain enumerations (kept as plain tuples so they are easy to bind to
# Tkinter Combobox widgets and to validate against in the service layer).
# ---------------------------------------------------------------------------

# Cylinder sizes supported by the system (kilograms).
GAS_TYPES: tuple[int, ...] = (11, 15)

# Delivery methods used on the daily sales notice.
DELIVERY_METHODS: tuple[str, ...] = (
    "الشركة",       # Company
    "الجمعية",      # Association
    "خط الأنابيب",  # Pipeline
)

# Transport methods accepted on a transfer notice (same domain as delivery).
TRANSPORT_METHODS: tuple[str, ...] = DELIVERY_METHODS

# Product numbers that are valid on a transfer notice.
PRODUCT_NUMBERS: tuple[str, ...] = ("16291", "14358", "14360")


# ---------------------------------------------------------------------------
# Notice-number prefixes. A notice number is guaranteed unique because it
# combines the prefix, the current date, and an auto-incrementing sequence
# that is stored in the database (see services.generate_notice_number).
# ---------------------------------------------------------------------------
SALES_NOTICE_PREFIX = "SN"
TRANSFER_NOTICE_PREFIX = "TR"
