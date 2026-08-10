# -*- coding: utf-8 -*-
"""
统一本机数据目录。
默认：%LOCALAPPDATA%\\MCP-GUI-Manager\\
便携模式：exe/脚本同级 portable/（由 prefs 或旁路 portable.flag 开启）
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

_APP_DIR_NAME = "MCP-GUI-Manager"
_portable_override: bool | None = None


def _exe_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def portable_flag_path() -> Path:
    return _exe_dir() / "portable.flag"


def is_portable() -> bool:
    """便携优先：显式覆盖 > portable.flag > prefs.portable。"""
    global _portable_override
    if _portable_override is not None:
        return _portable_override
    if portable_flag_path().exists():
        return True
    # 避免循环：prefs 依赖本模块，这里只读原始文件
    try:
        raw = _default_local_root() / "prefs.json"
        if raw.exists():
            import json

            data = json.loads(raw.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("portable"):
                return True
    except Exception:  # noqa: BLE001
        pass
    # 便携目录下的 prefs
    try:
        import json

        p = _exe_dir() / "portable" / "prefs.json"
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("portable"):
                return True
    except Exception:  # noqa: BLE001
        pass
    return False


def set_portable(enabled: bool, persist_flag: bool = True) -> None:
    """运行时切换便携模式；persist_flag 时写/删 portable.flag。"""
    global _portable_override
    _portable_override = bool(enabled)
    flag = portable_flag_path()
    if persist_flag:
        try:
            if enabled:
                flag.write_text("1\n", encoding="utf-8")
            elif flag.exists():
                flag.unlink()
        except OSError:
            pass


def _default_local_root() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(base) / _APP_DIR_NAME


def app_root() -> Path:
    if is_portable():
        return _exe_dir() / "portable"
    return _default_local_root()


def ensure_app_dirs() -> Path:
    root = app_root()
    for sub in ("backup", "templates", "logs", "cache"):
        (root / sub).mkdir(parents=True, exist_ok=True)
    return root


def prefs_file() -> Path:
    ensure_app_dirs()
    return app_root() / "prefs.json"


def backup_dir() -> Path:
    ensure_app_dirs()
    return app_root() / "backup"


def templates_dir() -> Path:
    ensure_app_dirs()
    return app_root() / "templates"


def logs_dir() -> Path:
    ensure_app_dirs()
    return app_root() / "logs"


def cache_dir() -> Path:
    ensure_app_dirs()
    return app_root() / "cache"
