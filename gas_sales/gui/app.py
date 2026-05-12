"""
Main Tkinter application window.

Owns the Notebook (tabbed) container and hosts three tabs:

* Sales    - create new daily-sales notices
* Transfers - create new transfer notices
* Reports  - browse, filter, print, export to PDF

The header at the top of the window renders the company logo when
``assets/logo.png`` is present, otherwise a text-only banner.
"""

from __future__ import annotations

import logging
import tkinter as tk
from tkinter import ttk

from ..config import ASSETS_DIR, COMPANY_NAME_AR, COMPANY_NAME_EN, COMPANY_TAGLINE, LOGO_PATH
from ..database import init_db
from .reports_tab import ReportsTab
from .sales_tab import SalesTab
from .transfers_tab import TransfersTab

logger = logging.getLogger(__name__)


class HJCapApp(tk.Tk):
    """Root Tk window for the application."""

    def __init__(self) -> None:
        super().__init__()
        self.title(f"{COMPANY_NAME_EN} - {COMPANY_TAGLINE}")
        self.geometry("1100x720")
        self.minsize(960, 640)

        # Always make sure the database schema exists before any tab queries run.
        init_db()

        self._configure_style()
        self._build_header()
        self._build_tabs()
        self._build_statusbar()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------
    def _configure_style(self) -> None:
        style = ttk.Style(self)
        # 'clam' works everywhere and respects our custom colors.
        try:
            style.theme_use("clam")
        except tk.TclError:  # pragma: no cover
            pass

        style.configure("Header.TFrame", background="#0b4f6c")
        style.configure(
            "Header.TLabel",
            background="#0b4f6c",
            foreground="white",
            font=("Segoe UI", 14, "bold"),
        )
        style.configure(
            "HeaderSub.TLabel",
            background="#0b4f6c",
            foreground="#c9e7f2",
            font=("Segoe UI", 10),
        )
        style.configure("Status.TLabel", background="#eeeeee", padding=4)
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"))
        style.configure("TNotebook.Tab", padding=(16, 8), font=("Segoe UI", 10, "bold"))

    def _build_header(self) -> None:
        header = ttk.Frame(self, style="Header.TFrame", padding=10)
        header.pack(fill="x", side="top")

        # --- logo (optional) ---------------------------------------------------
        self._logo_image = None  # keep a reference or Tk will garbage collect it
        if LOGO_PATH.exists():
            try:
                self._logo_image = tk.PhotoImage(file=str(LOGO_PATH))
                # Downscale massive logos by subsampling if they are larger than
                # ~96 px; PhotoImage.subsample reduces size without Pillow.
                w = self._logo_image.width()
                if w > 96:
                    factor = max(1, w // 96)
                    self._logo_image = self._logo_image.subsample(factor, factor)
                ttk.Label(
                    header, image=self._logo_image, background="#0b4f6c"
                ).pack(side="left", padx=(0, 12))
            except tk.TclError:
                logger.warning("Logo file %s could not be loaded by Tk.", LOGO_PATH)

        text_block = ttk.Frame(header, style="Header.TFrame")
        text_block.pack(side="left", fill="y")
        ttk.Label(text_block, text=COMPANY_NAME_AR, style="Header.TLabel").pack(anchor="w")
        ttk.Label(
            text_block,
            text=f"{COMPANY_NAME_EN}   -   {COMPANY_TAGLINE}",
            style="HeaderSub.TLabel",
        ).pack(anchor="w")

        # Hint at where to drop a logo if none was found.
        if self._logo_image is None:
            ttk.Label(
                header,
                text=f"(ضع شعار الشركة في: {ASSETS_DIR / 'logo.png'})",
                style="HeaderSub.TLabel",
            ).pack(side="right")

    def _build_tabs(self) -> None:
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=8, pady=(8, 4))

        self.sales_tab = SalesTab(notebook, on_saved=self._on_record_saved)
        self.transfers_tab = TransfersTab(notebook, on_saved=self._on_record_saved)
        self.reports_tab = ReportsTab(notebook, status_setter=self.set_status)

        notebook.add(self.sales_tab, text="إشعارات المبيعات اليومية")
        notebook.add(self.transfers_tab, text="التحويلات")
        notebook.add(self.reports_tab, text="التقارير والطباعة")

        self._notebook = notebook

    def _build_statusbar(self) -> None:
        self._status = tk.StringVar(value="جاهز.")
        ttk.Label(
            self,
            textvariable=self._status,
            style="Status.TLabel",
            anchor="w",
        ).pack(fill="x", side="bottom")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def set_status(self, message: str) -> None:
        """Update the status bar at the bottom of the window."""
        self._status.set(message)

    def _on_record_saved(self, kind: str, notice_number: str) -> None:
        """Called by sales/transfers tabs after a successful insert."""
        self.set_status(f"تم حفظ {kind} برقم إشعار: {notice_number}")
        # Refresh the reports tab so the new row is visible immediately.
        self.reports_tab.refresh()


def run() -> None:
    """Entry point used by ``run.py``."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )
    app = HJCapApp()
    app.mainloop()
