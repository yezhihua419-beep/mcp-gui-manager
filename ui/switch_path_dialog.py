# -*- coding: utf-8 -*-
"""切换配置路径：本机探测候选 + 人工确权（不自动锁定）。"""

from __future__ import annotations

import queue
import threading
from pathlib import Path
from typing import Any, Callable

import customtkinter as ctk
from tkinter import filedialog, messagebox

from ui.theme import (
    P,
    font,
    font_caption,
    style_ghost_button,
    style_primary_button,
    style_secondary_button,
)
from utils.client_detect import (
    DetectedClient,
    add_detect_blacklist,
    create_empty_mcp_config,
    detect_clients,
)
from utils.i18n import get_language, t


class SwitchPathDialog(ctk.CTkToplevel):
    def __init__(self, master: Any, on_select: Callable[[Path], None]) -> None:
        super().__init__(master)
        self._on_select = on_select
        self.title(t("switch_path_title"))
        self.geometry("640x520")
        self.configure(fg_color=P.CANVAS)
        self.transient(master)
        self.grab_set()
        self.bind("<Escape>", lambda _e: self.destroy())
        self.protocol("WM_DELETE_WINDOW", self.destroy)

        tip = ctk.CTkLabel(
            self,
            text=t("detect_disclaimer"),
            text_color=P.INK_SUBTLE,
            font=font_caption(),
            wraplength=600,
            justify="left",
        )
        tip.pack(fill="x", padx=14, pady=(12, 4))

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=14, pady=4)
        self._btn_refresh = ctk.CTkButton(bar, text=t("detect_refresh"), width=88, height=28, command=self._reload)
        self._btn_refresh.pack(side="left")
        style_secondary_button(self._btn_refresh)
        self._btn_browse = ctk.CTkButton(bar, text=t("wizard_browse"), width=140, height=28, command=self._browse)
        self._btn_browse.pack(side="right")
        style_primary_button(self._btn_browse)

        self._box = ctk.CTkScrollableFrame(self, fg_color=P.SURFACE_1)
        self._box.pack(fill="both", expand=True, padx=14, pady=(4, 14))
        self._status = ctk.CTkLabel(self, text="", text_color=P.INK_TERTIARY, font=font_caption())
        self._status.pack(fill="x", padx=14, pady=(0, 10))

        self._detect_token = 0
        self.after(50, self._reload)

    def _lang(self) -> str:
        return get_language()

    def _reload(self) -> None:
        """后台线程探测本机客户端，主线程轮询渲染（不阻塞 UI）。"""
        for w in self._box.winfo_children():
            w.destroy()
        ctk.CTkLabel(
            self._box,
            text=t("detect_scanning"),
            text_color=P.INK_SUBTLE,
            font=font_caption(),
        ).pack(anchor="w", padx=8, pady=14)
        self._detect_token += 1
        token = self._detect_token
        self._status.configure(text=t("detect_scanning"))
        try:
            self._btn_refresh.configure(state="disabled")
        except Exception:  # noqa: BLE001
            pass

        q: "queue.Queue[tuple[str, Any]]" = queue.Queue()

        def worker() -> None:
            try:
                q.put(("ok", detect_clients()))
            except Exception as e:  # noqa: BLE001
                q.put(("err", e))

        threading.Thread(target=worker, daemon=True).start()

        def poll() -> None:
            try:
                if not self.winfo_exists():
                    return
            except Exception:  # noqa: BLE001
                return
            try:
                kind, payload = q.get_nowait()
            except queue.Empty:
                try:
                    self.after(60, poll)
                except Exception:  # noqa: BLE001
                    pass
                return
            if token != self._detect_token:
                return
            try:
                self._btn_refresh.configure(state="normal")
            except Exception:  # noqa: BLE001
                pass
            if kind == "err":
                self._status.configure(text=t("detect_fail", e=payload))
                return
            self._render_items(payload)

        self.after(30, poll)

    def _render_items(self, items: list[DetectedClient]) -> None:
        for w in self._box.winfo_children():
            w.destroy()
        if not items:
            ctk.CTkLabel(
                self._box,
                text=t("detect_empty"),
                text_color=P.INK_MUTED,
                font=font_caption(),
            ).pack(anchor="w", padx=8, pady=12)
            self._status.configure(text=t("detect_empty_status"))
            return
        for item in items:
            self._add_row(item)
        self._status.configure(text=t("detect_count", n=len(items)))

    def _conf_badge(self, conf: str) -> str:
        return {
            "high": t("detect_conf_high"),
            "medium": t("detect_conf_medium"),
            "low": t("detect_conf_low"),
        }.get(conf, conf)

    def _add_row(self, item: DetectedClient) -> None:
        row = ctk.CTkFrame(
            self._box,
            fg_color=P.SURFACE_2,
            corner_radius=8,
            border_width=1,
            border_color=P.HAIRLINE,
        )
        row.pack(fill="x", padx=4, pady=5)

        head = ctk.CTkFrame(row, fg_color="transparent")
        head.pack(fill="x", padx=10, pady=(8, 2))
        title = f"{self._conf_badge(item.confidence)}  {item.label(self._lang())}"
        ctk.CTkLabel(head, text=title, font=font(13, "bold"), text_color=P.INK, anchor="w").pack(
            side="left", fill="x", expand=True
        )

        if item.note == "installed_no_config":
            st = t("detect_status_no_config")
            st_color = P.WARN
        elif item.config_exists:
            st = t("detect_status_ok")
            st_color = P.SUCCESS
        else:
            st = t("detect_status_missing")
            st_color = P.INK_TERTIARY
        ctk.CTkLabel(row, text=st, text_color=st_color, font=font_caption(), anchor="w").pack(
            fill="x", padx=10
        )
        ctk.CTkLabel(
            row,
            text=str(item.config_path),
            text_color=P.INK_MUTED,
            font=font_caption(),
            anchor="w",
            wraplength=560,
            justify="left",
        ).pack(fill="x", padx=10, pady=(2, 4))
        if item.confidence == "low":
            ctk.CTkLabel(
                row, text=t("detect_low_hint"), text_color=P.INK_TERTIARY, font=font_caption(), anchor="w"
            ).pack(fill="x", padx=10)
        elif item.confidence == "medium" and "fingerprint" not in item.sources:
            ctk.CTkLabel(
                row, text=t("detect_med_hint"), text_color=P.INK_TERTIARY, font=font_caption(), anchor="w"
            ).pack(fill="x", padx=10)

        btns = ctk.CTkFrame(row, fg_color="transparent")
        btns.pack(fill="x", padx=10, pady=(4, 10))

        def _use(p: Path = item.config_path) -> None:
            if not p.exists():
                if not messagebox.askyesno(t("detect_use_missing_title"), t("detect_use_missing_body"), parent=self):
                    return
            self._on_select(p)
            self.destroy()

        def _create() -> None:
            try:
                create_empty_mcp_config(item.config_path)
            except FileExistsError:
                messagebox.showinfo(t("detect_create_exists_title"), t("detect_create_exists_body"), parent=self)
            except OSError as e:
                messagebox.showerror(t("detect_create_fail_title"), str(e), parent=self)
                return
            messagebox.showinfo(t("detect_create_ok_title"), t("detect_create_ok_body", path=item.config_path), parent=self)
            self._on_select(item.config_path)
            self.destroy()

        def _ignore() -> None:
            add_detect_blacklist(item.blacklist_key)
            self._reload()

        b_use = ctk.CTkButton(btns, text=t("detect_use"), width=72, height=28, command=_use)
        b_use.pack(side="left", padx=(0, 6))
        style_primary_button(b_use)

        if item.installed and not item.config_exists:
            b_new = ctk.CTkButton(
                btns, text=t("detect_create"), width=100, height=28, command=_create
            )
            b_new.pack(side="left", padx=(0, 6))
            style_secondary_button(b_new)

        b_ign = ctk.CTkButton(btns, text=t("detect_ignore"), width=64, height=28, command=_ignore)
        b_ign.pack(side="right")
        style_ghost_button(b_ign)

    def _browse(self) -> None:
        p = filedialog.askopenfilename(
            parent=self,
            title=t("wizard_browse"),
            filetypes=[(t("file_json"), "*.json"), (t("file_all"), "*.*")],
        )
        if p:
            self._on_select(Path(p))
            self.destroy()
