# -*- coding: utf-8 -*-
"""
本机客户端启发式探测：注册表 → 路径模板 → 进程 → 目录指纹。
只产出候选，不自动切换；不承诺 100% 准确。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from utils.client_catalog import CLIENT_CATALOG, ClientDef, client_by_id
from utils.path_helper import ensure_parent_dir
from utils.prefs import get_recent_paths, load_prefs, save_prefs

Confidence = str  # high / medium / low
_RANK = {"high": 0, "medium": 1, "low": 2}


@dataclass
class DetectedClient:
    client_id: str
    family: str
    name_zh: str
    name_en: str
    config_path: Path
    confidence: Confidence
    config_exists: bool
    installed: bool
    exe_path: Path | None = None
    install_root: Path | None = None
    sources: list[str] = field(default_factory=list)
    note: str = ""

    @property
    def blacklist_key(self) -> str:
        return f"{self.client_id}|{self.config_path}"

    def label(self, lang: str = "zh") -> str:
        return self.name_zh if lang != "en" else self.name_en


def get_detect_blacklist() -> set[str]:
    data = load_prefs()
    raw = data.get("detect_blacklist") or []
    if not isinstance(raw, list):
        return set()
    return {str(x) for x in raw}


def add_detect_blacklist(key: str) -> None:
    bl = get_detect_blacklist()
    bl.add(key)
    save_prefs({"detect_blacklist": sorted(bl)})


def create_empty_mcp_config(path: Path) -> Path:
    """在标准路径创建空白 mcpServers（不覆盖已有文件）。"""
    ensure_parent_dir(path)
    if path.exists():
        raise FileExistsError(str(path))
    path.write_text(
        json.dumps({"mcpServers": {}}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return path


def identify_client_for_path(path: Path | None) -> tuple[str, str, str]:
    """返回 (client_id, name_zh, family)。"""
    if path is None:
        return ("unknown", "未知", "unknown")
    try:
        text = str(path.resolve()).lower().replace("/", "\\")
    except OSError:
        text = str(path).lower().replace("/", "\\")

    rules: list[tuple[str, str, str, str]] = [
        (r"trae solo cn", "trae_solo_cn", "TRAE SOLO CN", "trae"),
        (r"trae cn", "trae_cn", "Trae CN", "trae"),
        (r"\trae\user", "trae", "Trae（国际版）", "trae"),
        (r"claude_desktop_config.json", "claude", "Claude Desktop", "claude"),
        (r"\claude\\", "claude", "Claude Desktop", "claude"),
        (r"cursor.mcp", "cursor", "Cursor", "cursor"),
        (r"\.cursor\mcp.json", "cursor", "Cursor", "cursor"),
        (r"\cursor\\", "cursor", "Cursor", "cursor"),
    ]
    for needle, cid, name, fam in rules:
        if needle in text:
            return (cid, name, fam)
    return ("custom", "自定义路径", "custom")


def current_client_label(config_path: Path | None, lang: str = "zh") -> tuple[str, str]:
    """返回 (client_id, 展示名)。"""
    cid, name_zh, _fam = identify_client_for_path(config_path)
    en_map = {
        "cursor": "Cursor",
        "trae_cn": "Trae CN",
        "trae_solo_cn": "TRAE SOLO CN",
        "trae": "Trae",
        "claude": "Claude Desktop",
        "custom": "Custom",
        "unknown": "Unknown",
    }
    if lang == "en":
        return cid, en_map.get(cid, name_zh)
    return cid, name_zh


def detect_clients() -> list[DetectedClient]:
    """打开「切换」时调用；不在启动时深扫。"""
    blacklist = get_detect_blacklist()
    acc: dict[str, DetectedClient] = {}

    def _merge(item: DetectedClient) -> None:
        if item.blacklist_key in blacklist or str(item.config_path) in blacklist:
            return
        try:
            k = f"{item.client_id}|{item.config_path.resolve()}"
        except OSError:
            k = item.blacklist_key
        old = acc.get(k)
        if old is None:
            acc[k] = item
            return
        if _RANK.get(item.confidence, 9) < _RANK.get(old.confidence, 9):
            old.confidence = item.confidence
        old.installed = old.installed or item.installed
        old.config_exists = old.config_exists or item.config_exists
        if item.exe_path and not old.exe_path:
            old.exe_path = item.exe_path
        if item.install_root and not old.install_root:
            old.install_root = item.install_root
        for s in item.sources:
            if s not in old.sources:
                old.sources.append(s)
        if item.note == "installed_no_config" or (
            old.installed and not old.config_exists
        ):
            old.note = "installed_no_config" if not old.config_exists else old.note
        elif item.note and not old.note:
            old.note = item.note

    appdata = Path(os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming"))
    local = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    pf = Path(os.environ.get("ProgramFiles") or r"C:\Program Files")
    pf86 = Path(os.environ.get("ProgramFiles(x86)") or r"C:\Program Files (x86)")

    # 路径模板
    for cdef in CLIENT_CATALOG:
        for rel in cdef.appdata_configs:
            cfg = appdata / rel
            root_dir = appdata / rel.split("\\")[0]
            _merge(
                _from_path_hit(
                    cdef, cfg, installed=root_dir.exists() or cfg.parent.exists(), source="path"
                )
            )
        for rel in cdef.localappdata_configs:
            cfg = local / rel
            root_dir = local / rel.split("\\")[0]
            _merge(
                _from_path_hit(
                    cdef, cfg, installed=root_dir.exists() or cfg.parent.exists(), source="path"
                )
            )
        for folder in cdef.programs_folders:
            root = local / "Programs" / folder
            if root.is_dir():
                _merge(
                    _from_install_root(
                        cdef,
                        _preferred_config(cdef, appdata, local),
                        root,
                        confidence="medium",
                        source="programs",
                    )
                )
        for folder in cdef.program_files_folders:
            for base in (pf, pf86):
                root = base / folder
                if root.is_dir():
                    _merge(
                        _from_install_root(
                            cdef,
                            _preferred_config(cdef, appdata, local),
                            root,
                            confidence="medium",
                            source="programfiles",
                        )
                    )

    # 注册表
    for cdef, install_loc in _scan_registry():
        cfg = _preferred_config(cdef, appdata, local)
        root = Path(install_loc) if install_loc else None
        conf: Confidence = "medium"
        if root and root.is_dir():
            conf = "high" if _fingerprint_ok(root, cdef) else "medium"
        _merge(
            DetectedClient(
                client_id=cdef.id,
                family=cdef.family,
                name_zh=cdef.name_zh,
                name_en=cdef.name_en,
                config_path=cfg,
                confidence=conf,
                config_exists=cfg.exists(),
                installed=True,
                exe_path=_find_exe_in_root(root, cdef) if root else None,
                install_root=root if root and root.is_dir() else None,
                sources=["registry"],
                note="" if cfg.exists() else "installed_no_config",
            )
        )

    # 进程
    for cdef, exe in _scan_processes():
        cfg = _preferred_config(cdef, appdata, local)
        root = exe.parent if exe else None
        conf: Confidence = "low"
        if root and _fingerprint_ok(root, cdef):
            conf = "high"
        elif root:
            conf = "medium"
        _merge(
            DetectedClient(
                client_id=cdef.id,
                family=cdef.family,
                name_zh=cdef.name_zh,
                name_en=cdef.name_en,
                config_path=cfg,
                confidence=conf,
                config_exists=cfg.exists(),
                installed=True,
                exe_path=exe,
                install_root=root,
                sources=["process"],
                note="" if cfg.exists() else "installed_no_config",
            )
        )

    # 常用收藏
    for recent in get_recent_paths():
        rp = Path(recent)
        cid, name_zh, fam = identify_client_for_path(rp)
        cdef = client_by_id(cid)
        _merge(
            DetectedClient(
                client_id=cid,
                family=fam,
                name_zh=cdef.name_zh if cdef else name_zh,
                name_en=cdef.name_en if cdef else name_zh,
                config_path=rp,
                confidence="high" if rp.exists() else "medium",
                config_exists=rp.exists(),
                installed=True,
                sources=["recent"],
                note="recent",
            )
        )

    out: list[DetectedClient] = []
    for item in acc.values():
        if item.blacklist_key in blacklist or str(item.config_path) in blacklist:
            continue
        if not item.config_exists and not item.installed:
            continue
        # 仅路径模板且产品根不存在 → 丢弃未装客户端
        if not item.config_exists and not item.install_root:
            strong = {"registry", "process", "programs", "programfiles", "recent"}
            if not (strong & set(item.sources)):
                product = _product_root_from_config(item.config_path)
                if product is not None and not product.exists():
                    continue
                if not item.config_path.parent.exists():
                    continue
        if item.installed and not item.config_exists:
            item.note = "installed_no_config"
        out.append(item)

    out.sort(key=lambda x: (_RANK.get(x.confidence, 9), 0 if x.config_exists else 1, x.name_zh))
    return out


def _product_root_from_config(cfg: Path) -> Path | None:
    """…/Roaming/<Product>/… → Product 目录。"""
    parts = list(cfg.parts)
    for i, part in enumerate(parts):
        if part.lower() in ("roaming", "local") and i + 1 < len(parts):
            return Path(*parts[: i + 2])
    return None


def _preferred_config(cdef: ClientDef, appdata: Path, local: Path) -> Path:
    if cdef.appdata_configs:
        return appdata / cdef.appdata_configs[0]
    if cdef.localappdata_configs:
        return local / cdef.localappdata_configs[0]
    return appdata / cdef.id / "mcp.json"


def _from_path_hit(cdef: ClientDef, cfg: Path, *, installed: bool, source: str) -> DetectedClient:
    exists = cfg.exists()
    inst = bool(installed or exists)
    if exists and inst:
        conf: Confidence = "high"
    elif inst:
        conf = "medium"
    elif exists:
        conf = "medium"
    else:
        conf = "low"
    return DetectedClient(
        client_id=cdef.id,
        family=cdef.family,
        name_zh=cdef.name_zh,
        name_en=cdef.name_en,
        config_path=cfg,
        confidence=conf,
        config_exists=exists,
        installed=inst,
        sources=[source],
        note="" if exists else ("installed_no_config" if inst else ""),
    )


def _from_install_root(
    cdef: ClientDef,
    cfg: Path,
    root: Path,
    *,
    confidence: Confidence,
    source: str,
) -> DetectedClient:
    fp = _fingerprint_ok(root, cdef)
    return DetectedClient(
        client_id=cdef.id,
        family=cdef.family,
        name_zh=cdef.name_zh,
        name_en=cdef.name_en,
        config_path=cfg,
        confidence="high" if fp else confidence,
        config_exists=cfg.exists(),
        installed=True,
        exe_path=_find_exe_in_root(root, cdef),
        install_root=root,
        sources=[source] + (["fingerprint"] if fp else []),
        note="" if cfg.exists() else "installed_no_config",
    )


def _fingerprint_ok(root: Path | None, cdef: ClientDef | None) -> bool:
    if not root or not cdef or not root.is_dir():
        return False
    for rel in cdef.install_markers:
        if (root / rel).exists():
            return True
    if (root / "resources" / "app").is_dir():
        return True
    return False


def _find_exe_in_root(root: Path | None, cdef: ClientDef) -> Path | None:
    if not root or not root.is_dir():
        return None
    for name in cdef.process_names:
        cand = root / name
        if cand.is_file():
            return cand
    try:
        keys = list(cdef.registry_keywords)
        for p in root.glob("*.exe"):
            low = p.name.lower()
            if any(k in low for k in keys):
                return p
    except OSError:
        pass
    return None


def _scan_registry() -> list[tuple[ClientDef, str]]:
    if sys.platform != "win32":
        return []
    try:
        import winreg
    except ImportError:
        return []

    out: list[tuple[ClientDef, str]] = []
    roots = [
        (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Uninstall"),
        (
            winreg.HKEY_LOCAL_MACHINE,
            r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall",
        ),
    ]
    seen: set[str] = set()
    for hive, sub in roots:
        try:
            with winreg.OpenKey(hive, sub) as key:
                i = 0
                while True:
                    try:
                        sk_name = winreg.EnumKey(key, i)
                    except OSError:
                        break
                    i += 1
                    try:
                        with winreg.OpenKey(key, sk_name) as sk:
                            try:
                                display, _ = winreg.QueryValueEx(sk, "DisplayName")
                            except OSError:
                                continue
                            disp = str(display).lower()
                            install = ""
                            try:
                                install, _ = winreg.QueryValueEx(sk, "InstallLocation")
                            except OSError:
                                pass
                            matched: ClientDef | None = None
                            # 更具体的 id 优先
                            for cdef in sorted(
                                CLIENT_CATALOG,
                                key=lambda c: -max((len(k) for k in c.registry_keywords), default=0),
                            ):
                                if not any(k in disp for k in cdef.registry_keywords):
                                    continue
                                if cdef.id == "trae" and (
                                    "cn" in disp or "solo" in disp or "work" in disp
                                ):
                                    continue
                                if cdef.id == "trae_cn" and ("solo" in disp or "work" in disp):
                                    continue
                                matched = cdef
                                break
                            if not matched:
                                continue
                            sig = f"{matched.id}|{install}|{disp}"
                            if sig in seen:
                                continue
                            seen.add(sig)
                            out.append((matched, str(install or "")))
                    except OSError:
                        continue
        except OSError:
            continue
    return out


def _scan_processes() -> list[tuple[ClientDef, Path | None]]:
    if sys.platform != "win32":
        return []
    out: list[tuple[ClientDef, Path | None]] = []
    for exe in _list_process_exe_paths():
        low = exe.name.lower()
        best: ClientDef | None = None
        best_score = -1
        for cdef in CLIENT_CATALOG:
            score = 0
            for pn in cdef.process_names:
                if low == pn:
                    score = 100
                    break
                if pn.replace(" ", "") == low.replace(" ", ""):
                    score = 90
                    break
            if score == 0:
                for k in cdef.registry_keywords:
                    if k and k in low:
                        score = max(score, len(k))
            if cdef.id == "trae" and ("cn" in low or "solo" in low):
                score = 0
            if cdef.id == "trae_cn" and "solo" in low:
                score = 0
            if score > best_score:
                best_score = score
                best = cdef
        if best and best_score > 0:
            out.append((best, exe))
    return out


def _list_process_exe_paths() -> list[Path]:
    found: list[Path] = []
    try:
        flags = 0x08000000 if sys.platform == "win32" else 0
        r = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "Get-CimInstance Win32_Process | "
                "Where-Object { $_.ExecutablePath } | "
                "Select-Object -ExpandProperty ExecutablePath",
            ],
            capture_output=True,
            text=True,
            timeout=12,
            creationflags=flags,
        )
        if r.returncode != 0:
            return found
        for line in r.stdout.splitlines():
            line = line.strip().strip('"')
            if line.lower().endswith(".exe"):
                p = Path(line)
                if p.is_file():
                    found.append(p)
    except Exception:  # noqa: BLE001
        return found
    return found
