# -*- coding: utf-8 -*-
"""0.1.6 界面/体验修补回归：远程字段保留、命令 token 预检、批量勾选回调、主题输入弹窗、i18n 键集。"""

from __future__ import annotations

import unittest
from typing import Any

from tests._support import isolated_app


class PureLogicTests(unittest.TestCase):
    def test_first_command_token_handles_args_and_quotes(self) -> None:
        from ui.edit_panel import first_command_token

        self.assertEqual(first_command_token("npx -y @modelcontextprotocol/server-github"), "npx")
        self.assertEqual(first_command_token("  python  -m  mcp  "), "python")
        self.assertEqual(
            first_command_token('"C:\\Program Files\\nodejs\\node.exe" server.js'),
            "C:\\Program Files\\nodejs\\node.exe",
        )
        self.assertEqual(first_command_token("'C:\\My Tools\\run.cmd' --flag"), "C:\\My Tools\\run.cmd")
        self.assertEqual(first_command_token(""), "")
        self.assertEqual(first_command_token("   "), "")

    def test_url_only_write_omits_empty_command_and_roundtrips(self) -> None:
        from core.config_io import build_mcp_document, load_config, normalize_server_entry, save_config

        cm = isolated_app()
        td, _portable = cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        mcp = td / "mcp.json"
        srv = normalize_server_entry(
            "remote-sse",
            {
                "url": "https://mcp.example.com/sse",
                "transport": "sse",
                "headers": {"Authorization": "Bearer secret-token"},
                "cwd": str(td),
            },
        )
        doc = build_mcp_document([srv])
        entry = doc["mcpServers"]["remote-sse"]
        self.assertNotIn("command", entry)
        self.assertEqual(entry["url"], "https://mcp.example.com/sse")
        self.assertEqual(entry["headers"], {"Authorization": "Bearer secret-token"})
        self.assertEqual(entry["cwd"], str(td))
        save_config([srv], mcp)
        loaded = load_config(mcp)["servers"][0]
        self.assertEqual(loaded["url"], "https://mcp.example.com/sse")
        self.assertEqual(loaded["transport"], "sse")
        self.assertEqual(loaded["headers"], {"Authorization": "Bearer secret-token"})
        self.assertEqual(loaded["cwd"], str(td))
        self.assertEqual(loaded.get("command") or "", "")

    def test_preserve_extra_fields_keeps_legacy_remote_fields_when_missing(self) -> None:
        from core.config_io import preserve_extra_fields

        old = {
            "name": "x",
            "command": "",
            "url": "https://old.example/mcp",
            "headers": {"X-Token": "abc"},
            "cwd": "/old",
            "transport": "http",
            "custom": 1,
        }
        new: dict[str, Any] = {"name": "x", "command": ""}  # 旧调用方只给标准键
        preserve_extra_fields(new, old)
        self.assertEqual(new["url"], "https://old.example/mcp")
        self.assertEqual(new["headers"], {"X-Token": "abc"})
        self.assertEqual(new["cwd"], "/old")
        self.assertEqual(new["transport"], "http")
        self.assertEqual(new["custom"], 1)

        # 表单显式清空 url 时（collect 含空键）不应被旧值复活
        cleared: dict[str, Any] = {
            "name": "x", "command": "node", "url": "", "headers": {}, "cwd": "", "transport": "",
        }
        preserve_extra_fields(cleared, old)
        self.assertEqual(cleared["url"], "")
        self.assertEqual(cleared["headers"], {})
        self.assertEqual(cleared["cwd"], "")
        self.assertEqual(cleared["transport"], "")

    def test_i18n_key_parity_and_new_keys(self) -> None:
        from utils.i18n import _STRINGS

        zh, en = _STRINGS["zh"], _STRINGS["en"]
        self.assertEqual(set(zh), set(en))
        for key in (
            "field_url", "field_cwd", "field_transport", "field_headers",
            "transport_default", "list_count_selected", "batch_checked_count",
            "list_check_all", "list_check_none", "btn_batch_testing_progress",
            "log_copy", "log_fold", "dialog_ok", "dialog_cancel",
            "test_url_unsupported_title", "wizard_selected_path",
        ):
            self.assertIn(key, zh)
            self.assertTrue(zh[key])
            self.assertTrue(en[key])
        # 含 {client} 的文案不得写死 Cursor
        for lang in (zh, en):
            for key, val in lang.items():
                if "{client}" in val:
                    rendered = val.replace("{client}", "TRAE SOLO CN")
                    self.assertNotIn("Cursor", rendered, f"{key} hardcodes Cursor")


class WidgetLogicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._cm = isolated_app()
        cls._td, cls._portable = cls._cm.__enter__()
        import customtkinter as ctk

        cls._ctk = ctk
        cls.root = ctk.CTk()
        cls.root.withdraw()

    @classmethod
    def tearDownClass(cls) -> None:
        try:
            cls.root.destroy()
        finally:
            cls._cm.__exit__(None, None, None)

    def test_edit_panel_remote_roundtrip_and_soft_warning(self) -> None:
        from ui import theme
        from ui.edit_panel import EditPanel

        theme.activate_theme(theme.THEME_LINEAR, persist=False)
        panel = EditPanel(self.root, on_changed=lambda: None)
        try:
            srv = {
                "name": "remote-sse",
                "command": "",
                "args": [],
                "env": {},
                "description": "remote",
                "disabled": False,
                "url": "https://mcp.example.com/sse",
                "headers": {"Authorization": "Bearer secret-token", "X-Empty": ""},
                "cwd": "D:\\proj",
                "transport": "sse",
            }
            panel.load_server(srv)
            self.assertEqual(panel._url.get(), srv["url"])
            self.assertEqual(panel._cwd.get(), srv["cwd"])
            self.assertEqual(panel._transport.get(), "sse")
            self.assertEqual(len(panel._header_rows), 2)
            col = panel.collect()
            self.assertEqual(col["url"], srv["url"])
            self.assertEqual(col["cwd"], srv["cwd"])
            self.assertEqual(col["transport"], "sse")
            self.assertEqual(col["headers"], srv["headers"])
            self.assertEqual(col["command"], "")

            # transport 自定义历史值保留
            panel.load_server({**srv, "transport": "websocket"})
            self.assertEqual(panel.collect()["transport"], "websocket")

            # 自定义清空 url 时 collect 显式输出空字符串
            panel.clear()
            col2 = panel.collect()
            self.assertEqual(col2["url"], "")
            self.assertEqual(col2["headers"], {})

            # 命令预检：带参数/不存在的命令只做柔和提示，不标红
            panel._command.insert(0, "definitely-not-a-real-command-xyz --flag")
            panel._check_command()
            self.assertTrue(panel._cmd_warn.winfo_manager())
            self.assertIn("definitely-not-a-real-command-xyz", panel._cmd_warn.cget("text"))
            self.assertNotEqual(panel._command.cget("border_color"), theme.P.DANGER_FG)
            panel._command.delete(0, "end")
            panel._command.insert(0, "npx -y @modelcontextprotocol/server-github")
            panel._check_command()
            self.assertEqual(panel._cmd_warn.cget("text"), "")
        finally:
            panel.destroy()

    def test_list_panel_check_callback_counts_and_filter(self) -> None:
        from ui.list_panel import ListPanel

        calls: list[int] = []
        panel = ListPanel(self.root, on_select=lambda _n: None, on_selection_change=lambda: calls.append(1))
        try:
            servers = [
                {"name": "alpha", "command": "npx", "args": [], "env": {}, "description": "", "disabled": False},
                {"name": "beta", "command": "uvx", "args": [], "env": {}, "description": "", "disabled": True},
                {"name": "gamma", "command": "", "url": "https://x/mcp", "args": [], "env": {}, "description": "", "disabled": False},
            ]
            panel.set_servers(servers)
            self.assertGreaterEqual(len(calls), 1)
            self.assertEqual(panel.get_checked_names(), [])
            self.assertEqual(panel.get_visible_names(), ["alpha", "beta", "gamma"])
            panel.set_checked_names(["alpha"])
            self.assertEqual(panel.get_checked_names(), ["alpha"])
            self.assertIn("1", panel._count_label.cget("text"))
            self.assertIn("1", panel._checked_label.cget("text"))
            panel.select_all_checked()
            self.assertEqual(panel.get_checked_names(), ["alpha", "beta", "gamma"])
            panel.clear_checked()
            self.assertEqual(panel.get_checked_names(), [])
            # 搜索可按 url 匹配
            panel._search.insert(0, "https://x/mcp")
            panel._on_search()
            self.assertEqual(panel.get_visible_names(), ["gamma"])
        finally:
            panel.destroy()

    def test_input_dialog_validates_int_and_returns_value(self) -> None:
        from ui.dialog_input import InputDialog

        dlg = InputDialog(self.root, "t", "p", "7", integer=True, min_value=1, max_value=10)

        def _fill_ok() -> None:
            dlg._entry.delete(0, "end")
            dlg._entry.insert(0, "8")
            dlg._ok()

        dlg.after(80, _fill_ok)
        self.assertEqual(dlg.show(), 8)

        dlg2 = InputDialog(self.root, "t", "p", "7", integer=True, min_value=1, max_value=10)
        dlg2.after(80, dlg2._cancel)
        self.assertIsNone(dlg2.show())

    def test_log_panel_fold_and_copy(self) -> None:
        from ui.log_panel import LogPanel

        lp = LogPanel(self.root)
        try:
            lp.append("hello", "ok")
            self.assertIn("hello", lp.get_text())
            lp.set_collapsed(True)
            self.assertTrue(lp.is_collapsed())
            self.assertFalse(lp._text.winfo_manager())
            lp.set_collapsed(False)
            self.assertTrue(lp._text.winfo_manager())
            lp._copy_all()
            self.assertEqual(self.root.clipboard_get(), lp.get_text())
        finally:
            lp.destroy()


if __name__ == "__main__":
    unittest.main()