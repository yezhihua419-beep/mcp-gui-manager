# -*- coding: utf-8 -*-
"""主题对比度与字号回归测试（W-006）：静态调色板计算 WCAG AA 比值，不创建 Tk 窗口。"""

from __future__ import annotations

import unittest

from ui.theme import BUTTON_SIZE, CAPTION_SIZE, _PALETTES


def _lum(color: str) -> float:
    c = color.lstrip("#")
    rgb = [int(c[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]

    def _lin(v: float) -> float:
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = (_lin(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(fg: str, bg: str) -> float:
    a, b = _lum(fg), _lum(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


# 实际 UI 中出现的文字/底色组合：全部要求 ≥ 4.5:1（WCAG AA 正文）
PAIRS: list[tuple[str, str]] = [
    ("INK_TERTIARY", "SURFACE_1"),
    ("INK_TERTIARY", "SURFACE_2"),
    ("INK_TERTIARY", "FIELD_BG"),
    ("INK_SUBTLE", "SURFACE_1"),
    ("INK_SUBTLE", "SURFACE_2"),
    ("INK_SUBTLE", "FIELD_BG"),
    ("INK_MUTED", "SURFACE_1"),
    ("INK_MUTED", "SURFACE_2"),
    ("INK_MUTED", "FIELD_BG"),
    ("INK", "SURFACE_1"),
    ("INK", "SURFACE_2"),
    ("INK", "FIELD_BG"),
    ("ON_PRIMARY", "PRIMARY"),
    ("ON_PRIMARY", "PRIMARY_HOVER"),
    ("SUCCESS", "SURFACE_1"),
    ("SUCCESS", "SURFACE_2"),
    ("SUCCESS", "STATUS_OK_BG"),
    ("DIRTY_FG", "SURFACE_1"),
    ("DIRTY_FG", "SURFACE_2"),
    ("STATUS_WARN_FG", "STATUS_WARN_BG"),
    ("STATUS_ERR_FG", "STATUS_ERR_BG"),
    ("DANGER_FG", "SURFACE_1"),
    ("DANGER_FG", "SURFACE_2"),
    ("DANGER_FG", "FIELD_BG"),
    ("WARN", "SURFACE_1"),
    ("WARN", "SURFACE_2"),
]


class ThemeContrastTests(unittest.TestCase):
    def test_all_palettes_meet_wcag_aa(self) -> None:
        for name, pal in _PALETTES.items():
            with self.subTest(theme=name):
                for fg, bg in PAIRS:
                    self.assertIn(fg, pal, f"{name} missing {fg}")
                    self.assertIn(bg, pal, f"{name} missing {bg}")
                    ratio = contrast(pal[fg], pal[bg])
                    self.assertGreaterEqual(
                        ratio,
                        4.5,
                        f"{name}: {fg} on {bg} = {ratio:.2f} (<4.5)",
                    )

    def test_danger_button_soft_white_text(self) -> None:
        for name, pal in _PALETTES.items():
            with self.subTest(theme=name):
                for bg in ("DANGER", "DANGER_HOVER"):
                    ratio = contrast("#f7f8fa", pal[bg])
                    self.assertGreaterEqual(
                        ratio, 4.5, f"{name}: #f7f8fa on {bg} = {ratio:.2f} (<4.5)"
                    )

    def test_typography_scale_matches_design_floor(self) -> None:
        self.assertEqual(CAPTION_SIZE, 12)
        self.assertEqual(BUTTON_SIZE, 13)


if __name__ == "__main__":
    unittest.main()