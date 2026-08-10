# -*- coding: utf-8 -*-
"""检测/重启本机 AI 客户端进程（按当前管理的配置路径识别，不写死 Cursor）。"""

from __future__ import annotations

import os
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Callable

from utils.client_catalog import CLIENT_CATALOG, ClientDef, client_by_id
from utils.client_detect import identify_client_for_path

_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _tasklist_text() -> str:
    try:
        return subprocess.check_output(
            ["tasklist", "/FO", "CSV", "/NH"],
            creationflags=_CREATE_NO_WINDOW,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
        ).lower()
    except Exception:  # noqa: BLE001
        return ""


def process_images_for_client(client_id: str) -> tuple[str, ...]:
    """taskkill /IM 用的进程映像名。"""
    cdef = client_by_id(client_id)
    if not cdef:
        return ()
    # 规范化：首字母大写风格 + 原样
    names: list[str] = []
    for pn in cdef.process_names:
        if not pn:
            continue
        names.append(pn)
        # Windows 常见 Title Case
        parts = pn.replace(".exe", "").split(" ")
        titled = " ".join(p[:1].upper() + p[1:] for p in parts if p) + ".exe"
        if titled.lower() not in {n.lower() for n in names}:
            names.append(titled)
    # 去重保序
    out: list[str] = []
    seen: set[str] = set()
    for n in names:
        k = n.lower()
        if k not in seen:
            seen.add(k)
            out.append(n)
    return tuple(out)


def is_client_running(client_id: str) -> bool:
    """指定客户端是否在跑。"""
    images = process_images_for_client(client_id)
    if not images:
        return False
    lower = _tasklist_text()
    if not lower:
        return False
    return any(im.lower() in lower for im in images)


def is_cursor_running() -> bool:
    """兼容旧调用。"""
    return is_client_running("cursor")


def wait_client_exit(
    client_id: str,
    on_exit: Callable[[], None],
    poll_sec: float = 2.0,
    cancel_event: threading.Event | None = None,
) -> threading.Thread:
    def _worker() -> None:
        while True:
            if cancel_event and cancel_event.is_set():
                return
            if not is_client_running(client_id):
                try:
                    on_exit()
                except Exception:  # noqa: BLE001
                    pass
                return
            time.sleep(poll_sec)

    t = threading.Thread(target=_worker, daemon=True)
    t.start()
    return t


def wait_cursor_exit(
    on_exit: Callable[[], None],
    poll_sec: float = 2.0,
    cancel_event: threading.Event | None = None,
) -> threading.Thread:
    return wait_client_exit("cursor", on_exit, poll_sec=poll_sec, cancel_event=cancel_event)


def _exe_candidates(client_id: str) -> list[Path]:
    cdef = client_by_id(client_id)
    local = os.environ.get("LOCALAPPDATA") or ""
    pf = os.environ.get("ProgramFiles") or r"C:\Program Files"
    pf86 = os.environ.get("ProgramFiles(x86)") or r"C:\Program Files (x86)"
    out: list[Path] = []
    if not cdef:
        return out
    if local:
        for folder in cdef.programs_folders:
            root = Path(local) / "Programs" / folder
            found = _find_exe(root, cdef)
            if found:
                out.append(found)
    for folder in cdef.program_files_folders:
        for base in (pf, pf86):
            found = _find_exe(Path(base) / folder, cdef)
            if found:
                out.append(found)
    # which
    for tip in ("cursor", "trae", "claude"):
        if tip in cdef.id or tip in cdef.family:
            w = shutil.which(tip)
            if w:
                out.append(Path(w))
    return out


def _find_exe(root: Path, cdef: ClientDef) -> Path | None:
    if not root.is_dir():
        return None
    for pn in cdef.process_names:
        cand = root / pn
        if cand.is_file():
            return cand
    try:
        for p in root.glob("*.exe"):
            low = p.name.lower()
            if any(k in low for k in cdef.registry_keywords):
                return p
    except OSError:
        pass
    return None


def restart_client(client_id: str) -> tuple[bool, str]:
    """结束对应客户端进程并尝试重新启动。"""
    images = process_images_for_client(client_id)
    if not images:
        return False, f"unknown client: {client_id}"

    killed_any = False
    for im in images:
        try:
            r = subprocess.run(
                ["taskkill", "/F", "/IM", im],
                capture_output=True,
                creationflags=_CREATE_NO_WINDOW,
                timeout=15,
            )
            if r.returncode == 0:
                killed_any = True
        except Exception:  # noqa: BLE001
            continue

    time.sleep(1.2)

    for exe in _exe_candidates(client_id):
        if not exe.exists():
            continue
        try:
            flags = 0
            if hasattr(subprocess, "DETACHED_PROCESS"):
                flags |= subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
            subprocess.Popen([str(exe)], creationflags=flags)
            return True, str(exe)
        except OSError as e:
            return False, str(e)

    if killed_any:
        return False, "process killed but exe not found — reopen manually"
    return False, "client exe not found"


def restart_cursor() -> tuple[bool, str]:
    return restart_client("cursor")


def restart_for_config_path(config_path: Path | None) -> tuple[bool, str]:
    cid, _, _ = identify_client_for_path(config_path)
    if cid in ("custom", "unknown"):
        return False, "custom path — restart the IDE manually"
    return restart_client(cid)
