"""Shared widget helpers used by multiple tabs."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional


class LabeledField(ttk.Frame):
    """A simple ``label + input`` composite widget laid out horizontally."""

    def __init__(
        self,
        master,
        label: str,
        *,
        widget: str = "entry",
        values=None,
        width: int = 28,
        initial: str = "",
    ) -> None:
        super().__init__(master)
        ttk.Label(self, text=label, width=22, anchor="e").pack(side="right", padx=6)

        self._var = tk.StringVar(value=initial)
        if widget == "combobox":
            self._input = ttk.Combobox(
                self,
                textvariable=self._var,
                values=list(values or []),
                state="readonly",
                width=width - 2,
            )
        else:
            self._input = ttk.Entry(self, textvariable=self._var, width=width)
        self._input.pack(side="right", fill="x", expand=True)

    # -- accessors ----------------------------------------------------------
    def get(self) -> str:
        return self._var.get().strip()

    def set(self, value) -> None:
        self._var.set("" if value is None else str(value))

    @property
    def var(self) -> tk.StringVar:
        return self._var

    @property
    def widget(self):
        return self._input


class TimestampField(ttk.Frame):
    """Date + time side-by-side with a 'now' checkbox that disables them."""

    def __init__(self, master, *, date_label="التاريخ", time_label="الوقت"):
        super().__init__(master)

        self.auto_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            self,
            text="تلقائي (الآن)",
            variable=self.auto_var,
            command=self._on_toggle,
        ).pack(side="right", padx=6)

        self.time_field = LabeledField(self, time_label, width=12)
        self.time_field.pack(side="right", padx=6)

        self.date_field = LabeledField(self, date_label, width=14)
        self.date_field.pack(side="right", padx=6)

        self._on_toggle()

    def _on_toggle(self) -> None:
        state = "disabled" if self.auto_var.get() else "normal"
        self.date_field.widget.configure(state=state)
        self.time_field.widget.configure(state=state)

    def values(self) -> tuple[Optional[str], Optional[str]]:
        """Return (date, time) or (None, None) when 'automatic' is selected."""
        if self.auto_var.get():
            return None, None
        return self.date_field.get() or None, self.time_field.get() or None
