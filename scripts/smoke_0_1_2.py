# -*- coding: utf-8 -*-
"""
0.1.2 虚拟冒烟：全部写入临时目录，不改真实 Cursor mcp.json。
用法：
  .venv\\Scripts\\python.exe scripts\\smoke_0_1_2.py
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)


def main() -> int:
    td = Path(tempfile.mkdtemp(prefix="mcp012_"))
    portable = td / "portable"
    portable.mkdir()

    import utils.app_paths as ap

    orig_root = ap.app_root
    ap._portable_override = True
    ap.app_root = lambda: portable  # type: ignore[method-assign]
    ap.ensure_app_dirs()

    results: list[tuple[str, bool, str]] = []

    def ok(name: str, cond: bool, detail: object = "") -> None:
        results.append((name, bool(cond), str(detail)))
        print(("PASS" if cond else "FAIL"), "-", name, detail if detail else "")

    try:
        from core.config_io import (
            ConfigError,
            _is_readonly,
            build_mcp_document,
            export_servers,
            load_config,
            save_config,
            try_repair_file,
            validate_document_detailed,
        )
        from core.json_repair import repair_json_text
        from core.mcp_tester import test_mcp_server
        from ui.theme import THEME_LINEAR, get_theme, hot_reload_theme, load_theme
        from utils.backup_helper import (
            cleanup_old_backups,
            get_backup_note,
            list_backups,
            restore_backup,
        )
        from utils.constants import APP_VERSION, BATCH_DELETE_CONFIRM_MIN, LOG_MAX_BYTES
        from utils.i18n import LANG_EN, LANG_ZH, set_language, t
        from utils.logger import error, info, warn
        from utils.prefs import get_recent_paths, prune_invalid_recent_paths, save_prefs

        ok("T01_imports", True, f"ver={APP_VERSION}")
        ok("T02_constants", BATCH_DELETE_CONFIRM_MIN == 3 and LOG_MAX_BYTES == 5_000_000)

        mcp = td / "mcp.json"
        mcp.write_text('{"mcpServers": {}}\n', encoding="utf-8")
        echo = td / "echo_mcp.py"
        echo.write_text(
            "import json,sys\n"
            "for line in sys.stdin:\n"
            " line=line.strip()\n"
            " if not line: continue\n"
            " try: m=json.loads(line)\n"
            " except: continue\n"
            ' if m.get("method")=="initialize":\n'
            '  sys.stdout.write(json.dumps({"jsonrpc":"2.0","id":m["id"],"result":'
            '{"protocolVersion":"2024-11-05","capabilities":{},'
            '"serverInfo":{"name":"e","version":"0"}}})+"\\n"); '
            "sys.stdout.flush(); break\n",
            encoding="utf-8",
        )
        servers = [
            {
                "name": "a-echo",
                "command": sys.executable,
                "args": [str(echo)],
                "env": {},
                "description": "ok",
                "disabled": False,
            },
            {
                "name": "b-off",
                "command": "nonexistent-cmd-xyz",
                "args": [],
                "env": {},
                "description": "off",
                "disabled": True,
            },
        ]

        ok("T03_validate", validate_document_detailed(build_mcp_document(servers)).ok)
        bak = save_config(servers, mcp, backup_note="virtual-smoke-012")
        ok("T04_save_backup", bak is not None and Path(bak).exists(), bak)
        ok("T05_backup_note", get_backup_note(Path(bak)) == "virtual-smoke-012")
        ok("T06_reload", len(load_config(mcp)["servers"]) == 2)
        hits = list_backups(keyword="virtual-smoke")
        ok("T07_backup_filter", any(h.path == bak for h in hits), f"n={len(hits)}")

        en_path = td / "en.json"
        export_servers([s for s in servers if not s.get("disabled")], en_path)
        en_doc = json.loads(en_path.read_text(encoding="utf-8"))
        ok("T08_export_enabled_only", list(en_doc["mcpServers"].keys()) == ["a-echo"])

        tr = test_mcp_server(servers[0], mcp_path=mcp)
        ok("T09_handshake", tr.status == "ok", tr.status)
        tr2 = test_mcp_server(
            {"name": "x", "command": "___no_such_mcp_bin___", "args": []}, mcp_path=mcp
        )
        ok("T10_not_found", tr2.status in ("not_found", "start_failed"), tr2.status)

        broken = td / "broken.json"
        broken.write_text('{"mcpServers": {', encoding="utf-8")
        rok, msg, _ = try_repair_file(broken, write=True)
        ok("T11_repair", rok, msg)

        mcp.write_text("{ broken", encoding="utf-8")
        try:
            save_config(servers, mcp)
            ok("T12_refuse_corrupt", False)
        except ConfigError:
            ok("T12_refuse_corrupt", True)
        mcp.write_text(json.dumps({"mcpServers": {}}, indent=2) + "\n", encoding="utf-8")
        save_config(servers, mcp, backup_note="after-corrupt")

        ro = td / "ro.json"
        ro.write_text('{"mcpServers":{}}\n', encoding="utf-8")
        import ctypes

        ctypes.windll.kernel32.SetFileAttributesW(str(ro), 0x1)
        ok("T13_readonly_detect", _is_readonly(ro))
        try:
            save_config(servers, ro)
            ok("T14_readonly_block", False)
        except ConfigError:
            ok("T14_readonly_block", True)
        ctypes.windll.kernel32.SetFileAttributesW(str(ro), 0x80)

        save_prefs(
            {
                "recent_paths": [str(mcp), str(td / "missing.json")],
                "last_mcp_path": str(td / "missing.json"),
            }
        )
        removed = prune_invalid_recent_paths()
        ok(
            "T15_prune_paths",
            "missing.json" in "".join(removed) and str(mcp) in get_recent_paths(),
            removed,
        )

        baks = list_backups()
        ok("T16_list_baks", len(baks) >= 1, len(baks))
        restore_backup(baks[0].path, mcp)
        ok("T17_restore", mcp.exists())
        ok("T18_cleanup_noop", cleanup_old_backups(max_age_days=36500) == 0)

        info("smoke %s", "info")
        warn("smoke %s", "warn")
        error("smoke %s", "error")
        ok("T19_logger", True)

        set_language(LANG_ZH)
        ok("T20_i18n_zh", "Ctrl+S" in t("shortcut_hint"))
        set_language(LANG_EN)
        ok("T21_i18n_en", "save" in t("shortcut_hint").lower() or "Ctrl+S" in t("shortcut_hint"))
        set_language(LANG_ZH)

        load_theme()
        hot_reload_theme(THEME_LINEAR)
        ok("T22_theme_hot", get_theme() == THEME_LINEAR)
        ok("T23_repair_helper", repair_json_text('{"mcpServers": {').ok)

        import shutil as sh

        ok(
            "T24_cmd_detect",
            bool(sh.which(sys.executable) or Path(sys.executable).exists())
            and not bool(sh.which("___no_such___") or Path("___no_such___").exists()),
        )
    finally:
        ap._portable_override = None
        ap.app_root = orig_root  # type: ignore[method-assign]
        shutil.rmtree(td, ignore_errors=True)

    failed = [n for n, c, _ in results if not c]
    print("---")
    print(f"PASS {sum(1 for _, c, _ in results if c)}/{len(results)}")
    if failed:
        print("FAILED:", ", ".join(failed))
        return 1
    print("SMOKE_0.1.2_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
