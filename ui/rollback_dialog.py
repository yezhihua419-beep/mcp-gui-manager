# -*- coding: utf-8 -*-
"""应急回滚面板：备注、筛选、清理、一键恢复。"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

import customtkinter as ctk
from tkinter import messagebox

from ui.dialog_input import prompt_int, prompt_text
from ui.theme import (
    P,
    bind_field_focus,
    font,
    font_caption,
    select_bg_color,
    select_border_color,
    style_field,
    style_primary_button,
    style_secondary_button,
)
from utils.backup_helper import (
    BackupInfo,
    cleanup_old_backups,
    list_backups,
    restore_backup,
    set_backup_note,
)
from utils.client_detect import current_client_label
from utils.i18n import LANG_EN, get_language, t
from utils.prefs import get_backup_max_age_days, save_prefs


class RollbackDialog(ctk.CTkToplevel):
    def __init__(
        self,
        master: Any,
        target: Path,
        on_restored: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(master)
        self._target = target
        self._on_restored = on_restored
        self._items: list[BackupInfo] = []
        self._selected: BackupInfo | None = None
        self._rows: list[tuple[ctk.CTkFrame, BackupInfo]] = []

        self.title(t("rollback_title"))
        self.geometry("660x520")
        self.configure(fg_color=P.CANVAS)
        self.transient(master)
        self.grab_set()
        self.bind("<Escape>", lambda _e: self.destroy())

        ctk.CTkLabel(
            self, text=t("rollback_hint"), font=font(13, "bold"), text_color=P.INK
        ).pack(padx=14, pady=(14, 4), anchor="w")
        ctk.CTkLabel(
            self,
            text=t("rollback_target", path=target),
            font=font_caption(),
            text_color=P.INK_SUBTLE,
            wraplength=620,
            justify="left",
        ).pack(padx=14, pady=(0, 8), anchor="w")

        filt = ctk.CTkFrame(self, fg_color="transparent")
        filt.pack(fill="x", padx=12, pady=(0, 6))
        self._kw = ctk.CTkEntry(filt, placeholder_text=t("rollback_filter_ph"), height=30)
        self._kw.pack(side="left", fill="x", expand=True, padx=(0, 6))
        style_field(self._kw)
        bind_field_focus(self._kw)
        self._date = ctk.CTkEntry(filt, placeholder_text=t("rollback_date_ph"), width=120, height=30)
        self._date.pack(side="left", padx=(0, 6))
        style_field(self._date)
        bind_field_focus(self._date)
        btn_f = ctk.CTkButton(filt, text=t("rollback_filter"), width=72, command=self._reload)
        btn_f.pack(side="left")
        style_secondary_button(btn_f)

        # 避免 transparent 滚动区在部分主题落黑底，显式用面板色
        self._box = ctk.CTkScrollableFrame(self, fg_color=P.SURFACE_1)
        self._box.pack(fill="both", expand=True, padx=12, pady=4)

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=12, pady=12)
        self._btn_refresh = ctk.CTkButton(bar, text=t("rollback_refresh"), width=72, command=self._reload)
        self._btn_refresh.pack(side="left")
        style_secondary_button(self._btn_refresh)
        self._btn_note = ctk.CTkButton(bar, text=t("rollback_edit_note"), width=88, command=self._edit_note)
        self._btn_note.pack(side="left", padx=6)
        style_secondary_button(self._btn_note)
        self._btn_clean = ctk.CTkButton(bar, text=t("rollback_cleanup"), width=110, command=self._cleanup)
        self._btn_clean.pack(side="left", padx=6)
        style_secondary_button(self._btn_clean)
        self._btn_restore = ctk.CTkButton(bar, text=t("rollback_restore"), width=120, command=self._restore)
        self._btn_restore.pack(side="right")
        style_primary_button(self._btn_restore)
        self._btn_restore.configure(state="disabled")

        self._reload()

    def _update_selection_visuals(self) -> None:
        for frame, info in self._rows:
            selected = info is self._selected
            try:
                frame.configure(
                    fg_color=select_bg_color() if selected else P.SURFACE_1,
                    border_color=select_border_color() if selected else P.HAIRLINE,
                )
            except Exception:  # noqa: BLE001
                pass
        try:
            self._btn_restore.configure(state="normal" if self._selected is not None else "disabled")
        except Exception:  # noqa: BLE001
            pass

    def _select(self, item: BackupInfo) -> None:
        self._selected = item
        self._update_selection_visuals()

    def _reload(self) -> None:
        for w in self._box.winfo_children():
            w.destroy()
        self._rows = []
        self._items = list_backups(keyword=self._kw.get(), date_prefix=self._date.get())
        self._selected = None
        self._update_selection_visuals()
        if not self._items:
            ctk.CTkLabel(
                self._box, text=t("rollback_empty"), text_color=P.INK_MUTED, font=font(13)
            ).pack(pady=20)
            return
        for info in self._items:
            row = ctk.CTkFrame(
                self._box,
                fg_color=P.SURFACE_1,
                corner_radius=10,
                border_width=1,
                border_color=P.HAIRLINE,
            )
            row.pack(fill="x", pady=4)
            lbl1 = ctk.CTkLabel(
                row, text=info.label, anchor="w", font=font(12), text_color=P.INK
            )
            lbl1.pack(fill="x", padx=12, pady=(8, 2))
            lbl2 = ctk.CTkLabel(
                row,
                text=str(info.path),
                anchor="w",
                font=font_caption(),
                text_color=P.INK_SUBTLE,
            )
            lbl2.pack(fill="x", padx=12, pady=(0, 8))
            self._rows.append((row, info))

            def _sel(_e=None, item=info) -> None:
                self._select(item)

            def _dbl(_e=None, item=info) -> None:
                self._select(item)
                self._restore()

            for w in (row, lbl1, lbl2):
                w.bind("<Button-1>", _sel)
                w.bind("<Double-Button-1>", _dbl)

    def _edit_note(self) -> None:
        if not self._selected:
            messagebox.showwarning(t("rollback_title"), t("rollback_pick"), parent=self)
            return
        note = prompt_text(
            self,
            t("rollback_edit_note"),
            t("rollback_note_prompt"),
            initial=self._selected.note,
        )
        if note is None:
            return
        set_backup_note(self._selected.path, note)
        self._reload()

    def _cleanup(self) -> None:
        days = get_backup_max_age_days()
        ans = prompt_int(
            self,
            t("rollback_cleanup"),
            t("rollback_cleanup_prompt", days=days),
            initial=days,
            min_value=1,
            max_value=3650,
        )
        if ans is None:
            return
        save_prefs({"backup_max_age_days": int(ans)})
        n = cleanup_old_backups(int(ans))
        messagebox.showinfo(t("rollback_cleanup"), t("rollback_cleanup_ok", n=n), parent=self)
        self._reload()

    def _restore(self) -> None:
        if not self._selected:
            messagebox.showwarning(t("rollback_title"), t("rollback_pick"), parent=self)
            return
        if not messagebox.askyesno(
            t("rollback_title"),
            t("rollback_confirm", name=self._selected.path.name),
            parent=self,
        ):
            return
        try:
            snap = restore_backup(self._selected.path, self._target)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror(t("rollback_fail_title"), str(e), parent=self)
            return
        lang = "en" if get_language() == LANG_EN else "zh"
        _cid, cname = current_client_label(self._target, lang=lang)
        tip = t("rollback_ok", path=self._target, client=cname)
        if snap:
            tip += "\n" + t("backup_full", path=snap)
        messagebox.showinfo(t("rollback_ok_title"), tip, parent=self)
        if self._on_restored:
            self._on_restored()
        self.destroy()