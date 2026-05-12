"""Transfer-notice creation tab."""

from __future__ import annotations

import logging
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable

from .. import services
from ..config import PRODUCT_NUMBERS, TRANSPORT_METHODS
from ..pdf_report import export_transfer_notice
from ..utils import ValidationError
from ._widgets import LabeledField, TimestampField

logger = logging.getLogger(__name__)


class TransfersTab(ttk.Frame):
    def __init__(self, master, on_saved: Callable[[str, str], None]):
        super().__init__(master, padding=16)
        self._on_saved = on_saved
        self._last_transfer = None
        self._build()

    def _build(self) -> None:
        ttk.Label(
            self,
            text="إنشاء إشعار تحويل",
            font=("Segoe UI", 13, "bold"),
            foreground="#0b4f6c",
        ).pack(anchor="e", pady=(0, 10))

        form = ttk.LabelFrame(self, text="بيانات التحويل", padding=12)
        form.pack(fill="x")

        self.transport = LabeledField(
            form, "طريقة النقل", widget="combobox",
            values=list(TRANSPORT_METHODS), initial=TRANSPORT_METHODS[0],
        )
        self.transport.pack(fill="x", pady=4)

        self.quantity = LabeledField(form, "الكمية", initial="0")
        self.quantity.pack(fill="x", pady=4)

        self.product = LabeledField(
            form, "رقم المنتج", widget="combobox",
            values=list(PRODUCT_NUMBERS), initial=PRODUCT_NUMBERS[0],
        )
        self.product.pack(fill="x", pady=4)

        self.from_tank = LabeledField(form, "من خزان")
        self.from_tank.pack(fill="x", pady=4)

        self.to_tank = LabeledField(form, "إلى خزان")
        self.to_tank.pack(fill="x", pady=4)

        self.from_wh = LabeledField(form, "من مستودع")
        self.from_wh.pack(fill="x", pady=4)

        self.to_wh = LabeledField(form, "إلى مستودع")
        self.to_wh.pack(fill="x", pady=4)

        self.timestamp = TimestampField(form)
        self.timestamp.pack(fill="x", pady=4)

        self.notes = LabeledField(form, "ملاحظات", width=40)
        self.notes.pack(fill="x", pady=4)

        btns = ttk.Frame(self)
        btns.pack(fill="x", pady=12)
        ttk.Button(btns, text="حفظ التحويل", style="Accent.TButton",
                   command=self._on_save).pack(side="right", padx=4)
        ttk.Button(btns, text="طباعة PDF للتحويل الأخير",
                   command=self._on_print_last).pack(side="right", padx=4)
        ttk.Button(btns, text="مسح الحقول",
                   command=self._clear).pack(side="right", padx=4)

        self._info = tk.StringVar(value="")
        ttk.Label(self, textvariable=self._info,
                  foreground="#0b4f6c", font=("Segoe UI", 10, "italic")
                  ).pack(anchor="e", pady=(6, 0))

    # ------------------------------------------------------------------
    def _on_save(self) -> None:
        try:
            date, time = self.timestamp.values()
            transfer = services.create_transfer(
                transport_method=self.transport.get(),
                quantity=self.quantity.get(),
                product_number=self.product.get(),
                from_tank=self.from_tank.get(),
                to_tank=self.to_tank.get(),
                from_warehouse=self.from_wh.get(),
                to_warehouse=self.to_wh.get(),
                transfer_date=date,
                transfer_time=time,
                notes=self.notes.get(),
            )
        except ValidationError as exc:
            messagebox.showwarning("تحقق من البيانات", str(exc))
            return
        except Exception:
            logger.exception("Unexpected error while creating a transfer")
            messagebox.showerror(
                "خطأ غير متوقع",
                "حدث خطأ أثناء حفظ التحويل. يرجى المحاولة مجددًا.",
            )
            return

        self._last_transfer = transfer
        self._info.set(f"تم حفظ التحويل برقم: {transfer.notice_number}")
        self._on_saved("إشعار تحويل", transfer.notice_number)
        self._clear(keep_info=True)

    def _on_print_last(self) -> None:
        if not self._last_transfer:
            messagebox.showinfo("لا يوجد تحويل", "قم أولاً بحفظ تحويل قبل الطباعة.")
            return
        try:
            path = export_transfer_notice(self._last_transfer)
        except Exception:
            logger.exception("PDF export failed")
            messagebox.showerror("خطأ في التصدير", "تعذر إنشاء ملف PDF.")
            return
        messagebox.showinfo("تم التصدير", f"تم حفظ ملف PDF في:\n{path}")

    def _clear(self, *, keep_info: bool = False) -> None:
        self.quantity.set("0")
        for field in (self.from_tank, self.to_tank, self.from_wh, self.to_wh, self.notes):
            field.set("")
        if not keep_info:
            self._info.set("")
