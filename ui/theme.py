# -*- coding: utf-8 -*-
"""
多主题（精选，awesome-design-md）：
- 跟随系统 → 深色用 Linear，浅色用 Cursor
- 深色 3：Linear / Raycast / Supabase
- 浅色 3：Cursor / Vercel / Claude

颜色通过可变对象 P 读取；切换主题走热重载 + sync_ctk_theme_from_palette。
调色板满足 WCAG AA（正文/辅助文字/主按钮/状态色 ≥ 4.5:1，见 tests/test_theme_contrast.py）。
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import customtkinter as ctk

# re-export for style helpers typing

from utils.prefs import load_prefs, save_prefs

THEME_SYSTEM = "system"
THEME_LINEAR = "linear"
THEME_RAYCAST = "raycast"
THEME_CURSOR = "cursor"
THEME_VERCEL = "vercel"
THEME_WARP = "warp"  # 资源保留，不再出现在菜单
THEME_SUPABASE = "supabase"
THEME_CLAUDE = "claude"
# 设计权威为 Linear（DESIGN.md）；默认跟随系统仍解析到 Linear/Cursor
DEFAULT_THEME = THEME_SYSTEM

# 菜单顺序：系统 + 深 3 + 浅 3
SUPPORTED_THEMES = (
    THEME_SYSTEM,
    THEME_LINEAR,
    THEME_RAYCAST,
    THEME_SUPABASE,
    THEME_CURSOR,
    THEME_VERCEL,
    THEME_CLAUDE,
)

# 品牌名（System 文案走 i18n）
THEME_LABELS = {
    THEME_SYSTEM: "System",
    THEME_LINEAR: "Linear",
    THEME_RAYCAST: "Raycast",
    THEME_SUPABASE: "Supabase",
    THEME_CURSOR: "Cursor",
    THEME_VERCEL: "Vercel",
    THEME_CLAUDE: "Claude",
}

# DESIGN.md：caption 12px、按钮 14px/500（桌面 13px 折中，保证不挤压布局）
CAPTION_SIZE = 12
BUTTON_SIZE = 13

# 路线 A：去绝对黑白、分层灰度、按钮降饱和；品牌色仅作点缀
_SOFT_ON = "#f7f8fa"  # 替代 #fff（按钮上的浅字）
_SOFT_INK_DARK = "#1d2129"  # 替代 #000（浅色标题）

# 说明：深色主题的 DANGER 用作按钮底色（配浅字），DANGER_FG 用作表面上的危险文字
# （两者亮度需求相反，因此拆成两个 token）。
_PALETTES: dict[str, dict[str, Any]] = {
    THEME_LINEAR: {
        # 对齐 awesome-design-md/linear.app；FIELD 略内凹以便辨认
        "mode": "Dark",
        "json": "theme_linear.json",
        "PRIMARY": "#5863c7",
        "PRIMARY_HOVER": "#4f59b5",
        "PRIMARY_FOCUS": "#5e69d1",
        "ON_PRIMARY": "#ffffff",
        "INK": "#f7f8f8",
        "INK_MUTED": "#d0d6e0",
        "INK_SUBTLE": "#a3a8b3",
        "INK_TERTIARY": "#8a8f98",
        "CANVAS": "#010102",
        "SURFACE_1": "#0f1011",
        "SURFACE_2": "#141516",
        "SURFACE_3": "#18191a",
        "FIELD_BG": "#0a0a0c",
        "SELECT_BG": "#1a1b2e",
        "HAIRLINE": "#23252a",
        "HAIRLINE_STRONG": "#34343a",
        "SUCCESS": "#3ec061",
        "DANGER": "#c93f3f",
        "DANGER_HOVER": "#b33535",
        "DANGER_FG": "#f07b7b",
        "WARN": "#e0a93b",
        "STATUS_OK_BG": "#122018",
        "STATUS_WARN_BG": "#1a1608",
        "STATUS_WARN_FG": "#e8c547",
        "STATUS_ERR_BG": "#1a0f10",
        "STATUS_ERR_FG": "#f08a8a",
        "DIRTY_FG": "#f08a8a",
        "ACCENT": "#5863c7",
    },
    THEME_RAYCAST: {
        "mode": "Dark",
        "json": "theme_raycast.json",
        # 主按钮改为柔和浅灰底 + 深灰字，告别纯白/纯黑
        "PRIMARY": "#e8e9ed",
        "PRIMARY_HOVER": "#d5d7de",
        "PRIMARY_FOCUS": "#c8cad2",
        "ON_PRIMARY": _SOFT_INK_DARK,
        "INK": "#e5e7eb",
        "INK_MUTED": "#c9ced6",
        "INK_SUBTLE": "#a9b0bc",
        "INK_TERTIARY": "#949ba8",
        "CANVAS": "#141517",
        "SURFACE_1": "#1a1c1f",
        "SURFACE_2": "#1f2126",
        "SURFACE_3": "#262a30",
        "FIELD_BG": "#12141a",
        "SELECT_BG": "#1e2a33",
        "HAIRLINE": "#2e3238",
        "HAIRLINE_STRONG": "#4a505a",
        "SUCCESS": "#5cc79a",
        "DANGER": "#c93f3f",
        "DANGER_HOVER": "#b33535",
        "DANGER_FG": "#f08a8a",
        "WARN": "#e0c05a",
        "STATUS_OK_BG": "#1a2420",
        "STATUS_WARN_BG": "#242016",
        "STATUS_WARN_FG": "#e0c05a",
        "STATUS_ERR_BG": "#241818",
        "STATUS_ERR_FG": "#f08a8a",
        "DIRTY_FG": "#e89a9a",
        "ACCENT": "#5ba3d9",
    },
    THEME_CURSOR: {
        # 对齐 awesome-design-md/cursor；卡片用 canvas-soft，输入框用 surface-card
        "mode": "Light",
        "json": "theme_cursor.json",
        "PRIMARY": "#b83d00",
        "PRIMARY_HOVER": "#9e3400",
        "PRIMARY_FOCUS": "#a33a00",
        "ON_PRIMARY": "#ffffff",
        "INK": "#26251e",
        "INK_MUTED": "#4f4d47",
        "INK_SUBTLE": "#646157",
        "INK_TERTIARY": "#6b685e",
        "CANVAS": "#f7f7f4",
        "SURFACE_1": "#fafaf7",
        "SURFACE_2": "#efeee8",
        "SURFACE_3": "#e6e5e0",
        "FIELD_BG": "#ffffff",
        "SELECT_BG": "#f3e8dc",
        "HAIRLINE": "#e6e5e0",
        "HAIRLINE_STRONG": "#cfcdc4",
        "SUCCESS": "#176a4f",
        "DANGER": "#b32446",
        "DANGER_HOVER": "#991d3a",
        "DANGER_FG": "#b32446",
        "WARN": "#8a5a14",
        "STATUS_OK_BG": "#e8f5ef",
        "STATUS_WARN_BG": "#f7f0e0",
        "STATUS_WARN_FG": "#7a5a10",
        "STATUS_ERR_BG": "#fce8ee",
        "STATUS_ERR_FG": "#a32243",
        "DIRTY_FG": "#a32243",
        "ACCENT": "#b83d00",
    },
    THEME_VERCEL: {
        "mode": "Light",
        "json": "theme_vercel.json",
        "PRIMARY": "#22262e",
        "PRIMARY_HOVER": "#343a45",
        "PRIMARY_FOCUS": "#1d2129",
        "ON_PRIMARY": _SOFT_ON,
        "INK": "#1d2129",
        "INK_MUTED": "#3f4856",
        "INK_SUBTLE": "#535e6c",
        "INK_TERTIARY": "#5a6573",
        "CANVAS": "#f7f8fa",
        "SURFACE_1": "#f0f2f5",
        "SURFACE_2": "#e8eaef",
        "SURFACE_3": "#dde1e8",
        "FIELD_BG": "#fafbfc",
        "SELECT_BG": "#e8eef8",
        "HAIRLINE": "#e5e6eb",
        "HAIRLINE_STRONG": "#b8bec8",
        "SUCCESS": "#1f5fa8",
        "DANGER": "#b32626",
        "DANGER_HOVER": "#991f1f",
        "DANGER_FG": "#b32626",
        "WARN": "#84550f",
        "STATUS_OK_BG": "#e8f0fa",
        "STATUS_WARN_BG": "#f5efdf",
        "STATUS_WARN_FG": "#6f4a0c",
        "STATUS_ERR_BG": "#f5e8e8",
        "STATUS_ERR_FG": "#a32020",
        "DIRTY_FG": "#a33a3a",
        "ACCENT": "#1f5fa8",
    },
    THEME_WARP: {
        "mode": "Dark",
        "json": "theme_warp.json",
        "PRIMARY": "#e8e4dc",
        "PRIMARY_HOVER": "#d5cfc3",
        "PRIMARY_FOCUS": "#c9c0ad",
        "ON_PRIMARY": "#2b2622",
        "INK": "#e5e7eb",
        "INK_MUTED": "#c9ced6",
        "INK_SUBTLE": "#a9b0bc",
        "INK_TERTIARY": "#949ba8",
        "CANVAS": "#141517",
        "SURFACE_1": "#1c1a18",
        "SURFACE_2": "#23201d",
        "SURFACE_3": "#2c2824",
        "FIELD_BG": "#161412",
        "SELECT_BG": "#2a2622",
        "HAIRLINE": "#35312c",
        "HAIRLINE_STRONG": "#5a534c",
        "SUCCESS": "#5cc79a",
        "DANGER": "#c93f3f",
        "DANGER_HOVER": "#b33535",
        "DANGER_FG": "#f08a8a",
        "WARN": "#e0c05a",
        "STATUS_OK_BG": "#1a2420",
        "STATUS_WARN_BG": "#242016",
        "STATUS_WARN_FG": "#e0c05a",
        "STATUS_ERR_BG": "#241818",
        "STATUS_ERR_FG": "#f08a8a",
        "DIRTY_FG": "#e89a9a",
        "ACCENT": "#d5cfc3",
    },
    THEME_SUPABASE: {
        "mode": "Dark",
        "json": "theme_supabase.json",
        # 品牌绿仅点缀；灰度做层级
        "PRIMARY": "#2f7d58",
        "PRIMARY_HOVER": "#276a4a",
        "PRIMARY_FOCUS": "#348560",
        "ON_PRIMARY": _SOFT_ON,
        "INK": "#e5e7eb",
        "INK_MUTED": "#c9ced6",
        "INK_SUBTLE": "#a9b0bc",
        "INK_TERTIARY": "#949ba8",
        "CANVAS": "#141517",
        "SURFACE_1": "#191c1a",
        "SURFACE_2": "#1f2126",
        "SURFACE_3": "#262a28",
        "FIELD_BG": "#12141a",
        "SELECT_BG": "#1e2a24",
        "HAIRLINE": "#2e3230",
        "HAIRLINE_STRONG": "#4a5050",
        "SUCCESS": "#5cc79a",
        "DANGER": "#c93f3f",
        "DANGER_HOVER": "#b33535",
        "DANGER_FG": "#f08a8a",
        "WARN": "#e0c05a",
        "STATUS_OK_BG": "#1a2420",
        "STATUS_WARN_BG": "#242016",
        "STATUS_WARN_FG": "#e0c05a",
        "STATUS_ERR_BG": "#241818",
        "STATUS_ERR_FG": "#f08a8a",
        "DIRTY_FG": "#e89a9a",
        "ACCENT": "#2f7d58",
    },
    THEME_CLAUDE: {
        "mode": "Light",
        "json": "theme_claude.json",
        "PRIMARY": "#8f4a30",
        "PRIMARY_HOVER": "#7a3e27",
        "PRIMARY_FOCUS": "#97523a",
        "ON_PRIMARY": "#ffffff",
        "INK": "#1d2129",
        "INK_MUTED": "#3f4856",
        "INK_SUBTLE": "#535e6c",
        "INK_TERTIARY": "#5a6573",
        "CANVAS": "#f7f5f0",
        "SURFACE_1": "#f0ebe3",
        "SURFACE_2": "#e8e0d2",
        "SURFACE_3": "#ddd3c2",
        "FIELD_BG": "#faf8f4",
        "SELECT_BG": "#f0e4d8",
        "HAIRLINE": "#e0d8cc",
        "HAIRLINE_STRONG": "#c4b8a6",
        "SUCCESS": "#276b43",
        "DANGER": "#a82d2d",
        "DANGER_HOVER": "#8f2525",
        "DANGER_FG": "#a82d2d",
        "WARN": "#7d5a12",
        "STATUS_OK_BG": "#e8f0ea",
        "STATUS_WARN_BG": "#f3ecd8",
        "STATUS_WARN_FG": "#6f4a0c",
        "STATUS_ERR_BG": "#f3e6e6",
        "STATUS_ERR_FG": "#a02424",
        "DIRTY_FG": "#a33939",
        "ACCENT": "#8f4a30",
    },
}


class _P:
    """可变调色板：UI 用 P.INK，切换主题后属性会更新。"""

    mode: str = "Dark"
    json: str = "theme_linear.json"
    PRIMARY: str = "#5863c7"
    PRIMARY_HOVER: str = "#4f59b5"
    PRIMARY_FOCUS: str = "#5e69d1"
    ON_PRIMARY: str = "#ffffff"
    INK: str = "#f7f8f8"
    INK_MUTED: str = "#d0d6e0"
    INK_SUBTLE: str = "#a3a8b3"
    INK_TERTIARY: str = "#8a8f98"
    CANVAS: str = "#010102"
    SURFACE_1: str = "#0f1011"
    SURFACE_2: str = "#141516"
    SURFACE_3: str = "#18191a"
    FIELD_BG: str = "#0a0a0c"
    SELECT_BG: str = "#1a1b2e"
    HAIRLINE: str = "#23252a"
    HAIRLINE_STRONG: str = "#34343a"
    SUCCESS: str = "#3ec061"
    DANGER: str = "#c93f3f"
    DANGER_HOVER: str = "#b33535"
    DANGER_FG: str = "#f07b7b"
    WARN: str = "#e0a93b"
    STATUS_OK_BG: str = "#122018"
    STATUS_WARN_BG: str = "#1a1608"
    STATUS_WARN_FG: str = "#e8c547"
    STATUS_ERR_BG: str = "#1a0f10"
    STATUS_ERR_FG: str = "#f08a8a"
    DIRTY_FG: str = "#f08a8a"
    ACCENT: str = "#5863c7"


P = _P()
_current_theme = DEFAULT_THEME
_comfort_mode = False


def _hex_to_rgb(color: str) -> tuple[int, int, int]:
    c = color.lstrip("#")
    if len(c) != 6:
        return (0, 0, 0)
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))


def _rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{max(0, min(255, r)):02x}{max(0, min(255, g)):02x}{max(0, min(255, b)):02x}"


def _mix_hex(a: str, b: str, t: float) -> str:
    """按比例混合两色，t=0 为 a，t=1 为 b。"""
    ar, ag, ab = _hex_to_rgb(a)
    br, bg, bb = _hex_to_rgb(b)
    return _rgb_to_hex(
        int(ar + (br - ar) * t),
        int(ag + (bg - ag) * t),
        int(ab + (bb - ab) * t),
    )


def is_comfort_mode() -> bool:
    return _comfort_mode


def set_comfort_mode(enabled: bool, *, persist: bool = True) -> None:
    """护眼柔和：背景与主字略柔化，但保留对比度底线；切换后需调用方刷 UI。"""
    global _comfort_mode
    _comfort_mode = bool(enabled)
    if persist:
        save_prefs({"comfort_mode": _comfort_mode})
    activate_theme(_current_theme, persist=False)
    apply_app_theme()


def _apply_comfort_adjustments() -> None:
    """在当前 P 上就地柔化背景与主字（不改底稿调色板，不破坏 AA 对比度）。"""
    if not _comfort_mode:
        return
    if P.mode == "Light":
        # 浅色：底略暖灰、主字略柔；辅助色/语义色与按钮对比不动
        P.CANVAS = _mix_hex(P.CANVAS, "#ebe6dc", 0.18)
        P.SURFACE_1 = _mix_hex(P.SURFACE_1, P.CANVAS, 0.12)
        P.INK = _mix_hex(P.INK, P.INK_MUTED, 0.12)
        P.HAIRLINE_STRONG = _mix_hex(P.HAIRLINE_STRONG, P.HAIRLINE, 0.25)
    else:
        # 深色：抬高死黑、底色略暖；文字与主色保持可读对比
        P.CANVAS = _mix_hex(P.CANVAS, "#24262b", 0.28)
        P.SURFACE_1 = _mix_hex(P.SURFACE_1, "#2a2c32", 0.2)
        P.SURFACE_2 = _mix_hex(P.SURFACE_2, "#30333a", 0.15)
        P.FIELD_BG = _mix_hex(getattr(P, "FIELD_BG", P.SURFACE_2), P.SURFACE_1, 0.3)
        P.INK = _mix_hex(P.INK, P.INK_MUTED, 0.12)


def is_windows_light_apps() -> bool:
    """Windows「应用浅色模式」是否开启。"""
    if sys.platform != "win32":
        return False
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
        ) as key:
            value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return int(value) == 1
    except OSError:
        return False


def resolve_theme(theme_id: str | None = None) -> str:
    """偏好 id → 实际调色板 id（system 会解析为 Linear 或 Cursor）。"""
    tid = _current_theme if theme_id is None else theme_id
    if tid == THEME_SYSTEM:
        return THEME_CURSOR if is_windows_light_apps() else THEME_LINEAR
    if tid in _PALETTES:
        return tid
    return THEME_LINEAR


def theme_json_path(theme_id: str | None = None) -> Path:
    tid = resolve_theme(theme_id)
    name = _PALETTES[tid]["json"]
    if hasattr(sys, "_MEIPASS"):
        return Path(getattr(sys, "_MEIPASS")) / "ui" / str(name)
    return Path(__file__).resolve().parent / str(name)


def get_theme() -> str:
    """用户选择的主题偏好（可能是 system）。"""
    return _current_theme


def get_effective_theme() -> str:
    return resolve_theme(_current_theme)


def theme_menu_values() -> list[str]:
    from utils.i18n import t

    out: list[str] = []
    for tid in SUPPORTED_THEMES:
        if tid == THEME_SYSTEM:
            out.append(t("theme_system"))
        else:
            out.append(THEME_LABELS[tid])
    return out


def theme_label_for(theme_id: str) -> str:
    from utils.i18n import t

    if theme_id == THEME_SYSTEM:
        return t("theme_system")
    return THEME_LABELS.get(theme_id, theme_id)


def theme_id_from_label(label: str) -> str | None:
    from utils.i18n import t

    if label in (t("theme_system"), "System", "跟随系统"):
        return THEME_SYSTEM
    for tid, name in THEME_LABELS.items():
        if tid != THEME_SYSTEM and name == label:
            return tid
    return None


def load_theme() -> str:
    """从本机偏好读取主题并激活。"""
    global _comfort_mode
    data = load_prefs()
    _comfort_mode = bool(data.get("comfort_mode", False))
    tid = str(data.get("theme") or DEFAULT_THEME)
    if tid not in SUPPORTED_THEMES:
        # 旧版 warp 等 → 回退跟随系统
        tid = DEFAULT_THEME
    activate_theme(tid, persist=False)
    return tid


def set_theme(theme_id: str) -> None:
    activate_theme(theme_id, persist=True)


def activate_theme(theme_id: str, persist: bool = True) -> None:
    global _current_theme
    if theme_id not in SUPPORTED_THEMES:
        theme_id = DEFAULT_THEME
    _current_theme = theme_id
    pal = _PALETTES[resolve_theme(theme_id)]
    for key, val in pal.items():
        setattr(P, key, val)
    if "ACCENT" not in pal:
        P.ACCENT = P.PRIMARY
    if "FIELD_BG" not in pal:
        P.FIELD_BG = P.SURFACE_2
    if "SELECT_BG" not in pal:
        P.SELECT_BG = P.SURFACE_3
    if "DANGER_FG" not in pal:
        P.DANGER_FG = P.DANGER
    _apply_comfort_adjustments()
    if persist:
        save_prefs({"theme": theme_id})
    _sync_aliases()


def _pair(color: str) -> list[str]:
    """CTk 主题值为 [light, dark]，本应用强制同一色避免模式错乱。"""
    return [color, color]


def sync_ctk_theme_from_palette() -> None:
    """
    把当前 P 调色板灌进 CTk ThemeManager，
    让 OptionMenu / SegmentedButton / Entry 等与手刷样式一致。
    """
    from customtkinter.windows.widgets.theme import ThemeManager

    theme = ThemeManager.theme
    if not theme:
        return

    def _set(widget: str, key: str, color: str) -> None:
        if widget in theme and key in theme[widget]:
            theme[widget][key] = _pair(color)

    _set("CTk", "fg_color", P.CANVAS)
    _set("CTkToplevel", "fg_color", P.CANVAS)
    _set("CTkFrame", "fg_color", P.SURFACE_1)
    _set("CTkFrame", "top_fg_color", P.SURFACE_2)
    _set("CTkFrame", "border_color", P.HAIRLINE)
    _set("CTkButton", "fg_color", P.PRIMARY)
    _set("CTkButton", "hover_color", P.PRIMARY_HOVER)
    _set("CTkButton", "text_color", P.ON_PRIMARY)
    _set("CTkButton", "border_color", P.HAIRLINE_STRONG)
    _set("CTkLabel", "text_color", P.INK)
    field = getattr(P, "FIELD_BG", P.SURFACE_2)
    _set("CTkEntry", "fg_color", field)
    _set("CTkEntry", "border_color", P.HAIRLINE_STRONG)
    _set("CTkEntry", "text_color", P.INK)
    _set("CTkEntry", "placeholder_text_color", P.INK_TERTIARY)
    _set("CTkTextbox", "fg_color", field)
    _set("CTkTextbox", "border_color", P.HAIRLINE_STRONG)
    _set("CTkTextbox", "text_color", P.INK_MUTED)
    _set("CTkComboBox", "fg_color", field)
    _set("CTkComboBox", "border_color", P.HAIRLINE_STRONG)
    _set("CTkComboBox", "text_color", P.INK)
    _set("CTkComboBox", "button_color", P.SURFACE_2)
    _set("CTkComboBox", "button_hover_color", P.SURFACE_3)
    _set("CTkComboBox", "dropdown_fg_color", P.SURFACE_2)
    _set("CTkComboBox", "dropdown_hover_color", P.SURFACE_3)
    _set("CTkComboBox", "dropdown_text_color", P.INK)
    # 圆角统一 8px（CTk JSON 内若存在则覆盖）
    for wname in (
        "CTkFrame", "CTkButton", "CTkEntry", "CTkTextbox", "CTkComboBox",
        "CTkOptionMenu", "CTkSegmentedButton",
    ):
        if wname in theme and "corner_radius" in theme[wname]:
            theme[wname]["corner_radius"] = 8
    _set("CTkCheckBox", "fg_color", P.PRIMARY)
    _set("CTkCheckBox", "hover_color", P.PRIMARY_HOVER)
    _set("CTkCheckBox", "border_color", P.HAIRLINE_STRONG)
    _set("CTkCheckBox", "text_color", P.INK)
    _set("CTkCheckBox", "checkmark_color", P.ON_PRIMARY)
    _set("CTkSwitch", "fg_color", P.HAIRLINE_STRONG)
    _set("CTkSwitch", "progress_color", P.PRIMARY)
    _set("CTkSwitch", "button_color", P.INK)
    _set("CTkSwitch", "text_color", P.INK)
    _set("CTkOptionMenu", "fg_color", P.SURFACE_2)
    _set("CTkOptionMenu", "button_color", P.PRIMARY)
    _set("CTkOptionMenu", "button_hover_color", P.PRIMARY_HOVER)
    _set("CTkOptionMenu", "text_color", P.INK)
    _set("CTkSegmentedButton", "fg_color", P.SURFACE_2)
    _set("CTkSegmentedButton", "selected_color", P.PRIMARY)
    _set("CTkSegmentedButton", "selected_hover_color", P.PRIMARY_HOVER)
    _set("CTkSegmentedButton", "unselected_color", P.SURFACE_2)
    _set("CTkSegmentedButton", "unselected_hover_color", P.SURFACE_3)
    _set("CTkSegmentedButton", "text_color", P.INK)
    _set("CTkScrollbar", "button_color", P.HAIRLINE_STRONG)
    _set("CTkScrollbar", "button_hover_color", P.PRIMARY)
    _set("DropdownMenu", "fg_color", P.SURFACE_2)
    _set("DropdownMenu", "hover_color", P.SURFACE_3)
    _set("DropdownMenu", "text_color", P.INK)
    _set("CTkScrollableFrame", "label_fg_color", P.SURFACE_1)
    _set("CTkScrollableFrame", "fg_color", P.SURFACE_1)


def apply_app_theme() -> None:
    """应用当前主题的 appearance + CTk JSON（新建窗口前或热重载前调用）。"""
    if _current_theme not in SUPPORTED_THEMES:
        load_theme()
    ctk.set_appearance_mode(P.mode)
    path = theme_json_path()
    if path.exists():
        ctk.set_default_color_theme(str(path))
    else:
        ctk.set_default_color_theme("blue")
    sync_ctk_theme_from_palette()


def hot_reload_theme(theme_id: str) -> None:
    """切换主题并刷新 CTk 全局外观，不销毁窗口；控件色由各面板 apply_theme 补刷。"""
    activate_theme(theme_id, persist=True)
    apply_app_theme()


def font(size: int = 13, weight: str = "normal") -> ctk.CTkFont:
    # Windows：优先 Segoe UI Variable，贴近产品界面质感
    family = "Segoe UI Variable Text" if sys.platform == "win32" else "Segoe UI"
    try:
        return ctk.CTkFont(family=family, size=size, weight=weight)
    except Exception:  # noqa: BLE001
        return ctk.CTkFont(family="Segoe UI", size=size, weight=weight)


def font_title() -> ctk.CTkFont:
    return font(17, "bold")


def font_flow() -> ctk.CTkFont:
    return font(12, "normal")


def font_caption() -> ctk.CTkFont:
    return font(CAPTION_SIZE, "normal")


def font_mono(size: int = 12) -> ctk.CTkFont:
    for family in ("Cascadia Mono", "Consolas", "Courier New"):
        try:
            return ctk.CTkFont(family=family, size=size, weight="normal")
        except Exception:  # noqa: BLE001
            continue
    return ctk.CTkFont(size=size, weight="normal")


def style_secondary_button(btn: ctk.CTkButton) -> None:
    btn.configure(
        fg_color=P.SURFACE_2,
        hover_color=P.SURFACE_3,
        border_width=1,
        border_color=P.HAIRLINE_STRONG,
        text_color=P.INK_MUTED,
        corner_radius=8,
        font=font(BUTTON_SIZE),
    )


def style_ghost_button(btn: ctk.CTkButton) -> None:
    btn.configure(
        fg_color="transparent",
        hover_color=P.SURFACE_3,
        border_width=0,
        text_color=P.INK_SUBTLE,
        corner_radius=8,
        font=font(BUTTON_SIZE),
    )


def style_danger_button(btn: ctk.CTkButton) -> None:
    btn.configure(
        fg_color=P.DANGER,
        hover_color=P.DANGER_HOVER,
        text_color=_SOFT_ON,
        corner_radius=8,
        border_width=0,
        font=font(BUTTON_SIZE, "bold"),
    )


def style_primary_button(btn: ctk.CTkButton) -> None:
    btn.configure(
        fg_color=P.PRIMARY,
        hover_color=P.PRIMARY_HOVER,
        text_color=P.ON_PRIMARY,
        corner_radius=8,
        border_width=0,
        font=font(BUTTON_SIZE, "bold"),
    )


def style_menu_button(menu: Any) -> None:
    """操作栏的次级下拉菜单（如「更多」）。"""
    try:
        menu.configure(
            fg_color=P.SURFACE_2,
            button_color=P.SURFACE_3,
            button_hover_color=P.PRIMARY_HOVER,
            text_color=P.INK,
            dropdown_fg_color=P.SURFACE_2,
            dropdown_hover_color=P.SURFACE_3,
            dropdown_text_color=P.INK,
            corner_radius=8,
            border_width=1,
            border_color=P.HAIRLINE_STRONG,
            font=font(BUTTON_SIZE),
        )
    except Exception:  # noqa: BLE001
        try:
            style_chrome_control(menu)
        except Exception:  # noqa: BLE001
            pass


def style_combo(widget: Any) -> None:
    """CTkComboBox：与输入框一致的纸面/内凹风格。"""
    try:
        widget.configure(
            fg_color=getattr(P, "FIELD_BG", P.SURFACE_2),
            border_width=1,
            border_color=P.HAIRLINE_STRONG,
            text_color=P.INK,
            button_color=P.SURFACE_2,
            button_hover_color=P.SURFACE_3,
            dropdown_fg_color=P.SURFACE_2,
            dropdown_hover_color=P.SURFACE_3,
            dropdown_text_color=P.INK,
            corner_radius=8,
            font=font(13),
        )
    except Exception:  # noqa: BLE001
        pass


def style_card(frame: ctk.CTkFrame) -> None:
    # CTk 无真阴影：用略强描边模拟分层；护眼模式描边更淡
    border = P.HAIRLINE if _comfort_mode else P.HAIRLINE_STRONG
    frame.configure(
        fg_color=P.SURFACE_1,
        border_width=1,
        border_color=border,
        corner_radius=8,
    )


def style_field(widget: Any) -> None:
    """Entry / Textbox：与面板分层（纸面/内凹）+ 常驻可见边框。"""
    try:
        widget.configure(
            fg_color=getattr(P, "FIELD_BG", P.SURFACE_2),
            border_width=1,
            border_color=P.HAIRLINE_STRONG,
            text_color=P.INK,
            corner_radius=8,
        )
    except Exception:  # noqa: BLE001
        pass
    # placeholder 单独刷（部分控件无此键则忽略）
    try:
        widget.configure(placeholder_text_color=P.INK_TERTIARY)
    except Exception:  # noqa: BLE001
        pass


def style_label(widget: Any) -> None:
    """标签必须透明底，避免出现白/黑色块贴片。"""
    try:
        widget.configure(fg_color="transparent")
    except Exception:  # noqa: BLE001
        pass


def bind_field_focus(widget: Any) -> None:
    """聚焦时用低饱和品牌色描边，失焦恢复默认边框。"""

    def _in(_e: Any = None) -> None:
        try:
            widget.configure(border_width=2, border_color=P.PRIMARY_FOCUS)
        except Exception:  # noqa: BLE001
            pass

    def _out(_e: Any = None) -> None:
        # 不抢错误高亮：若已是危险边则跳过
        try:
            cur = str(widget.cget("border_color")).lower().replace(" ", "")
            danger = {P.DANGER.lower(), P.DANGER_FG.lower()}
            if any(d in cur or d.lstrip("#") in cur for d in danger if d):
                return
        except Exception:  # noqa: BLE001
            pass
        style_field(widget)

    widget.bind("<FocusIn>", _in, add="+")
    widget.bind("<FocusOut>", _out, add="+")


def style_chrome_control(widget: Any) -> None:
    """顶栏 OptionMenu / SegmentedButton。"""
    name = widget.__class__.__name__
    try:
        if name == "CTkOptionMenu":
            widget.configure(
                fg_color=P.SURFACE_2,
                button_color=P.PRIMARY,
                button_hover_color=P.PRIMARY_HOVER,
                text_color=P.INK,
                dropdown_fg_color=P.SURFACE_2,
                dropdown_hover_color=P.SURFACE_3,
                dropdown_text_color=P.INK,
                font=font_caption(),
            )
        elif name == "CTkSegmentedButton":
            widget.configure(
                fg_color=P.SURFACE_2,
                selected_color=P.PRIMARY,
                selected_hover_color=P.PRIMARY_HOVER,
                unselected_color=P.SURFACE_2,
                unselected_hover_color=P.SURFACE_3,
                text_color=P.INK,
                font=font_caption(),
            )
    except Exception:  # noqa: BLE001
        pass


def status_colors(level: str) -> tuple[str, str]:
    if level == "ok":
        return (P.STATUS_OK_BG, P.SUCCESS)
    if level == "warn":
        return (P.STATUS_WARN_BG, P.STATUS_WARN_FG)
    if level == "err":
        return (P.STATUS_ERR_BG, P.STATUS_ERR_FG)
    return (P.SURFACE_2, P.INK_MUTED)


def select_border_color() -> str:
    """列表选中边框：低饱和强调色，避免黑白硬反差。"""
    return getattr(P, "ACCENT", P.PRIMARY)


def select_bg_color() -> str:
    """列表选中底色。"""
    return getattr(P, "SELECT_BG", P.SURFACE_3)


# 兼容旧代码：模块级别名指向当前值（仅启动时正确；UI 请用 P.xxx）
def _sync_aliases() -> None:
    g = globals()
    for key in (
        "PRIMARY",
        "PRIMARY_HOVER",
        "INK",
        "INK_MUTED",
        "INK_SUBTLE",
        "CANVAS",
        "SURFACE_1",
        "SURFACE_2",
        "SURFACE_3",
        "HAIRLINE",
        "SUCCESS",
        "DANGER",
        "DANGER_FG",
    ):
        g[key] = getattr(P, key)


activate_theme(DEFAULT_THEME, persist=False)
_sync_aliases()