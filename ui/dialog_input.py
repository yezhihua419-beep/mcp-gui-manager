# -*- coding: utf-8 -*-
"""轻量主题化输入弹窗（替代原生 simpledialog，跟随主题/中英文，Esc 取消、Enter 确认）。"""

from __future__ import annotations

from typing import Any

import customtkinter as ctk

from ui.theme import (
    P,
    font,
    font_caption,
    style_field,
    style_primary_button,
    style_secondary_button,
)
from utils.i18n import t


class InputDialog(ctk.CTkToplevel):
    def __init__(
        self,
        master: Any,
        title: str,
        prompt: str,
        initial: str = "",
        *,
        integer: bool = False,
        min_value: int | None = None,
        max_value: int | None = None,
    ) -> None:
        super().__init__(master)
        self.result: str | int | None = None
        self._integer = integer
        self._min = min_value
        self._max = max_value
        self.title(title)
        self.configure(fg_color=P.CANVAS)
        self.resizable(False, False)
        try:
            self.transient(master)
        except Exception:  # noqa: BLE001
            pass
        self.geometry("400x190")
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self.bind("<Escape>", lambda _e: self._cancel())
        self.bind("<Return>", lambda _e: self._ok())

        wrap = ctk.CTkFrame(self, fg_color=P.SURFACE_1, corner_radius=8, border_width=1, border_color=P.HAIRLINE)
        wrap.pack(fill="both", expand=True, padx=14, pady=14)
        self._prompt = ctk.CTkLabel(
            wrap,
            text=prompt,
            wraplength=340,
            justify="left",
            anchor="w",
            text_color=P.INK,
            font=font(13),
            fg_color="transparent",
        )
        self._prompt.pack(fill="x", padx=14, pady=(14, 6))
        self._entry = ctk.CTkEntry(wrap, height=32)
        self._entry.pack(fill="x", padx=14, pady=2)
        self._entry.insert(0, initial)
        style_field(self._entry)
        self._error = ctk.CTkLabel(wrap, text="", text_color=P.DANGER_FG, font=font_caption(), fg_color="transparent")
        self._error.pack(anchor="w", padx=14)

        bar = ctk.CTkFrame(wrap, fg_color="transparent")
        bar.pack(fill="x", padx=14, pady=(6, 12))
        self._btn_ok = ctk.CTkButton(bar, text=t("dialog_ok"), width=88, height=30, command=self._ok)
        self._btn_ok.pack(side="right")
        style_primary_button(self._btn_ok)
        self._btn_cancel = ctk.CTkButton(bar, text=t("dialog_cancel"), width=88, height=30, command=self._cancel)
        self._btn_cancel.pack(side="right", padx=(0, 8))
        style_secondary_button(self._btn_cancel)

        self.after(40, self._focus_entry)

    def _focus_entry(self) -> None:
        try:
            if self.winfo_exists():
                self._entry.focus_set()
                self._entry.select_range(0, "end")
        except Exception:  # noqa: BLE001
            pass

    def _center_on_master(self) -> None:
        try:
            self.update_idletasks()
            mw, mh = self.winfo_width(), self.winfo_height()
            pw, ph = self.master.winfo_width(), self.master.winfo_height()
            px, py = self.master.winfo_rootx(), self.master.winfo_rooty()
            x = max(0, px + (pw - mw) // 2)
            y = max(0, py + (ph - mh) // 2)
            self.geometry(f"+{x}+{y}")
        except Exception:  # noqa: BLE001
            pass

    def _ok(self) -> None:
        raw = self._entry.get().strip()
        if self._integer:
            try:
                val = int(raw)
            except ValueError:
                self._error.configure(text=t("dialog_invalid_int", min=self._min if self._min is not None else 0, max=self._max if self._max is not None else 9999))
                return
            if self._min is not None and val < self._min:
                self._error.configure(text=t("dialog_invalid_int", min=self._min, max=self._max if self._max is not None else 9999))
                return
            if self._max is not None and val > self._max:
                self._error.configure(text=t("dialog_invalid_int", min=self._min if self._min is not None else 0, max=self._max))
                return
            self.result = val
        else:
            self.result = raw
        self._close()

    def _cancel(self) -> None:
        self.result = None
        self._close()

    def _close(self) -> None:
        try:
            self.grab_release()
        except Exception:  # noqa: BLE001
            pass
        self.destroy()

    def show(self) -> str | int | None:
        self._center_on_master()
        try:
            self.grab_set()
        except Exception:  # noqa: BLE001
            pass
        self.wait_window()
        return self.result


def prompt_text(master: Any, title: str, prompt: str, initial: str = "") -> str | None:
    return InputDialog(master, title, prompt, initial).show()  # type: ignore[return-value]


def prompt_int(
    master: Any,
    title: str,
    prompt: str,
    initial: int,
    min_value: int | None = None,
    max_value: int | None = None,
) -> int | None:
    return InputDialog(
        master, title, prompt, str(initial), integer=True, min_value=min_value, max_value=max_value
    ).show()  # type: ignore[return-value]