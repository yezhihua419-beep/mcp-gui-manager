# -*- coding: utf-8 -*-
"""右下：运行日志（可折叠、可一键复制）。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import customtkinter as ctk

from ui.theme import (
    P,
    font_caption,
    font_mono,
    font_title,
    style_field,
    style_ghost_button,
    style_secondary_button,
)
from utils.i18n import t


class LogPanel(ctk.CTkFrame):
    def __init__(self, master: Any, **kwargs: Any) -> None:
        super().__init__(master, **kwargs)
        self._collapsed = False
        self._copy_reset_job: str | None = None

        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=14, pady=(10, 2))
        self._title = ctk.CTkLabel(head, text="", font=font_title(), text_color=P.INK, fg_color="transparent")
        self._title.pack(side="left")
        self._sub = ctk.CTkLabel(
            head, text="", text_color=P.INK_SUBTLE, font=font_caption(), fg_color="transparent"
        )
        self._sub.pack(side="left", padx=10)
        self._btn_clear = ctk.CTkButton(head, text="", width=64, height=28, command=self.clear)
        self._btn_clear.pack(side="right")
        style_secondary_button(self._btn_clear)
        self._btn_copy = ctk.CTkButton(head, text="", width=64, height=28, command=self._copy_all)
        self._btn_copy.pack(side="right", padx=(0, 6))
        style_secondary_button(self._btn_copy)
        self._btn_fold = ctk.CTkButton(head, text="", width=64, height=28, command=self._toggle_fold)
        self._btn_fold.pack(side="right", padx=(0, 6))
        style_ghost_button(self._btn_fold)

        self._text = ctk.CTkTextbox(self, height=56, font=font_mono(12))
        self._text.pack(fill="both", expand=True, padx=12, pady=(4, 10))
        style_field(self._text)
        self._text.configure(state="disabled")
        self.apply_language()

    def apply_language(self) -> None:
        self._title.configure(text=t("log_title"), text_color=P.INK)
        self._sub.configure(text=t("log_sub"), text_color=P.INK_SUBTLE)
        self._btn_clear.configure(text=t("log_clear"))
        if self._copy_reset_job is None:
            self._btn_copy.configure(text=t("log_copy"))
        self._btn_fold.configure(text=t("log_unfold") if self._collapsed else t("log_fold"))

    def apply_theme(self) -> None:
        self.configure(fg_color=P.SURFACE_1, border_color=P.HAIRLINE)
        style_field(self._text)
        try:
            self._text.configure(text_color=P.INK_MUTED, font=font_mono(12))
        except Exception:  # noqa: BLE001
            pass
        self._title.configure(text_color=P.INK)
        self._sub.configure(text_color=P.INK_SUBTLE)
        self.apply_language()
        style_secondary_button(self._btn_clear)
        style_secondary_button(self._btn_copy)
        style_ghost_button(self._btn_fold)

    def is_collapsed(self) -> bool:
        return self._collapsed

    def set_collapsed(self, collapsed: bool) -> None:
        collapsed = bool(collapsed)
        if collapsed == self._collapsed:
            return
        self._collapsed = collapsed
        if collapsed:
            self._text.pack_forget()
        else:
            self._text.pack(fill="both", expand=True, padx=12, pady=(4, 10))
        self._btn_fold.configure(text=t("log_unfold") if collapsed else t("log_fold"))

    def _toggle_fold(self) -> None:
        self.set_collapsed(not self._collapsed)

    def get_text(self) -> str:
        return self._text.get("1.0", "end").strip()

    def _copy_all(self) -> None:
        text = self.get_text()
        if not text:
            return
        self.clipboard_clear()
        self.clipboard_append(text)
        self._btn_copy.configure(text=t("log_copied"))
        if self._copy_reset_job is not None:
            try:
                self.after_cancel(self._copy_reset_job)
            except Exception:  # noqa: BLE001
                pass
        self._copy_reset_job = self.after(1200, self._reset_copy_label)

    def _reset_copy_label(self) -> None:
        self._copy_reset_job = None
        try:
            if self.winfo_exists():
                self._btn_copy.configure(text=t("log_copy"))
        except Exception:  # noqa: BLE001
            pass

    def clear(self) -> None:
        self._text.configure(state="normal")
        self._text.delete("1.0", "end")
        self._text.configure(state="disabled")

    def append(self, message: str, level: str = "info") -> None:
        stamp = datetime.now().strftime("%H:%M:%S")
        prefix = {"ok": "✓ ", "warn": "! ", "err": "× ", "info": ""}.get(level, "")
        self._text.configure(state="normal")
        self._text.insert("end", f"[{stamp}] {prefix}{message}\n")
        self._text.see("end")
        self._text.configure(state="disabled")