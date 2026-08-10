# -*- coding: utf-8 -*-
"""本地分级日志：INFO / WARN / ERROR，仅写磁盘，不上传。"""

from __future__ import annotations

import logging
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path

from utils.app_paths import logs_dir
from utils.constants import LOG_BACKUP_COUNT, LOG_MAX_BYTES

_initialized = False
_logger: logging.Logger | None = None


def get_logger(name: str = "mcp-gui") -> logging.Logger:
    global _initialized, _logger
    if _logger is not None and _initialized:
        return logging.getLogger(name)

    root = logging.getLogger("mcp-gui")
    if not _initialized:
        root.setLevel(logging.INFO)
        root.handlers.clear()
        log_path = logs_dir() / f"app_{datetime.now().strftime('%Y%m%d')}.log"
        try:
            handler = RotatingFileHandler(
                log_path, maxBytes=LOG_MAX_BYTES, backupCount=LOG_BACKUP_COUNT, encoding="utf-8"
            )
            handler.setFormatter(
                logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
            )
            root.addHandler(handler)
        except OSError:
            # 写盘失败时静默：仍可给 UI 用
            pass
        _initialized = True
        _logger = root
    return logging.getLogger(name)


def info(msg: str, *args: object, **kwargs: object) -> None:
    # 兼容 logging 的 "%s" % args 写法
    get_logger().info(msg, *args, **kwargs)


def warn(msg: str, *args: object, **kwargs: object) -> None:
    get_logger().warning(msg, *args, **kwargs)


def error(msg: str, *args: object, **kwargs: object) -> None:
    get_logger().error(msg, *args, **kwargs)


def test_log_path() -> Path:
    """连通性测试专用日志文件路径。"""
    return logs_dir() / f"test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
