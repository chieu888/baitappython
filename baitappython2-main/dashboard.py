"""
Dashboard - Giao diện dashboard hiển thị thông tin thời tiết
- Hiển thị nhiệt độ
- Hiển thị độ ẩm
- Hiển thị sức gió
- Ô nhập thành phố nằm ở main.py
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

import pandas as pd


class DashboardFrame(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg="#1a1a2e")

        # Header label
        header = tk.Frame(self, bg="#1a1a2e")
        header.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(
            header,
            text="📊  Dashboard",
            font=("Segoe UI", 13, "bold"),
            fg="#e0e0ff",
            bg="#1a1a2e",
        ).pack(anchor="w")

        # Divider
        tk.Frame(self, bg="#4a4a8a", height=1).pack(fill="x", padx=12, pady=(0, 8))

        # City label
        self.city_value = tk.StringVar(value="Thành phố: --")
        tk.Label(
            self,
            textvariable=self.city_value,
            font=("Segoe UI", 11, "bold"),
            fg="#a0cfff",
            bg="#1a1a2e",
        ).pack(anchor="w", padx=16, pady=(0, 8))

        # Cards container
        cards = tk.Frame(self, bg="#1a1a2e")
        cards.pack(fill="x", padx=12, pady=(0, 12))

        self.temp_value     = tk.StringVar(value="-- °C")
        self.humidity_value = tk.StringVar(value="-- %")
        self.wind_value     = tk.StringVar(value="-- m/s")

        card_data = [
            ("🌡️", "Nhiệt độ",  self.temp_value,     "#ff6b6b", "#2e1a1a"),
            ("💧", "Độ ẩm",     self.humidity_value, "#4ecdc4", "#1a2e2d"),
            ("🌬️", "Sức gió",   self.wind_value,     "#a29bfe", "#1e1a2e"),
        ]

        for col, (icon, title, var, accent, bg) in enumerate(card_data):
            self._create_card(cards, icon, title, var, accent, bg, col)
            cards.columnconfigure(col, weight=1)

    def _create_card(
        self,
        parent: tk.Frame,
        icon: str,
        title: str,
        variable: tk.StringVar,
        accent: str,
        card_bg: str,
        column: int,
    ) -> None:
        outer = tk.Frame(parent, bg=accent, padx=2, pady=2)
        outer.grid(row=0, column=column, sticky="nsew", padx=8, pady=4)

        inner = tk.Frame(outer, bg=card_bg, padx=14, pady=12)
        inner.pack(fill="both", expand=True)

        top = tk.Frame(inner, bg=card_bg)
        top.pack(fill="x")
        tk.Label(top, text=icon, font=("Segoe UI", 18), bg=card_bg, fg=accent).pack(side="left")
        tk.Label(top, text=title, font=("Segoe UI", 10, "bold"),
                 bg=card_bg, fg="#cccccc").pack(side="left", padx=(6, 0))

        tk.Label(
            inner,
            textvariable=variable,
            font=("Segoe UI", 22, "bold"),
            fg=accent,
            bg=card_bg,
        ).pack(anchor="w", pady=(6, 0))

    def update_dashboard(self, df: "pd.DataFrame") -> None:
        first_row = df.iloc[0]
        self.city_value.set(f"Thành phố: {first_row['Thành phố']}")
        self.temp_value.set(f"{first_row['Nhiệt độ (°C)']} °C")
        self.humidity_value.set(f"{first_row['Độ ẩm (%)']} %")
        self.wind_value.set(f"{first_row['Mức gió (m/s)']} m/s")

    def reset(self) -> None:
        self.city_value.set("Thành phố: --")
        self.temp_value.set("-- °C")
        self.humidity_value.set("-- %")
        self.wind_value.set("-- m/s")
