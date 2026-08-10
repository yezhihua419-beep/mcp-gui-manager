# -*- coding: utf-8 -*-
"""
MCP-GUI-Manager 入口。
主题切换改为热重载，不再重建窗口。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> None:
    from ui.theme import apply_app_theme, load_theme
    from ui.main_window import MainWindow
    from utils.app_paths import ensure_app_dirs
    from utils.i18n import load_language
    from utils.logger import info

    ensure_app_dirs()
    load_language()
    load_theme()
    apply_app_theme()
    info("app start")
    app = MainWindow()
    app.mainloop()
    info("app exit")


if __name__ == "__main__":
    main()
