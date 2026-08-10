# -*- coding: utf-8 -*-
"""中间表单：可视化编辑 MCP 条目 + 字段说明。"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any, Callable

import customtkinter as ctk

from ui.theme import (
    P,
    bind_field_focus,
    font,
    font_caption,
    font_title,
    style_field,
    style_label,
    style_secondary_button,
)
from utils.i18n import t


class EditPanel(ctk.CTkFrame):
    def __init__(
        self,
        master: Any,
        on_changed: Callable[[], None] | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(master, **kwargs)
        self._on_changed = on_changed
        self._env_rows: list[tuple[ctk.CTkEntry, ctk.CTkEntry, ctk.CTkButton]] = []
        self._loading = False
        self._hint_mode = "default"
        self._client_label = "IDE"

        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=14, pady=(14, 2))
        self._title = ctk.CTkLabel(head, text="", font=font_title(), text_color=P.INK, fg_color="transparent")
        self._title.pack(side="left")

        self._hint = ctk.CTkLabel(
            self, text="", text_color=P.INK_SUBTLE, font=font_caption(), anchor="w", fg_color="transparent"
        )
        self._hint.pack(fill="x", padx=14, pady=(0, 6))

        # ScrollableFrame 的 transparent 在部分主题会落到黑底，显式跟面板同色
        form = ctk.CTkScrollableFrame(self, fg_color=P.SURFACE_1)
        form.pack(fill="both", expand=True, padx=10, pady=(0, 12))
        self._form = form

        self._lbl_name = ctk.CTkLabel(form, text="", text_color=P.INK, font=font(13), fg_color="transparent")
        self._lbl_name.pack(anchor="w", padx=8, pady=(8, 2))
        self._tip_name = ctk.CTkLabel(
            form, text="", text_color=P.INK_TERTIARY, font=font_caption(), fg_color="transparent"
        )
        self._tip_name.pack(anchor="w", padx=8)
        self._name = ctk.CTkEntry(form, height=34)
        self._name.pack(fill="x", padx=8, pady=2)
        self._name.bind("<KeyRelease>", self._fire_changed)

        self._lbl_command = ctk.CTkLabel(form, text="", text_color=P.INK, font=font(13), fg_color="transparent")
        self._lbl_command.pack(anchor="w", padx=8, pady=(10, 2))
        self._tip_command = ctk.CTkLabel(
            form, text="", text_color=P.INK_TERTIARY, font=font_caption(), fg_color="transparent"
        )
        self._tip_command.pack(anchor="w", padx=8)
        self._command = ctk.CTkEntry(form, height=34)
        self._command.pack(fill="x", padx=8, pady=2)
        self._command.bind("<KeyRelease>", self._fire_changed)
        self._command.bind("<FocusOut>", self._check_command, add="+")
        self._cmd_warn = ctk.CTkLabel(
            form, text="", text_color=P.DANGER, font=font_caption(), fg_color="transparent"
        )
        self._cmd_warn.pack(anchor="w", padx=8)

        self._lbl_args = ctk.CTkLabel(form, text="", text_color=P.INK, font=font(13), fg_color="transparent")
        self._lbl_args.pack(anchor="w", padx=8, pady=(10, 2))
        self._lbl_args_hint = ctk.CTkLabel(
            form, text="", text_color=P.INK_SUBTLE, font=font_caption(), fg_color="transparent"
        )
        self._lbl_args_hint.pack(anchor="w", padx=8)
        self._tip_args = ctk.CTkLabel(
            form, text="", text_color=P.INK_TERTIARY, font=font_caption(), fg_color="transparent"
        )
        self._tip_args.pack(anchor="w", padx=8)
        self._args = ctk.CTkTextbox(form, height=90)
        self._args.pack(fill="x", padx=8, pady=2)
        self._args.bind("<KeyRelease>", self._fire_changed)

        self._lbl_transport = ctk.CTkLabel(form, text="", text_color=P.INK, font=font(13), fg_color="transparent")
        self._lbl_transport.pack(anchor="w", padx=8, pady=(10, 2))
        self._tip_transport = ctk.CTkLabel(
            form, text="", text_color=P.INK_TERTIARY, font=font_caption(), fg_color="transparent"
        )
        self._tip_transport.pack(anchor="w", padx=8)
        self._transport = ctk.CTkEntry(form, height=34)
        self._transport.pack(fill="x", padx=8, pady=2)
        self._transport.bind("<KeyRelease>", self._fire_changed)

        self._lbl_desc = ctk.CTkLabel(form, text="", text_color=P.INK, font=font(13), fg_color="transparent")
        self._lbl_desc.pack(anchor="w", padx=8, pady=(10, 2))
        self._desc = ctk.CTkTextbox(form, height=50)
        self._desc.pack(fill="x", padx=8, pady=2)
        self._desc.bind("<KeyRelease>", self._fire_changed)

        self._enabled_var = ctk.BooleanVar(value=True)
        self._enabled_sw = ctk.CTkSwitch(
            form, text="", variable=self._enabled_var, command=self._fire_changed
        )
        self._enabled_sw.pack(anchor="w", padx=8, pady=10)

        env_head = ctk.CTkFrame(form, fg_color="transparent")
        env_head.pack(fill="x", padx=8, pady=(8, 2))
        self._lbl_env = ctk.CTkLabel(env_head, text="", text_color=P.INK, font=font(13), fg_color="transparent")
        self._lbl_env.pack(side="left")
        self._btn_add_env = ctk.CTkButton(
            env_head, text="", width=90, height=28, command=self._add_env_row_clicked
        )
        self._btn_add_env.pack(side="right")
        style_secondary_button(self._btn_add_env)
        self._lbl_env_hint = ctk.CTkLabel(
            form, text="", text_color=P.INK_SUBTLE, font=font_caption(), fg_color="transparent"
        )
        self._lbl_env_hint.pack(anchor="w", padx=8)
        self._tip_env = ctk.CTkLabel(
            form, text="", text_color=P.INK_TERTIARY, font=font_caption(), fg_color="transparent"
        )
        self._tip_env.pack(anchor="w", padx=8)

        self._env_box = ctk.CTkFrame(form, fg_color="transparent")
        self._env_box.pack(fill="x", padx=4, pady=4)

        self._field_map = {
            "name": self._name,
            "command": self._command,
            "args": self._args,
            "env": self._env_box,
            "transport": self._transport,
        }
        self._labels = (
            self._title, self._hint, self._lbl_name, self._tip_name,
            self._lbl_command, self._tip_command, self._cmd_warn,
            self._lbl_args, self._lbl_args_hint, self._tip_args,
            self._lbl_transport, self._tip_transport, self._lbl_desc,
            self._lbl_env, self._lbl_env_hint, self._tip_env,
        )
        self._inputs = (self._name, self._command, self._transport, self._args, self._desc)
        for w in self._inputs:
            style_field(w)
            bind_field_focus(w)

        self.apply_language()
        self.clear()

    def set_client_label(self, name: str) -> None:
        """随当前管理的客户端刷新「启用」开关文案。"""
        self._client_label = name or "IDE"
        try:
            self._enabled_sw.configure(text=t("field_enabled", client=self._client_label))
        except Exception:  # noqa: BLE001
            pass

    def apply_language(self) -> None:
        self._title.configure(text=t("edit_title"), text_color=P.INK)
        self._refresh_hint()
        self._lbl_name.configure(text=t("field_name"), text_color=P.INK)
        self._tip_name.configure(text=t("tip_name"))
        self._name.configure(placeholder_text=t("ph_name"))
        self._lbl_command.configure(text=t("field_command"), text_color=P.INK)
        self._tip_command.configure(text=t("tip_command"))
        self._command.configure(placeholder_text=t("ph_command"))
        self._lbl_args.configure(text=t("field_args"), text_color=P.INK)
        self._lbl_args_hint.configure(text=t("field_args_hint"))
        self._tip_args.configure(text=t("tip_args"))
        self._lbl_transport.configure(text=t("field_transport"), text_color=P.INK)
        self._tip_transport.configure(text=t("tip_transport"))
        self._transport.configure(placeholder_text=t("ph_transport"))
        self._lbl_desc.configure(text=t("field_desc"), text_color=P.INK)
        self._enabled_sw.configure(text=t("field_enabled", client=self._client_label))
        self._lbl_env.configure(text=t("field_env"), text_color=P.INK)
        self._btn_add_env.configure(text=t("btn_add_env"))
        self._lbl_env_hint.configure(text=t("field_env_hint"))
        self._tip_env.configure(text=t("tip_env"))
        for k, v, btn in self._env_rows:
            k.configure(placeholder_text=t("ph_env_key"))
            v.configure(placeholder_text=t("ph_env_value"))
            btn.configure(text=t("btn_remove_env"))

    def apply_theme(self) -> None:
        self.configure(fg_color=P.SURFACE_1, border_color=P.HAIRLINE)
        try:
            self._form.configure(fg_color=P.SURFACE_1)
        except Exception:  # noqa: BLE001
            pass
        for lab in self._labels:
            style_label(lab)
        self.apply_language()
        style_secondary_button(self._btn_add_env)
        for w in self._inputs:
            style_field(w)
        for k, v, btn in self._env_rows:
            style_field(k)
            style_field(v)
            style_secondary_button(btn)

    def highlight_fields(self, paths: list[str]) -> None:
        """根据校验路径高亮错误字段（如 mcpServers.x.command → command）。"""
        self.clear_highlights()
        keys: set[str] = set()
        for p in paths:
            parts = p.split(".")
            if len(parts) >= 3:
                keys.add(parts[2].split("[")[0])
            elif len(parts) == 1 and parts[0] in self._field_map:
                keys.add(parts[0])
        for key in keys:
            w = self._field_map.get(key)
            if w is None:
                continue
            try:
                w.configure(border_width=2, border_color=P.DANGER)
            except Exception:  # noqa: BLE001
                pass

    def clear_highlights(self) -> None:
        # 恢复默认可见边框，禁止 border_width=0（会让输入框「隐形」）
        for w in self._inputs:
            style_field(w)

    def _refresh_hint(self) -> None:
        key = {
            "empty": "edit_hint_empty",
            "draft": "edit_hint_draft",
            "template": "edit_hint_template",
        }.get(self._hint_mode, "edit_hint_default")
        self._hint.configure(text=t(key), text_color=P.INK_SUBTLE)

    def set_hint_mode(self, mode: str) -> None:
        self._hint_mode = mode if mode in {"default", "empty", "draft", "template"} else "default"
        self._refresh_hint()

    def set_hint(self, text: str) -> None:
        self._hint.configure(text=text)

    def _fire_changed(self, *_args: Any) -> None:
        if self._loading:
            return
        self.clear_highlights()
        if self._on_changed:
            self._on_changed()

    def _check_command(self, *_args: Any) -> None:
        """失焦时预检 command 是否存在（PATH 或本地路径）。"""
        if self._loading:
            return
        cmd = self._command.get().strip()
        if not cmd:
            self._cmd_warn.configure(text="")
            style_field(self._command)
            return
        ok = bool(shutil.which(cmd) or Path(cmd).exists())
        if ok:
            self._cmd_warn.configure(text="")
            style_field(self._command)
        else:
            self._cmd_warn.configure(text=t("cmd_missing_warn", command=cmd), text_color=P.DANGER)
            try:
                self._command.configure(border_width=2, border_color=P.DANGER)
            except Exception:  # noqa: BLE001
                pass

    def _add_env_row_clicked(self) -> None:
        self._add_env_row()
        self._fire_changed()

    def _add_env_row(self, key: str = "", value: str = "") -> None:
        row = ctk.CTkFrame(self._env_box, fg_color="transparent")
        row.pack(fill="x", pady=2)
        k = ctk.CTkEntry(row, placeholder_text=t("ph_env_key"), width=160)
        k.pack(side="left", padx=2)
        k.insert(0, key)
        k.bind("<KeyRelease>", self._fire_changed)
        v = ctk.CTkEntry(row, placeholder_text=t("ph_env_value"))
        v.pack(side="left", fill="x", expand=True, padx=2)
        v.insert(0, value)
        v.bind("<KeyRelease>", self._fire_changed)
        style_field(k)
        style_field(v)
        bind_field_focus(k)
        bind_field_focus(v)

        def _remove() -> None:
            for i, (ek, ev, _) in enumerate(self._env_rows):
                if ek is k and ev is v:
                    self._env_rows.pop(i)
                    break
            row.destroy()
            self._fire_changed()

        btn = ctk.CTkButton(row, text=t("btn_remove_env"), width=64, height=28, command=_remove)
        btn.pack(side="right", padx=2)
        style_secondary_button(btn)
        self._env_rows.append((k, v, btn))

    def clear(self) -> None:
        self._loading = True
        self._name.delete(0, "end")
        self._command.delete(0, "end")
        self._transport.delete(0, "end")
        self._args.delete("1.0", "end")
        self._desc.delete("1.0", "end")
        self._enabled_var.set(True)
        for child in self._env_box.winfo_children():
            child.destroy()
        self._env_rows.clear()
        self.clear_highlights()
        self._loading = False

    def load_server(self, server: dict[str, Any] | None) -> None:
        self._loading = True
        try:
            self._name.delete(0, "end")
            self._command.delete(0, "end")
            self._transport.delete(0, "end")
            self._args.delete("1.0", "end")
            self._desc.delete("1.0", "end")
            self._enabled_var.set(True)
            for child in self._env_box.winfo_children():
                child.destroy()
            self._env_rows.clear()
            self.clear_highlights()
            if not server:
                return
            self._name.insert(0, server.get("name") or "")
            self._command.insert(0, server.get("command") or "")
            self._transport.insert(0, str(server.get("transport") or ""))
            args = server.get("args") or []
            self._args.insert("1.0", "\n".join(str(a) for a in args))
            self._desc.insert("1.0", server.get("description") or "")
            self._enabled_var.set(not bool(server.get("disabled", False)))
            for ek, ev in (server.get("env") or {}).items():
                self._add_env_row(str(ek), str(ev))
        finally:
            self._loading = False

    def collect(self) -> dict[str, Any]:
        name = self._name.get().strip()
        command = self._command.get().strip()
        transport = self._transport.get().strip()
        args_text = self._args.get("1.0", "end").strip()
        args = [ln.strip() for ln in args_text.splitlines() if ln.strip()]
        desc = self._desc.get("1.0", "end").strip()
        env: dict[str, str] = {}
        for k_entry, v_entry, _ in self._env_rows:
            k = k_entry.get().strip()
            if not k:
                continue
            env[k] = v_entry.get()
        data: dict[str, Any] = {
            "name": name,
            "command": command,
            "args": args,
            "env": env,
            "description": desc,
            "disabled": not bool(self._enabled_var.get()),
        }
        if transport:
            data["transport"] = transport
        return data

    def set_empty_guide(self) -> None:
        self.clear()
        self.set_hint_mode("empty")
