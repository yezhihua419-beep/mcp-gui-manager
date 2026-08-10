# -*- coding: utf-8 -*-
"""窗口重建时暂存会话态（主题切换不丢当前选中）。仅内存，不写盘。"""

from __future__ import annotations

from typing import Any

_stash: dict[str, Any] = {}


def stash(**kwargs: Any) -> None:
    _stash.clear()
    _stash.update(kwargs)


def pop_stash() -> dict[str, Any]:
    data = dict(_stash)
    _stash.clear()
    return data
