# -*- coding: utf-8 -*-
"""主窗口：稳定性加固 + Cursor 适配 + UX 增强。"""

from __future__ import annotations

import json
import sys
import threading
from copy import deepcopy
from pathlib import Path
from typing import Any

import customtkinter as ctk
from tkinter import filedialog, messagebox, simpledialog

from core.config_io import (
    ConfigError,
    build_mcp_document,
    create_initial_config,
    export_servers,
    import_merge,
    load_config,
    save_config,
    try_repair_file,
    validate_document_detailed,
)
from utils.constants import BATCH_DELETE_CONFIRM_MIN
from core.mcp_tester import test_mcp_server
from ui.edit_panel import EditPanel
from ui.list_panel import ListPanel
from ui.log_panel import LogPanel
from ui.rollback_dialog import RollbackDialog
from ui.switch_path_dialog import SwitchPathDialog
from ui.theme import (
    P,
    font,
    font_caption,
    font_flow,
    get_theme,
    hot_reload_theme,
    is_comfort_mode,
    set_comfort_mode,
    status_colors,
    style_card,
    style_chrome_control,
    style_danger_button,
    style_ghost_button,
    style_primary_button,
    style_secondary_button,
    theme_id_from_label,
    theme_label_for,
    theme_menu_values,
)
from ui.wizard import FirstRunWizard
from utils.app_paths import logs_dir, templates_dir
from utils.client_detect import current_client_label, identify_client_for_path
from utils.i18n import LANG_EN, LANG_ZH, get_language, lang_display_name, load_language, set_language, t
from utils.path_helper import get_cursor_mcp_json_path, scan_mcp_json_candidates
from utils.prefs import (
    add_recent_path,
    get_window_geometry,
    load_prefs,
    prune_invalid_recent_paths,
    save_prefs,
    save_window_geometry,
)
from utils.process_helper import is_client_running, restart_for_config_path, wait_client_exit


def _resource_path(relative: str) -> Path:
    if hasattr(sys, "_MEIPASS"):
        return Path(getattr(sys, "_MEIPASS")) / relative
    return Path(__file__).resolve().parent.parent / relative


def _test_status_text(code: str) -> str:
    mapping = {
        "ok": "test_status_ok",
        "start_failed": "test_status_start_failed",
        "timeout": "test_status_timeout",
        "bad_params": "test_status_bad_params",
        "not_found": "test_status_not_found",
        "permission": "test_status_permission",
        "port": "test_status_port",
    }
    return t(mapping.get(code, "test_advice_default")) if code in mapping else code


class MainWindow(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        load_language()
        self._request_restart = False
        self.configure(fg_color=P.CANVAS)

        geo = get_window_geometry()
        w = int(geo.get("width") or 1160)
        h = int(geo.get("height") or 780)
        self.geometry(f"{w}x{h}")
        self.minsize(960, 660)
        if geo.get("topmost"):
            self.attributes("-topmost", True)

        self._mcp_path = get_cursor_mcp_json_path()
        self._servers: list[dict[str, Any]] = []
        self._current_name: str | None = None
        self._dirty = False
        self._dirty_names: set[str] = set()
        self._testing = False
        self._config_ready = False
        self._pending_save: list[dict[str, Any]] | None = None
        self._pending_cancel: threading.Event | None = None
        self._topmost = bool(geo.get("topmost"))

        self._build_layout()
        self.apply_language()
        self._bind_shortcuts()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.bind("<Configure>", self._on_configure_debounce)
        self._geom_job: str | None = None
        # 进入应用即最大化（Windows: zoomed）；先设 geometry 作还原尺寸
        self.after_idle(self._maximize_on_start)
        self.after(80, self._bootstrap)

    def _maximize_on_start(self) -> None:
        try:
            self.state("zoomed")
        except Exception:  # noqa: BLE001
            try:
                self.attributes("-zoomed", True)
            except Exception:  # noqa: BLE001
                pass

    def _bind_shortcuts(self) -> None:
        # 全局快捷键（界面底部状态栏有提示）
        self.bind_all("<Control-s>", lambda e: self._on_save())
        self.bind_all("<Control-S>", lambda e: self._on_save())
        self.bind_all("<Control-n>", lambda e: self._on_add())
        self.bind_all("<Control-N>", lambda e: self._on_add())
        self.bind_all("<Control-f>", lambda e: self.list_panel.focus_search())
        self.bind_all("<Control-F>", lambda e: self.list_panel.focus_search())
        self.bind_all("<Control-z>", lambda e: self._on_rollback())
        self.bind_all("<Control-Z>", lambda e: self._on_rollback())
        self.bind_all("<Escape>", self._on_escape)
        # Delete 仅绑主窗，避免在输入框删字时误触
        self.bind("<Delete>", lambda e: self._on_delete())

    def _build_layout(self) -> None:
        brand = ctk.CTkFrame(self, fg_color=P.SURFACE_1, corner_radius=0, height=56)
        brand.pack(fill="x")
        brand.pack_propagate(False)
        self._brand_bar = brand
        brand_inner = ctk.CTkFrame(brand, fg_color="transparent")
        brand_inner.pack(fill="both", expand=True, padx=16, pady=8)

        self._brand = ctk.CTkLabel(
            brand_inner, text="MCP-GUI-Manager", font=font(18, "bold"), text_color=P.INK
        )
        self._brand.pack(side="left")
        self._brand_sub = ctk.CTkLabel(
            brand_inner, text="", font=font_caption(), text_color=P.INK_SUBTLE
        )
        self._brand_sub.pack(side="left", padx=(10, 0), pady=(4, 0))

        opts = ctk.CTkFrame(brand_inner, fg_color="transparent")
        opts.pack(side="right")

        self._theme_label = ctk.CTkLabel(opts, text="", text_color=P.INK_SUBTLE, font=font_caption())
        self._theme_label.pack(side="left", padx=(0, 6))
        self._theme_menu = ctk.CTkOptionMenu(
            opts, values=theme_menu_values(), command=self._on_theme_menu, width=128, height=28, font=font_caption()
        )
        self._theme_menu.pack(side="left", padx=(0, 14))
        self._theme_menu.set(theme_label_for(get_theme()))

        self._lang_label = ctk.CTkLabel(opts, text="", text_color=P.INK_SUBTLE, font=font_caption())
        self._lang_label.pack(side="left", padx=(0, 6))
        self._lang_seg = ctk.CTkSegmentedButton(
            opts, values=["中文", "English"], command=self._on_lang_segment, width=160, height=28, font=font_caption()
        )
        self._lang_seg.pack(side="left", padx=(0, 12))

        self._comfort_label = ctk.CTkLabel(opts, text="", text_color=P.INK_SUBTLE, font=font_caption())
        self._comfort_label.pack(side="left", padx=(0, 4))
        self._comfort_sw = ctk.CTkSwitch(opts, text="", width=42, command=self._on_comfort_toggle)
        self._comfort_sw.pack(side="left")
        if is_comfort_mode():
            self._comfort_sw.select()
        else:
            self._comfort_sw.deselect()

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(12, 4))
        self._flow = ctk.CTkLabel(top, text="", font=font_flow(), text_color=P.INK_MUTED)
        self._flow.pack(side="left", anchor="w")

        path_row = ctk.CTkFrame(
            self, fg_color=P.SURFACE_2, corner_radius=8, border_width=1, border_color=P.HAIRLINE
        )
        path_row.pack(fill="x", padx=16, pady=(4, 8))
        self._path_row = path_row
        path_inner = ctk.CTkFrame(path_row, fg_color="transparent")
        path_inner.pack(fill="x", padx=10, pady=8)
        self._managing = ctk.CTkLabel(path_inner, text="", text_color=P.INK_SUBTLE, font=font_caption())
        self._managing.pack(side="left")
        self._client_badge = ctk.CTkLabel(
            path_inner, text="", text_color=P.PRIMARY, font=font(12, "bold"), anchor="w"
        )
        self._client_badge.pack(side="left", padx=(4, 8))
        self._path_label = ctk.CTkLabel(
            path_inner, text=str(self._mcp_path), text_color=P.INK_MUTED, anchor="w", font=font(12)
        )
        self._path_label.pack(side="left", fill="x", expand=True, padx=(6, 8))
        self._btn_switch = ctk.CTkButton(path_inner, text="", width=72, height=28, command=self._on_switch_path)
        self._btn_switch.pack(side="right", padx=(0, 6))
        style_ghost_button(self._btn_switch)
        self._btn_copy = ctk.CTkButton(path_inner, text="", width=88, height=28, command=self._copy_path)
        self._btn_copy.pack(side="right")
        style_secondary_button(self._btn_copy)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=16, pady=(0, 8))

        self.list_panel = ListPanel(body, on_select=self._on_select, width=280)
        style_card(self.list_panel)
        self.list_panel.pack(side="left", fill="y", padx=(0, 10))

        right = ctk.CTkFrame(body, fg_color="transparent")
        right.pack(side="left", fill="both", expand=True)

        actions = ctk.CTkFrame(
            right, fg_color=P.SURFACE_1, corner_radius=8, border_width=1, border_color=P.HAIRLINE
        )
        actions.pack(fill="x", pady=(0, 10))
        self._actions = actions
        act_inner = ctk.CTkFrame(actions, fg_color="transparent")
        act_inner.pack(fill="x", padx=8, pady=6)

        self._lbl_common = ctk.CTkLabel(act_inner, text="", text_color=P.INK_TERTIARY, font=font_caption())
        self._lbl_common.pack(side="left", padx=(4, 4))
        self._btn_add = ctk.CTkButton(act_inner, text="", width=72, height=32, command=self._on_add)
        self._btn_add.pack(side="left", padx=3, pady=6)
        style_secondary_button(self._btn_add)
        self._btn_delete = ctk.CTkButton(act_inner, text="", width=72, height=32, command=self._on_delete)
        self._btn_delete.pack(side="left", padx=3, pady=6)
        style_danger_button(self._btn_delete)
        self._btn_save = ctk.CTkButton(act_inner, text="", width=118, height=32, command=self._on_save)
        self._btn_save.pack(side="left", padx=3, pady=6)
        style_primary_button(self._btn_save)
        self._btn_test = ctk.CTkButton(act_inner, text="", width=96, height=32, command=self._on_test)
        self._btn_test.pack(side="left", padx=3, pady=6)
        style_secondary_button(self._btn_test)

        self._lbl_more = ctk.CTkLabel(act_inner, text="", text_color=P.INK_TERTIARY, font=font_caption())
        self._lbl_more.pack(side="left", padx=(10, 4))
        self._btn_import = ctk.CTkButton(act_inner, text="", width=64, height=32, command=self._on_import)
        self._btn_import.pack(side="left", padx=2, pady=6)
        style_ghost_button(self._btn_import)
        self._btn_export = ctk.CTkButton(act_inner, text="", width=64, height=32, command=self._on_export)
        self._btn_export.pack(side="left", padx=2, pady=6)
        style_ghost_button(self._btn_export)
        self._btn_templates = ctk.CTkButton(act_inner, text="", width=72, height=32, command=self._on_templates)
        self._btn_templates.pack(side="left", padx=2, pady=6)
        style_ghost_button(self._btn_templates)
        self._btn_rollback = ctk.CTkButton(act_inner, text="", width=72, height=32, command=self._on_rollback)
        self._btn_rollback.pack(side="left", padx=2, pady=6)
        style_ghost_button(self._btn_rollback)
        self._btn_repair = ctk.CTkButton(act_inner, text="", width=88, height=32, command=self._on_repair)
        self._btn_repair.pack(side="left", padx=2, pady=6)
        style_ghost_button(self._btn_repair)

        # 批量操作条
        batch = ctk.CTkFrame(right, fg_color="transparent")
        batch.pack(fill="x", pady=(0, 6))
        self._btn_batch_enable = ctk.CTkButton(batch, text="", width=88, height=28, command=lambda: self._batch_set(False))
        self._btn_batch_enable.pack(side="left", padx=(0, 4))
        style_secondary_button(self._btn_batch_enable)
        self._btn_batch_disable = ctk.CTkButton(batch, text="", width=88, height=28, command=lambda: self._batch_set(True))
        self._btn_batch_disable.pack(side="left", padx=4)
        style_secondary_button(self._btn_batch_disable)
        self._btn_all_enable = ctk.CTkButton(batch, text="", width=96, height=28, command=lambda: self._set_all(False))
        self._btn_all_enable.pack(side="left", padx=4)
        style_secondary_button(self._btn_all_enable)
        self._btn_all_disable = ctk.CTkButton(batch, text="", width=96, height=28, command=lambda: self._set_all(True))
        self._btn_all_disable.pack(side="left", padx=4)
        style_secondary_button(self._btn_all_disable)
        self._btn_batch_delete = ctk.CTkButton(batch, text="", width=88, height=28, command=self._batch_delete)
        self._btn_batch_delete.pack(side="left", padx=4)
        style_danger_button(self._btn_batch_delete)
        self._btn_batch_test = ctk.CTkButton(batch, text="", width=96, height=28, command=self._batch_test)
        self._btn_batch_test.pack(side="left", padx=4)
        style_secondary_button(self._btn_batch_test)
        self._btn_copy_json = ctk.CTkButton(batch, text="", width=100, height=28, command=self._copy_server_json)
        self._btn_copy_json.pack(side="left", padx=4)
        style_ghost_button(self._btn_copy_json)
        self._btn_open_logs = ctk.CTkButton(batch, text="", width=88, height=28, command=self._open_logs)
        self._btn_open_logs.pack(side="left", padx=4)
        style_ghost_button(self._btn_open_logs)
        self._btn_restart_cursor = ctk.CTkButton(batch, text="", width=150, height=28, command=self._on_restart_cursor)
        self._btn_restart_cursor.pack(side="right")
        style_secondary_button(self._btn_restart_cursor)

        mid = ctk.CTkFrame(right, fg_color="transparent")
        mid.pack(fill="both", expand=True)
        self.edit_panel = EditPanel(mid, on_changed=self._mark_dirty)
        style_card(self.edit_panel)
        self.edit_panel.pack(fill="both", expand=True, pady=(0, 10))
        self.log_panel = LogPanel(mid, height=200)
        style_card(self.log_panel)
        self.log_panel.pack(fill="both", expand=False)

        self._status = ctk.CTkLabel(
            self, text="", anchor="w", height=32, corner_radius=0,
            fg_color=P.SURFACE_2, text_color=P.INK_MUTED, font=font_caption(), padx=16,
        )
        self._status.pack(fill="x", side="bottom")

    def apply_language(self) -> None:
        self._refresh_title()
        self._flow.configure(text=t("flow_hint") + "  ·  " + t("shortcut_hint"), text_color=P.INK_MUTED)
        self._theme_label.configure(text=t("theme_label"))
        self._theme_menu.configure(values=theme_menu_values())
        self._theme_menu.set(theme_label_for(get_theme()))
        self._lang_label.configure(text=t("lang_label"))
        self._lang_seg.set("English" if get_language() == LANG_EN else "中文")
        self._comfort_label.configure(text=t("comfort_label"), text_color=P.INK_SUBTLE)
        self._managing.configure(text=t("managing"))
        self._refresh_client_badge()
        self._btn_copy.configure(text=t("copy_path"))
        self._btn_switch.configure(text=t("btn_switch_path"))
        self._lbl_common.configure(text=t("group_common"))
        self._lbl_more.configure(text=t("group_more"))
        self._btn_add.configure(text=t("btn_add"))
        self._btn_delete.configure(text=t("btn_delete"))
        self._btn_save.configure(text=t("btn_save"))
        self._btn_test.configure(text=t("btn_testing") if self._testing else t("btn_test"))
        self._btn_import.configure(text=t("btn_import"))
        self._btn_export.configure(text=t("btn_export"))
        self._btn_templates.configure(text=t("btn_templates"))
        self._btn_rollback.configure(text=t("btn_rollback"))
        self._btn_repair.configure(text=t("btn_repair"))
        self._btn_batch_enable.configure(text=t("btn_batch_enable"))
        self._btn_batch_disable.configure(text=t("btn_batch_disable"))
        self._btn_all_enable.configure(text=t("btn_all_enable"))
        self._btn_all_disable.configure(text=t("btn_all_disable"))
        self._btn_batch_delete.configure(text=t("btn_batch_delete"))
        self._btn_batch_test.configure(text=t("btn_batch_test"))
        self._btn_copy_json.configure(text=t("btn_copy_json"))
        self._btn_open_logs.configure(text=t("btn_open_logs"))
        self._btn_restart_cursor.configure(text=t("btn_restart_cursor", client=self._client_display_name()))
        self._brand_sub.configure(text=t("brand_sub_client", client=self._client_display_name()))
        self.list_panel.apply_language()
        self.edit_panel.set_client_label(self._client_display_name())
        self.edit_panel.apply_language()
        self.log_panel.apply_language()
        if not self._status.cget("text"):
            self._set_status(t("status_preparing"), "info")

    def apply_theme_live(self) -> None:
        """主题热重载：刷控件色，保留选中与表单。"""
        self.configure(fg_color=P.CANVAS)
        self._brand_bar.configure(fg_color=P.SURFACE_1)
        self._brand.configure(text_color=P.INK, font=font(18, "bold"))
        self._brand_sub.configure(text_color=P.INK_SUBTLE, text=t("brand_sub_client", client=self._client_display_name()))
        self._theme_label.configure(text_color=P.INK_SUBTLE)
        self._lang_label.configure(text_color=P.INK_SUBTLE)
        self._comfort_label.configure(text_color=P.INK_SUBTLE)
        style_chrome_control(self._theme_menu)
        style_chrome_control(self._lang_seg)
        try:
            self._comfort_sw.configure(
                progress_color=P.PRIMARY,
                button_color=P.INK,
                fg_color=P.HAIRLINE_STRONG,
                text_color=P.INK,
            )
        except Exception:  # noqa: BLE001
            pass
        self._path_row.configure(fg_color=P.SURFACE_2, border_color=P.HAIRLINE)
        self._path_label.configure(text_color=P.INK_MUTED)
        self._managing.configure(text_color=P.INK_SUBTLE)
        self._client_badge.configure(text_color=P.PRIMARY)
        self._actions.configure(fg_color=P.SURFACE_1, border_color=P.HAIRLINE)
        self._lbl_common.configure(text_color=P.INK_TERTIARY)
        self._lbl_more.configure(text_color=P.INK_TERTIARY)
        style_card(self.list_panel)
        style_card(self.edit_panel)
        style_card(self.log_panel)
        style_secondary_button(self._btn_copy)
        style_ghost_button(self._btn_switch)
        style_secondary_button(self._btn_add)
        style_danger_button(self._btn_delete)
        style_primary_button(self._btn_save)
        style_secondary_button(self._btn_test)
        for b in (
            self._btn_import, self._btn_export, self._btn_templates,
            self._btn_rollback, self._btn_repair, self._btn_copy_json,
        ):
            style_ghost_button(b)
        style_secondary_button(self._btn_batch_enable)
        style_secondary_button(self._btn_batch_disable)
        style_secondary_button(self._btn_all_enable)
        style_secondary_button(self._btn_all_disable)
        style_danger_button(self._btn_batch_delete)
        style_secondary_button(self._btn_batch_test)
        style_ghost_button(self._btn_open_logs)
        style_secondary_button(self._btn_restart_cursor)
        self.list_panel.apply_theme()
        self.edit_panel.apply_theme()
        self.log_panel.apply_theme()
        self.apply_language()
        level = "warn" if self._dirty else "info"
        cur = self._status.cget("text")
        if cur:
            self._set_status(cur, level if self._dirty else "ok")

    def _on_theme_menu(self, label: str) -> None:
        theme_id = theme_id_from_label(label)
        if not theme_id or theme_id == get_theme():
            return
        hot_reload_theme(theme_id)
        self.apply_theme_live()
        self._set_status(t("theme_switched", theme=theme_label_for(theme_id)), "ok")
        self.log_panel.append(t("theme_switched", theme=theme_label_for(theme_id)), "ok")

    def _on_lang_segment(self, value: str) -> None:
        lang = LANG_EN if value == "English" else LANG_ZH
        if lang == get_language():
            return
        set_language(lang)
        self.apply_language()
        if self._dirty:
            self._mark_dirty()
        else:
            self._set_status(t("lang_switched", lang=lang_display_name()), "ok")
        self.log_panel.append(t("lang_switched", lang=lang_display_name()), "ok")

    def _on_comfort_toggle(self) -> None:
        enabled = bool(self._comfort_sw.get())
        if enabled == is_comfort_mode():
            return
        set_comfort_mode(enabled)
        self.apply_theme_live()
        msg = t("comfort_on") if enabled else t("comfort_off")
        self._set_status(msg, "ok")
        self.log_panel.append(msg, "ok")

    def _on_configure_debounce(self, _e: Any = None) -> None:
        if self._geom_job:
            try:
                self.after_cancel(self._geom_job)
            except Exception:  # noqa: BLE001
                pass
        self._geom_job = self.after(600, self._persist_geometry)

    def _persist_geometry(self) -> None:
        try:
            save_window_geometry(self.winfo_width(), self.winfo_height(), topmost=self._topmost)
        except Exception:  # noqa: BLE001
            pass

    def _set_status(self, text: str, level: str = "info") -> None:
        bg, fg = status_colors(level)
        self._status.configure(text=text, fg_color=bg, text_color=fg)

    def _refresh_title(self) -> None:
        base = t("app_title")
        self.title(f"{base} [*]" if self._dirty else base)

    def _on_escape(self, _e: Any = None) -> None:
        # 关闭最上层抓取焦点的弹窗；否则清空搜索焦点
        for w in self.winfo_children():
            if isinstance(w, ctk.CTkToplevel) and w.winfo_exists():
                try:
                    w.destroy()
                    return
                except Exception:  # noqa: BLE001
                    pass

    def _mark_dirty(self) -> None:
        if not self._config_ready:
            return
        self._dirty = True
        if self._current_name:
            self._dirty_names.add(self._current_name)
        self.list_panel.set_dirty_names(self._dirty_names)
        name = self._current_name or t("dirty_form")
        self._set_status(t("dirty_status", name=name), "warn")
        self._refresh_title()

    def _clear_dirty(self) -> None:
        self._dirty = False
        self._dirty_names.clear()
        self.list_panel.set_dirty_names(set())
        self.edit_panel.clear_highlights()
        self._refresh_title()

    def _confirm_discard_if_dirty(self, action_key: str) -> bool:
        if not self._dirty:
            return True
        return bool(messagebox.askyesno(t("dirty_title"), t("dirty_body", action=t(action_key))))

    def _copy_path(self) -> None:
        self.clipboard_clear()
        self.clipboard_append(str(self._mcp_path))
        self._set_status(t("path_copied"), "ok")
        self.log_panel.append(t("log_path_copied", path=self._mcp_path), "ok")

    def _ensure_config_ready(self) -> bool:
        if self._config_ready:
            return True
        messagebox.showwarning(t("not_ready_title"), t("not_ready_body"))
        return False

    def _bootstrap(self) -> None:
        prefs = load_prefs()
        removed = prune_invalid_recent_paths()
        if removed:
            self.after(200, lambda: self._set_status(t("paths_pruned", n=len(removed)), "warn"))
        if not prefs.get("wizard_done"):
            # 旧版用户已有偏好：跳过向导，避免每次弹窗
            if prefs.get("lang") or prefs.get("theme") or prefs.get("last_mcp_path"):
                save_prefs({"wizard_done": True})
            else:
                FirstRunWizard(self, on_done=self._after_wizard)
                return
        # 恢复上次选中
        last_sel = prefs.get("last_selected_name")
        if last_sel:
            self._current_name = str(last_sel)
        self._bootstrap_load()

    def _after_wizard(self, path: Path) -> None:
        self._mcp_path = path
        self._path_label.configure(text=str(path))
        self._refresh_client_badge()
        self.apply_theme_live()
        self._bootstrap_load()

    def _bootstrap_load(self) -> None:
        path = self._mcp_path
        self._refresh_client_badge()
        if not path.exists():
            # 多路径兜底
            cands = [c for c in scan_mcp_json_candidates() if c.path.exists()]
            if cands:
                choice = messagebox.askyesno(
                    t("no_config_title"),
                    t("path_fallback_body", path=path, alt=cands[0].path),
                )
                if choice:
                    self._mcp_path = cands[0].path
                    self._path_label.configure(text=str(self._mcp_path))
                    self._refresh_client_badge()
                    add_recent_path(str(self._mcp_path))
                    self._reload_from_disk(first=True)
                    return
            create = messagebox.askyesno(t("no_config_title"), t("no_config_body", path=path))
            if not create:
                # 引导手动选择
                picked = filedialog.askopenfilename(
                    title=t("wizard_browse"),
                    filetypes=[(t("file_json"), "*.json"), (t("file_all"), "*.*")],
                )
                if picked:
                    self._mcp_path = Path(picked)
                    self._path_label.configure(text=str(self._mcp_path))
                    self._refresh_client_badge()
                    add_recent_path(str(self._mcp_path))
                    self._reload_from_disk(first=True)
                    return
                self._config_ready = False
                self._set_status(t("no_config_status"), "warn")
                self.log_panel.append(t("log_skip_create"), "warn")
                self.edit_panel.set_empty_guide()
                return
            try:
                create_initial_config(path)
                add_recent_path(str(path))
                messagebox.showinfo(t("created_title"), t("created_body", path=path))
            except ConfigError as e:
                messagebox.showerror(t("create_fail_title"), str(e))
                self._set_status(t("create_fail_status"), "err")
                return
            except Exception as e:  # noqa: BLE001
                messagebox.showerror(t("create_fail_title"), t("unexpected", e=e))
                self._set_status(t("create_fail_status"), "err")
                return
        self._reload_from_disk(first=True)

    def _reload_from_disk(self, first: bool = False) -> None:
        try:
            data = load_config(self._mcp_path)
        except ConfigError as e:
            # 损坏时提示修复
            if messagebox.askyesno(t("load_fail_title"), t("load_fail_repair", e=e)):
                ok, msg, _ = try_repair_file(self._mcp_path, write=True)
                if ok:
                    messagebox.showinfo(t("repair_ok_title"), t("repair_ok_body", msg=msg))
                    return self._reload_from_disk(first=first)
            messagebox.showerror(t("load_fail_title"), t("load_fail_body", e=e))
            self.log_panel.append(t("log_load_fail", e=e), "err")
            self._set_status(t("load_fail_status"), "err")
            self._config_ready = False
            return
        except Exception as e:  # noqa: BLE001
            messagebox.showerror(t("load_fail_title"), t("unexpected", e=e))
            self._config_ready = False
            return

        self._servers = data["servers"]
        self._config_ready = True
        self._clear_dirty()
        add_recent_path(str(self._mcp_path))

        if self._current_name and not self._find(self._current_name):
            self._current_name = None
        self.list_panel.set_servers(self._servers, select_name=self._current_name)
        if self._current_name and self._find(self._current_name):
            self._show_server(self._current_name)
            save_prefs({"last_selected_name": self._current_name})
        else:
            self._current_name = None
            self.edit_panel.set_empty_guide()

        n = len(self._servers)
        self.log_panel.append(t("log_loaded", n=n), "ok")
        if first:
            if n == 0:
                self._set_status(t("ready_empty"), "ok")
                self.log_panel.append(t("log_tip_save"))
            else:
                self._set_status(t("ready_loaded", n=n), "ok")
                self.log_panel.append(t("log_tip_restart", client=self._client_display_name()))
        else:
            self._set_status(t("reloaded", n=n), "ok")

    def _find(self, name: str) -> dict[str, Any] | None:
        for s in self._servers:
            if s["name"] == name:
                return s
        return None

    def _on_select(self, name: str | None) -> None:
        if name and name == self._current_name:
            return
        if not self._confirm_discard_if_dirty("action_switch"):
            self.list_panel.set_servers(self._servers, select_name=self._current_name)
            return
        # 丢弃时清当前脏标
        if self._current_name:
            self._dirty_names.discard(self._current_name)
        self._dirty = bool(self._dirty_names)
        self.list_panel.set_dirty_names(self._dirty_names)
        self._refresh_title()
        self._current_name = name
        self.list_panel.set_servers(self._servers, select_name=name)
        self._show_server(name)
        if name:
            save_prefs({"last_selected_name": name})
            self._set_status(t("editing", name=name), "info")

    def _show_server(self, name: str | None) -> None:
        if not name:
            self.edit_panel.set_empty_guide()
            return
        self.edit_panel.set_hint_mode("default")
        self.edit_panel.load_server(self._find(name))

    def _on_add(self) -> None:
        if not self._ensure_config_ready():
            return
        if not self._confirm_discard_if_dirty("action_new"):
            return
        base = "new-mcp"
        name = base
        i = 1
        existing = {s["name"] for s in self._servers}
        while name in existing:
            i += 1
            name = f"{base}-{i}"
        server = {
            "name": name, "command": "", "args": [], "env": {},
            "description": "", "disabled": False,
        }
        self._servers.append(server)
        self._current_name = name
        self.list_panel.set_servers(self._servers, select_name=name)
        self._dirty_names.add(name)
        self.list_panel.set_dirty_names(self._dirty_names)
        self.edit_panel.set_hint_mode("draft")
        self.edit_panel.load_server(server)
        self._mark_dirty()
        self.log_panel.append(t("log_draft", name=name), "warn")
        self._set_status(t("status_draft", name=name), "warn")

    def _ask_backup_note(self) -> str:
        note = simpledialog.askstring(
            t("backup_note_title"),
            t("backup_note_prompt"),
            parent=self,
        )
        return (note or "").strip()

    def _write_servers(
        self,
        servers: list[dict[str, Any]],
        backup_note: str = "",
        ask_note: bool = False,
    ) -> Path | None:
        """统一写入：校验高亮 + 当前客户端进程锁 + 可选延迟写入。"""
        doc = build_mcp_document(servers)
        vr = validate_document_detailed(doc)
        if not vr.ok:
            paths = [i.path for i in vr.issues]
            self.edit_panel.highlight_fields(paths)
            raise ConfigError(vr.summary)

        if ask_note and not backup_note:
            backup_note = self._ask_backup_note()

        cid, cname = self._client_id_and_name()
        if cid not in ("custom", "unknown") and is_client_running(cid):
            choice = messagebox.askyesnocancel(
                t("cursor_lock_title", client=cname),
                t("cursor_lock_body", client=cname),
            )
            if choice is None:
                raise ConfigError(t("save_cancel_lock"))
            if choice is False:
                self._pending_save = deepcopy(servers)
                self._pending_note = backup_note
                if self._pending_cancel:
                    self._pending_cancel.set()
                self._pending_cancel = threading.Event()
                ev = self._pending_cancel

                def _do() -> None:
                    try:
                        backup = save_config(
                            self._pending_save or [],
                            self._mcp_path,
                            backup_note=getattr(self, "_pending_note", "") or "",
                        )
                    except Exception as e:  # noqa: BLE001
                        self.after(0, lambda: messagebox.showerror(t("save_fail_title"), str(e)))
                        return

                    def _ok() -> None:
                        self._pending_save = None
                        self._servers = deepcopy(servers)
                        self._clear_dirty()
                        self.list_panel.set_servers(self._servers, select_name=self._current_name)
                        tip = t("deferred_save_ok", client=cname)
                        if backup:
                            tip += "\n" + t("backup_full", path=backup)
                        messagebox.showinfo(t("save_ok_title"), tip)
                        self._set_status(t("deferred_save_ok", client=cname), "ok")
                        self.log_panel.append(tip, "ok")

                    self.after(0, _ok)

                wait_client_exit(
                    cid,
                    lambda: self.after(0, _do) if not ev.is_set() else None,
                    cancel_event=ev,
                )
                self._set_status(t("deferred_save_wait", client=cname), "warn")
                self.log_panel.append(t("deferred_save_wait", client=cname), "warn")
                return None

        return save_config(servers, self._mcp_path, backup_note=backup_note)

    def _on_delete(self) -> None:
        if not self._ensure_config_ready():
            return
        name = self.list_panel.get_selected_name()
        if not name:
            messagebox.showwarning(t("del_none_title"), t("del_none_body"))
            return
        if not messagebox.askyesno(t("del_confirm_title"), t("del_confirm_body", name=name)):
            return
        self._servers = [s for s in self._servers if s["name"] != name]
        try:
            backup = self._write_servers(self._servers)
        except ConfigError as e:
            messagebox.showerror(t("del_fail_title"), t("del_fail_body", e=e))
            self._reload_from_disk()
            return
        if backup is None and self._pending_save is not None:
            return
        self._current_name = None
        self._clear_dirty()
        self.edit_panel.set_empty_guide()
        self.list_panel.set_servers(self._servers)
        tip = t("del_ok_body", name=name)
        if backup:
            tip += "\n" + t("backup_file", name=backup.name)
        tip += "\n\n" + t("restart_hint", client=self._client_display_name())
        messagebox.showinfo(t("del_ok_title"), tip)
        self._set_status(t("del_ok_status", name=name), "ok")

    def _on_save(self) -> None:
        if not self._ensure_config_ready():
            return
        collected = self.edit_panel.collect()
        new_name = collected.get("name") or ""
        if not new_name:
            messagebox.showwarning(t("save_noname_title"), t("save_noname_body"))
            self.edit_panel.highlight_fields(["name"])
            return
        if not collected.get("command") and not collected.get("url"):
            if not messagebox.askyesno(
                t("save_nocmd_title"),
                t("save_nocmd_body", client=self._client_display_name()),
            ):
                return

        old_name = self._current_name
        for s in self._servers:
            if s["name"] == new_name and s["name"] != old_name:
                messagebox.showerror(t("save_conflict_title"), t("save_conflict_body", name=new_name))
                return

        if old_name and old_name != new_name:
            self._servers = [s for s in self._servers if s["name"] != old_name]
            self._servers.append(collected)
        elif old_name:
            for i, s in enumerate(self._servers):
                if s["name"] == old_name:
                    self._servers[i] = collected
                    break
            else:
                self._servers.append(collected)
        else:
            self._servers.append(collected)

        try:
            backup = self._write_servers(self._servers, ask_note=True)
        except ConfigError as e:
            messagebox.showerror(t("save_fail_title"), t("save_fail_body", e=e))
            self.log_panel.append(t("save_fail_status") + f" {e}", "err")
            self._set_status(t("save_fail_status"), "err")
            return
        except Exception as e:  # noqa: BLE001
            messagebox.showerror(t("save_fail_title"), t("unexpected", e=e))
            return

        if backup is None and self._pending_save is not None:
            return

        self._current_name = new_name
        save_prefs({"last_selected_name": new_name})
        self._clear_dirty()
        self.list_panel.set_servers(self._servers, select_name=new_name)
        self.edit_panel.set_hint_mode("default")
        self.edit_panel.load_server(collected)

        lines = [t("save_ok_line", name=new_name)]
        if backup:
            lines.append(t("save_backup_line", name=backup.name))
            self.log_panel.append(t("log_backup", path=backup), "ok")
        else:
            lines.append(t("save_first_write"))
        lines.append(t("save_restart_line", client=self._client_display_name()))
        tip = "\n".join(lines)
        # 启停联动：若 disabled 变化，强调重启
        if collected.get("disabled"):
            tip += "\n" + t("toggle_restart_hint", client=self._client_display_name())
        self.log_panel.append(t("save_ok_line", name=new_name), "ok")
        cname = self._client_display_name()
        if messagebox.askyesno(t("save_ok_title"), tip + "\n\n" + t("ask_restart_cursor", client=cname)):
            self._on_restart_cursor()
        self._set_status(t("save_ok_status", name=new_name, client=cname), "ok")

    def _on_test(self) -> None:
        if not self._ensure_config_ready():
            return
        if self._testing:
            messagebox.showinfo(t("test_busy_title"), t("test_busy_body"))
            return
        server = self.edit_panel.collect()
        if not server.get("name") and not self._current_name:
            messagebox.showwarning(t("test_none_title"), t("test_none_body"))
            return
        if not server.get("command"):
            messagebox.showwarning(t("test_nocmd_title"), t("test_nocmd_body"))
            return
        if self._dirty:
            messagebox.showinfo(
                t("test_dirty_title"),
                t("test_dirty_body", client=self._client_display_name()),
            )

        self._testing = True
        label = server.get("name") or self._current_name or t("unnamed")
        self._btn_test.configure(state="disabled", text=t("btn_testing"))
        self._set_status(t("test_running", name=label), "info")
        self.log_panel.append(t("log_test_start", name=label))

        def worker() -> None:
            result = test_mcp_server(
                server,
                mcp_path=self._mcp_path,
                log=lambda m: self.after(0, lambda msg=m: self.log_panel.append(msg)),
            )

            def done() -> None:
                self._testing = False
                self._btn_test.configure(state="normal", text=t("btn_test"))
                status_txt = _test_status_text(result.status)
                advice = result.advice or t("test_advice_default")
                ok = result.status == "ok"
                for step in result.steps:
                    mark = "✓" if step.ok else "×"
                    self.log_panel.append(f"{mark} [{step.key}] {step.detail}", "ok" if step.ok else "err")
                self.log_panel.append(
                    t("log_test_result", status=status_txt, detail=result.detail),
                    "ok" if ok else "err",
                )
                self.log_panel.append(t("log_test_advice", advice=advice))
                self._set_status(t("test_done_status", status=status_txt, advice=advice), "ok" if ok else "warn")
                # 一键复制测试日志
                body = t("test_result_body", detail=result.detail, advice=advice)
                if result.steps:
                    body += "\n\n" + "\n".join(
                        f"{'OK' if s.ok else 'FAIL'} · {s.key}: {s.detail}" for s in result.steps
                    )
                if messagebox.askyesno(
                    t("test_result_title", status=status_txt),
                    body + "\n\n" + t("test_copy_ask"),
                ):
                    self.clipboard_clear()
                    self.clipboard_append(result.log_text or body)
                    self._set_status(t("test_copied"), "ok")

            self.after(0, done)

        threading.Thread(target=worker, daemon=True).start()

    def _on_export(self) -> None:
        if not self._ensure_config_ready():
            return
        if not self._servers:
            messagebox.showwarning(t("export_empty_title"), t("export_empty_body"))
            return
        if self._dirty and not messagebox.askyesno(t("export_dirty_title"), t("export_dirty_body")):
            return
        # 是=仅启用；否=全部；取消=放弃
        choice = messagebox.askyesnocancel(t("export_scope_title"), t("export_scope_body"))
        if choice is None:
            return
        servers = (
            [s for s in self._servers if not s.get("disabled")]
            if choice
            else list(self._servers)
        )
        if not servers:
            messagebox.showwarning(t("export_empty_title"), t("export_enabled_empty"))
            return
        path = filedialog.asksaveasfilename(
            title=t("export_dialog"),
            defaultextension=".json",
            filetypes=[(t("file_json"), "*.json"), (t("file_all"), "*.*")],
            initialfile="mcp-backup.json",
        )
        if not path:
            return
        try:
            export_servers(servers, Path(path))
        except ConfigError as e:
            messagebox.showerror(t("export_fail_title"), str(e))
            return
        self.log_panel.append(t("log_exported", path=path), "ok")
        messagebox.showinfo(t("export_ok_title"), t("export_ok_body", path=path))
        self._set_status(t("export_ok_status"), "ok")

    def _on_import(self) -> None:
        if not self._ensure_config_ready():
            return
        if not self._confirm_discard_if_dirty("action_import"):
            return
        path = filedialog.askopenfilename(
            title=t("import_dialog"),
            filetypes=[(t("file_json"), "*.json"), (t("file_all"), "*.*")],
        )
        if not path:
            return
        if not messagebox.askyesno(t("import_confirm_title"), t("import_confirm_body")):
            return
        try:
            # 导入前若客户端占用则走统一写入
            text = Path(path).read_text(encoding="utf-8")
            data = json.loads(text)
            incoming = data.get("mcpServers")
            if not isinstance(incoming, dict):
                raise ConfigError(t("cfg_import_servers"))
            merged_map = {s["name"]: deepcopy(s) for s in self._servers if s.get("name")}
            from core.config_io import normalize_server_entry

            for name, raw in incoming.items():
                merged_map[str(name)] = normalize_server_entry(str(name), raw)
            merged = sorted(merged_map.values(), key=lambda s: s["name"].lower())
            backup = self._write_servers(merged)
            if backup is None and self._pending_save is not None:
                self._servers = merged
                return
            self._servers = merged
        except ConfigError as e:
            messagebox.showerror(t("import_fail_title"), t("import_fail_body", e=e))
            return
        except Exception as e:  # noqa: BLE001
            # 回退旧 import_merge
            try:
                merged, backup = import_merge(self._servers, Path(path), self._mcp_path)
                self._servers = merged
            except ConfigError as e2:
                messagebox.showerror(t("import_fail_title"), t("import_fail_body", e=e2))
                return
            messagebox.showerror(t("import_fail_title"), str(e))
            return

        self._current_name = None
        self._clear_dirty()
        self.edit_panel.set_empty_guide()
        self.list_panel.set_servers(self._servers)
        tip = t("import_ok_body", n=len(self._servers))
        if backup:
            tip += "\n" + t("backup_full", path=backup)
        tip += "\n\n" + t("import_restart", client=self._client_display_name())
        messagebox.showinfo(t("import_ok_title"), tip)
        self._set_status(t("import_ok_status", n=len(self._servers)), "ok")

    def _tpl_title(self, tpl: dict[str, Any]) -> str:
        if get_language() == LANG_EN:
            return str(tpl.get("title_en") or tpl.get("title") or tpl.get("id"))
        return str(tpl.get("title") or tpl.get("id"))

    def _tpl_desc(self, tpl: dict[str, Any]) -> str:
        if get_language() == LANG_EN:
            scen = str(tpl.get("scenario_en") or "")
            desc = str(tpl.get("description_en") or tpl.get("description") or "")
        else:
            scen = str(tpl.get("scenario_zh") or "")
            desc = str(tpl.get("description") or "")
        return f"{scen}\n{desc}".strip()

    def _on_templates(self) -> None:
        if not self._ensure_config_ready():
            return
        if not self._confirm_discard_if_dirty("action_templates"):
            return
        tpl_path = _resource_path("template/templates.json")
        try:
            data = json.loads(tpl_path.read_text(encoding="utf-8"))
            templates = list(data.get("templates") or [])
        except Exception as e:  # noqa: BLE001
            messagebox.showerror(t("tpl_fail_title"), t("tpl_fail_body", e=e))
            return

        # 合并用户自定义模板
        user_dir = templates_dir()
        for uf in user_dir.glob("*.json"):
            try:
                ud = json.loads(uf.read_text(encoding="utf-8"))
                if isinstance(ud, dict) and ud.get("server"):
                    templates.append(ud)
                elif isinstance(ud, dict) and isinstance(ud.get("templates"), list):
                    templates.extend(ud["templates"])
            except Exception:  # noqa: BLE001
                continue

        win = ctk.CTkToplevel(self)
        win.title(t("tpl_win_title"))
        win.geometry("580x520")
        win.configure(fg_color=P.CANVAS)
        win.transient(self)
        win.grab_set()

        ctk.CTkLabel(win, text=t("tpl_win_hint"), font=font(13, "bold"), text_color=P.INK).pack(
            padx=14, pady=12, anchor="w"
        )
        preview = ctk.CTkTextbox(win, height=120, font=font(12))
        preview.pack(fill="x", padx=12, pady=(0, 8))
        preview.insert("1.0", t("tpl_preview_ph"))
        preview.configure(state="disabled")

        box = ctk.CTkScrollableFrame(win, fg_color="transparent")
        box.pack(fill="both", expand=True, padx=12, pady=4)

        bar = ctk.CTkFrame(win, fg_color="transparent")
        bar.pack(fill="x", padx=12, pady=10)
        save_as = ctk.CTkButton(bar, text=t("tpl_save_custom"), width=140, command=self._save_custom_template)
        save_as.pack(side="left")
        style_secondary_button(save_as)

        for tpl in templates:
            frame = ctk.CTkFrame(
                box, fg_color=P.SURFACE_1, corner_radius=8, border_width=1, border_color=P.HAIRLINE
            )
            frame.pack(fill="x", pady=6)
            danger = bool(tpl.get("danger"))
            title = self._tpl_title(tpl)
            if danger:
                title = f"⚠ {title}"
            ctk.CTkLabel(frame, text=title, font=font(13, "bold"), text_color=P.INK).pack(
                anchor="w", padx=12, pady=(10, 2)
            )
            ctk.CTkLabel(
                frame, text=self._tpl_desc(tpl), wraplength=500, justify="left",
                text_color=P.INK_MUTED, font=font_caption(),
            ).pack(anchor="w", padx=12, pady=2)

            def show_preview(t_item=tpl) -> None:
                doc = {"mcpServers": {}}
                srv = deepcopy(t_item.get("server") or {})
                name = srv.pop("name", "template") if isinstance(srv, dict) else "template"
                if isinstance(srv, dict):
                    # server 含 name 字段时需拆开
                    body = {k: v for k, v in (t_item.get("server") or {}).items() if k != "name"}
                    nm = (t_item.get("server") or {}).get("name") or name
                    doc["mcpServers"][nm] = body
                preview.configure(state="normal")
                preview.delete("1.0", "end")
                preview.insert("1.0", json.dumps(doc, ensure_ascii=False, indent=2))
                preview.configure(state="disabled")

            def add_one(t_item=tpl, danger_flag=danger) -> None:
                if danger_flag and not messagebox.askyesno(t("tpl_danger_title"), t("tpl_danger_body")):
                    return
                show_preview(t_item)
                if not messagebox.askyesno(t("tpl_preview_confirm_title"), t("tpl_preview_confirm_body")):
                    return
                server = deepcopy(t_item.get("server") or {})
                name = server.get("name") or "template-mcp"
                existing = {s["name"] for s in self._servers}
                base = name
                i = 1
                while name in existing:
                    i += 1
                    name = f"{base}-{i}"
                server["name"] = name
                self._servers.append(server)
                try:
                    backup = self._write_servers(self._servers)
                except ConfigError as e:
                    messagebox.showerror(t("tpl_add_fail"), t("tpl_add_fail_body", e=e))
                    self._reload_from_disk()
                    return
                if backup is None and self._pending_save is not None:
                    win.destroy()
                    return
                self._current_name = name
                self._clear_dirty()
                self.list_panel.set_servers(self._servers, select_name=name)
                self.edit_panel.set_hint_mode("template")
                self.edit_panel.load_server(server)
                msg = t("tpl_ok_body", title=self._tpl_title(t_item), name=name)
                if backup:
                    msg += "\n" + t("backup_file", name=backup.name)
                msg += "\n\n" + t("tpl_ok_extra", client=self._client_display_name())
                messagebox.showinfo(t("tpl_ok_title"), msg)
                self._set_status(t("tpl_ok_status", name=name), "ok")
                win.destroy()

            row_btns = ctk.CTkFrame(frame, fg_color="transparent")
            row_btns.pack(fill="x", padx=12, pady=10)
            prev_btn = ctk.CTkButton(row_btns, text=t("tpl_preview"), width=88, height=30, command=show_preview)
            prev_btn.pack(side="left")
            style_secondary_button(prev_btn)
            add_btn = ctk.CTkButton(row_btns, text=t("tpl_add"), width=100, height=30, command=add_one)
            add_btn.pack(side="right")
            style_primary_button(add_btn)

    def _save_custom_template(self) -> None:
        if not self._current_name:
            messagebox.showwarning(t("tpl_save_none_title"), t("tpl_save_none_body"))
            return
        server = self.edit_panel.collect()
        name = server.get("name") or "custom"
        tpl = {
            "id": f"user_{name}",
            "title": name,
            "title_en": name,
            "scenario_zh": "用户自定义",
            "scenario_en": "Custom",
            "description": server.get("description") or name,
            "description_en": server.get("description") or name,
            "server": server,
        }
        path = templates_dir() / f"{name}.json"
        try:
            path.write_text(json.dumps(tpl, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except OSError as e:
            messagebox.showerror(t("tpl_fail_title"), str(e))
            return
        messagebox.showinfo(t("tpl_custom_ok_title"), t("tpl_custom_ok_body", path=path))

    def _on_rollback(self) -> None:
        RollbackDialog(self, target=self._mcp_path, on_restored=lambda: self._reload_from_disk())

    def _on_repair(self) -> None:
        if not self._mcp_path.exists():
            messagebox.showwarning(t("repair_none_title"), t("repair_none_body"))
            return
        if not messagebox.askyesno(t("repair_title"), t("repair_body", path=self._mcp_path)):
            return
        ok, msg, _ = try_repair_file(self._mcp_path, write=True)
        if ok:
            messagebox.showinfo(t("repair_ok_title"), t("repair_ok_body", msg=msg))
            self._reload_from_disk()
        else:
            messagebox.showerror(t("repair_fail_title"), msg)

    def _client_id_and_name(self) -> tuple[str, str]:
        lang = "en" if get_language() == LANG_EN else "zh"
        return current_client_label(self._mcp_path, lang=lang)

    def _client_display_name(self) -> str:
        return self._client_id_and_name()[1]

    def _refresh_client_badge(self) -> None:
        """顶栏标明当前在管哪个客户端，并同步重启按钮文案。"""
        cid, name = self._client_id_and_name()
        try:
            self._client_badge.configure(text=name, text_color=P.PRIMARY)
            self._brand_sub.configure(text=t("brand_sub_client", client=name))
            self._btn_restart_cursor.configure(text=t("btn_restart_cursor", client=name))
            self._managing.configure(text=t("managing"))
            self.edit_panel.set_client_label(name)
        except Exception:  # noqa: BLE001
            pass

    def _on_switch_path(self) -> None:
        if not self._confirm_discard_if_dirty("action_switch_path"):
            return

        def _use(p: Path) -> None:
            self._mcp_path = p
            self._path_label.configure(text=str(p))
            self._refresh_client_badge()
            add_recent_path(str(p))
            save_prefs({"last_mcp_path": str(p)})
            self._reload_from_disk()
            _cid, name = current_client_label(p, lang="en" if get_language() == LANG_EN else "zh")
            self._set_status(t("client_switched", client=name, path=p), "ok")
            self.log_panel.append(t("client_switched", client=name, path=p), "ok")

        SwitchPathDialog(self, on_select=_use)

    def _batch_set(self, disabled: bool) -> None:
        if not self._ensure_config_ready():
            return
        names = self.list_panel.get_checked_names()
        if not names:
            messagebox.showwarning(t("batch_none_title"), t("batch_none_body"))
            return
        for s in self._servers:
            if s["name"] in names:
                s["disabled"] = disabled
        try:
            backup = self._write_servers(self._servers)
        except ConfigError as e:
            messagebox.showerror(t("save_fail_title"), str(e))
            return
        if backup is None and self._pending_save is not None:
            return
        self._clear_dirty()
        self.list_panel.clear_checked()
        self.list_panel.set_servers(self._servers, select_name=self._current_name)
        tip = t("batch_ok", n=len(names))
        tip += "\n" + t("toggle_restart_hint", client=self._client_display_name())
        if messagebox.askyesno(
            t("save_ok_title"), tip + "\n\n" + t("ask_restart_cursor", client=self._client_display_name())
        ):
            self._on_restart_cursor()

    def _batch_delete(self) -> None:
        if not self._ensure_config_ready():
            return
        names = self.list_panel.get_checked_names()
        if not names:
            messagebox.showwarning(t("batch_none_title"), t("batch_none_body"))
            return
        body = t("batch_del_body", n=len(names))
        if len(names) >= BATCH_DELETE_CONFIRM_MIN:
            body = t("batch_del_body_strict", n=len(names))
        if not messagebox.askyesno(t("batch_del_title"), body):
            return
        self._servers = [s for s in self._servers if s["name"] not in names]
        try:
            backup = self._write_servers(self._servers)
        except ConfigError as e:
            messagebox.showerror(t("del_fail_title"), str(e))
            self._reload_from_disk()
            return
        if backup is None and self._pending_save is not None:
            return
        if self._current_name in names:
            self._current_name = None
            self.edit_panel.set_empty_guide()
        self._clear_dirty()
        self.list_panel.clear_checked()
        self.list_panel.set_servers(self._servers, select_name=self._current_name)
        messagebox.showinfo(t("del_ok_title"), t("batch_ok", n=len(names)))

    def _set_all(self, disabled: bool) -> None:
        if not self._ensure_config_ready():
            return
        if not self._servers:
            return
        if not messagebox.askyesno(
            t("btn_all_disable") if disabled else t("btn_all_enable"),
            t("all_toggle_confirm", n=len(self._servers), state=t("list_disabled") if disabled else t("list_enabled")),
        ):
            return
        for s in self._servers:
            s["disabled"] = disabled
        try:
            backup = self._write_servers(self._servers)
        except ConfigError as e:
            messagebox.showerror(t("save_fail_title"), str(e))
            return
        if backup is None and self._pending_save is not None:
            return
        self._clear_dirty()
        self.list_panel.set_servers(self._servers, select_name=self._current_name)
        self._set_status(t("batch_ok", n=len(self._servers)), "ok")

    def _batch_test(self) -> None:
        if not self._ensure_config_ready():
            return
        names = self.list_panel.get_checked_names()
        if not names:
            messagebox.showwarning(t("batch_none_title"), t("batch_none_body"))
            return
        if self._testing:
            messagebox.showinfo(t("test_busy_title"), t("test_busy_body"))
            return
        self._testing = True
        self._btn_batch_test.configure(state="disabled")
        servers = [deepcopy(s) for s in self._servers if s["name"] in names]

        def worker() -> None:
            lines: list[str] = []
            for s in servers:
                r = test_mcp_server(s, mcp_path=self._mcp_path)
                lines.append(f"{s['name']}: {_test_status_text(r.status)} — {r.detail}")

            def done() -> None:
                self._testing = False
                self._btn_batch_test.configure(state="normal", text=t("btn_batch_test"))
                text = "\n".join(lines)
                self.log_panel.append(text, "info")
                if messagebox.askyesno(t("test_result_title", status="batch"), text + "\n\n" + t("test_copy_ask")):
                    self.clipboard_clear()
                    self.clipboard_append(text)
                desk = Path.home() / "Desktop" / "mcp-batch-test.txt"
                try:
                    desk.write_text(text + "\n", encoding="utf-8")
                    self.log_panel.append(t("test_saved_desktop", path=desk), "ok")
                except OSError:
                    pass

            self.after(0, done)

        threading.Thread(target=worker, daemon=True).start()

    def _open_logs(self) -> None:
        import os
        import subprocess

        path = logs_dir()
        path.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(str(path))  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001
            subprocess.Popen(["explorer", str(path)])

    def _copy_server_json(self) -> None:
        server = self.edit_panel.collect() if self._current_name else None
        if not server or not server.get("name"):
            messagebox.showwarning(t("copy_json_none_title"), t("copy_json_none_body"))
            return
        name = server["name"]
        body = {k: v for k, v in server.items() if k != "name" and v not in ("", None, [], {})}
        if server.get("disabled"):
            body["disabled"] = True
        frag = json.dumps({"mcpServers": {name: body}}, ensure_ascii=False, indent=2)
        self.clipboard_clear()
        self.clipboard_append(frag)
        self._set_status(t("copy_json_ok"), "ok")
        self.log_panel.append(t("copy_json_ok"), "ok")

    def _on_restart_cursor(self) -> None:
        cid, cname = self._client_id_and_name()
        if cid in ("custom", "unknown"):
            messagebox.showinfo(t("restart_cursor_title", client=cname), t("restart_manual_only"))
            return
        if not messagebox.askyesno(
            t("restart_cursor_title", client=cname),
            t("restart_cursor_body", client=cname),
        ):
            return
        ok, msg = restart_for_config_path(self._mcp_path)
        if ok:
            self._set_status(t("restart_cursor_ok", client=cname), "ok")
            self.log_panel.append(t("restart_cursor_ok", client=cname) + f" ({msg})", "ok")
        else:
            messagebox.showwarning(t("restart_cursor_fail_title"), msg)
            self._set_status(t("restart_cursor_fail", client=cname), "warn")

    def _on_close(self) -> None:
        if self._dirty:
            # 是=保存并关闭；否=放弃；取消=留下
            n = max(1, len(self._dirty_names))
            choice = messagebox.askyesnocancel(
                t("quit_title"),
                t("quit_body_count", n=n),
            )
            if choice is None:
                return
            if choice:
                try:
                    # 先把当前表单合并再存
                    if self._current_name:
                        collected = self.edit_panel.collect()
                        for i, s in enumerate(self._servers):
                            if s["name"] == self._current_name or s["name"] == collected.get("name"):
                                self._servers[i] = collected
                                break
                    self._write_servers(self._servers, ask_note=False)
                    self._clear_dirty()
                except Exception as e:  # noqa: BLE001
                    messagebox.showerror(t("save_fail_title"), str(e))
                    return
        self._persist_geometry()
        if self._current_name:
            save_prefs({"last_selected_name": self._current_name})
        if self._pending_cancel:
            self._pending_cancel.set()
        self.destroy()
