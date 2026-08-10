# -*- coding: utf-8 -*-
"""首次启动向导：定位路径 → 主题语言 → 完成。"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

import customtkinter as ctk
from tkinter import filedialog

from ui.theme import (
    P,
    font,
    font_caption,
    get_theme,
    is_comfort_mode,
    set_comfort_mode,
    set_theme,
    style_primary_button,
    style_secondary_button,
    theme_id_from_label,
    theme_label_for,
    theme_menu_values,
)
from utils.i18n import LANG_EN, LANG_ZH, get_language, set_language, t
from utils.path_helper import scan_mcp_json_candidates, standard_mcp_path
from utils.prefs import add_recent_path, save_prefs


class FirstRunWizard(ctk.CTkToplevel):
    def __init__(self, master: Any, on_done: Callable[[Path], None]) -> None:
        super().__init__(master)
        self._on_done = on_done
        self._step = 0
        self._path = standard_mcp_path()

        self.title(t("wizard_title"))
        self.geometry("560x420")
        self.configure(fg_color=P.CANVAS)
        self.transient(master)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self._finish)

        self._body = ctk.CTkFrame(self, fg_color="transparent")
        self._body.pack(fill="both", expand=True, padx=16, pady=16)
        self._nav = ctk.CTkFrame(self, fg_color="transparent")
        self._nav.pack(fill="x", padx=16, pady=(0, 14))
        self._btn_back = ctk.CTkButton(self._nav, text=t("wizard_back"), width=88, command=self._back)
        self._btn_back.pack(side="left")
        style_secondary_button(self._btn_back)
        self._btn_next = ctk.CTkButton(self._nav, text=t("wizard_next"), width=100, command=self._next)
        self._btn_next.pack(side="right")
        style_primary_button(self._btn_next)

        self._render()

    def _clear(self) -> None:
        for w in self._body.winfo_children():
            w.destroy()

    def _render(self) -> None:
        self._clear()
        self._btn_back.configure(state="normal" if self._step > 0 else "disabled")
        self._btn_next.configure(text=t("wizard_finish") if self._step >= 2 else t("wizard_next"))
        if self._step == 0:
            self._step_path()
        elif self._step == 1:
            self._step_prefs()
        else:
            self._step_done()

    def _step_path(self) -> None:
        ctk.CTkLabel(
            self._body, text=t("wizard_step1"), font=font(16, "bold"), text_color=P.INK
        ).pack(anchor="w", pady=(4, 8))
        ctk.CTkLabel(
            self._body, text=t("wizard_step1_hint"), text_color=P.INK_MUTED, font=font_caption(), wraplength=500, justify="left"
        ).pack(anchor="w", pady=(0, 10))

        box = ctk.CTkScrollableFrame(self._body, fg_color="transparent", height=220)
        box.pack(fill="both", expand=True)

        for c in scan_mcp_json_candidates():
            label = f"{c.label} — {c.path}"
            if not c.path.exists():
                label += t("wizard_missing_suffix")

            def _pick(p: Path = c.path) -> None:
                self._path = p

            btn = ctk.CTkButton(box, text=label, anchor="w", command=_pick, height=32)
            btn.pack(fill="x", pady=3)
            style_secondary_button(btn)

        def _browse() -> None:
            p = filedialog.askopenfilename(
                title=t("wizard_browse"),
                filetypes=[(t("file_json"), "*.json"), (t("file_all"), "*.*")],
            )
            if p:
                self._path = Path(p)

        b = ctk.CTkButton(self._body, text=t("wizard_browse"), command=_browse)
        b.pack(anchor="e", pady=8)
        style_secondary_button(b)

    def _step_prefs(self) -> None:
        ctk.CTkLabel(
            self._body, text=t("wizard_step2"), font=font(16, "bold"), text_color=P.INK
        ).pack(anchor="w", pady=(4, 8))
        ctk.CTkLabel(
            self._body,
            text=t("wizard_step2_hint"),
            text_color=P.INK_MUTED,
            font=font_caption(),
            wraplength=500,
            justify="left",
        ).pack(anchor="w", pady=(0, 10))

        ctk.CTkLabel(self._body, text=t("lang_label"), text_color=P.INK_SUBTLE).pack(anchor="w")
        seg = ctk.CTkSegmentedButton(
            self._body,
            values=["中文", "English"],
            command=lambda v: set_language(LANG_EN if v == "English" else LANG_ZH),
        )
        seg.pack(anchor="w", pady=6)
        seg.set("English" if get_language() == LANG_EN else "中文")

        ctk.CTkLabel(self._body, text=t("theme_label"), text_color=P.INK_SUBTLE).pack(anchor="w", pady=(12, 0))
        menu = ctk.CTkOptionMenu(
            self._body,
            values=theme_menu_values(),
            command=lambda label: set_theme(theme_id_from_label(label) or get_theme()),
        )
        menu.pack(anchor="w", pady=6)
        menu.set(theme_label_for(get_theme()))

        row = ctk.CTkFrame(self._body, fg_color="transparent")
        row.pack(anchor="w", pady=(14, 0))
        ctk.CTkLabel(row, text=t("comfort_label"), text_color=P.INK_SUBTLE).pack(side="left", padx=(0, 8))
        sw = ctk.CTkSwitch(row, text="", command=lambda: set_comfort_mode(bool(sw.get())))
        sw.pack(side="left")
        if is_comfort_mode():
            sw.select()
        else:
            sw.deselect()

    def _step_done(self) -> None:
        ctk.CTkLabel(
            self._body, text=t("wizard_step3"), font=font(16, "bold"), text_color=P.INK
        ).pack(anchor="w", pady=(4, 8))
        ctk.CTkLabel(
            self._body,
            text=t("wizard_step3_body", path=self._path),
            text_color=P.INK_MUTED,
            wraplength=500,
            justify="left",
            font=font_caption(),
        ).pack(anchor="w")

    def _back(self) -> None:
        if self._step > 0:
            self._step -= 1
            self._render()

    def _next(self) -> None:
        if self._step < 2:
            self._step += 1
            self._render()
            return
        self._finish()

    def _finish(self) -> None:
        add_recent_path(str(self._path))
        save_prefs({"wizard_done": True, "last_mcp_path": str(self._path)})
        self._on_done(self._path)
        self.destroy()
