# -*- coding: utf-8 -*-
"""Cursor mcp.json 路径解析与多实例扫描。"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from utils.prefs import get_recent_paths, load_prefs


@dataclass
class McpPathCandidate:
    path: Path
    label: str
    kind: str  # standard / portable / custom / recent


def get_cursor_mcp_json_path() -> Path:
    """
    默认 Cursor 全局 MCP 配置路径。
    若偏好记录了 last_mcp_path 且文件存在，优先用它。
    """
    prefs = load_prefs()
    last = prefs.get("last_mcp_path")
    if last:
        p = Path(str(last))
        if p.exists():
            return p

    appdata = os.environ.get("APPDATA")
    if not appdata:
        appdata = str(Path.home() / "AppData" / "Roaming")
    return Path(appdata) / "Cursor" / "User" / "globalStorage" / "cursor.mcp" / "mcp.json"


def standard_mcp_path() -> Path:
    appdata = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    return Path(appdata) / "Cursor" / "User" / "globalStorage" / "cursor.mcp" / "mcp.json"


def ensure_parent_dir(file_path: Path) -> None:
    file_path.parent.mkdir(parents=True, exist_ok=True)


def scan_mcp_json_candidates() -> list[McpPathCandidate]:
    """
    扫描本机可能的 mcp.json：
    - 标准 Roaming Cursor
    - LOCALAPPDATA 下 Cursor 便携/多用户常见路径
    - 偏好里的常用路径
    去重，存在的优先排前。
    """
    seen: set[str] = set()
    out: list[McpPathCandidate] = []

    def _add(path: Path, label: str, kind: str) -> None:
        key = str(path.resolve()) if path.exists() else str(path)
        if key in seen:
            return
        seen.add(key)
        out.append(McpPathCandidate(path=path, label=label, kind=kind))

    std = standard_mcp_path()
    _add(std, "Cursor 标准版", "standard")

    local = os.environ.get("LOCALAPPDATA") or ""
    home = Path.home()
    suspects: list[tuple[Path, str, str]] = []
    if local:
        base = Path(local)
        suspects.extend(
            [
                (base / "Cursor" / "User" / "globalStorage" / "cursor.mcp" / "mcp.json", "Cursor Local", "portable"),
                (base / "Programs" / "cursor" / "resources" / "app" / "mcp.json", "Cursor 安装目录", "portable"),
            ]
        )
    suspects.extend(
        [
            (home / ".cursor" / "mcp.json", "用户目录 .cursor", "portable"),
            (home / "AppData" / "Roaming" / "Cursor" / "User" / "globalStorage" / "cursor.mcp" / "mcp.json", "Cursor Roaming", "standard"),
        ]
    )

    # 多用户：扫描其他用户 Roaming（能读则加；权限不足跳过）
    try:
        users = Path(os.environ.get("SystemDrive", "C:")) / "Users"
        if users.is_dir():
            for user_dir in users.iterdir():
                if not user_dir.is_dir():
                    continue
                p = user_dir / "AppData" / "Roaming" / "Cursor" / "User" / "globalStorage" / "cursor.mcp" / "mcp.json"
                if p.exists():
                    suspects.append((p, f"用户 {user_dir.name}", "standard"))
    except OSError:
        pass

    for path, label, kind in suspects:
        if path.exists():
            _add(path, label, kind)

    for recent in get_recent_paths():
        rp = Path(recent)
        _add(rp, "常用路径", "recent")

    # 存在的排前
    out.sort(key=lambda c: (0 if c.path.exists() else 1, c.label))
    return out
