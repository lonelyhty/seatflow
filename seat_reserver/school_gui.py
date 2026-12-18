"""Manual school settings. Opening and applying this dialog never access the network."""
from __future__ import annotations

import tkinter as tk
from dataclasses import replace
from tkinter import ttk

from .model import parse_time
from .schools import SchoolEntry, validate_school_target


class SchoolDialog:
    def __init__(self, parent, settings, apply):
        self.settings = settings
        self.apply_callback = apply
        self.window = tk.Toplevel(parent)
        self.window.title("学校与放号规则")
        self.window.geometry("920x610")
        self.window.minsize(810, 590)
        self.window.transient(parent)
        self.window.grab_set()
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.window.bind("<Escape>", lambda _: self.close())
        names = ("school_name", "entry_url", "campus", "floor", "third_level",
                 "release_time", "release_days_before", "days_ahead", "time_unit")
        self.vars = {name: tk.StringVar(self.window, value=getattr(settings, name)) for name in names}
        self.last_entry = settings.entry_url
        body = ttk.Frame(self.window, style="Card.TFrame", padding=20)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        body.columnconfigure(3, weight=1)

        def section(row, title):
            ttk.Label(body, text=title, style="Section.TLabel").grid(
                row=row, column=0, columnspan=4, sticky="w", pady=(12 if row else 0, 5))

        def field(row, name, label, column=0, *, wide=False):
            ttk.Label(body, text=label).grid(
                row=row, column=column, sticky="w", padx=(16 if column else 0, 10), pady=5)
            ttk.Entry(body, textvariable=self.vars[name]).grid(
                row=row, column=column + 1, columnspan=3 if wide else 1, sticky="ew", pady=5)

        section(0, "学校入口")
        field(1, "school_name", "学校名称（备注）", wide=True)
        field(2, "entry_url", "预约入口链接", wide=True)
        self.entry_status = tk.StringVar(self.window)
        ttk.Label(body, textvariable=self.entry_status, style="Muted.TLabel", wraplength=760).grid(
            row=3, column=0, columnspan=4, sticky="w", pady=(0, 5))
        self.vars["entry_url"].trace_add("write", self.entry_changed)
        self.entry_changed()

        section(4, "按预约网页填写位置")
        field(5, "campus", "校区 / 馆名")
        field(5, "floor", "楼层 / 二级区域", 2)
        field(6, "third_level", "三级区域（可空）", wide=True)
        ttk.Label(body, text="请照抄网页显示的名称。比如网页显示 2F，这里也填 2F。没有三级区域时留空。",
                  style="Muted.TLabel", wraplength=760).grid(row=7, column=0, columnspan=4, sticky="w")

        section(8, "按本校规定填写放号规则")
        field(9, "release_time", "放号时间（北京）")
        field(9, "release_days_before", "提前几天放号", 2)
        field(10, "days_ahead", "可预约未来天数")
        field(10, "time_unit", "时段步长（分钟）", 2)
        ttk.Label(body, text="例如今天 08:00 开放明天的座位，提前天数填 1。实际到馆时段在主窗口填写。",
                  style="Muted.TLabel", wraplength=760).grid(row=11, column=0, columnspan=4, sticky="w")
        self.status = tk.StringVar(self.window)
        ttk.Label(body, textvariable=self.status, foreground="#993a22", wraplength=760).grid(
            row=12, column=0, columnspan=4, sticky="w", pady=7)
        body.rowconfigure(12, weight=1)
        footer = ttk.Frame(body, style="Card.TFrame")
        footer.grid(row=13, column=0, columnspan=4, sticky="ew")
        self.apply_button = ttk.Button(footer, text="应用", style="Primary.TButton", command=self.apply)
        self.apply_button.pack(side="right")
        ttk.Button(footer, text="取消", command=self.close).pack(side="right", padx=8)

    def entry_changed(self, *_):
        value = self.vars["entry_url"].get().strip()
        if self.last_entry and value != self.last_entry:
            for name in ("campus", "floor", "third_level", "release_time",
                         "release_days_before", "days_ahead", "time_unit"):
                self.vars[name].set("")
        self.last_entry = value
        if not value:
            self.entry_status.set("请从学习通的图书馆座位预约页面复制完整链接。更换入口后需重新填写位置和放号规则。")
            return
        try:
            SchoolEntry.parse(value)
        except ValueError as error:
            self.entry_status.set(str(error))
        else:
            self.entry_status.set("链接格式正确。请先确认链接属于本校，学校名称仅作备注。")

    def collect(self):
        values = {name: var.get().strip() for name, var in self.vars.items()}
        values["entry_url"] = validate_school_target(values["school_name"], values["entry_url"]).url
        for name in ("release_days_before", "days_ahead", "time_unit"):
            try:
                values[name] = int(values[name])
            except ValueError:
                raise ValueError("请填写提前天数、可预约天数和步长，三项均为整数。") from None
        return replace(self.settings, **values)

    def apply(self):
        try:
            settings = self.collect()
            settings.validate_school()
            parse_time(settings.release_time)
            self.apply_callback(settings)
        except ValueError as error:
            self.status.set(str(error))
            return
        self.close()

    def close(self):
        self.window.destroy()
