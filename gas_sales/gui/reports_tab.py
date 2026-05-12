"""Reports tab: filter by date range, view in a grid, export to PDF."""

from __future__ import annotations

import logging
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk
from typing import Callable, List

from .. import services
from ..pdf_report import export_sales_report, export_transfers_report
from ..utils import now_date

logger = logging.getLogger(__name__)


def _open_file(path: Path) -> None:
    """Best-effort OS-level 'open file' so the user can see their PDF."""
    try:
        if sys.platform.startswith("win"):
            import os
            os.startfile(str(path))  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])
    except Exception:
        logger.exception("Could not open %s with default viewer", path)


class ReportsTab(ttk.Frame):
    def __init__(self, master, status_setter: Callable[[str], None]):
        super().__init__(master, padding=12)
        self._set_status = status_setter
        self._build()
        self.refresh()

    # ------------------------------------------------------------------
    def _build(self) -> None:
        # --- filters ---------------------------------------------------------
        filters = ttk.LabelFrame(self, text="تصفية حسب التاريخ", padding=10)
        filters.pack(fill="x")

        today = now_date()
        ttk.Label(filters, text="من:").pack(side="right", padx=(6, 2))
        self.date_from = tk.StringVar(value=today)
        ttk.Entry(filters, textvariable=self.date_from, width=12).pack(side="right")

        ttk.Label(filters, text="إلى:").pack(side="right", padx=(12, 2))
        self.date_to = tk.StringVar(value=today)
        ttk.Entry(filters, textvariable=self.date_to, width=12).pack(side="right")

        ttk.Button(filters, text="تحديث", command=self.refresh).pack(side="right", padx=10)
        ttk.Button(filters, text="كل السجلات",
                   command=self._show_all).pack(side="right")

        # --- notebook split between sales and transfers ---------------------
        inner = ttk.Notebook(self)
        inner.pack(fill="both", expand=True, pady=(10, 0))

        self._sales_tree = self._build_tree(
            inner,
            columns=(
                ("notice", "رقم الإشعار", 170),
                ("date", "التاريخ", 90),
                ("time", "الوقت", 70),
                ("type", "النوع (كجم)", 90),
                ("qty", "الكمية", 80),
                ("delivery", "التوصيل", 110),
                ("tanks", "الخزانات", 80),
            ),
        )
        self._transfers_tree = self._build_tree(
            inner,
            columns=(
                ("notice", "رقم الإشعار", 170),
                ("date", "التاريخ", 90),
                ("time", "الوقت", 70),
                ("method", "طريقة النقل", 100),
                ("qty", "الكمية", 70),
                ("product", "رقم المنتج", 90),
                ("ft", "من خزان", 90),
                ("tt", "إلى خزان", 90),
                ("fw", "من مستودع", 110),
                ("tw", "إلى مستودع", 110),
            ),
        )
        inner.add(self._sales_tree.master, text="المبيعات اليومية")
        inner.add(self._transfers_tree.master, text="التحويلات")
        self._inner_notebook = inner

        # --- action buttons --------------------------------------------------
        actions = ttk.Frame(self)
        actions.pack(fill="x", pady=10)
        ttk.Button(actions, text="تصدير تقرير المبيعات PDF",
                   style="Accent.TButton",
                   command=self._export_sales_pdf).pack(side="right", padx=4)
        ttk.Button(actions, text="تصدير تقرير التحويلات PDF",
                   style="Accent.TButton",
                   command=self._export_transfers_pdf).pack(side="right", padx=4)
        ttk.Button(actions, text="حذف السجل المحدد",
                   command=self._delete_selected).pack(side="right", padx=4)

    def _build_tree(self, parent, *, columns):
        wrapper = ttk.Frame(parent)
        cols = [c[0] for c in columns]
        tree = ttk.Treeview(wrapper, columns=cols, show="headings", height=14)
        for key, label, width in columns:
            tree.heading(key, text=label)
            tree.column(key, width=width, anchor="center")
        vsb = ttk.Scrollbar(wrapper, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        return tree

    # ------------------------------------------------------------------
    # Data loading
    # ------------------------------------------------------------------
    def refresh(self) -> None:
        df = self.date_from.get().strip() or None
        dt = self.date_to.get().strip() or None
        self._load(df, dt)

    def _show_all(self) -> None:
        self.date_from.set("")
        self.date_to.set("")
        self._load(None, None)

    def _load(self, date_from, date_to) -> None:
        try:
            sales = services.list_sales(date_from=date_from, date_to=date_to)
            transfers = services.list_transfers(date_from=date_from, date_to=date_to)
        except Exception:
            logger.exception("Failed to load records")
            messagebox.showerror("خطأ", "تعذر تحميل السجلات من قاعدة البيانات.")
            return

        self._sales = sales
        self._transfers = transfers

        self._fill_tree(self._sales_tree, [
            (s.id, (s.notice_number, s.sale_date, s.sale_time,
                    s.gas_type, s.quantity, s.delivery_method, s.tank_count))
            for s in sales
        ])
        self._fill_tree(self._transfers_tree, [
            (t.id, (t.notice_number, t.transfer_date, t.transfer_time,
                    t.transport_method, t.quantity, t.product_number,
                    t.from_tank, t.to_tank, t.from_warehouse, t.to_warehouse))
            for t in transfers
        ])

        self._set_status(
            f"تم تحميل {len(sales)} مبيعات و {len(transfers)} تحويلات."
        )

    @staticmethod
    def _fill_tree(tree: ttk.Treeview, rows) -> None:
        tree.delete(*tree.get_children())
        for row_id, values in rows:
            tree.insert("", "end", iid=str(row_id), values=values)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def _export_sales_pdf(self) -> None:
        if not getattr(self, "_sales", []):
            messagebox.showinfo("لا توجد بيانات", "لا توجد مبيعات لتصديرها.")
            return
        try:
            path = export_sales_report(
                self._sales,
                date_from=self.date_from.get() or None,
                date_to=self.date_to.get() or None,
            )
        except Exception:
            logger.exception("Sales PDF export failed")
            messagebox.showerror("خطأ في التصدير", "تعذر إنشاء ملف PDF.")
            return
        self._set_status(f"تم إنشاء التقرير: {path}")
        if messagebox.askyesno("تم التصدير", f"تم حفظ التقرير في:\n{path}\n\nهل ترغب بفتحه الآن؟"):
            _open_file(path)

    def _export_transfers_pdf(self) -> None:
        if not getattr(self, "_transfers", []):
            messagebox.showinfo("لا توجد بيانات", "لا توجد تحويلات لتصديرها.")
            return
        try:
            path = export_transfers_report(
                self._transfers,
                date_from=self.date_from.get() or None,
                date_to=self.date_to.get() or None,
            )
        except Exception:
            logger.exception("Transfers PDF export failed")
            messagebox.showerror("خطأ في التصدير", "تعذر إنشاء ملف PDF.")
            return
        self._set_status(f"تم إنشاء التقرير: {path}")
        if messagebox.askyesno("تم التصدير", f"تم حفظ التقرير في:\n{path}\n\nهل ترغب بفتحه الآن؟"):
            _open_file(path)

    def _delete_selected(self) -> None:
        """Delete the currently-selected row in whichever tree is active."""
        active_idx = self._inner_notebook.index("current")
        tree = self._sales_tree if active_idx == 0 else self._transfers_tree
        sel = tree.selection()
        if not sel:
            messagebox.showinfo("لا يوجد تحديد", "يرجى اختيار سجل لحذفه.")
            return
        if not messagebox.askyesno("تأكيد الحذف", "هل أنت متأكد من حذف السجل المحدد؟"):
            return

        row_id = int(sel[0])
        try:
            if active_idx == 0:
                services.delete_sale(row_id)
            else:
                services.delete_transfer(row_id)
        except Exception:
            logger.exception("Delete failed")
            messagebox.showerror("خطأ", "تعذر حذف السجل.")
            return
        self.refresh()
