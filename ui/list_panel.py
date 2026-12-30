# -*- coding: utf-8 -*-
"""左侧 MCP 服务列表：搜索、批量勾选（计数/全选/清空）、未保存红点、禁用淡化。"""

from __future__ import annotations

from typing import Any, Callable

import customtkinter as ctk

from ui.theme import (
    P,
    bind_field_focus,
    font,
    font_caption,
    font_title,
    select_bg_color,
    select_border_color,
    style_field,
    style_ghost_button,
    style_secondary_button,
)
from utils.i18n import t


class ListPanel(ctk.CTkFrame):
    def __init__(
        self,
        master: Any,
        on_select: Callable[[str | None], None],
        on_selection_change: Callable[[], None] | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(master, **kwargs)
        self._on_select = on_select
        self._on_selection_change = on_selection_change
        self._servers: list[dict[str, Any]] = []
        self._selected: str | None = None
        self._dirty_names: set[str] = set()
        self._checked: set[str] = set()
        self._filter = ""
        self._anchor: str | None = None  # Shift 区间锚点

        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=14, pady=(14, 2))
        self._title = ctk.CTkLabel(head, text="", font=font_title(), text_color=P.INK)
        self._title.pack(side="left")
        self._count_label = ctk.CTkLabel(
            head, text="", text_color=P.INK_SUBTLE, font=font_caption()
        )
        self._count_label.pack(side="right")

        self._sub = ctk.CTkLabel(self, text="", text_color=P.INK_SUBTLE, font=font_caption())
        self._sub.pack(anchor="w", padx=14, pady=(0, 2))

        self._dirty_bar = ctk.CTkLabel(
            self, text="", text_color=P.DIRTY_FG, font=font_caption()
        )
        self._dirty_bar.pack(anchor="w", padx=14, pady=(0, 2))

        self._search = ctk.CTkEntry(
            self,
            height=30,
            placeholder_text=t("list_search_ph"),
        )
        self._search.pack(fill="x", padx=12, pady=(0, 4))
        style_field(self._search)
        bind_field_focus(self._search)
        self._search.bind("<KeyRelease>", self._on_search)

        self._hint_keys = ctk.CTkLabel(
            self, text="", text_color=P.INK_TERTIARY, font=font_caption(), fg_color="transparent"
        )
        self._hint_keys.pack(anchor="w", padx=14, pady=(0, 4))

        # 批量勾选区：贴近列表底部（计数/全选/清空 + 主窗放入 6 个批量按钮）
        self.batch_area = ctk.CTkFrame(self, fg_color="transparent")
        self.batch_area.pack(side="bottom", fill="x", padx=10, pady=(4, 8))
        check_bar = ctk.CTkFrame(self.batch_area, fg_color="transparent")
        check_bar.pack(fill="x", padx=2, pady=(0, 4))
        self._checked_label = ctk.CTkLabel(
            check_bar, text="", text_color=P.INK_SUBTLE, font=font_caption(), fg_color="transparent"
        )
        self._checked_label.pack(side="left")
        self._btn_check_none = ctk.CTkButton(
            check_bar, text="", width=46, height=24, command=self.clear_checked
        )
        self._btn_check_none.pack(side="right")
        style_ghost_button(self._btn_check_none)
        self._btn_check_all = ctk.CTkButton(
            check_bar, text="", width=46, height=24, command=self.select_all_checked
        )
        self._btn_check_all.pack(side="right", padx=(0, 4))
        style_ghost_button(self._btn_check_all)

        self.batch_buttons_frame = ctk.CTkFrame(self.batch_area, fg_color="transparent")
        self.batch_buttons_frame.pack(fill="x")

        self._listbox = ctk.CTkScrollableFrame(self, fg_color=P.SURFACE_1, width=220)
        self._listbox.pack(fill="both", expand=True, padx=10, pady=(0, 4))
        self._row_widgets: list[Any] = []
        self.apply_language()

    def _refresh_counts(self) -> None:
        n = len(self._servers)
        m = len(self._checked)
        count_txt = t("list_count_selected", n=n, m=m) if m else t("list_count", n=n)
        self._count_label.configure(text=count_txt, text_color=P.INK_SUBTLE)
        self._checked_label.configure(text=t("batch_checked_count", m=m), text_color=P.INK_SUBTLE)
        try:
            self._btn_check_all.configure(state="normal" if self._servers else "disabled")
            self._btn_check_none.configure(state="normal" if m else "disabled")
        except Exception:  # noqa: BLE001
            pass

    def _notify_selection_change(self) -> None:
        self._refresh_counts()
        if self._on_selection_change:
            self._on_selection_change()

    def apply_language(self) -> None:
        self._title.configure(text=t("list_title"), text_color=P.INK)
        self._sub.configure(text=t("list_sub"), text_color=P.INK_SUBTLE)
        self._hint_keys.configure(text=t("list_keys_hint"), text_color=P.INK_TERTIARY)
        self._search.configure(placeholder_text=t("list_search_ph"))
        self._btn_check_all.configure(text=t("list_check_all"))
        self._btn_check_none.configure(text=t("list_check_none"))
        style_field(self._search)
        self._refresh_dirty_bar()
        self._refresh_counts()
        self._rebuild()

    def apply_theme(self) -> None:
        self.configure(fg_color=P.SURFACE_1, border_color=P.HAIRLINE)
        try:
            self._listbox.configure(fg_color=P.SURFACE_1)
        except Exception:  # noqa: BLE001
            pass
        self._title.configure(text_color=P.INK)
        self._sub.configure(text_color=P.INK_SUBTLE)
        self._hint_keys.configure(text_color=P.INK_TERTIARY)
        style_field(self._search)
        style_ghost_button(self._btn_check_all)
        style_ghost_button(self._btn_check_none)
        self.apply_language()

    def focus_search(self) -> None:
        self._search.focus_set()
        self._search.select_range(0, "end")

    def set_dirty_names(self, names: set[str]) -> None:
        self._dirty_names = set(names)
        self._refresh_dirty_bar()
        self._rebuild()

    def _refresh_dirty_bar(self) -> None:
        n = len(self._dirty_names)
        if n:
            self._dirty_bar.configure(text=t("list_dirty_count", n=n), text_color=P.DIRTY_FG)
        else:
            self._dirty_bar.configure(text="")

    def set_servers(self, servers: list[dict[str, Any]], select_name: str | None = None) -> None:
        self._servers = list(servers)
        valid = {s["name"] for s in self._servers}
        self._checked &= valid
        self._dirty_names &= valid
        if select_name is not None:
            self._selected = select_name
        elif self._selected and self._selected not in valid:
            self._selected = None
        self._refresh_dirty_bar()
        self._refresh_counts()
        self._rebuild()
        if self._on_selection_change:
            self._on_selection_change()

    def get_selected_name(self) -> str | None:
        return self._selected

    def get_checked_names(self) -> list[str]:
        return [s["name"] for s in self._servers if s["name"] in self._checked]

    def get_visible_names(self) -> list[str]:
        return [s["name"] for s in self._filtered()]

    def set_checked_names(self, names: list[str] | set[str]) -> None:
        valid = {s["name"] for s in self._servers}
        self._checked = set(names) & valid
        self._rebuild()
        self._notify_selection_change()

    def select_all_checked(self) -> None:
        self._checked.update(self.get_visible_names())
        self._rebuild()
        self._notify_selection_change()

    def clear_checked(self) -> None:
        self._checked.clear()
        self._rebuild()
        self._notify_selection_change()

    def _on_search(self, *_a: Any) -> None:
        self._filter = self._search.get().strip().lower()
        self._rebuild()

    def _filtered(self) -> list[dict[str, Any]]:
        if not self._filter:
            return self._servers
        out = []
        for s in self._servers:
            blob = " ".join(
                [
                    str(s.get("name") or ""),
                    str(s.get("command") or ""),
                    str(s.get("url") or ""),
                    str(s.get("description") or ""),
                    " ".join(str(a) for a in (s.get("args") or [])),
                ]
            ).lower()
            if self._filter in blob:
                out.append(s)
        return out

    def _rebuild(self) -> None:
        for w in self._row_widgets:
            w.destroy()
        self._row_widgets.clear()

        servers = self._filtered()
        if not self._servers:
            empty = ctk.CTkFrame(
                self._listbox,
                fg_color=P.SURFACE_2,
                corner_radius=8,
                border_width=1,
                border_color=P.HAIRLINE,
            )
            empty.pack(fill="x", padx=2, pady=8)
            inner = ctk.CTkFrame(empty, fg_color="transparent")
            inner.pack(fill="x", padx=12, pady=14)
            ctk.CTkLabel(
                inner, text=t("list_empty_title"), font=font(13, "bold"), text_color=P.INK
            ).pack(anchor="w")
            ctk.CTkLabel(
                inner,
                text=t("list_empty_body"),
                text_color=P.INK_SUBTLE,
                justify="left",
                font=font_caption(),
            ).pack(anchor="w", pady=(6, 0))
            self._row_widgets.append(empty)
            return

        if not servers:
            miss = ctk.CTkLabel(
                self._listbox, text=t("list_no_match"), text_color=P.INK_MUTED, font=font_caption()
            )
            miss.pack(pady=12)
            self._row_widgets.append(miss)
            return

        for s in servers:
            name = s["name"]
            enabled = not s.get("disabled", False)
            status = t("list_enabled") if enabled else t("list_disabled")
            dirty = name in self._dirty_names
            status_color = P.SUCCESS if enabled else P.INK_TERTIARY
            selected = name == self._selected
            checked = name in self._checked

            # 禁用淡化；选中用低饱和底，避免黑白硬反差
            if selected:
                bg = select_bg_color()
            elif not enabled:
                bg = P.SURFACE_1
            else:
                bg = P.SURFACE_2

            row = ctk.CTkFrame(
                self._listbox,
                fg_color=bg,
                corner_radius=8,
                border_width=1,
                border_color=select_border_color() if selected else P.HAIRLINE,
            )
            row.pack(fill="x", padx=2, pady=3)

            content = ctk.CTkFrame(row, fg_color="transparent")
            content.pack(fill="x", padx=8, pady=6)
            top = ctk.CTkFrame(content, fg_color="transparent")
            top.pack(fill="x")

            var = ctk.BooleanVar(value=checked)

            def _toggle(n: str = name, v: ctk.BooleanVar = var) -> None:
                if v.get():
                    self._checked.add(n)
                else:
                    self._checked.discard(n)
                self._notify_selection_change()

            chk = ctk.CTkCheckBox(top, text="", width=22, variable=var, command=_toggle)
            chk.pack(side="left")

            # 脏项柔和标记；禁用仅降字色，不用划掉符号
            title_color = P.DIRTY_FG if dirty else (P.INK_TERTIARY if not enabled else P.INK)
            mark = "· " if dirty else ""
            title_txt = f"{mark}{name}"
            if dirty:
                title_txt += t("list_unsaved")

            lbl = ctk.CTkLabel(
                top,
                text=title_txt,
                anchor="w",
                font=font(13, "bold" if selected else "normal"),
                text_color=title_color,
            )
            lbl.pack(side="left", fill="x", expand=True)

            ctk.CTkLabel(
                content,
                text=status,
                anchor="w",
                font=font_caption(),
                text_color=status_color,
            ).pack(fill="x", padx=(28, 0))

            def _click(event: Any, n: str = name) -> None:
                ctrl = bool(event.state & 0x4)
                shift = bool(event.state & 0x1)
                if shift and self._anchor:
                    names = [x["name"] for x in self._filtered()]
                    try:
                        i0, i1 = names.index(self._anchor), names.index(n)
                        lo, hi = min(i0, i1), max(i0, i1)
                        for nm in names[lo : hi + 1]:
                            self._checked.add(nm)
                    except ValueError:
                        self._checked.add(n)
                    self._rebuild()
                    self._notify_selection_change()
                    self._on_select(n)
                    return
                if ctrl:
                    if n in self._checked:
                        self._checked.discard(n)
                    else:
                        self._checked.add(n)
                    self._anchor = n
                    self._rebuild()
                    self._notify_selection_change()
                    self._on_select(n)
                    return
                self._anchor = n
                self._on_select(n)

            for w in (row, content, lbl):
                w.bind("<Button-1>", _click)
            self._row_widgets.append(row)

    def _select(self, name: str) -> None:
        self._on_select(name)