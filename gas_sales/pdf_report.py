"""
PDF report generation using ReportLab.

Three reports are exposed:

* :func:`export_sale_notice`      - single sales-notice receipt
* :func:`export_transfer_notice`  - single transfer-notice receipt
* :func:`export_sales_report`     - tabular report of many sales
* :func:`export_transfers_report` - tabular report of many transfers

Arabic text is reshaped via :func:`gas_sales.utils.shape_arabic`. If a
company logo exists at :data:`gas_sales.config.LOGO_PATH` it is placed
at the top-right of every page; otherwise the header degrades gracefully
to text only.
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import Iterable, List, Sequence

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .config import (
    COMPANY_NAME_AR,
    COMPANY_NAME_EN,
    COMPANY_TAGLINE,
    LOGO_PATH,
    REPORTS_DIR,
)
from .models import DailySale, Transfer
from .utils import shape_arabic

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------
_styles = getSampleStyleSheet()

_title_style = ParagraphStyle(
    "HJTitle",
    parent=_styles["Title"],
    fontName="Helvetica-Bold",
    fontSize=18,
    alignment=1,  # center
    spaceAfter=6,
)
_subtitle_style = ParagraphStyle(
    "HJSubtitle",
    parent=_styles["Normal"],
    fontName="Helvetica",
    fontSize=11,
    alignment=1,
    textColor=colors.grey,
    spaceAfter=14,
)
_heading_style = ParagraphStyle(
    "HJHeading",
    parent=_styles["Heading2"],
    fontName="Helvetica-Bold",
    fontSize=13,
    alignment=1,
    textColor=colors.HexColor("#0b4f6c"),
    spaceAfter=10,
)
_footer_style = ParagraphStyle(
    "HJFooter",
    parent=_styles["Normal"],
    fontName="Helvetica-Oblique",
    fontSize=8,
    alignment=1,
    textColor=colors.grey,
)


def _branded_header() -> List:
    """
    Build the logo + company-name block that appears at the top of every
    PDF. If the logo file is missing we fall back to a text-only header.
    """
    flow: List = []
    if LOGO_PATH.exists():
        try:
            img = Image(str(LOGO_PATH), width=3 * cm, height=3 * cm)
            img.hAlign = "CENTER"
            flow.append(img)
            flow.append(Spacer(1, 0.2 * cm))
        except Exception:  # pragma: no cover - defensive
            logger.exception("Failed to embed logo; continuing without it.")
    flow.append(Paragraph(shape_arabic(COMPANY_NAME_AR), _title_style))
    flow.append(Paragraph(COMPANY_NAME_EN, _subtitle_style))
    flow.append(Paragraph(shape_arabic(COMPANY_TAGLINE), _subtitle_style))
    return flow


def _footer(canvas, doc):
    """PageNumber + generated-at footer."""
    canvas.saveState()
    footer_text = (
        f"{COMPANY_NAME_EN}  |  "
        f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}  |  "
        f"Page {doc.page}"
    )
    canvas.setFont("Helvetica-Oblique", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawCentredString(A4[0] / 2.0, 1 * cm, footer_text)
    canvas.restoreState()


def _make_doc(path: Path, title: str) -> SimpleDocTemplate:
    return SimpleDocTemplate(
        str(path),
        pagesize=A4,
        title=title,
        author=COMPANY_NAME_EN,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=2 * cm,
    )


def _two_column_table(rows: Sequence[Sequence[str]]) -> Table:
    """A 2-column label/value table used on single-notice receipts."""
    # shape Arabic cell-by-cell
    shaped = [[shape_arabic(str(c)) for c in row] for row in rows]
    table = Table(shaped, colWidths=[5 * cm, 11 * cm])
    table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#0b4f6c")),
                ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eef6fa")),
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 11),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (0, -1), "RIGHT"),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return table


def _grid_table(header: Sequence[str], rows: Iterable[Sequence]) -> Table:
    """A full-width grid used on multi-row tabular reports."""
    shaped_header = [shape_arabic(str(c)) for c in header]
    shaped_rows = [[shape_arabic(str(c)) for c in row] for row in rows]
    data = [shaped_header, *shaped_rows]
    table = Table(data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0b4f6c")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                    [colors.white, colors.HexColor("#f5fafd")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


# ---------------------------------------------------------------------------
# Single-notice exports
# ---------------------------------------------------------------------------
def _build_path(stem: str) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return REPORTS_DIR / f"{stem}_{timestamp}.pdf"


def export_sale_notice(sale: DailySale, path: Path | None = None) -> Path:
    path = Path(path) if path else _build_path(f"sale_{sale.notice_number}")
    doc = _make_doc(path, f"Sale Notice {sale.notice_number}")

    story: List = []
    story.extend(_branded_header())
    story.append(Paragraph(shape_arabic("إشعار مبيعات يومية"), _heading_style))

    rows = [
        ("رقم الإشعار", sale.notice_number),
        ("التاريخ", sale.sale_date),
        ("الوقت", sale.sale_time),
        ("نوع الاسطوانة (كجم)", str(sale.gas_type)),
        ("الكمية", str(sale.quantity)),
        ("طريقة التوصيل", sale.delivery_method),
        ("عدد الخزانات", str(sale.tank_count)),
        ("ملاحظات", sale.notes or "-"),
    ]
    story.append(_two_column_table(rows))
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    logger.info("Wrote sale notice PDF: %s", path)
    return path


def export_transfer_notice(transfer: Transfer, path: Path | None = None) -> Path:
    path = Path(path) if path else _build_path(f"transfer_{transfer.notice_number}")
    doc = _make_doc(path, f"Transfer Notice {transfer.notice_number}")

    story: List = []
    story.extend(_branded_header())
    story.append(Paragraph(shape_arabic("إشعار تحويل"), _heading_style))

    rows = [
        ("رقم الإشعار", transfer.notice_number),
        ("التاريخ", transfer.transfer_date),
        ("الوقت", transfer.transfer_time),
        ("طريقة النقل", transfer.transport_method),
        ("الكمية", str(transfer.quantity)),
        ("رقم المنتج", transfer.product_number),
        ("خزان المصدر", transfer.from_tank),
        ("خزان الوجهة", transfer.to_tank),
        ("المستودع المصدر", transfer.from_warehouse),
        ("المستودع الوجهة", transfer.to_warehouse),
        ("ملاحظات", transfer.notes or "-"),
    ]
    story.append(_two_column_table(rows))
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    logger.info("Wrote transfer notice PDF: %s", path)
    return path


# ---------------------------------------------------------------------------
# Tabular reports
# ---------------------------------------------------------------------------
def export_sales_report(
    sales: Sequence[DailySale],
    path: Path | None = None,
    *,
    date_from: str | None = None,
    date_to: str | None = None,
) -> Path:
    path = Path(path) if path else _build_path("sales_report")
    doc = _make_doc(path, "Sales Report")

    story: List = []
    story.extend(_branded_header())
    story.append(Paragraph(shape_arabic("تقرير مبيعات الغاز"), _heading_style))

    if date_from or date_to:
        range_txt = f"من {date_from or '—'} إلى {date_to or '—'}"
        story.append(Paragraph(shape_arabic(range_txt), _subtitle_style))

    header = [
        "رقم الإشعار", "التاريخ", "الوقت", "النوع (كجم)",
        "الكمية", "طريقة التوصيل", "عدد الخزانات",
    ]
    rows = [
        [
            s.notice_number, s.sale_date, s.sale_time, s.gas_type,
            s.quantity, s.delivery_method, s.tank_count,
        ]
        for s in sales
    ]
    story.append(_grid_table(header, rows))
    story.append(Spacer(1, 0.5 * cm))

    total_qty = sum(s.quantity for s in sales)
    total_tanks = sum(s.tank_count for s in sales)
    summary = (
        f"عدد السجلات: {len(sales)}   |   "
        f"إجمالي الكمية: {total_qty}   |   "
        f"إجمالي الخزانات: {total_tanks}"
    )
    story.append(Paragraph(shape_arabic(summary), _subtitle_style))

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    logger.info("Wrote sales report PDF: %s", path)
    return path


def export_transfers_report(
    transfers: Sequence[Transfer],
    path: Path | None = None,
    *,
    date_from: str | None = None,
    date_to: str | None = None,
) -> Path:
    path = Path(path) if path else _build_path("transfers_report")
    doc = _make_doc(path, "Transfers Report")

    story: List = []
    story.extend(_branded_header())
    story.append(Paragraph(shape_arabic("تقرير التحويلات"), _heading_style))

    if date_from or date_to:
        range_txt = f"من {date_from or '—'} إلى {date_to or '—'}"
        story.append(Paragraph(shape_arabic(range_txt), _subtitle_style))

    header = [
        "رقم الإشعار", "التاريخ", "الوقت", "طريقة النقل",
        "الكمية", "رقم المنتج", "من خزان", "إلى خزان",
        "من مستودع", "إلى مستودع",
    ]
    rows = [
        [
            t.notice_number, t.transfer_date, t.transfer_time,
            t.transport_method, t.quantity, t.product_number,
            t.from_tank, t.to_tank, t.from_warehouse, t.to_warehouse,
        ]
        for t in transfers
    ]
    story.append(_grid_table(header, rows))
    story.append(Spacer(1, 0.5 * cm))

    total_qty = sum(t.quantity for t in transfers)
    summary = f"عدد السجلات: {len(transfers)}   |   إجمالي الكمية: {total_qty}"
    story.append(Paragraph(shape_arabic(summary), _subtitle_style))

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    logger.info("Wrote transfers report PDF: %s", path)
    return path
