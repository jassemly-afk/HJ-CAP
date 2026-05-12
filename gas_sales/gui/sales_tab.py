"""Daily-sales notice creation tab."""

from __future__ import annotations

import logging
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable

from .. import services
from ..config import DELIVERY_METHODS, GAS_TYPES
from ..pdf_report import export_sale_notice
from ..utils import ValidationError
from ._widgets import LabeledField, TimestampField

logger = logging.getLogger(__name__)


class SalesTab(ttk.Frame):
    def __init__(self, master, on_saved: Callable[[str, str], None]):
        super().__init__(master, padding=16)
        self._on_saved = on_saved
        self._last_sale = None
        self._build()

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------
    def _build(self) -> None:
        ttk.Label(
            self,
            text="إنشاء إشعار مبيعات يومية",
            font=("Segoe UI", 13, "bold"),
            foreground="#0b4f6c",
        ).pack(anchor="e", pady=(0, 10))

        form = ttk.LabelFrame(self, text="بيانات الإشعار", padding=12)
        form.pack(fill="x")

        self.gas_type = LabeledField(
            form, "نوع الاسطوانة (كجم)", widget="combobox",
            values=[str(g) for g in GAS_TYPES], initial=str(GAS_TYPES[0]),
        )
        self.gas_type.pack(fill="x", pady=4)

        self.quantity = LabeledField(form, "الكمية", initial="0")
        self.quantity.pack(fill="x", pady=4)

        self.delivery = LabeledField(
            form, "طريقة التوصيل", widget="combobox",
            values=list(DELIVERY_METHODS), initial=DELIVERY_METHODS[0],
        )
        self.delivery.pack(fill="x", pady=4)

        self.tank_count = LabeledField(form, "عدد الخزانات", initial="0")
        self.tank_count.pack(fill="x", pady=4)

        self.timestamp = TimestampField(form)
        self.timestamp.pack(fill="x", pady=4)

        self.notes = LabeledField(form, "ملاحظات", width=40)
        self.notes.pack(fill="x", pady=4)

        # --- action buttons --------------------------------------------------
        btns = ttk.Frame(self)
        btns.pack(fill="x", pady=12)

        ttk.Button(btns, text="حفظ الإشعار", style="Accent.TButton",
                   command=self._on_save).pack(side="right", padx=4)
        ttk.Button(btns, text="طباعة PDF للإشعار الأخير",
                   command=self._on_print_last).pack(side="right", padx=4)
        ttk.Button(btns, text="مسح الحقول",
                   command=self._clear).pack(side="right", padx=4)

        # --- feedback area ---------------------------------------------------
        self._info = tk.StringVar(value="")
        ttk.Label(self, textvariable=self._info,
                  foreground="#0b4f6c", font=("Segoe UI", 10, "italic")
                  ).pack(anchor="e", pady=(6, 0))

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def _on_save(self) -> None:
        try:
            date, time = self.timestamp.values()
            sale = services.create_daily_sale(
                gas_type=int(self.gas_type.get() or 0),
                quantity=self.quantity.get(),
                delivery_method=self.delivery.get(),
                tank_count=self.tank_count.get(),
                sale_date=date,
                sale_time=time,
                notes=self.notes.get(),
            )
        except ValidationError as exc:
            messagebox.showwarning("تحقق من البيانات", str(exc))
            return
        except Exception:  # pragma: no cover - unexpected
            logger.exception("Unexpected error while creating a sale")
            messagebox.showerror(
                "خطأ غير متوقع",
                "حدث خطأ أثناء حفظ الإشعار. تمت استعادة الحالة السابقة، يرجى المحاولة مجددًا.",
            )
            return

        self._last_sale = sale
        self._info.set(f"تم حفظ الإشعار برقم: {sale.notice_number}")
        self._on_saved("إشعار مبيعات", sale.notice_number)
        self._clear(keep_info=True)

    def _on_print_last(self) -> None:
        if not self._last_sale:
            messagebox.showinfo("لا يوجد إشعار", "قم أولاً بحفظ إشعار قبل الطباعة.")
            return
        try:
            path = export_sale_notice(self._last_sale)
        except Exception:
            logger.exception("PDF export failed")
            messagebox.showerror("خطأ في التصدير", "تعذر إنشاء ملف PDF.")
            return
        messagebox.showinfo("تم التصدير", f"تم حفظ ملف PDF في:\n{path}")

    def _clear(self, *, keep_info: bool = False) -> None:
        self.quantity.set("0")
        self.tank_count.set("0")
        self.notes.set("")
        if not keep_info:
            self._info.set("")
