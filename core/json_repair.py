# -*- coding: utf-8 -*-
"""
简易畸形 JSON 修复：去 BOM、补逗号、补括号、去尾逗号，再格式化。
仅用于用户手动改坏的配置急救，不保证语义正确。
"""

from __future__ import annotations

import json
import re
from typing import Any


class RepairResult:
    def __init__(self, ok: bool, text: str = "", data: Any = None, message: str = "") -> None:
        self.ok = ok
        self.text = text
        self.data = data
        self.message = message


def try_parse(text: str) -> Any | None:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def repair_json_text(raw: str) -> RepairResult:
    """尝试把损坏 JSON 修到可解析；成功返回格式化文本。"""
    if raw is None:
        return RepairResult(False, message="empty")

    text = raw.lstrip("\ufeff").strip()
    if not text:
        empty = {"mcpServers": {}}
        pretty = json.dumps(empty, ensure_ascii=False, indent=2) + "\n"
        return RepairResult(True, text=pretty, data=empty, message="empty→skeleton")

    direct = try_parse(text)
    if direct is not None:
        pretty = json.dumps(direct, ensure_ascii=False, indent=2) + "\n"
        return RepairResult(True, text=pretty, data=direct, message="already valid")

    candidate = text
    # 单引号 → 双引号（保守：仅键与简单字符串）
    candidate = re.sub(r"'([^'\\]*)'", r'"\1"', candidate)
    # 去掉对象/数组尾逗号
    candidate = re.sub(r",(\s*[}\]])", r"\1", candidate)
    # 简单补缺失逗号：}\s*{ 或 ]\s*" 等常见手滑
    candidate = re.sub(r"([}\]\"0-9true]|false|null)\s*\n\s*(\"|\{|\[)", r"\1,\n\2", candidate)

    # 括号平衡补全
    opens = candidate.count("{") - candidate.count("}")
    if opens > 0:
        candidate += "}" * opens
    opens_arr = candidate.count("[") - candidate.count("]")
    if opens_arr > 0:
        candidate += "]" * opens_arr

    parsed = try_parse(candidate)
    if parsed is None:
        # 再试一次：截到最后一个完整 } 
        last = candidate.rfind("}")
        if last > 0:
            parsed = try_parse(candidate[: last + 1])
            if parsed is not None:
                candidate = candidate[: last + 1]

    if parsed is None:
        return RepairResult(False, message="repair failed: still invalid JSON")

    # 若根不是对象，包一层
    if not isinstance(parsed, dict):
        return RepairResult(False, message="root is not an object after repair")

    if "mcpServers" not in parsed:
        parsed["mcpServers"] = {}

    pretty = json.dumps(parsed, ensure_ascii=False, indent=2) + "\n"
    return RepairResult(True, text=pretty, data=parsed, message="repaired")
