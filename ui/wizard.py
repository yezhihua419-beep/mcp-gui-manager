# -*- coding: utf-8 -*-
"""首次启动向导：定位路径（单选卡片）→ 主题语言（即时热刷新）→ 完成。"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

import customtkinter as ctk
from tkinter import filedialog

from ui.theme import (
    P,
    apply_app_theme,
    font,
    font_caption,
    get_theme,
    is_comfort_mode,
    select_bg_color,
    select_border_color,
    set_comfort_mode,
    set_theme,
    style_chrome_control,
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
        self._candidate_rows: list[tuple[Path, ctk.CTkFrame, ctk.CTkLabel, ctk.CTkLabel]] = []
        self._picked_label: ctk.CTkLabel | None = None

        self.title(t("wizard_title"))
        self.geometry("560x440")
        self.minsize(520, 400)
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
        self._candidate_rows = []
        self._picked_label = None

    def _render(self) -> None:
        self._clear()
        self.title(t("wizard_title"))
        try:
            self.configure(fg_color=P.CANVAS)
        except Exception:  # noqa: BLE001
            pass
        self._btn_back.configure(text=t("wizard_back"), state="normal" if self._step > 0 else "disabled")
        self._btn_next.configure(text=t("wizard_finish") if self._step >= 2 else t("wizard_next"))
        style_secondary_button(self._btn_back)
        style_primary_button(self._btn_next)
        if self._step == 0:
            self._step_path()
        elif self._step == 1:
            self._step_prefs()
        else:
            self._step_done()

    def _schedule_refresh(self) -> None:
        """语言/主题/护眼切换后即时重绘向导自身（不关闭窗口）。"""
        try:
            self.after_idle(self._render)
        except Exception:  # noqa: BLE001
            self._render()

    def _step_path(self) -> None:
        ctk.CTkLabel(
            self._body, text=t("wizard_step1"), font=font(16, "bold"), text_color=P.INK
        ).pack(anchor="w", pady=(4, 6))
        ctk.CTkLabel(
            self._body,
            text=t("wizard_step1_hint"),
            text_color=P.INK_MUTED,
            font=font_caption(),
            wraplength=500,
            justify="left",
        ).pack(anchor="w", pady=(0, 8))

        box = ctk.CTkScrollableFrame(self._body, fg_color=P.SURFACE_1, height=170)
        box.pack(fill="both", expand=True)

        for c in scan_mcp_json_candidates():
            selected = c.path == self._path
            frame = ctk.CTkFrame(
                box,
                fg_color=select_bg_color() if selected else P.SURFACE_2,
                corner_radius=8,
                border_width=2 if selected else 1,
                border_color=select_border_color() if selected else P.HAIRLINE,
            )
            frame.pack(fill="x", padx=2, pady=3)

            mark = ctk.CTkLabel(
                frame,
                text="✓" if selected else "",
                width=22,
                font=font(14, "bold"),
                text_color=select_border_color(),
                fg_color="transparent",
            )
            mark.pack(side="left", padx=(8, 0))

            inner = ctk.CTkFrame(frame, fg_color="transparent")
            inner.pack(side="left", fill="x", expand=True, padx=(2, 8), pady=6)

            title_lbl = ctk.CTkLabel(
                inner,
                text=c.label,
                anchor="w",
                justify="left",
                font=font(13, "bold"),
                text_color=P.INK,
                fg_color="transparent",
            )
            title_lbl.pack(fill="x")
            path_text = str(c.path)
            if not c.path.exists():
                path_text += t("wizard_missing_suffix")
            path_lbl = ctk.CTkLabel(
                inner,
                text=path_text,
                anchor="w",
                justify="left",
                wraplength=400,
                font=font_caption(),
                text_color=P.INK_SUBTLE,
                fg_color="transparent",
            )
            path_lbl.pack(fill="x")

            def _pick(p: Path = c.path) -> None:
                self._path = p
                self._refresh_selection_visuals()

            for w in (frame, mark, inner, title_lbl, path_lbl):
                w.bind("<Button-1>", lambda _e, f=_pick: f())
            self._candidate_rows.append((c.path, frame, mark, title_lbl))

        self._picked_label = ctk.CTkLabel(
            self._body,
            text=t("wizard_selected_path", path=self._path),
            text_color=P.INK_SUBTLE,
            font=font_caption(),
            wraplength=500,
            justify="left",
            anchor="w",
        )
        self._picked_label.pack(fill="x", pady=(6, 0))

        def _browse() -> None:
            p = filedialog.askopenfilename(
                parent=self,
                title=t("wizard_browse"),
                filetypes=[(t("file_json"), "*.json"), (t("file_all"), "*.*")],
            )
            if p:
                self._path = Path(p)
                self._refresh_selection_visuals()

        b = ctk.CTkButton(self._body, text=t("wizard_browse"), height=30, command=_browse)
        b.pack(anchor="e", pady=(6, 0))
        style_secondary_button(b)

    def _refresh_selection_visuals(self) -> None:
        for path, frame, mark, title_lbl in self._candidate_rows:
            selected = path == self._path
            try:
                frame.configure(
                    fg_color=select_bg_color() if selected else P.SURFACE_2,
                    border_width=2 if selected else 1,
                    border_color=select_border_color() if selected else P.HAIRLINE,
                )
                mark.configure(text="✓" if selected else "", text_color=select_border_color())
                title_lbl.configure(font=font(13, "bold" if selected else "normal"))
            except Exception:  # noqa: BLE001
                pass
        if self._picked_label is not None:
            try:
                self._picked_label.configure(text=t("wizard_selected_path", path=self._path))
            except Exception:  # noqa: BLE001
                pass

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

        def _on_lang(v: str) -> None:
            new = LANG_EN if v == "English" else LANG_ZH
            if new != get_language():
                set_language(new)
            try:
                if hasattr(self.master, "apply_language"):
                    self.master.apply_language()
            except Exception:  # noqa: BLE001
                pass
            self._schedule_refresh()

        seg = ctk.CTkSegmentedButton(self._body, values=["中文", "English"], command=_on_lang)
        seg.pack(anchor="w", pady=6)
        seg.set("English" if get_language() == LANG_EN else "中文")
        style_chrome_control(seg)

        ctk.CTkLabel(self._body, text=t("theme_label"), text_color=P.INK_SUBTLE).pack(anchor="w", pady=(12, 0))

        def _on_theme(label: str) -> None:
            tid = theme_id_from_label(label) or get_theme()
            set_theme(tid)
            apply_app_theme()
            try:
                if hasattr(self.master, "apply_theme_live"):
                    self.master.apply_theme_live()
            except Exception:  # noqa: BLE001
                pass
            self._schedule_refresh()

        menu = ctk.CTkOptionMenu(self._body, values=theme_menu_values(), command=_on_theme)
        menu.pack(anchor="w", pady=6)
        menu.set(theme_label_for(get_theme()))
        style_chrome_control(menu)

        row = ctk.CTkFrame(self._body, fg_color="transparent")
        row.pack(anchor="w", pady=(14, 0))
        ctk.CTkLabel(row, text=t("comfort_label"), text_color=P.INK_SUBTLE).pack(side="left", padx=(0, 8))

        def _on_comfort() -> None:
            set_comfort_mode(bool(sw.get()))
            try:
                if hasattr(self.master, "apply_theme_live"):
                    self.master.apply_theme_live()
            except Exception:  # noqa: BLE001
                pass
            self._schedule_refresh()

        sw = ctk.CTkSwitch(row, text="", command=_on_comfort)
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