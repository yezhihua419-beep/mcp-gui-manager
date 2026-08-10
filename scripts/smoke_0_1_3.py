# -*- coding: utf-8 -*-
"""
0.1.3 虚拟冒烟：探测/空白配置/动态客户端文案。
不改真实 mcp.json；不重启本机 IDE。
用法：
  .venv\\Scripts\\python.exe scripts\\smoke_0_1_3.py
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)


def main() -> int:
    from utils.client_detect import (
        create_empty_mcp_config,
        current_client_label,
        detect_clients,
        identify_client_for_path,
    )
    from utils.i18n import _STRINGS, set_language, t
    from utils.process_helper import process_images_for_client, restart_for_config_path

    fails: list[str] = []

    def check(name: str, cond: bool, detail: object = "") -> None:
        print(("PASS" if cond else "FAIL"), "-", name, detail if detail != "" else "")
        if not cond:
            fails.append(name)

    td = Path(tempfile.mkdtemp(prefix="mcp013_"))
    cfg = td / "User" / "globalStorage" / "cursor.mcp" / "mcp.json"
    create_empty_mcp_config(cfg)
    data = json.loads(cfg.read_text(encoding="utf-8"))
    check("empty_create", cfg.exists() and "mcpServers" in data)
    try:
        create_empty_mcp_config(cfg)
        check("empty_no_overwrite", False, "should raise")
    except FileExistsError:
        check("empty_no_overwrite", True)

    cases = [
        (r"C:/Users/x/AppData/Roaming/Cursor/User/globalStorage/cursor.mcp/mcp.json", "cursor"),
        (r"C:/Users/x/AppData/Roaming/Trae CN/User/mcp.json", "trae_cn"),
        (r"C:/Users/x/AppData/Roaming/TRAE SOLO CN/User/mcp.json", "trae_solo_cn"),
        (r"C:/Users/x/AppData/Roaming/Claude/claude_desktop_config.json", "claude"),
        (r"D:/custom/foo/mcp.json", "custom"),
    ]
    for p, expect in cases:
        cid, zh, fam = identify_client_for_path(Path(p))
        check(f"id_{expect}", cid == expect, (cid, zh, fam))
        _id, label = current_client_label(Path(p), lang="zh")
        if expect == "cursor":
            check(f"label_{expect}", label == "Cursor", label)
        else:
            check(f"label_{expect}", bool(label) and "Cursor" not in label, label)

    client_keys = [
        (lang, k) for lang, table in _STRINGS.items() for k, v in table.items() if "{client}" in v
    ]
    bad: list[str] = []
    for lang, k in client_keys:
        set_language(lang)
        s = t(k, client="TRAE SOLO CN", name="demo", path="P")
        if "Cursor" in s or "{client}" in s:
            bad.append(f"{lang}:{k}")
            print("FAIL i18n", lang, k, repr(s[:120]))
    check("i18n_client_keys", not bad, f"keys={len(client_keys)} bad={bad}")

    set_language("zh")
    for k in ("app_title", "no_config_body", "wizard_step1", "wizard_step3_body", "test_advice_ok"):
        s = t(k, path="X")
        check(f"neutral_{k}", "Cursor" not in s, s[:60].replace("\n", " / "))

    items = detect_clients()
    check("detect_runs", isinstance(items, list) and len(items) >= 1, f"n={len(items)}")
    for it in items[:10]:
        check(f"detect_{it.client_id}", bool(it.name_zh), f"{it.confidence} exists={it.config_exists}")

    imgs = process_images_for_client("trae_solo_cn")
    check("proc_images_trae", len(imgs) >= 1, imgs)
    check("restart_fn", callable(restart_for_config_path))

    print("---")
    if fails:
        print("SMOKE_0.1.3_FAIL", fails)
        return 1
    print("SMOKE_0.1.3_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
