# -*- coding: utf-8 -*-
"""全局常量：路径名、备份策略、协议等集中于此，避免四处翻代码。"""

from __future__ import annotations

APP_NAME = "MCP-GUI-Manager"
APP_VERSION = "0.1.6"

# 备份
MAX_BACKUPS = 30
DEFAULT_BACKUP_MAX_AGE_DAYS = 30

# 日志
LOG_MAX_BYTES = 5_000_000
LOG_BACKUP_COUNT = 5

# MCP 握手
MCP_PROTOCOL_VERSION = "2024-11-05"
DEFAULT_TEST_TIMEOUT_SEC = 12

# 批量删除二次确认阈值
BATCH_DELETE_CONFIRM_MIN = 3
