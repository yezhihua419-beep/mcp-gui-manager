# -*- coding: utf-8 -*-
"""本机偏好：语言、主题、窗口、路径快捷列表、便携开关等。不上传、不改 mcp.json。"""

from __future__ import annotations

import json
from typing import Any

from utils.app_paths import prefs_file


def prefs_path():
    return prefs_file()


def load_prefs() -> dict[str, Any]:
    path = prefs_file()
    try:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:  # noqa: BLE001
        pass
    return {}


def save_prefs(updates: dict[str, Any]) -> None:
    """合并写入偏好。"""
    data = load_prefs()
    data.update(updates)
    path = prefs_file()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except OSError:
        pass


def get_recent_paths() -> list[str]:
    data = load_prefs()
    paths = data.get("recent_paths") or []
    if not isinstance(paths, list):
        return []
    return [str(p) for p in paths if p]


def add_recent_path(path: str, limit: int = 8) -> None:
    paths = get_recent_paths()
    path = str(path)
    paths = [p for p in paths if p != path]
    paths.insert(0, path)
    save_prefs({"recent_paths": paths[:limit], "last_mcp_path": path})


def prune_invalid_recent_paths() -> list[str]:
    """移除不存在的收藏路径，返回被清理列表。"""
    from pathlib import Path

    kept: list[str] = []
    removed: list[str] = []
    for p in get_recent_paths():
        if Path(p).exists():
            kept.append(p)
        else:
            removed.append(p)
    if removed:
        data = {"recent_paths": kept}
        last = load_prefs().get("last_mcp_path")
        if last and str(last) in removed:
            data["last_mcp_path"] = kept[0] if kept else ""
        save_prefs(data)
    return removed


def get_backup_max_age_days() -> int:
    from utils.constants import DEFAULT_BACKUP_MAX_AGE_DAYS

    data = load_prefs()
    try:
        return int(data.get("backup_max_age_days") or DEFAULT_BACKUP_MAX_AGE_DAYS)
    except (TypeError, ValueError):
        return DEFAULT_BACKUP_MAX_AGE_DAYS


def get_window_geometry() -> dict[str, Any]:
    data = load_prefs()
    geo = data.get("window") or {}
    return geo if isinstance(geo, dict) else {}


def save_window_geometry(
    width: int,
    height: int,
    *,
    topmost: bool = False,
    list_collapsed: bool = False,
) -> None:
    save_prefs(
        {
            "window": {
                "width": int(width),
                "height": int(height),
                "topmost": bool(topmost),
                "list_collapsed": bool(list_collapsed),
            }
        }
    )
