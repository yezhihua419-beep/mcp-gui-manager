# -*- coding: utf-8 -*-
"""config_io 回归测试：A1 未知字段/顶层键透传、B1 原子写与校验失败回滚、修复严格校验。"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from core import config_io
from core.config_io import (
    ConfigError,
    build_mcp_document,
    export_servers,
    load_config,
    preserve_extra_fields,
    save_config,
    try_repair_file,
    validate_document_detailed,
)
from tests._support import isolated_app


def _server(name: str, command: str = "node", **extra) -> dict:
    base = {"name": name, "command": command, "args": [], "env": {}, "description": "", "disabled": False}
    base.update(extra)
    return base


class ConfigIoTests(unittest.TestCase):
    def setUp(self) -> None:
        self._cm = isolated_app()
        self.td, self.portable = self._cm.__enter__()
        self.addCleanup(self._cm.__exit__, None, None, None)
        self.mcp = self.td / "mcp.json"

    # ---- A1：不丢未知字段 / 顶层键 ----
    def test_unknown_server_fields_and_top_level_keys_roundtrip(self) -> None:
        original = {
            "mcpServers": {
                "demo": {
                    "command": "node",
                    "args": ["a.js"],
                    "type": "stdio",
                    "autoApprove": ["read"],
                    "envFile": ".env",
                    "timeout": 30,
                }
            },
            "otherTopKey": {"keep": 1},
        }
        self.mcp.write_text(json.dumps(original, ensure_ascii=False, indent=2), encoding="utf-8")

        data = load_config(self.mcp)
        demo = data["servers"][0]
        self.assertEqual(demo["type"], "stdio")
        self.assertEqual(demo["autoApprove"], ["read"])
        self.assertEqual(demo["envFile"], ".env")
        self.assertEqual(demo["timeout"], 30)

        save_config(data["servers"], self.mcp)
        saved = json.loads(self.mcp.read_text(encoding="utf-8"))
        self.assertEqual(saved["otherTopKey"], {"keep": 1})
        entry = saved["mcpServers"]["demo"]
        self.assertEqual(entry["type"], "stdio")
        self.assertEqual(entry["autoApprove"], ["read"])
        self.assertEqual(entry["envFile"], ".env")
        self.assertEqual(entry["timeout"], 30)
        self.assertNotIn("name", entry)

    def test_preserve_extra_fields_on_edit(self) -> None:
        old = {"name": "x", "command": "node", "type": "stdio", "custom": {"a": 1}, "_internal": 1}
        new = _server("x", "python")
        preserve_extra_fields(new, old)
        self.assertEqual(new["type"], "stdio")
        self.assertEqual(new["custom"], {"a": 1})
        self.assertNotIn("_internal", new)
        doc = build_mcp_document([new])
        self.assertEqual(doc["mcpServers"]["x"]["type"], "stdio")
        self.assertEqual(doc["mcpServers"]["x"]["command"], "python")

    # ---- B1：原子写 + 校验失败回滚 ----
    def test_atomic_write_verify_failure_restores_backup(self) -> None:
        self.mcp.write_text(
            json.dumps({"mcpServers": {"keep": {"command": "node"}}}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        before = self.mcp.read_text(encoding="utf-8")

        orig = config_io._verify_written
        config_io._verify_written = lambda path, expected: False
        try:
            with self.assertRaises(ConfigError):
                save_config([_server("new", "python")], self.mcp)
        finally:
            config_io._verify_written = orig

        self.assertEqual(self.mcp.read_text(encoding="utf-8"), before)
        self.assertEqual(list(self.td.glob(".mcp.json.tmp_*")), [])

    def test_save_refuses_corrupt_existing(self) -> None:
        self.mcp.write_text("{ broken", encoding="utf-8")
        with self.assertRaises(ConfigError):
            save_config([_server("new")], self.mcp)
        self.assertEqual(self.mcp.read_text(encoding="utf-8"), "{ broken")

    def test_save_validation_blocks_bad_doc(self) -> None:
        bad = [{"name": "bad name!", "command": "node", "args": [], "env": {}, "description": "", "disabled": False}]
        with self.assertRaises(ConfigError):
            save_config(bad, self.mcp)
        self.assertFalse(self.mcp.exists())

    def test_save_creates_new_file_and_backup_on_second_save(self) -> None:
        first = save_config([_server("a")], self.mcp)
        self.assertIsNone(first)
        self.assertTrue(self.mcp.exists())
        second = save_config([_server("a"), _server("b")], self.mcp, backup_note="n2")
        self.assertIsNotNone(second)
        self.assertTrue(Path(second).exists())

    # ---- 修复 JSON 严格校验 ----
    def test_repair_valid_structure(self) -> None:
        broken = self.td / "broken.json"
        broken.write_text('{"mcpServers": {', encoding="utf-8")
        ok, _msg, _text = try_repair_file(broken, write=True)
        self.assertTrue(ok)
        self.assertIn("mcpServers", json.loads(broken.read_text(encoding="utf-8")))

    def test_repair_refuses_invalid_structure(self) -> None:
        bad = self.td / "bad.json"
        bad.write_text('{"mcpServers": "not-an-object"', encoding="utf-8")
        before = bad.read_text(encoding="utf-8")
        ok, _msg, _text = try_repair_file(bad, write=True)
        self.assertFalse(ok)
        self.assertEqual(bad.read_text(encoding="utf-8"), before)

    # ---- 校验 / 导出 ----
    def test_validate_document_detailed(self) -> None:
        self.assertTrue(validate_document_detailed({"mcpServers": {}}).ok)
        self.assertFalse(validate_document_detailed({"mcpServers": []}).ok)
        self.assertFalse(validate_document_detailed({"mcpServers": {"a": {"args": "x"}}}).ok)
        self.assertFalse(validate_document_detailed({"mcpServers": {"a": {"env": []}}}).ok)
        self.assertTrue(validate_document_detailed({"mcpServers": {"a": {"command": "x", "type": "stdio"}}}).ok)

    def test_export_servers_keeps_extra_fields(self) -> None:
        out = self.td / "out.json"
        export_servers([_server("a", type="stdio")], out)
        doc = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(doc["mcpServers"]["a"]["type"], "stdio")
        self.assertNotIn("name", doc["mcpServers"]["a"])


if __name__ == "__main__":
    unittest.main()