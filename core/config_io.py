# -*- coding: utf-8 -*-
"""
mcp.json 读取 / 保存 / 备份 / 导入导出。
安全规则：写前强校验 + 三级备份；JSON 非法则拒绝写入，不覆盖原文件。
"""

from __future__ import annotations

import json
import re
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from core.json_repair import repair_json_text
from utils.backup_helper import make_timestamped_backup
from utils.i18n import t
from utils.logger import error as log_error
from utils.logger import info as log_info
from utils.logger import warn as log_warn
from utils.path_helper import ensure_parent_dir, get_cursor_mcp_json_path

# Cursor mcp.json 允许的服务字段（未知字段保留但不拦截）
_ALLOWED_SERVER_KEYS = {
    "command",
    "args",
    "env",
    "description",
    "disabled",
    "url",
    "transport",
    "headers",
    "cwd",
}
_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


class ConfigError(Exception):
    """配置读写相关错误（给 UI 弹窗用）。"""


@dataclass
class ValidationIssue:
    path: str  # 如 mcpServers.foo.command
    message: str


@dataclass
class ValidationResult:
    ok: bool
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def summary(self) -> str:
        if self.ok:
            return ""
        return "\n".join(f"· [{i.path}] {i.message}" for i in self.issues)


def _normalize_server_entry(name: str, raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raw = {}
    env = raw.get("env") or {}
    if not isinstance(env, dict):
        env = {}
    args = raw.get("args") or []
    if isinstance(args, str):
        args = [args] if args.strip() else []
    elif not isinstance(args, list):
        args = []
    entry = {
        "name": name,
        "command": str(raw.get("command") or ""),
        "args": [str(a) for a in args],
        "env": {str(k): str(v) for k, v in env.items()},
        "description": str(raw.get("description") or ""),
        "disabled": bool(raw.get("disabled", False)),
    }
    # 透传可选官方字段
    for key in ("url", "transport", "headers", "cwd"):
        if key in raw and raw[key] is not None:
            entry[key] = raw[key]
    return entry


def normalize_server_entry(name: str, raw: Any) -> dict[str, Any]:
    """公开规范化入口（导入合并等复用）。"""
    return _normalize_server_entry(name, raw)


def _to_file_entry(server: dict[str, Any]) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "command": server.get("command") or "",
    }
    # url/transport 型服务可额外携带
    for key in ("url", "transport", "cwd"):
        if server.get(key):
            entry[key] = server[key]
    if server.get("headers") and isinstance(server["headers"], dict):
        entry["headers"] = dict(server["headers"])
    args = server.get("args") or []
    if args:
        entry["args"] = list(args)
    env = server.get("env") or {}
    if env:
        entry["env"] = dict(env)
    desc = (server.get("description") or "").strip()
    if desc:
        entry["description"] = desc
    if server.get("disabled"):
        entry["disabled"] = True
    return entry


def empty_config() -> dict[str, Any]:
    return {"mcpServers": {}}


def validate_document_detailed(doc: dict[str, Any]) -> ValidationResult:
    """写入前：JSON 可序列化 + Cursor 结构校验。"""
    issues: list[ValidationIssue] = []
    if not isinstance(doc, dict):
        return ValidationResult(False, [ValidationIssue("$", t("cfg_doc_obj"))])

    if "mcpServers" not in doc:
        issues.append(ValidationIssue("mcpServers", t("cfg_no_servers")))
        return ValidationResult(False, issues)

    servers = doc["mcpServers"]
    if not isinstance(servers, dict):
        issues.append(ValidationIssue("mcpServers", t("cfg_servers_obj")))
        return ValidationResult(False, issues)

    for name, raw in servers.items():
        npath = f"mcpServers.{name}"
        if not isinstance(name, str) or not name.strip():
            issues.append(ValidationIssue(npath, t("cfg_bad_name")))
            continue
        if not _NAME_RE.match(name):
            issues.append(ValidationIssue(npath, t("cfg_name_charset", name=name)))
        if not isinstance(raw, dict):
            issues.append(ValidationIssue(npath, t("cfg_server_obj", name=name)))
            continue

        command = raw.get("command")
        if command is not None and not isinstance(command, str):
            issues.append(ValidationIssue(f"{npath}.command", t("cfg_command_str")))
        # command/url 都空：结构上允许（草稿），由 UI 二次确认
        if "args" in raw and raw["args"] is not None and not isinstance(raw["args"], list):
            issues.append(ValidationIssue(f"{npath}.args", t("cfg_args_list")))
        elif isinstance(raw.get("args"), list):
            for i, a in enumerate(raw["args"]):
                if not isinstance(a, (str, int, float, bool)):
                    issues.append(ValidationIssue(f"{npath}.args[{i}]", t("cfg_arg_scalar")))
        if "env" in raw and raw["env"] is not None and not isinstance(raw["env"], dict):
            issues.append(ValidationIssue(f"{npath}.env", t("cfg_env_obj")))
        if "disabled" in raw and raw["disabled"] is not None and not isinstance(raw["disabled"], bool):
            issues.append(ValidationIssue(f"{npath}.disabled", t("cfg_disabled_bool")))
        if "transport" in raw and raw["transport"] is not None:
            if not isinstance(raw["transport"], str):
                issues.append(ValidationIssue(f"{npath}.transport", t("cfg_transport_str")))

    try:
        json.dumps(doc, ensure_ascii=False)
    except (TypeError, ValueError) as e:
        issues.append(ValidationIssue("$", t("cfg_ser_fail", e=e)))

    return ValidationResult(ok=len(issues) == 0, issues=issues)


def validate_document(doc: dict[str, Any]) -> None:
    result = validate_document_detailed(doc)
    if not result.ok:
        raise ConfigError(result.summary or t("cfg_no_servers"))


def load_config(path: Path | None = None) -> dict[str, list[dict[str, Any]]]:
    path = path or get_cursor_mcp_json_path()
    if not path.exists():
        raise ConfigError(t("cfg_missing", path=path))

    try:
        text = path.read_text(encoding="utf-8")
    except PermissionError as e:
        raise ConfigError(t("cfg_read_perm", path=path)) from e
    except OSError as e:
        raise ConfigError(t("cfg_read_fail", e=e)) from e

    try:
        data = json.loads(text) if text.strip() else empty_config()
    except json.JSONDecodeError as e:
        log_error("bad json on load: %s", e)
        raise ConfigError(t("cfg_bad_json", path=path, e=e)) from e

    if not isinstance(data, dict):
        raise ConfigError(t("cfg_root_obj"))

    servers_raw = data.get("mcpServers")
    if servers_raw is None:
        servers_raw = {}
    if not isinstance(servers_raw, dict):
        raise ConfigError(t("cfg_servers_obj"))

    servers = [_normalize_server_entry(n, v) for n, v in servers_raw.items()]
    servers.sort(key=lambda s: s["name"].lower())
    log_info("loaded %s servers from %s", len(servers), path)
    return {"servers": servers, "path": path, "raw": data}


def build_mcp_document(servers: list[dict[str, Any]]) -> dict[str, Any]:
    mcp_servers: dict[str, Any] = {}
    for s in servers:
        name = (s.get("name") or "").strip()
        if not name:
            continue
        mcp_servers[name] = _to_file_entry(s)
    return {"mcpServers": mcp_servers}


def _is_readonly(path: Path) -> bool:
    if not path.exists():
        return False
    try:
        import ctypes

        attrs = ctypes.windll.kernel32.GetFileAttributesW(str(path))  # type: ignore[attr-defined]
        if attrs != -1 and (attrs & 0x1):
            return True
    except Exception:  # noqa: BLE001
        pass
    try:
        with path.open("a", encoding="utf-8"):
            return False
    except OSError:
        return True


def save_config(
    servers: list[dict[str, Any]],
    path: Path | None = None,
    backup_note: str = "",
) -> Path | None:
    """
    保存配置：强校验 → 三级备份（可带备注）→ 写入 → 二次读回校验。
    返回应用 backup/ 下的备份路径（若原文件不存在则为 None）。
    """
    path = path or get_cursor_mcp_json_path()
    doc = build_mcp_document(servers)
    result = validate_document_detailed(doc)
    if not result.ok:
        log_warn("save blocked by validation: %s", result.summary)
        raise ConfigError(result.summary)

    if _is_readonly(path):
        raise ConfigError(t("cfg_readonly", path=path))

    ensure_parent_dir(path)
    backup_path = None
    if path.exists():
        try:
            existing = path.read_text(encoding="utf-8")
            if existing.strip():
                json.loads(existing)
        except json.JSONDecodeError as e:
            log_error("disk corrupt, refuse overwrite: %s", e)
            raise ConfigError(t("cfg_disk_corrupt", e=e)) from e
        except PermissionError as e:
            raise ConfigError(t("cfg_read_exist_perm", path=path)) from e

        try:
            backup_path = make_timestamped_backup(path, note=backup_note)
        except OSError as e:
            raise ConfigError(t("cfg_backup_fail", e=e)) from e

    payload = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    try:
        path.write_text(payload, encoding="utf-8")
    except PermissionError as e:
        raise ConfigError(t("cfg_write_perm", path=path)) from e
    except OSError as e:
        raise ConfigError(t("cfg_write_fail", e=e)) from e

    # 二次写入校验：读回对比，防止残缺写入
    try:
        back = json.loads(path.read_text(encoding="utf-8"))
        if back != doc:
            log_error("post-write verify mismatch: %s", path)
            raise ConfigError(t("cfg_verify_fail", path=path))
    except json.JSONDecodeError as e:
        raise ConfigError(t("cfg_verify_fail", path=path)) from e

    log_info("saved config to %s (backup=%s)", path, backup_path)
    return backup_path


def create_initial_config(path: Path | None = None) -> Path:
    path = path or get_cursor_mcp_json_path()
    if path.exists():
        raise ConfigError(t("cfg_exists", path=path))
    ensure_parent_dir(path)
    doc = empty_config()
    validate_document(doc)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def export_servers(servers: list[dict[str, Any]], export_path: Path) -> None:
    doc = build_mcp_document(servers)
    validate_document(doc)
    try:
        export_path.write_text(
            json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except OSError as e:
        raise ConfigError(t("cfg_export_fail", e=e)) from e


def import_merge(
    servers: list[dict[str, Any]],
    import_path: Path,
    mcp_path: Path | None = None,
) -> tuple[list[dict[str, Any]], Path | None]:
    mcp_path = mcp_path or get_cursor_mcp_json_path()
    try:
        text = import_path.read_text(encoding="utf-8")
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise ConfigError(t("cfg_import_bad_json", e=e)) from e
    except OSError as e:
        raise ConfigError(t("cfg_import_read", e=e)) from e

    if not isinstance(data, dict):
        raise ConfigError(t("cfg_import_root"))
    incoming = data.get("mcpServers")
    if not isinstance(incoming, dict):
        raise ConfigError(t("cfg_import_servers"))

    merged_map: dict[str, dict[str, Any]] = {
        s["name"]: deepcopy(s) for s in servers if s.get("name")
    }
    for name, raw in incoming.items():
        merged_map[str(name)] = _normalize_server_entry(str(name), raw)

    merged = sorted(merged_map.values(), key=lambda s: s["name"].lower())
    backup = save_config(merged, path=mcp_path)
    return merged, backup


def try_repair_file(path: Path, write: bool = False) -> tuple[bool, str, str]:
    """
    修复畸形 JSON。
    返回 (ok, message, repaired_text)。
    write=True 时：先备份再写回（仅当修复成功）。
    """
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as e:
        return False, str(e), ""

    result = repair_json_text(raw)
    if not result.ok:
        return False, result.message, ""

    # 结构再校验
    if isinstance(result.data, dict):
        vr = validate_document_detailed(result.data)
        if not vr.ok:
            # 修复后仍结构不合规则允许写骨架+原 mcpServers 尽力保留
            log_warn("repaired json still has structure issues: %s", vr.summary)

    if write:
        try:
            if path.exists():
                make_timestamped_backup(path)
            path.write_text(result.text, encoding="utf-8")
        except OSError as e:
            return False, str(e), result.text

    return True, result.message, result.text
