# -*- coding: utf-8 -*-
"""backup_helper 测试：备份/备注/列表/恢复、偏好天数清理、旁路 .bak_ 轮转。"""

from __future__ import annotations

import json
import os
import time
import unittest
from pathlib import Path

from tests._support import isolated_app
from utils.backup_helper import (
    _prune_side_backups,
    backup_dir,
    get_backup_note,
    list_backups,
    make_timestamped_backup,
    restore_backup,
)
from utils.prefs import save_prefs


class BackupHelperTests(unittest.TestCase):
    def setUp(self) -> None:
        self._cm = isolated_app()
        self.td, self.portable = self._cm.__enter__()
        self.addCleanup(self._cm.__exit__, None, None, None)
        self.src = self.td / "mcp.json"
        self.src.write_text('{"mcpServers": {}}\n', encoding="utf-8")

    def test_backup_note_list_restore(self) -> None:
        bak = make_timestamped_backup(self.src, note="hello")
        self.assertIsNotNone(bak)
        self.assertTrue(bak.exists())
        self.assertEqual(get_backup_note(bak), "hello")
        found = list_backups(keyword="hello")
        self.assertTrue(any(b.path == bak for b in found))

        self.src.write_text('{"mcpServers": {"a": {"command": "x"}}}\n', encoding="utf-8")
        snap = restore_backup(bak, self.src)
        self.assertIsNotNone(snap)
        self.assertEqual(self.src.read_text(encoding="utf-8"), '{"mcpServers": {}}\n')

    def test_auto_prune_respects_prefs_days(self) -> None:
        old = backup_dir() / "mcp_20200101_000000_deadbeef.json"
        old.write_text("{}", encoding="utf-8")
        old_time = time.time() - 5 * 86400
        os.utime(old, (old_time, old_time))
        save_prefs({"backup_max_age_days": 1})
        make_timestamped_backup(self.src)
        self.assertFalse(old.exists())

    def test_prune_side_backups_keeps_latest_five(self) -> None:
        for i in range(8):
            p = self.td / f"mcp.json.bak_2026010{i}_000000"
            p.write_text("{}", encoding="utf-8")
            os.utime(p, (1000 + i, 1000 + i))
        _prune_side_backups(self.src)
        remain = sorted(p.name for p in self.td.glob("mcp.json.bak_*"))
        self.assertEqual(len(remain), 5)
        self.assertEqual(remain, [f"mcp.json.bak_2026010{i}_000000" for i in range(3, 8)])

    def test_restore_rejects_corrupt_backup(self) -> None:
        bad = backup_dir() / "mcp_bad.json"
        bad.write_text("{ not json", encoding="utf-8")
        with self.assertRaises(json.JSONDecodeError):
            restore_backup(bad, self.src)


if __name__ == "__main__":
    unittest.main()