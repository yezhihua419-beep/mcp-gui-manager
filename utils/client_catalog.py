# -*- coding: utf-8 -*-
"""
本机 AI 客户端目录（探测用）。
仅描述「去哪找」；不自动切换配置。新增客户端只需加一条定义。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ClientDef:
    """单个客户端的探测指纹。"""

    id: str
    family: str  # cursor / trae / claude
    name_zh: str
    name_en: str
    # 卸载项 DisplayName 子串（小写比较）
    registry_keywords: tuple[str, ...] = ()
    # 进程名（小写，无路径）
    process_names: tuple[str, ...] = ()
    # 相对 %APPDATA% 的配置文件候选
    appdata_configs: tuple[str, ...] = ()
    # 相对 %LOCALAPPDATA% 的配置文件候选
    localappdata_configs: tuple[str, ...] = ()
    # 安装目录内存在即加分的相对路径（目录或文件）
    install_markers: tuple[str, ...] = ()
    # %LOCALAPPDATA%\Programs 下常见安装文件夹名
    programs_folders: tuple[str, ...] = ()
    # Program Files 常见文件夹名
    program_files_folders: tuple[str, ...] = ()


# 当前开放探测：Cursor（原有）+ TRAE 系 + Claude Desktop
CLIENT_CATALOG: tuple[ClientDef, ...] = (
    ClientDef(
        id="cursor",
        family="cursor",
        name_zh="Cursor",
        name_en="Cursor",
        registry_keywords=("cursor",),
        process_names=("cursor.exe",),
        appdata_configs=(
            r"Cursor\User\globalStorage\cursor.mcp\mcp.json",
        ),
        localappdata_configs=(
            r"Cursor\User\globalStorage\cursor.mcp\mcp.json",
        ),
        install_markers=(r"resources\app", r"Cursor.exe"),
        programs_folders=("cursor", "Cursor"),
        program_files_folders=("Cursor",),
    ),
    ClientDef(
        id="trae_cn",
        family="trae",
        name_zh="Trae CN",
        name_en="Trae CN",
        registry_keywords=("trae cn", "trae-cn"),
        process_names=("trae cn.exe", "traecn.exe", "trae.exe"),
        appdata_configs=(
            r"Trae CN\User\mcp.json",
            r"Trae CN\User\settings\mcp.json",
        ),
        install_markers=(r"resources", r"Trae CN.exe"),
        programs_folders=("Trae CN",),
        program_files_folders=("Trae CN",),
    ),
    ClientDef(
        id="trae_solo_cn",
        family="trae",
        name_zh="TRAE SOLO CN",
        name_en="TRAE SOLO CN / TRAE Work CN",
        registry_keywords=("trae solo cn", "trae work cn", "trae work"),
        process_names=(
            "trae solo cn.exe",
            "trae work cn.exe",
            "traesolocn.exe",
            "trae.exe",
        ),        appdata_configs=(
            r"TRAE SOLO CN\User\mcp.json",
        ),
        install_markers=(r"resources",),
        programs_folders=("TRAE SOLO CN",),
        program_files_folders=(),
    ),
    ClientDef(
        id="trae",
        family="trae",
        name_zh="Trae（国际版）",
        name_en="Trae (International)",
        registry_keywords=("trae",),
        process_names=("trae.exe",),
        appdata_configs=(
            r"Trae\User\mcp.json",
            r"Trae\User\settings\mcp.json",
        ),
        install_markers=(r"resources", r"Trae.exe"),
        programs_folders=("Trae",),
        program_files_folders=("Trae",),
    ),
    ClientDef(
        id="claude",
        family="claude",
        name_zh="Claude Desktop",
        name_en="Claude Desktop",
        registry_keywords=("claude",),
        process_names=("claude.exe",),
        appdata_configs=(
            r"Claude\claude_desktop_config.json",
        ),
        install_markers=(r"Claude.exe",),
        programs_folders=("Claude",),
        program_files_folders=("Claude",),
    ),
)


def client_by_id(client_id: str) -> ClientDef | None:
    for c in CLIENT_CATALOG:
        if c.id == client_id:
            return c
    return None


def display_name(client_id: str, lang: str = "zh") -> str:
    c = client_by_id(client_id)
    if not c:
        return client_id or "Unknown"
    return c.name_zh if lang != "en" else c.name_en
