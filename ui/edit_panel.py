# -*- coding: utf-8 -*-
"""中间表单：可视化编辑 MCP 条目 + 字段说明（紧凑布局，支持远程 URL/Headers/cwd）。"""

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
    style_combo,
    style_field,
    style_secondary_button,
)
from utils.i18n import t


def first_command_token(command: str) -> str:
    """取启动命令的首个 token（支持引号包裹的带空格路径），用于友好的存在性预检。"""
    s = (command or "").strip()
    if not s:
        return ""
    if s[0] in ('"', "'"):
        quote = s[0]
        rest = s[1:]
        idx = rest.find(quote)
        return rest[:idx] if idx != -1 else rest
    parts = s.split()
    return parts[0] if parts else ""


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
        self._header_rows: list[tuple[ctk.CTkEntry, ctk.CTkEntry, ctk.CTkButton]] = []
        self._loading = False
        self._hint_mode = "default"
        self._client_label = "IDE"

        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=14, pady=(12, 2))
        self._title = ctk.CTkLabel(head, text="", font=font_title(), text_color=P.INK, fg_color="transparent")
        self._title.pack(side="left")

        self._enabled_var = ctk.BooleanVar(value=True)
        self._enabled_sw = ctk.CTkSwitch(
            head, text="", variable=self._enabled_var, command=self._fire_changed
        )
        self._enabled_sw.pack(side="right")

        self._hint = ctk.CTkLabel(
            self, text="", text_color=P.INK_SUBTLE, font=font_caption(), anchor="w", fg_color="transparent"
        )
        self._hint.pack(fill="x", padx=14, pady=(0, 4))

        # ScrollableFrame 的 transparent 在部分主题会落到黑底，显式跟面板同色
        form = ctk.CTkScrollableFrame(self, fg_color=P.SURFACE_1)
        form.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self._form = form

        def _label_row(top_pad: int = 8) -> ctk.CTkFrame:
            row = ctk.CTkFrame(form, fg_color="transparent")
            row.pack(fill="x", padx=8, pady=(top_pad, 2))
            return row

        # 名称
        r = _label_row(6)
        self._lbl_name = ctk.CTkLabel(r, text="", text_color=P.INK, font=font(13), fg_color="transparent")
        self._lbl_name.pack(side="left")
        self._tip_name = ctk.CTkLabel(r, text="", text_color=P.INK_TERTIARY, font=font_caption(), fg_color="transparent")
        self._tip_name.pack(side="right")
        self._name = ctk.CTkEntry(form, height=32)
        self._name.pack(fill="x", padx=8, pady=2)
        self._name.bind("<KeyRelease>", self._fire_changed)

        # 启动命令
        r = _label_row()
        self._lbl_command = ctk.CTkLabel(r, text="", text_color=P.INK, font=font(13), fg_color="transparent")
        self._lbl_command.pack(side="left")
        self._tip_command = ctk.CTkLabel(r, text="", text_color=P.INK_TERTIARY, font=font_caption(), fg_color="transparent")
        self._tip_command.pack(side="right")
        self._command = ctk.CTkEntry(form, height=32)
        self._command.pack(fill="x", padx=8, pady=2)
        self._command.bind("<KeyRelease>", self._fire_changed)
        self._command.bind("<FocusOut>", self._check_command, add="+")
        self._cmd_warn = ctk.CTkLabel(
            form, text="", text_color=P.WARN, font=font_caption(), fg_color="transparent"
        )

        # 服务 URL（远程）
        r = _label_row()
        self._lbl_url = ctk.CTkLabel(r, text="", text_color=P.INK, font=font(13), fg_color="transparent")
        self._lbl_url.pack(side="left")
        self._tip_url = ctk.CTkLabel(r, text="", text_color=P.INK_TERTIARY, font=font_caption(), fg_color="transparent")
        self._tip_url.pack(side="right")
        self._url = ctk.CTkEntry(form, height=32)
        self._url.pack(fill="x", padx=8, pady=2)
        self._url.bind("<KeyRelease>", self._fire_changed)

        # 启动参数
        r = _label_row()
        self._lbl_args = ctk.CTkLabel(r, text="", text_color=P.INK, font=font(13), fg_color="transparent")
        self._lbl_args.pack(side="left")
        self._lbl_args_hint = ctk.CTkLabel(r, text="", text_color=P.INK_SUBTLE, font=font_caption(), fg_color="transparent")
        self._lbl_args_hint.pack(side="right")
        self._args = ctk.CTkTextbox(form, height=52)
        self._args.pack(fill="x", padx=8, pady=2)
        self._args.bind("<KeyRelease>", self._fire_changed)

        # 传输方式 + 工作目录（两列）
        pair = ctk.CTkFrame(form, fg_color="transparent")
        pair.pack(fill="x", padx=8, pady=(6, 0))
        pair.grid_columnconfigure(0, weight=1)
        pair.grid_columnconfigure(1, weight=1)
        col_t = ctk.CTkFrame(pair, fg_color="transparent")
        col_t.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        self._lbl_transport = ctk.CTkLabel(col_t, text="", text_color=P.INK, font=font(13), fg_color="transparent")
        self._lbl_transport.pack(anchor="w", pady=(0, 2))
        self._transport = ctk.CTkComboBox(
            col_t, height=32, values=[t("transport_default"), "stdio", "sse", "http"],
            command=lambda _v: self._fire_changed(),
        )
        self._transport.pack(fill="x")
        try:
            self._transport._entry.bind("<KeyRelease>", self._fire_changed)  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001
            pass
        col_c = ctk.CTkFrame(pair, fg_color="transparent")
        col_c.grid(row=0, column=1, sticky="ew", padx=(4, 0))
        self._lbl_cwd = ctk.CTkLabel(col_c, text="", text_color=P.INK, font=font(13), fg_color="transparent")
        self._lbl_cwd.pack(anchor="w", pady=(0, 2))
        self._cwd = ctk.CTkEntry(col_c, height=32)
        self._cwd.pack(fill="x")
        self._cwd.bind("<KeyRelease>", self._fire_changed)
        # 备注
        r = _label_row()
        self._lbl_desc = ctk.CTkLabel(r, text="", text_color=P.INK, font=font(13), fg_color="transparent")
        self._lbl_desc.pack(side="left")
        self._desc = ctk.CTkTextbox(form, height=36)
        self._desc.pack(fill="x", padx=8, pady=2)
        self._desc.bind("<KeyRelease>", self._fire_changed)

        # 环境变量
        env_head = ctk.CTkFrame(form, fg_color="transparent")
        env_head.pack(fill="x", padx=8, pady=(8, 0))
        self._lbl_env = ctk.CTkLabel(env_head, text="", text_color=P.INK, font=font(13), fg_color="transparent")
        self._lbl_env.pack(side="left")
        self._btn_add_env = ctk.CTkButton(
            env_head, text="", width=86, height=26, command=self._add_env_row_clicked
        )
        self._btn_add_env.pack(side="right")
        style_secondary_button(self._btn_add_env)
        self._lbl_env_hint = ctk.CTkLabel(
            form, text="", text_color=P.INK_SUBTLE, font=font_caption(), fg_color="transparent"
        )
        self._lbl_env_hint.pack(anchor="w", padx=8)
        self._env_box = ctk.CTkFrame(form, fg_color="transparent", height=1)
        self._env_box.pack(fill="x", padx=4, pady=(0, 2))

        # 请求头（远程 MCP）
        headers_head = ctk.CTkFrame(form, fg_color="transparent")
        headers_head.pack(fill="x", padx=8, pady=(8, 0))
        self._lbl_headers = ctk.CTkLabel(headers_head, text="", text_color=P.INK, font=font(13), fg_color="transparent")
        self._lbl_headers.pack(side="left")
        self._btn_add_header = ctk.CTkButton(
            headers_head, text="", width=86, height=26, command=self._add_header_row_clicked
        )
        self._btn_add_header.pack(side="right")
        style_secondary_button(self._btn_add_header)
        self._lbl_headers_hint = ctk.CTkLabel(
            form, text="", text_color=P.INK_SUBTLE, font=font_caption(), fg_color="transparent"
        )
        self._lbl_headers_hint.pack(anchor="w", padx=8)
        self._headers_box = ctk.CTkFrame(form, fg_color="transparent", height=1)
        self._headers_box.pack(fill="x", padx=4, pady=(0, 6))

        self._field_map = {
            "name": self._name,
            "command": self._command,
            "url": self._url,
            "args": self._args,
            "env": self._env_box,
            "headers": self._headers_box,
            "transport": self._transport,
            "cwd": self._cwd,
            "description": self._desc,
        }
        self._labels = (
            self._title, self._hint, self._lbl_name, self._tip_name,
            self._lbl_command, self._tip_command, self._cmd_warn,
            self._lbl_url, self._tip_url,
            self._lbl_args, self._lbl_args_hint,
            self._lbl_transport, self._lbl_cwd, self._lbl_desc,
            self._lbl_env, self._lbl_env_hint, self._lbl_headers, self._lbl_headers_hint,
        )
        # 紧凑标签行：降低行高，压缩整张表单高度
        for lab in (
            self._lbl_name, self._tip_name, self._lbl_command, self._tip_command,
            self._lbl_url, self._tip_url, self._lbl_args, self._lbl_args_hint,
            self._lbl_transport, self._lbl_cwd, self._lbl_desc,
            self._lbl_env, self._lbl_env_hint, self._lbl_headers, self._lbl_headers_hint,
        ):
            try:
                lab.configure(height=20)
            except Exception:  # noqa: BLE001
                pass
        self._inputs = (self._name, self._command, self._url, self._cwd, self._args, self._desc)
        for w in self._inputs:
            style_field(w)
            bind_field_focus(w)
        style_combo(self._transport)

        self.apply_language()
        self.clear()

    # ---- 语言 / 主题 ----

    def set_client_label(self, name: str) -> None:
        """记录当前管理的客户端名（启用开关用短文案，避免占满标题行）。"""
        self._client_label = name or "IDE"

    def _transport_raw(self) -> str:
        val = self._transport.get().strip()
        if not val or val in (
            t("transport_default"), "自动（默认）", "Auto (default)", "默认", "Default",
        ):
            return ""
        return val

    def _refresh_transport_values(self) -> None:
        raw = self._transport_raw()
        vals = [t("transport_default"), "stdio", "sse", "http"]
        if raw and raw not in vals:
            vals.append(raw)
        self._transport.configure(values=vals)
        self._transport.set(raw if raw else t("transport_default"))

    def apply_language(self) -> None:
        self._title.configure(text=t("edit_title"), text_color=P.INK)
        self._refresh_hint()
        self._lbl_name.configure(text=t("field_name"), text_color=P.INK)
        self._tip_name.configure(text=t("tip_name"), text_color=P.INK_TERTIARY)
        self._name.configure(placeholder_text=t("ph_name"))
        self._lbl_command.configure(text=t("field_command"), text_color=P.INK)
        self._tip_command.configure(text=t("tip_command"), text_color=P.INK_TERTIARY)
        self._command.configure(placeholder_text=t("ph_command"))
        self._lbl_url.configure(text=t("field_url"), text_color=P.INK)
        self._tip_url.configure(text=t("tip_url"), text_color=P.INK_TERTIARY)
        self._url.configure(placeholder_text=t("ph_url"))
        self._lbl_args.configure(text=t("field_args"), text_color=P.INK)
        self._lbl_args_hint.configure(text=t("field_args_hint"), text_color=P.INK_SUBTLE)
        self._lbl_transport.configure(text=t("field_transport"), text_color=P.INK)
        self._refresh_transport_values()
        self._lbl_cwd.configure(text=t("field_cwd"), text_color=P.INK)
        self._cwd.configure(placeholder_text=t("ph_cwd"))
        self._lbl_desc.configure(text=t("field_desc"), text_color=P.INK)
        self._enabled_sw.configure(text=t("field_enabled_short"))
        self._lbl_env.configure(text=t("field_env"), text_color=P.INK)
        self._btn_add_env.configure(text=t("btn_add_env"))
        self._lbl_env_hint.configure(text=t("field_env_hint"), text_color=P.INK_SUBTLE)
        self._lbl_headers.configure(text=t("field_headers"), text_color=P.INK)
        self._btn_add_header.configure(text=t("btn_add_header"))
        self._lbl_headers_hint.configure(text=t("field_headers_hint"), text_color=P.INK_SUBTLE)
        for k, v, btn in self._env_rows:
            k.configure(placeholder_text=t("ph_env_key"))
            v.configure(placeholder_text=t("ph_env_value"))
            btn.configure(text=t("btn_remove_env"))
        for k, v, btn in self._header_rows:
            k.configure(placeholder_text=t("ph_header_key"))
            v.configure(placeholder_text=t("ph_header_value"))
            btn.configure(text=t("btn_remove_env"))

    def apply_theme(self) -> None:
        self.configure(fg_color=P.SURFACE_1, border_color=P.HAIRLINE)
        try:
            self._form.configure(fg_color=P.SURFACE_1)
        except Exception:  # noqa: BLE001
            pass
        self._title.configure(text_color=P.INK)
        self._hint.configure(text_color=P.INK_SUBTLE)
        for lab in (self._lbl_name, self._lbl_command, self._lbl_url, self._lbl_args,
                    self._lbl_transport, self._lbl_cwd, self._lbl_desc,
                    self._lbl_env, self._lbl_headers):
            lab.configure(text_color=P.INK)
        for lab in (self._tip_name, self._tip_command, self._tip_url):
            lab.configure(text_color=P.INK_TERTIARY)
        for lab in (self._lbl_args_hint, self._lbl_env_hint, self._lbl_headers_hint):
            lab.configure(text_color=P.INK_SUBTLE)
        self._cmd_warn.configure(text_color=P.WARN)
        for w in self._inputs:
            style_field(w)
        style_combo(self._transport)
        style_secondary_button(self._btn_add_env)
        style_secondary_button(self._btn_add_header)
        for k, v, btn in self._env_rows:
            style_field(k)
            style_field(v)
            style_secondary_button(btn)
        for k, v, btn in self._header_rows:
            style_field(k)
            style_field(v)
            style_secondary_button(btn)

    # ---- 高亮 / 提示 ----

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
                w.configure(border_width=2, border_color=P.DANGER_FG)
            except Exception:  # noqa: BLE001
                pass

    def clear_highlights(self) -> None:
        # 恢复默认可见边框，禁止 border_width=0（会让输入框「隐形」）
        for w in self._inputs:
            style_field(w)
        style_combo(self._transport)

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

    # ---- 事件 ----

    def _fire_changed(self, *_args: Any) -> None:
        if self._loading:
            return
        self.clear_highlights()
        if self._on_changed:
            self._on_changed()

    def _set_cmd_warn(self, text: str) -> None:
        """动态显示/隐藏命令提示行（空提示不占高度）。"""
        if text:
            try:
                self._cmd_warn.configure(text=text, text_color=P.WARN)
                if not self._cmd_warn.winfo_manager():
                    self._cmd_warn.pack(anchor="w", padx=8, after=self._command)
            except Exception:  # noqa: BLE001
                pass
        else:
            try:
                self._cmd_warn.configure(text="")
                if self._cmd_warn.winfo_manager():
                    self._cmd_warn.pack_forget()
            except Exception:  # noqa: BLE001
                pass

    def _check_command(self, *_args: Any) -> None:
        """失焦时预检 command 首个 token 是否存在（PATH 或本地路径），只做柔和提示。"""
        if self._loading:
            return
        cmd = self._command.get().strip()
        token = first_command_token(cmd)
        if not token:
            self._set_cmd_warn("")
            style_field(self._command)
            return
        try:
            path = Path(token).expanduser()
            ok = bool(shutil.which(token) or path.exists())
        except OSError:
            ok = bool(shutil.which(token))
        if ok:
            self._set_cmd_warn("")
            style_field(self._command)
        else:
            # 柔和提示：不标红、不改边框，避免对 npx -y / 包装脚本误报
            self._set_cmd_warn(t("cmd_missing_warn", command=token))
            style_field(self._command)

    # ---- 键值行（env / headers） ----

    def _add_env_row_clicked(self) -> None:
        self._add_env_row()
        self._fire_changed()

    def _add_header_row_clicked(self) -> None:
        self._add_header_row()
        self._fire_changed()

    def _add_kv_row(
        self,
        box: ctk.CTkFrame,
        rows: list[tuple[ctk.CTkEntry, ctk.CTkEntry, ctk.CTkButton]],
        key_ph: str,
        val_ph: str,
        key: str = "",
        value: str = "",
    ) -> None:
        row = ctk.CTkFrame(box, fg_color="transparent")
        row.pack(fill="x", pady=2)
        k = ctk.CTkEntry(row, placeholder_text=key_ph, width=150, height=30)
        k.pack(side="left", padx=2)
        k.insert(0, key)
        k.bind("<KeyRelease>", self._fire_changed)
        v = ctk.CTkEntry(row, placeholder_text=val_ph, height=30)
        v.pack(side="left", fill="x", expand=True, padx=2)
        v.insert(0, value)
        v.bind("<KeyRelease>", self._fire_changed)
        style_field(k)
        style_field(v)
        bind_field_focus(k)
        bind_field_focus(v)

        def _remove() -> None:
            for i, (ek, ev, _) in enumerate(rows):
                if ek is k and ev is v:
                    rows.pop(i)
                    break
            row.destroy()
            self._fire_changed()

        btn = ctk.CTkButton(row, text=t("btn_remove_env"), width=60, height=28, command=_remove)
        btn.pack(side="right", padx=2)
        style_secondary_button(btn)
        rows.append((k, v, btn))

    def _add_env_row(self, key: str = "", value: str = "") -> None:
        self._add_kv_row(self._env_box, self._env_rows, t("ph_env_key"), t("ph_env_value"), key, value)

    def _add_header_row(self, key: str = "", value: str = "") -> None:
        self._add_kv_row(self._headers_box, self._header_rows, t("ph_header_key"), t("ph_header_value"), key, value)

    # ---- 数据 ----

    def _clear_rows(self) -> None:
        for box, rows in ((self._env_box, self._env_rows), (self._headers_box, self._header_rows)):
            for child in box.winfo_children():
                child.destroy()
            rows.clear()

    def clear(self) -> None:
        self._loading = True
        try:
            self._name.delete(0, "end")
            self._command.delete(0, "end")
            self._url.delete(0, "end")
            self._cwd.delete(0, "end")
            self._args.delete("1.0", "end")
            self._desc.delete("1.0", "end")
            self._enabled_var.set(True)
            self._clear_rows()
            self._transport.configure(values=[t("transport_default"), "stdio", "sse", "http"])
            self._transport.set(t("transport_default"))
            self.clear_highlights()
            self._set_cmd_warn("")
        finally:
            self._loading = False

    def load_server(self, server: dict[str, Any] | None) -> None:
        self._loading = True
        try:
            self._name.delete(0, "end")
            self._command.delete(0, "end")
            self._url.delete(0, "end")
            self._cwd.delete(0, "end")
            self._args.delete("1.0", "end")
            self._desc.delete("1.0", "end")
            self._enabled_var.set(True)
            self._clear_rows()
            self.clear_highlights()
            self._set_cmd_warn("")
            if not server:
                self._transport.configure(values=[t("transport_default"), "stdio", "sse", "http"])
                self._transport.set(t("transport_default"))
                return
            self._name.insert(0, server.get("name") or "")
            self._command.insert(0, server.get("command") or "")
            self._url.insert(0, str(server.get("url") or ""))
            self._cwd.insert(0, str(server.get("cwd") or ""))
            raw_transport = str(server.get("transport") or "").strip()
            vals = [t("transport_default"), "stdio", "sse", "http"]
            if raw_transport and raw_transport not in vals:
                vals.append(raw_transport)
            self._transport.configure(values=vals)
            self._transport.set(raw_transport if raw_transport else t("transport_default"))
            args = server.get("args") or []
            self._args.insert("1.0", "\n".join(str(a) for a in args))
            self._desc.insert("1.0", server.get("description") or "")
            self._enabled_var.set(not bool(server.get("disabled", False)))
            env = server.get("env") or {}
            if isinstance(env, dict):
                for ek, ev in env.items():
                    self._add_env_row(str(ek), str(ev))
            headers = server.get("headers") or {}
            if isinstance(headers, dict):
                for hk, hv in headers.items():
                    self._add_header_row(str(hk), str(hv))
        finally:
            self._loading = False

    def collect(self) -> dict[str, Any]:
        name = self._name.get().strip()
        command = self._command.get().strip()
        url = self._url.get().strip()
        cwd = self._cwd.get().strip()
        transport = self._transport_raw()
        args_text = self._args.get("1.0", "end").strip()
        args = [ln.strip() for ln in args_text.splitlines() if ln.strip()]
        desc = self._desc.get("1.0", "end").strip()
        env: dict[str, str] = {}
        for k_entry, v_entry, _ in self._env_rows:
            k = k_entry.get().strip()
            if not k:
                continue
            env[k] = v_entry.get()
        headers: dict[str, str] = {}
        for k_entry, v_entry, _ in self._header_rows:
            k = k_entry.get().strip()
            if not k:
                continue
            headers[k] = v_entry.get()
        # 保留空键占位：既避免旧值被误补回，也便于 _to_file_entry 过滤空值
        data: dict[str, Any] = {
            "name": name,
            "command": command,
            "args": args,
            "env": env,
            "description": desc,
            "disabled": not bool(self._enabled_var.get()),
            "url": url,
            "cwd": cwd,
            "transport": transport,
            "headers": headers,
        }
        return data

    def set_empty_guide(self) -> None:
        self.clear()
        self.set_hint_mode("empty")