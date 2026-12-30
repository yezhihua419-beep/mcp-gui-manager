# -*- coding: utf-8 -*-
"""杂项测试：json_repair 与 client_detect 纯逻辑。"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from core.json_repair import repair_json_text
from tests._support import isolated_app
from utils.client_detect import create_empty_mcp_config, identify_client_for_path


class JsonRepairTests(unittest.TestCase):
    def test_empty_returns_skeleton(self) -> None:
        r = repair_json_text("   ")
        self.assertTrue(r.ok)
        self.assertEqual(r.data, {"mcpServers": {}})

    def test_already_valid(self) -> None:
        r = repair_json_text('{"mcpServers": {"a": {"command": "x"}}}')
        self.assertTrue(r.ok)
        self.assertEqual(r.message, "already valid")

    def test_missing_closing_brace(self) -> None:
        r = repair_json_text('{"mcpServers": {')
        self.assertTrue(r.ok)
        self.assertEqual(r.data, {"mcpServers": {}})
        self.assertEqual(json.loads(r.text), {"mcpServers": {}})

    def test_trailing_comma(self) -> None:
        r = repair_json_text('{"mcpServers": {"a": {"command": "x"},},}')
        self.assertTrue(r.ok)
        self.assertIn("a", r.data["mcpServers"])


class ClientDetectTests(unittest.TestCase):
    def test_identify_rules(self) -> None:
        self.assertEqual(
            identify_client_for_path(Path(r"C:\Users\u\AppData\Roaming\Cursor\User\globalStorage\cursor.mcp\mcp.json"))[0],
            "cursor",
        )
        self.assertEqual(
            identify_client_for_path(Path(r"C:\Users\u\AppData\Roaming\Claude\claude_desktop_config.json"))[0],
            "claude",
        )
        self.assertEqual(identify_client_for_path(Path(r"D:\tmp\my-mcp.json"))[0], "custom")
        self.assertEqual(identify_client_for_path(None)[0], "unknown")

    def test_create_empty_config_no_overwrite(self) -> None:
        with isolated_app() as (td, _portable):
            target = td / "nested" / "mcp.json"
            create_empty_mcp_config(target)
            self.assertEqual(json.loads(target.read_text(encoding="utf-8")), {"mcpServers": {}})
            with self.assertRaises(FileExistsError):
                create_empty_mcp_config(target)


if __name__ == "__main__":
    unittest.main()