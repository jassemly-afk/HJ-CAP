"""Small utility helpers: validation, datetime formatting, Arabic shaping."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Iterable


class ValidationError(ValueError):
    """Raised when user input fails validation."""


# ---------------------------------------------------------------------------
# Date / time helpers
# ---------------------------------------------------------------------------
DATE_FMT = "%Y-%m-%d"
TIME_FMT = "%H:%M"


def now_date() -> str:
    """Return today's date as an ISO string (YYYY-MM-DD)."""
    return datetime.now().strftime(DATE_FMT)


def now_time() -> str:
    """Return the current wall-clock time as HH:MM."""
    return datetime.now().strftime(TIME_FMT)


def parse_date(value: str) -> str:
    """Validate and normalize a date string; return the canonical form."""
    value = (value or "").strip()
    try:
        return datetime.strptime(value, DATE_FMT).strftime(DATE_FMT)
    except ValueError as exc:
        raise ValidationError(f"تاريخ غير صالح: {value!r} (المطلوب YYYY-MM-DD)") from exc


def parse_time(value: str) -> str:
    """Validate and normalize a time string."""
    value = (value or "").strip()
    try:
        return datetime.strptime(value, TIME_FMT).strftime(TIME_FMT)
    except ValueError as exc:
        raise ValidationError(f"وقت غير صالح: {value!r} (المطلوب HH:MM)") from exc


# ---------------------------------------------------------------------------
# Numeric / enum validators
# ---------------------------------------------------------------------------
def require_positive_int(value, field_name: str) -> int:
    """Validate that ``value`` is a non-negative integer."""
    try:
        ivalue = int(str(value).strip())
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"الحقل «{field_name}» يجب أن يكون رقمًا صحيحًا.") from exc
    if ivalue < 0:
        raise ValidationError(f"الحقل «{field_name}» لا يمكن أن يكون سالبًا.")
    return ivalue


def require_in(value, allowed: Iterable, field_name: str):
    """Validate membership in an allowed set."""
    if value not in allowed:
        allowed_str = "، ".join(str(a) for a in allowed)
        raise ValidationError(
            f"قيمة غير صالحة للحقل «{field_name}»: {value!r}. القيم المسموحة: {allowed_str}"
        )
    return value


def require_non_empty(value, field_name: str) -> str:
    """Validate that a string field is not empty."""
    if value is None or not str(value).strip():
        raise ValidationError(f"الحقل «{field_name}» مطلوب.")
    return str(value).strip()


# ---------------------------------------------------------------------------
# Arabic text shaping for PDF rendering.
# ReportLab cannot shape Arabic on its own, so we reshape + BiDi-reverse
# the text before drawing. If the optional libraries are missing we fall
# back to the raw string - the PDF still renders, just not joined.
# ---------------------------------------------------------------------------
try:  # pragma: no cover - import guard
    import arabic_reshaper  # type: ignore
    from bidi.algorithm import get_display  # type: ignore

    _ARABIC_AVAILABLE = True
except ImportError:  # pragma: no cover
    arabic_reshaper = None  # type: ignore
    get_display = None  # type: ignore
    _ARABIC_AVAILABLE = False


_ARABIC_RE = re.compile(r"[\u0600-\u06FF]")


def shape_arabic(text: str) -> str:
    """Return a display-ready version of ``text`` for RTL PDF rendering."""
    if not text or not _ARABIC_AVAILABLE or not _ARABIC_RE.search(text):
        return text
    reshaped = arabic_reshaper.reshape(text)  # type: ignore[union-attr]
    return get_display(reshaped)  # type: ignore[union-attr]
