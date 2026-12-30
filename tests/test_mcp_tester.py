# -*- coding: utf-8 -*-
"""mcp_tester 回归测试：A2 延迟响应握手（0.6s > 旧 0.35s 轮询）、超时、参数错误、日志轮转。"""

from __future__ import annotations

import json
import os
import sys
import time
import unittest
from pathlib import Path

from core.mcp_tester import (
    _build_initialize_request,
    _persist_test_log,
    _prune_test_logs,
    diagnose_mcp_server,
    test_mcp_server,
)
from tests._support import isolated_app
from utils.constants import APP_VERSION, MCP_PROTOCOL_VERSION


def _write_server(path: Path, delay: float, exit_after: bool = False) -> Path:
    tail = "        break\n" if exit_after else "        time.sleep(10)\n        break\n"
    src = (
        "import json, sys, time\n"
        "for line in sys.stdin:\n"
        "    line = line.strip()\n"
        "    if not line:\n"
        "        continue\n"
        "    m = json.loads(line)\n"
        "    if m.get('method') == 'initialize':\n"
        f"        time.sleep({delay!r})\n"
        "        sys.stdout.write(json.dumps({'jsonrpc':'2.0','id':m['id'],'result':"
        "{'protocolVersion':'2024-11-05','capabilities':{},'serverInfo':{'name':'e','version':'0'}}}) + '\\n')\n"
        "        sys.stdout.flush()\n"
        + tail
    )
    path.write_text(src, encoding="utf-8")
    return path


class McpTesterTests(unittest.TestCase):
    def setUp(self) -> None:
        self._cm = isolated_app()
        self.td, self.portable = self._cm.__enter__()
        self.addCleanup(self._cm.__exit__, None, None, None)

    def test_initialize_request_uses_constants(self) -> None:
        req = json.loads(_build_initialize_request())
        self.assertEqual(req["method"], "initialize")
        self.assertEqual(req["params"]["protocolVersion"], MCP_PROTOCOL_VERSION)
        self.assertEqual(req["params"]["clientInfo"]["name"], "mcp-gui-manager")
        self.assertEqual(req["params"]["clientInfo"]["version"], APP_VERSION)

    def test_delayed_response_is_ok(self) -> None:
        # 旧实现 0.35s 轮询会吞掉这行响应 → timeout；修复后应 ok
        script = _write_server(self.td / "slow_alive.py", delay=0.6)
        t0 = time.monotonic()
        r = test_mcp_server(
            {"name": "slow", "command": sys.executable, "args": [str(script)], "env": {}},
            timeout_sec=4,
        )
        elapsed = time.monotonic() - t0
        self.assertEqual(r.status, "ok", r.detail)
        self.assertLess(elapsed, 3.0)

    def test_delayed_response_then_exit_is_ok(self) -> None:
        script = _write_server(self.td / "slow_exit.py", delay=0.6, exit_after=True)
        r = test_mcp_server(
            {"name": "slow_exit", "command": sys.executable, "args": [str(script)], "env": {}},
            timeout_sec=4,
        )
        self.assertEqual(r.status, "ok", r.detail)

    def test_silent_server_times_out(self) -> None:
        script = self.td / "silent.py"
        script.write_text("import time\ntime.sleep(20)\n", encoding="utf-8")
        t0 = time.monotonic()
        r = test_mcp_server(
            {"name": "silent", "command": sys.executable, "args": [str(script)], "env": {}},
            timeout_sec=1.2,
        )
        self.assertEqual(r.status, "timeout")
        self.assertLess(time.monotonic() - t0, 4.0)

    def test_missing_command_and_bad_params(self) -> None:
        r = test_mcp_server({"name": "x", "command": "definitely-not-a-real-binary-xyz-123", "args": [], "env": {}})
        self.assertEqual(r.status, "not_found")
        r2 = test_mcp_server({"name": "x", "command": "", "args": [], "env": {}})
        self.assertEqual(r2.status, "bad_params")
        r3 = test_mcp_server({"name": "x", "command": sys.executable, "args": "oops", "env": {}})
        self.assertEqual(r3.status, "bad_params")
        r4 = test_mcp_server({"name": "x", "command": sys.executable, "args": [], "env": ["bad"]})
        self.assertEqual(r4.status, "bad_params")

    def test_early_bad_params_persists_log(self) -> None:
        logs = self.portable / "logs"
        before = len(list(logs.glob("test_*.log")))
        diagnose_mcp_server({"name": "x", "command": sys.executable, "args": "oops", "env": {}})
        diagnose_mcp_server({"name": "x", "command": sys.executable, "args": [], "env": []})
        after = len(list(logs.glob("test_*.log")))
        self.assertEqual(after - before, 2)

    def test_test_log_pruning(self) -> None:
        logs = self.portable / "logs"
        base = time.time() - 500
        for i in range(35):
            p = logs / f"test_20260101_00{i:02d}00.log"
            p.write_text("old", encoding="utf-8")
            os.utime(p, (base + i, base + i))
        _persist_test_log("fresh")
        remaining = list(logs.glob("test_*.log"))
        self.assertLessEqual(len(remaining), 30)
        self.assertEqual(_prune_test_logs(keep=30), 0)


if __name__ == "__main__":
    unittest.main()