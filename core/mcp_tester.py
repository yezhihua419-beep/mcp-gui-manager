# -*- coding: utf-8 -*-
"""
MCP 连通性测试：分步诊断 + JSON-RPC initialize 握手。
纯本地，不发起网络请求（MCP 进程本身若访问网络不在本工具控制范围）。
"""

from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from utils.constants import APP_VERSION, DEFAULT_TEST_TIMEOUT_SEC, MCP_PROTOCOL_VERSION
from utils.i18n import t
from utils.logger import test_log_path

LogFn = Callable[[str], None]


@dataclass
class StepResult:
    key: str
    ok: bool
    detail: str


@dataclass
class TestResult:
    status: str  # ok / start_failed / timeout / bad_params / not_found / permission / port
    detail: str
    steps: list[StepResult] = field(default_factory=list)
    advice: str = ""
    log_text: str = ""


DEFAULT_TIMEOUT_SEC = DEFAULT_TEST_TIMEOUT_SEC
_TEST_LOG_KEEP = 30


def _build_initialize_request() -> str:
    msg = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": MCP_PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": "mcp-gui-manager", "version": APP_VERSION},
        },
    }
    return json.dumps(msg, ensure_ascii=False) + "\n"


def diagnose_mcp_server(
    server: dict[str, Any],
    mcp_path: Path | None = None,
    log: LogFn | None = None,
    timeout_sec: float = DEFAULT_TIMEOUT_SEC,
) -> TestResult:
    """分步：文件存在 → JSON 合法 → 命令可执行 → 通信握手。"""
    lines: list[str] = []
    steps: list[StepResult] = []

    def _log(msg: str) -> None:
        lines.append(msg)
        if log:
            log(msg)

    # 1) 配置文件
    if mcp_path is not None:
        exists = mcp_path.exists()
        steps.append(
            StepResult("file", exists, t("diag_file_ok", path=mcp_path) if exists else t("diag_file_missing", path=mcp_path))
        )
        _log(steps[-1].detail)
        if exists:
            try:
                json.loads(mcp_path.read_text(encoding="utf-8"))
                steps.append(StepResult("json", True, t("diag_json_ok")))
            except Exception as e:  # noqa: BLE001
                steps.append(StepResult("json", False, t("diag_json_bad", e=e)))
                _log(steps[-1].detail)
                text = "\n".join(lines)
                _persist_test_log(text)
                return TestResult(
                    "bad_params",
                    steps[-1].detail,
                    steps=steps,
                    advice=t("test_advice_bad_params"),
                    log_text=text,
                )
            _log(steps[-1].detail)

    # 2) 参数
    command = (server.get("command") or "").strip()
    if not command:
        steps.append(StepResult("command", False, t("test_cmd_empty")))
        _log(steps[-1].detail)
        text = "\n".join(lines)
        _persist_test_log(text)
        return TestResult(
            "bad_params",
            steps[-1].detail,
            steps=steps,
            advice=t("test_advice_bad_params"),
            log_text=text,
        )

    args = server.get("args") or []
    if not isinstance(args, list):
        steps.append(StepResult("command", False, t("test_args_bad")))
        _log(steps[-1].detail)
        text = "\n".join(lines)
        _persist_test_log(text)
        return TestResult("bad_params", steps[-1].detail, steps=steps, advice=t("test_advice_bad_params"), log_text=text)

    env_extra = server.get("env") or {}
    if not isinstance(env_extra, dict):
        steps.append(StepResult("command", False, t("test_env_bad")))
        _log(steps[-1].detail)
        text = "\n".join(lines)
        _persist_test_log(text)
        return TestResult("bad_params", steps[-1].detail, steps=steps, advice=t("test_advice_bad_params"), log_text=text)

    # 3) 命令可执行
    resolved = shutil.which(command) or (command if Path(command).exists() else None)
    if not resolved:
        steps.append(StepResult("exec", False, t("test_not_found", command=command)))
        _log(steps[-1].detail)
        text = "\n".join(lines)
        _persist_test_log(text)
        return TestResult(
            "not_found",
            steps[-1].detail,
            steps=steps,
            advice=t("test_advice_not_found"),
            log_text=text,
        )
    steps.append(StepResult("exec", True, t("diag_exec_ok", command=resolved)))
    _log(steps[-1].detail)

    # 4) 握手
    result = _handshake(server, command, args, env_extra, timeout_sec, _log)
    steps.append(StepResult("handshake", result.status == "ok", result.detail))
    text = "\n".join(lines)
    result.steps = steps
    result.log_text = text
    if not result.advice:
        result.advice = _advice_for(result.status)
    _persist_test_log(text)
    return result


def test_mcp_server(
    server: dict[str, Any],
    log: LogFn | None = None,
    timeout_sec: float = DEFAULT_TIMEOUT_SEC,
    mcp_path: Path | None = None,
) -> TestResult:
    """兼容旧调用：走分步诊断。"""
    return diagnose_mcp_server(server, mcp_path=mcp_path, log=log, timeout_sec=timeout_sec)


def _advice_for(status: str) -> str:
    mapping = {
        "ok": "test_advice_ok",
        "start_failed": "test_advice_start_failed",
        "timeout": "test_advice_timeout",
        "bad_params": "test_advice_bad_params",
        "not_found": "test_advice_not_found",
        "permission": "test_advice_permission",
        "port": "test_advice_port",
    }
    return t(mapping.get(status, "test_advice_default"))


def _handshake(
    server: dict[str, Any],
    command: str,
    args: list[Any],
    env_extra: dict[str, Any],
    timeout_sec: float,
    _log: Callable[[str], None],
) -> TestResult:
    env = os.environ.copy()
    for k, v in env_extra.items():
        env[str(k)] = str(v)

    cmdline = [command] + [str(a) for a in args]
    _log(t("test_start_cmd", cmd=" ".join(cmdline)))
    _log(t("test_timeout_sec", sec=timeout_sec))

    try:
        proc = subprocess.Popen(
            cmdline,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
    except FileNotFoundError:
        return TestResult("not_found", t("test_not_found", command=command), advice=t("test_advice_not_found"))
    except PermissionError as e:
        return TestResult("permission", t("test_cannot_start", e=e), advice=t("test_advice_permission"))
    except OSError as e:
        msg = str(e).lower()
        if "address already in use" in msg or "10048" in msg:
            return TestResult("port", t("test_cannot_start", e=e), advice=t("test_advice_port"))
        return TestResult("start_failed", t("test_cannot_start", e=e), advice=t("test_advice_start_failed"))
    except Exception as e:  # noqa: BLE001
        return TestResult("start_failed", t("test_start_exc", e=e), advice=t("test_advice_start_failed"))

    payload = _build_initialize_request()
    try:
        assert proc.stdin is not None
        proc.stdin.write(payload)
        proc.stdin.flush()
        _log(t("test_sent"))
    except Exception as e:  # noqa: BLE001
        _safe_kill(proc)
        _close_pipes(proc)
        return TestResult("start_failed", t("test_stdin_fail", e=e), advice=t("test_advice_start_failed"))

    # 单个常驻读线程 + queue 等待响应：避免旧的「每 0.35s 新开线程 readline」把延迟到达的响应行吞掉
    lines_q: queue.Queue[str | None] = queue.Queue()

    def _pump_stdout() -> None:
        try:
            if proc.stdout is not None:
                for raw_line in proc.stdout:
                    lines_q.put(raw_line)
        except Exception:  # noqa: BLE001
            pass
        finally:
            lines_q.put(None)

    threading.Thread(target=_pump_stdout, name="mcp-stdout-reader", daemon=True).start()

    deadline = time.monotonic() + timeout_sec
    stdout_buf = ""
    stderr_buf = ""

    try:
        saw_eof = False
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            try:
                line = lines_q.get(timeout=min(0.2, remaining))
            except queue.Empty:
                continue
            if line is None:
                saw_eof = True
                break
            stdout_buf += line
            _log(f">> {line.strip()[:500]}")
            if _try_parse_initialize_ok(line) or _try_parse_initialize_ok(stdout_buf):
                _safe_kill(proc)
                _close_pipes(proc)
                return TestResult("ok", t("test_ok"), advice=t("test_advice_ok"))

        if saw_eof:
            code = proc.poll()
            if code is None:
                try:
                    code = proc.wait(timeout=1)
                except Exception:  # noqa: BLE001
                    code = None
            stderr_buf += _collect_remaining(proc)
            _log(t("test_exit_code", code=code))
            if stderr_buf.strip():
                _log(f"stderr：{stderr_buf.strip()[:800]}")
            if stdout_buf.strip():
                _log(f"stdout：{stdout_buf.strip()[:800]}")
            if _try_parse_initialize_ok(stdout_buf):
                _close_pipes(proc)
                return TestResult("ok", t("test_ok_exit"), advice=t("test_advice_ok"))
            extra = f" stderr: {stderr_buf.strip()[:300]}" if stderr_buf.strip() else ""
            _close_pipes(proc)
            return TestResult(
                "start_failed",
                t("test_early_exit", code=code) + extra,
                advice=t("test_advice_start_failed"),
            )

        _safe_kill(proc)
        stderr_buf += _collect_remaining(proc)
        _close_pipes(proc)
        if stderr_buf.strip():
            _log(f"stderr：{stderr_buf.strip()[:800]}")
        return TestResult("timeout", t("test_timeout_msg", sec=timeout_sec), advice=t("test_advice_timeout"))
    except Exception as e:  # noqa: BLE001
        _safe_kill(proc)
        _close_pipes(proc)
        return TestResult("start_failed", t("test_exc", e=e), advice=t("test_advice_start_failed"))


def _close_pipes(proc: subprocess.Popen) -> None:
    """关闭子进程管道，避免 ResourceWarning/句柄泄漏。"""
    for stream in (proc.stdin, proc.stdout, proc.stderr):
        try:
            if stream is not None:
                stream.close()
        except Exception:  # noqa: BLE001
            pass


def _collect_remaining(proc: subprocess.Popen) -> str:
    """进程结束/被杀后收集 stderr（stdout 已由读线程消费），返回 stderr 文本。"""
    try:
        _out, err = proc.communicate(timeout=1)
        return err or ""
    except Exception:  # noqa: BLE001
        return ""


def _persist_test_log(text: str) -> None:
    try:
        path = test_log_path()
        path.write_text(text + "\n", encoding="utf-8")
        _prune_test_logs(keep=_TEST_LOG_KEEP)
    except OSError:
        pass


def _prune_test_logs(keep: int = _TEST_LOG_KEEP) -> int:
    """只保留最近 keep 份 test_*.log，避免测试日志无限累积。"""
    folder = test_log_path().parent
    try:
        files = sorted(folder.glob("test_*.log"), key=lambda p: p.stat().st_mtime, reverse=True)
    except OSError:
        return 0
    removed = 0
    for old in files[keep:]:
        try:
            old.unlink(missing_ok=True)
            removed += 1
        except OSError:
            continue
    return removed


def _try_parse_initialize_ok(text: str) -> bool:
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        if obj.get("id") != 1:
            continue
        if "result" in obj or "error" in obj:
            return True
    return False


def _safe_kill(proc: subprocess.Popen) -> None:
    try:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
    except Exception:  # noqa: BLE001
        pass
