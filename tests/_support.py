# -*- coding: utf-8 -*-
"""测试隔离工具：把应用数据目录指向临时 portable 目录，避免碰用户真实 prefs/备份/日志。"""

from __future__ import annotations

import contextlib
import shutil
import tempfile
from pathlib import Path
from typing import Iterator

import utils.app_paths as ap


@contextlib.contextmanager
def isolated_app() -> Iterator[tuple[Path, Path]]:
    td = Path(tempfile.mkdtemp(prefix="mcm_test_"))
    portable = td / "portable"
    portable.mkdir(parents=True, exist_ok=True)
    orig_root = ap.app_root
    orig_override = ap._portable_override
    ap._portable_override = True
    ap.app_root = lambda: portable  # type: ignore[assignment]
    ap.ensure_app_dirs()
    try:
        yield td, portable
    finally:
        ap.app_root = orig_root  # type: ignore[assignment]
        ap._portable_override = orig_override
        shutil.rmtree(td, ignore_errors=True)