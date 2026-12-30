# -*- coding: utf-8 -*-
"""
三级备份 + 备注 / 筛选 / 清理。
"""

from __future__ import annotations

import hashlib
import json
import shutil
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from utils.app_paths import backup_dir
from utils.constants import DEFAULT_BACKUP_MAX_AGE_DAYS, MAX_BACKUPS
from utils.prefs import get_backup_max_age_days

_SIDECAR_KEEP = 5


@dataclass
class BackupInfo:
    path: Path
    stamp: str
    sha8: str
    size: int
    mtime: float
    note: str = ""

    @property
    def label(self) -> str:
        dt = datetime.fromtimestamp(self.mtime).strftime("%Y-%m-%d %H:%M:%S")
        base = f"{dt}  ·  {self.sha8}  ·  {self.size}B"
        if self.note:
            return f"{base}  ·  {self.note}"
        return base


def _file_sha8(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:8]


def _note_path(backup_path: Path) -> Path:
    return backup_path.with_suffix(backup_path.suffix + ".note")


def set_backup_note(backup_path: Path, note: str) -> None:
    note = (note or "").strip()
    np = _note_path(backup_path)
    if not note:
        try:
            np.unlink(missing_ok=True)
        except OSError:
            pass
        return
    try:
        np.write_text(note, encoding="utf-8")
    except OSError:
        pass


def get_backup_note(backup_path: Path) -> str:
    np = _note_path(backup_path)
    try:
        if np.exists():
            return np.read_text(encoding="utf-8").strip()
    except OSError:
        pass
    return ""


def make_timestamped_backup(source: Path, note: str = "") -> Path | None:
    if not source.exists() or not source.is_file():
        return None

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    sha8 = _file_sha8(source)
    dest_dir = backup_dir()
    dest = dest_dir / f"mcp_{stamp}_{sha8}.json"
    shutil.copy2(source, dest)
    if note:
        set_backup_note(dest, note)

    try:
        side = source.with_name(f"{source.name}.bak_{stamp}")
        shutil.copy2(source, side)
        _prune_side_backups(source)
    except OSError:
        pass

    # 自动清理遵循用户偏好天数（不再固定 30 天）
    prune_backups(max_age_days=get_backup_max_age_days())
    return dest


def _prune_side_backups(source: Path, keep: int = _SIDECAR_KEEP) -> None:
    """配置目录旁的 mcp.json.bak_* 旁路备份只保留最新 keep 份，避免无限增长。"""
    try:
        sides = sorted(
            source.parent.glob(f"{source.name}.bak_*"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
    except OSError:
        return
    for old in sides[keep:]:
        try:
            old.unlink(missing_ok=True)
        except OSError:
            continue


def prune_backups(
    keep: int = MAX_BACKUPS,
    max_age_days: int = DEFAULT_BACKUP_MAX_AGE_DAYS,
) -> int:
    d = backup_dir()
    files = sorted(d.glob("mcp_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    removed = 0
    cutoff = datetime.now() - timedelta(days=max_age_days)

    for i, path in enumerate(files):
        try:
            mtime = datetime.fromtimestamp(path.stat().st_mtime)
            if mtime < cutoff or i >= keep:
                _note_path(path).unlink(missing_ok=True)
                path.unlink(missing_ok=True)
                removed += 1
        except OSError:
            continue
    return removed


def cleanup_old_backups(max_age_days: int = DEFAULT_BACKUP_MAX_AGE_DAYS) -> int:
    """仅按天数清理（忽略数量上限），供 UI「一键清理」。"""
    d = backup_dir()
    cutoff = datetime.now() - timedelta(days=max_age_days)
    removed = 0
    for path in d.glob("mcp_*.json"):
        try:
            if datetime.fromtimestamp(path.stat().st_mtime) < cutoff:
                _note_path(path).unlink(missing_ok=True)
                path.unlink(missing_ok=True)
                removed += 1
        except OSError:
            continue
    return removed


def list_backups(keyword: str = "", date_prefix: str = "") -> list[BackupInfo]:
    """
    列出备份。keyword 匹配备注/文件名；date_prefix 如 20260810 或 2026-08-10。
    """
    d = backup_dir()
    out: list[BackupInfo] = []
    kw = (keyword or "").strip().lower()
    dp = (date_prefix or "").strip().replace("-", "")

    for path in sorted(d.glob("mcp_*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        name = path.stem
        parts = name.split("_")
        stamp = "_".join(parts[1:3]) if len(parts) >= 3 else name
        sha8 = parts[-1] if len(parts) >= 4 else "?"
        note = get_backup_note(path)
        try:
            st = path.stat()
            info = BackupInfo(
                path=path,
                stamp=stamp,
                sha8=sha8,
                size=st.st_size,
                mtime=st.st_mtime,
                note=note,
            )
        except OSError:
            continue

        if dp and dp not in stamp.replace("_", "") and dp not in datetime.fromtimestamp(info.mtime).strftime("%Y%m%d"):
            continue
        if kw:
            blob = f"{info.label} {path.name} {note}".lower()
            if kw not in blob:
                continue
        out.append(info)
    return out


def restore_backup(backup_path: Path, target: Path) -> Path | None:
    if not backup_path.exists():
        raise FileNotFoundError(str(backup_path))
    text = backup_path.read_text(encoding="utf-8")
    json.loads(text)

    snap = None
    if target.exists():
        snap = make_timestamped_backup(target, note="before-restore")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(backup_path, target)
    return snap
