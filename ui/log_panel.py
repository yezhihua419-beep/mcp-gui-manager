# -*- coding: utf-8 -*-
"""右下：运行日志。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import customtkinter as ctk

from ui.theme import P, font_caption, font_mono, font_title, style_field, style_secondary_button
from utils.i18n import t


class LogPanel(ctk.CTkFrame):
    def __init__(self, master: Any, **kwargs: Any) -> None:
        super().__init__(master, **kwargs)
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=14, pady=(12, 2))
        self._title = ctk.CTkLabel(head, text="", font=font_title(), text_color=P.INK, fg_color="transparent")
        self._title.pack(side="left")
        self._sub = ctk.CTkLabel(
            head, text="", text_color=P.INK_SUBTLE, font=font_caption(), fg_color="transparent"
        )
        self._sub.pack(side="left", padx=10)
        self._btn_clear = ctk.CTkButton(head, text="", width=64, height=28, command=self.clear)
        self._btn_clear.pack(side="right")
        style_secondary_button(self._btn_clear)

        self._text = ctk.CTkTextbox(self, height=180, font=font_mono(12))
        self._text.pack(fill="both", expand=True, padx=12, pady=(4, 12))
        style_field(self._text)
        self._text.configure(state="disabled")
        self.apply_language()

    def apply_language(self) -> None:
        self._title.configure(text=t("log_title"), text_color=P.INK)
        self._sub.configure(text=t("log_sub"), text_color=P.INK_SUBTLE)
        self._btn_clear.configure(text=t("log_clear"))

    def apply_theme(self) -> None:
        self.configure(fg_color=P.SURFACE_1, border_color=P.HAIRLINE)
        style_field(self._text)
        try:
            self._text.configure(text_color=P.INK_MUTED, font=font_mono(12))
        except Exception:  # noqa: BLE001
            pass
        self.apply_language()
        style_secondary_button(self._btn_clear)

    def get_text(self) -> str:
        return self._text.get("1.0", "end").strip()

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
