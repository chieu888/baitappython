"""
Bài hoàn chỉnh: Dashboard + Forecast + Biểu đồ
Kiến trúc MVC:
  - Model  : CSV (đọc/ghi bằng Pandas + Numpy)
  - View   : Tkinter (Main window + Sub window Thêm + Sub window Sửa)
  - Controller: Python (WeatherApp, AddWindow, EditWindow)
Bổ sung đủ tiêu chí 8 điểm:
  - Thêm / Sửa / Xóa dữ liệu trong bảng
  - Import CSV / Export CSV
  - About window (phiên bản, tác giả, ngày phát hành)
  - Tìm kiếm dữ liệu
  - Thống kê (numpy + pandas): nhiệt độ TB, max, min, độ ẩm TB, gió TB
  - Input validation + messagebox đầy đủ
  - Sub window Thêm, Sub window Sửa
  - Xóa có xác nhận, sửa nhiều dòng báo lỗi
"""

from __future__ import annotations

import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from datetime import date

import numpy as np
import pandas as pd

from api_runner import fetch_today_cities_vn, run_original_api
from dashboard import DashboardFrame
from forecast import ForecastChartFrame

# ───────────────────────── Hằng số ─────────────────────────────
APP_NAME    = "Weather Dashboard"
APP_VERSION = "1.0.0"
APP_AUTHOR  = "Nhóm 99"
APP_DATE    = "02/06/2025"

COLUMNS = ["Thành phố", "Ngày", "Nhiệt độ (°C)", "Độ ẩm (%)", "Mức gió (m/s)", "Mô tả"]

VN_CITIES = [
    "Hanoi", "Ho Chi Minh", "Da Nang", "Hai Phong", "Can Tho",
    "Nha Trang", "Hue", "Vung Tau", "Bien Hoa", "Buon Ma Thuot",
    "Rach Gia", "Phan Thiet", "Quang Ninh",
]


# ═══════════════════════ Sub window: THÊM ═══════════════════════
class AddWindow(tk.Toplevel):
    """Sub window để thêm một bản ghi thời tiết mới vào bảng."""

    def __init__(self, master: "WeatherApp"):#xử lý logic mở sub window thêm dữ liệu mới, khi người dùng bấm nút "Thêm" thì sẽ mở một cửa sổ mới (AddWindow) để người dùng nhập thông tin thời tiết mới, sau khi người dùng lưu thì sẽ thêm bản ghi mới vào DataFrame hiện tại của ứng dụng, làm mới bảng và cập nhật thống kê
        super().__init__(master)
        self.master_app = master
        self.title("➕ Thêm dữ liệu thời tiết")
        self.geometry("420x360")
        self.resizable(False, False)
        self.grab_set()  # Modal

        frame = ttk.Frame(self, padding=20)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Thêm dữ liệu thời tiết",
                  font=("Arial", 13, "bold")).pack(anchor="w", pady=(0, 12))

        self._vars: dict[str, tk.StringVar] = {}
        fields = [
            ("Thành phố",      "city",  "Ví dụ: Hanoi"),
            ("Ngày",           "date",  "Ví dụ: 2025-06-02"),
            ("Nhiệt độ (°C)",  "temp",  "Ví dụ: 30.5"),
            ("Độ ẩm (%)",      "humid", "Ví dụ: 75"),
            ("Mức gió (m/s)",  "wind",  "Ví dụ: 3.2"),
            ("Mô tả",          "desc",  "Ví dụ: Mưa nhẹ"),
        ]

        form = ttk.Frame(frame)
        form.pack(fill="x")
        for i, (label, key, placeholder) in enumerate(fields):
            ttk.Label(form, text=f"{label}:", width=16, anchor="w").grid(
                row=i, column=0, sticky="w", pady=5)
            var = tk.StringVar()
            entry = ttk.Entry(form, textvariable=var, width=28)
            entry.grid(row=i, column=1, sticky="w", pady=5)
            entry.insert(0, placeholder)
            entry.bind("<FocusIn>",  lambda e, p=placeholder, v=var: v.set("") if v.get() == p else None)
            self._vars[key] = var

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(pady=(16, 0))
        ttk.Button(btn_frame, text="✅ Lưu",  command=self._save).pack(side="left", padx=8)
        ttk.Button(btn_frame, text="❌ Hủy",  command=self.destroy).pack(side="left", padx=8)

    def _save(self):#xử lý nút button thêm dữ liệu mới vào bảng, kiểm tra dữ liệu nhập vào có hợp lệ không, nếu hợp lệ thì thêm vào DataFrame hiện tại của ứng dụng, nếu chưa có thì tạo mới, sau đó làm mới bảng và cập nhật thống kê
        city  = self._vars["city"].get().strip()
        day   = self._vars["date"].get().strip()
        temp  = self._vars["temp"].get().strip()
        humid = self._vars["humid"].get().strip()
        wind  = self._vars["wind"].get().strip()
        desc  = self._vars["desc"].get().strip()

        # ── Validation ──
        placeholders = {"Ví dụ: Hanoi", "Ví dụ: 2025-06-02", "Ví dụ: 30.5",
                        "Ví dụ: 75", "Ví dụ: 3.2", "Ví dụ: Mưa nhẹ"}
        for name, val in [("Thành phố", city), ("Ngày", day), ("Nhiệt độ", temp),
                           ("Độ ẩm", humid), ("Mức gió", wind), ("Mô tả", desc)]:
            if not val or val in placeholders: #validation nếu người dùng chưa nhập gì hoặc vẫn để nguyên placeholder thì sẽ báo lỗi
                return messagebox.showwarning("Thiếu dữ liệu",
                    f"⚠️ Vui lòng nhập đầy đủ trường: {name}", parent=self)

        try:
            float(temp)
        except ValueError:
            return messagebox.showwarning("Sai kiểu dữ liệu",
                "⚠️ Nhiệt độ phải là số.\nVí dụ: 30.5", parent=self)
        try:
            float(humid)
        except ValueError:
            return messagebox.showwarning("Sai kiểu dữ liệu",
                "⚠️ Độ ẩm phải là số.\nVí dụ: 75", parent=self)
        try:
            float(wind)
        except ValueError:
            return messagebox.showwarning("Sai kiểu dữ liệu",
                "⚠️ Mức gió phải là số.\nVí dụ: 3.2", parent=self)

        new_row = pd.DataFrame([{
            "Thành phố":     city,
            "Ngày":          day,
            "Nhiệt độ (°C)": float(temp),
            "Độ ẩm (%)":     float(humid),
            "Mức gió (m/s)": float(wind),
            "Mô tả":         desc,
        }])#thêm bản ghi mới vào DataFrame hiện tại của ứng dụng, nếu chưa có thì tạo mới, sau đó làm mới bảng và cập nhật thống kê

        if self.master_app._current_df is None:
            self.master_app._current_df = new_row
        else:
            self.master_app._current_df = pd.concat(
                [self.master_app._current_df, new_row], ignore_index=True)

        self.master_app._refresh_table()
        self.master_app._update_stats(self.master_app._current_df)
        self.master_app.status_var.set("✅ Đã thêm bản ghi mới")
        messagebox.showinfo("Thành công", "✅ Đã thêm dữ liệu vào bảng!", parent=self)
        self.destroy()


# ═══════════════════════ Sub window: SỬA ════════════════════════
class EditWindow(tk.Toplevel):
    """Sub window để sửa một bản ghi đang được chọn trong bảng."""

    def __init__(self, master: "WeatherApp", row_index: int, row_data: dict):
        super().__init__(master)
        self.master_app = master
        self.row_index  = row_index
        self.title("✏️ Sửa dữ liệu thời tiết")
        self.geometry("420x360")
        self.resizable(False, False)
        self.grab_set()

        frame = ttk.Frame(self, padding=20)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Sửa dữ liệu thời tiết",
                  font=("Arial", 13, "bold")).pack(anchor="w", pady=(0, 12))

        self._vars: dict[str, tk.StringVar] = {}
        fields = [
            ("Thành phố",      "Thành phố"),
            ("Ngày",           "Ngày"),
            ("Nhiệt độ (°C)",  "Nhiệt độ (°C)"),
            ("Độ ẩm (%)",      "Độ ẩm (%)"),
            ("Mức gió (m/s)",  "Mức gió (m/s)"),
            ("Mô tả",          "Mô tả"),
        ]

        form = ttk.Frame(frame)
        form.pack(fill="x")
        for i, (label, col_key) in enumerate(fields):
            ttk.Label(form, text=f"{label}:", width=16, anchor="w").grid(
                row=i, column=0, sticky="w", pady=5)
            var = tk.StringVar(value=str(row_data.get(col_key, "")))
            ttk.Entry(form, textvariable=var, width=28).grid(
                row=i, column=1, sticky="w", pady=5)
            self._vars[col_key] = var

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(pady=(16, 0))
        ttk.Button(btn_frame, text="✅ Lưu",  command=self._save).pack(side="left", padx=8)
        ttk.Button(btn_frame, text="❌ Hủy",  command=self.destroy).pack(side="left", padx=8)

    def _save(self):#xử lý nút button lưu sau khi sửa dữ liệu, kiểm tra dữ liệu nhập vào có hợp lệ không, nếu hợp lệ thì cập nhật vào DataFrame hiện tại của ứng dụng, sau đó làm mới bảng và cập nhật thống kê
        city  = self._vars["Thành phố"].get().strip()
        day   = self._vars["Ngày"].get().strip()
        temp  = self._vars["Nhiệt độ (°C)"].get().strip()
        humid = self._vars["Độ ẩm (%)"].get().strip()
        wind  = self._vars["Mức gió (m/s)"].get().strip()
        desc  = self._vars["Mô tả"].get().strip()

        # ── Validation ──
        for name, val in [("Thành phố", city), ("Ngày", day), ("Mô tả", desc)]:
            if not val:
                return messagebox.showwarning("Thiếu dữ liệu",
                    f"⚠️ Vui lòng nhập đầy đủ trường: {name}", parent=self)
        try:
            float(temp)
        except ValueError:
            return messagebox.showwarning("Sai kiểu dữ liệu",
                "⚠️ Nhiệt độ phải là số.\nVí dụ: 30.5", parent=self)
        try:
            float(humid)
        except ValueError:
            return messagebox.showwarning("Sai kiểu dữ liệu",
                "⚠️ Độ ẩm phải là số.\nVí dụ: 75", parent=self)
        try:
            float(wind)
        except ValueError:
            return messagebox.showwarning("Sai kiểu dữ liệu",
                "⚠️ Mức gió phải là số.\nVí dụ: 3.2", parent=self)

        df = self.master_app._current_df
        df.at[self.row_index, "Thành phố"]     = city
        df.at[self.row_index, "Ngày"]           = day
        df.at[self.row_index, "Nhiệt độ (°C)"]  = float(temp)
        df.at[self.row_index, "Độ ẩm (%)"]      = float(humid)
        df.at[self.row_index, "Mức gió (m/s)"]  = float(wind)
        df.at[self.row_index, "Mô tả"]          = desc

        self.master_app._refresh_table()#thêm bản ghi mới vào DataFrame hiện tại của ứng dụng, nếu chưa có thì tạo mới, sau đó làm mới bảng và cập nhật thống kê
        self.master_app._update_stats(df)
        self.master_app.status_var.set("✅ Đã cập nhật bản ghi")
        messagebox.showinfo("Thành công", "✅ Đã lưu thay đổi!", parent=self)
        self.destroy()


# ═══════════════════════ Main Window ════════════════════════════
class WeatherApp(tk.Tk):#xử lý logic chính của ứng dụng, xây dựng giao diện chính với menu bar, header, thanh thống kê và nội dung chính, xử lý nút bấm lấy dữ liệu từ API, thêm/sửa/xóa bản ghi, import/export CSV, tìm kiếm dữ liệu, cập nhật bảng và thống kê
    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME} v{APP_VERSION}")
        self.geometry("1200x860")
        self.minsize(950, 700)
        self.configure(bg="#0d0d1a")

        # ── Dark ttk style ──────────────────────────────────────
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background="#0d0d1a", foreground="#e0e0ff",
                        font=("Segoe UI", 9))
        style.configure("TFrame",       background="#0d0d1a")
        style.configure("TLabel",       background="#0d0d1a", foreground="#e0e0ff")
        style.configure("TLabelframe",  background="#0d0d1a", foreground="#a0cfff")
        style.configure("TLabelframe.Label", background="#0d0d1a", foreground="#a0cfff",
                        font=("Segoe UI", 9, "bold"))
        style.configure("TButton",      background="#16213e", foreground="#e0e0ff",
                        borderwidth=0, relief="flat", padding=(8, 5))
        style.map("TButton",
                  background=[("active", "#0f3460"), ("pressed", "#533483")],
                  foreground=[("active", "#ffffff")])
        style.configure("TEntry",       fieldbackground="#16213e", foreground="#e0e0ff",
                        insertcolor="#e0e0ff", borderwidth=1, relief="flat")
        style.configure("TScrollbar",   background="#16213e", troughcolor="#0d0d1a",
                        borderwidth=0)

        self._current_df: pd.DataFrame | None = None
        self._api_thread: threading.Thread | None = None
        self._today_thread: threading.Thread | None = None
        self._request_id: int = 0  # tăng mỗi lần bấm để bỏ qua kết quả cũ

        self.city_var   = tk.StringVar(value="")
        self.search_var = tk.StringVar(value="")
        self.status_var = tk.StringVar(value="Nhập thành phố rồi bấm Lấy dữ liệu API")

        self._build_menubar()
        self._build_header()
        self._build_stats_bar()
        self._build_content()

    # ── Menu bar ─────────────────────────────────────────────────
    def _build_menubar(self):#xây dựng menu bar với các mục File (Import CSV, Export CSV, Exit) và Help (Hướng dẫn, Giới thiệu), mỗi mục sẽ gọi một hàm xử lý tương ứng khi được chọn
        menubar = tk.Menu(self)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="📥  Import CSV...", command=self.import_csv)
        file_menu.add_command(label="📤  Export CSV...", command=self.export_csv)
        file_menu.add_separator()
        file_menu.add_command(label="❌  Thoát", command=self.quit)
        menubar.add_cascade(label="File", menu=file_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="📖  Hướng dẫn", command=self.show_help_form)
        help_menu.add_command(label="ℹ️   Giới thiệu", command=self.show_about)
        menubar.add_cascade(label="Trợ giúp", menu=help_menu)

        self.config(menu=menubar)

    # ── Header ───────────────────────────────────────────────────
    def _build_header(self):#xử lý nút bấm thêm icon hoặc màu button
        header = ttk.Frame(self, padding=(14, 12, 14, 6))
        header.pack(fill="x")

        # Gradient-like title bar
        title_bar = tk.Frame(header, bg="#0f3460", pady=8)
        title_bar.pack(fill="x", pady=(0, 10))
        tk.Label(title_bar, text=f"🌤  {APP_NAME}",
                 font=("Segoe UI", 20, "bold"),
                 fg="#e0e0ff", bg="#0f3460").pack(side="left", padx=16)
        tk.Label(title_bar, text=f"v{APP_VERSION}",
                 font=("Segoe UI", 10),
                 fg="#a0cfff", bg="#0f3460").pack(side="left")

        # Hàng 1: nhập thành phố + nút API
        row1 = ttk.Frame(header)
        row1.pack(fill="x", pady=(10, 4))

        ttk.Label(row1, text="Thành phố:").pack(side="left")
        city_entry = ttk.Entry(row1, textvariable=self.city_var, width=26)
        city_entry.pack(side="left", padx=6)
        city_entry.bind("<Return>", lambda e: self.load_weather())

        api_buttons = [
            ("🔍 Lấy dữ liệu", self.load_weather,     "get"),
            ("🌏 Hôm nay",      self.show_today_cities, "tod"),
            ("🔄 Dùng lại",     self.reset_app,         "rst"),
            ("ℹ️  About",        self.show_about,        "abt"),
        ]
        self._btn: dict[str, ttk.Button] = {}
        for label, cmd, key in api_buttons:
            btn = ttk.Button(row1, text=label, command=cmd)
            btn.pack(side="left", padx=4)
            self._btn[key] = btn

        # Hàng 2: CRUD + Import/Export
        row2 = ttk.Frame(header)
        row2.pack(fill="x", pady=(0, 4))

        ttk.Label(row2, text="Dữ liệu bảng:").pack(side="left")
        crud_buttons = [
            ("➕ Thêm",       self.open_add_window,  "add"),
            ("✏️  Sửa",        self.open_edit_window, "edit"),
            ("🗑️  Xóa",        self.delete_row,       "del"),
            ("📥 Import CSV", self.import_csv,        "imp"),
            ("📤 Export CSV", self.export_csv,        "exp"),
        ]
        for label, cmd, key in crud_buttons:
            btn = ttk.Button(row2, text=label, command=cmd)
            btn.pack(side="left", padx=4)
            self._btn[key] = btn

        # Hàng 3: tìm kiếm
        row3 = ttk.Frame(header)
        row3.pack(fill="x", pady=(0, 4))

        ttk.Label(row3, text="🔎 Tìm kiếm:").pack(side="left")
        search_entry = ttk.Entry(row3, textvariable=self.search_var, width=28)
        search_entry.insert(0, "Ví dụ: Hanoi, 2025-06-02, mưa")
        search_entry.bind("<FocusIn>", lambda e: (search_entry.delete(0, tk.END) if search_entry.get() == "Ví dụ: Hanoi, 2025-06-02, mưa" else None))
        search_entry.bind("<FocusOut>", lambda e: search_entry.insert(0, "Ví dụ: Hanoi, 2025-06-02, mưa") if not search_entry.get().strip() else None)
        search_entry.pack(side="left", padx=6)
        search_entry.bind("<KeyRelease>", lambda e: self._filter_table())
        ttk.Button(row3, text="Xóa bộ lọc",
                   command=self._clear_search).pack(side="left", padx=4)
        ttk.Label(row3, textvariable=self.status_var,
                  foreground="gray").pack(side="left", padx=12)

    # ── Thanh thống kê ───────────────────────────────────────────
    def _build_stats_bar(self):#xây dựng thanh thống kê sử dụng Pandas và Numpy để tính toán các giá trị thống kê như nhiệt độ trung bình, cao nhất, thấp nhất, độ ẩm trung bình, gió trung bình và số bản ghi hiện có trong bảng, sau đó hiển thị chúng trong một LabelFrame ở phía dưới header
        stats_outer = tk.Frame(self, bg="#16213e", pady=1)
        stats_outer.pack(fill="x", padx=12, pady=(0, 8))
        stats_frame = tk.Frame(stats_outer, bg="#16213e", pady=6)
        stats_frame.pack(fill="x")

        tk.Label(stats_frame, text="📊 Thống kê",
                 font=("Segoe UI", 9, "bold"),
                 fg="#a0cfff", bg="#16213e").grid(row=0, column=0, padx=(12, 16), sticky="w")

        self._stat_vars: dict[str, tk.StringVar] = {}
        labels = [
            ("avg_temp",  "🌡️ TB:",    "#ff6b6b"),
            ("max_temp",  "🔺 Max:",   "#fd79a8"),
            ("min_temp",  "🔻 Min:",   "#74b9ff"),
            ("avg_humid", "💧 Ẩm TB:", "#4ecdc4"),
            ("avg_wind",  "🌬️ Gió:",   "#a29bfe"),
            ("count",     "📅 Bản ghi:","#fdcb6e"),
        ]
        for i, (key, text, color) in enumerate(labels):
            self._stat_vars[key] = tk.StringVar(value="--")
            col = i * 2 + 1
            tk.Label(stats_frame, text=text,
                     font=("Segoe UI", 9, "bold"),
                     fg="#cccccc", bg="#16213e").grid(
                row=0, column=col, sticky="w", padx=(8, 2))
            tk.Label(stats_frame, textvariable=self._stat_vars[key],
                     font=("Segoe UI", 9, "bold"),
                     fg=color, bg="#16213e").grid(
                row=0, column=col + 1, sticky="w", padx=(0, 12))

    # ── Nội dung chính ───────────────────────────────────────────
    def _build_content(self):#xây dựng phần nội dung chính của ứng dụng, bao gồm bảng dự báo và biểu đồ, sử dụng các frame đã tạo trong các file khác
        content = tk.Frame(self, bg="#0d0d1a", padx=12, pady=0)
        content.pack(fill="both", expand=True)

        self.dashboard = DashboardFrame(content)
        self.dashboard.pack(fill="x", pady=(0, 8))

        self.forecast_chart = ForecastChartFrame(content)
        self.forecast_chart.pack(fill="both", expand=True, pady=(0, 12))

    # ── Lấy dữ liệu API ─────────────────────────────────────────
    def load_weather(self):#xử lý nút bấm lấy dữ liệu từ API, kiểm tra dữ liệu nhập vào có hợp lệ không, nếu hợp lệ thì gọi hàm run_original_api trong api_runner.py để lấy dữ liệu, nếu có lỗi thì sẽ hiển thị messagebox lỗi, nếu thành công thì sẽ cập nhật bảng và thống kê, sau đó cập nhật trạng thái thành công
        city = self.city_var.get().strip()
        if not city:
            return messagebox.showwarning("Thiếu dữ liệu",
                "⚠️ Vui lòng nhập tên thành phố trước khi lấy dữ liệu.")
        if any(ch.isdigit() for ch in city):
            return messagebox.showwarning("Dữ liệu không hợp lệ",
                "⚠️ Tên thành phố không được chứa số.\nVí dụ đúng: Hanoi, Da Nang")
        if len(city) < 2:
            return messagebox.showwarning("Dữ liệu không hợp lệ",
                "⚠️ Tên thành phố quá ngắn. Vui lòng nhập ít nhất 2 ký tự.")

        # Tăng request_id — kết quả cũ sẽ bị bỏ qua nếu có request mới hơn
        self._request_id += 1
        my_id = self._request_id

        self._set_controls_state("disabled")
        self.status_var.set("⏳ Đang lấy dữ liệu...")
        self.update_idletasks()
        self._api_thread = threading.Thread(
            target=self._api_worker, args=(city, my_id), daemon=True)
        self._api_thread.start()

    def _api_worker(self, city: str, req_id: int):#kiểm tra hàm chạy nếu có lỗi gửi lỗi time out hoặc lỗi kết nối mạng thì sẽ hiển thị messagebox lỗi, nếu thành công thì sẽ cập nhật bảng và thống kê, sau đó cập nhật trạng thái thành công
        try:
            result = run_original_api(city)
            self.after(0, lambda: self._on_api_result(result, req_id))
        except Exception as exc:
            self.after(0, lambda: self._on_api_result(None, req_id, exc))
        finally:
            self.after(0, lambda: setattr(self, "_api_thread", None))

    def _on_api_result(self, result, req_id: int, exc=None):#kiểm tra nếu có lỗi thì sẽ hiển thị messagebox lỗi, nếu thành công thì sẽ cập nhật bảng và thống kê, sau đó cập nhật trạng thái thành công
        self._set_controls_state("normal")
        # Bỏ qua kết quả từ request cũ (đã có request mới hơn)
        if req_id != self._request_id:
            return
        if exc:
            self.status_var.set("❌ Có lỗi khi lấy dữ liệu")
            return messagebox.showerror("Lỗi API",
                f"Không thể lấy dữ liệu thời tiết.\n\nChi tiết: {exc}\n\n"
                "Gợi ý: Kiểm tra lại tên thành phố hoặc kết nối Internet.")
        df = getattr(result, "dataframe", None)
        if df is None or df.empty:
            self.status_var.set("⚠️ Dữ liệu trả về không hợp lệ")
            return messagebox.showwarning("Dữ liệu rỗng",
                "API trả về dữ liệu rỗng. Vui lòng thử lại.")

        self._current_df = df.reset_index(drop=True)
        self._update_stats(self._current_df)
        self.dashboard.update_dashboard(self._current_df)
        self.forecast_chart.update_forecast_and_chart(self._current_df)

        msg = getattr(result, "message", "")
        if "offline" in msg.lower() or "giả lập" in msg.lower():
            self.status_var.set(f"📴 Offline — {len(self._current_df)} bản ghi giả lập")
        else:
            self.status_var.set(f"✅ Đã cập nhật — {len(self._current_df)} bản ghi")

    # ── CRUD: Thêm ───────────────────────────────────────────────
    def open_add_window(self):#xử lý logic mở sub window thêm dữ liệu mới, khi người dùng bấm nút "Thêm" thì sẽ mở một cửa sổ mới (AddWindow) để người dùng nhập thông tin thời tiết mới, sau khi người dùng lưu thì sẽ thêm bản ghi mới vào DataFrame hiện tại của ứng dụng, làm mới bảng và cập nhật thống kê
        AddWindow(self)

    # ── CRUD: Sửa ────────────────────────────────────────────────
    def open_edit_window(self):#xử lý logic mở sub window sửa dữ liệu, khi người dùng bấm nút "Sửa" thì sẽ kiểm tra xem đã chọn một dòng nào trong bảng chưa, nếu chưa chọn thì sẽ báo lỗi, nếu có chọn nhưng chọn nhiều dòng thì sẽ báo lỗi, nếu có chọn đúng một dòng thì sẽ mở một cửa sổ mới (EditWindow) để người dùng sửa thông tin thời tiết của dòng đó, sau khi người dùng lưu thì sẽ cập nhật bản ghi đó trong DataFrame hiện tại của ứng dụng, làm mới bảng và cập nhật thống kê
        selected = self.forecast_chart.table.selection()
        if not selected:
            return messagebox.showwarning("Chưa chọn dòng",
                "⚠️ Vui lòng chọn 1 dòng trong bảng để sửa.")
        if len(selected) > 1:
            return messagebox.showwarning("Chọn nhiều dòng",
                "⚠️ Chỉ được chọn 1 dòng để sửa.\nVui lòng chọn lại.")
        if self._current_df is None:
            return messagebox.showwarning("Chưa có dữ liệu",
                "⚠️ Chưa có dữ liệu trong bảng.")

        item_id   = selected[0]
        row_index = self.forecast_chart.table.index(item_id)
        row_data  = self._current_df.iloc[row_index].to_dict()
        EditWindow(self, row_index, row_data)

    # ── CRUD: Xóa ────────────────────────────────────────────────
    def delete_row(self):#xử lý logic xóa, nếu chưa chọn dòng nào thì sẽ báo lỗi, nếu có chọn dòng thì sẽ hỏi xác nhận trước khi xóa, sau khi xóa sẽ cập nhật bảng và thống kê
        selected = self.forecast_chart.table.selection()
        if not selected:
            return messagebox.showwarning("Chưa chọn dòng",
                "⚠️ Vui lòng chọn ít nhất 1 dòng trong bảng để xóa.")
        if self._current_df is None:
            return

        confirm = messagebox.askyesno("Xác nhận xóa",
            f"⚠️ Bạn có chắc muốn xóa {len(selected)} dòng đã chọn không?")
        if not confirm:
            return

        indexes = sorted(
            [self.forecast_chart.table.index(item) for item in selected],
            reverse=True)
        self._current_df = self._current_df.drop(
            index=indexes).reset_index(drop=True)

        self._refresh_table()
        self._update_stats(self._current_df)
        self.status_var.set(f"✅ Đã xóa {len(selected)} dòng")

    # ── Import CSV ───────────────────────────────────────────────
    def import_csv(self):#xử lý logic import CSV, mở file dialog để chọn file CSV, sau đó đọc file bằng Pandas, nếu có lỗi thì sẽ hiển thị messagebox lỗi, nếu thành công thì sẽ kiểm tra dữ liệu có hợp lệ không (có đủ cột cần thiết), nếu hợp lệ thì cập nhật bảng và thống kê, sau đó cập nhật trạng thái thành công
        file_path = filedialog.askopenfilename(
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Chọn file CSV để import",
        )
        if not file_path:
            return

        try:
            df = pd.read_csv(file_path, encoding="utf-8-sig")#đọc file CSV bằng Pandas, nếu có lỗi thì sẽ hiển thị messagebox lỗi với chi tiết lỗi, nếu thành công thì sẽ kiểm tra dữ liệu có hợp lệ không (có đủ cột cần thiết), nếu hợp lệ thì cập nhật bảng và thống kê, sau đó cập nhật trạng thái thành công
        except Exception as exc:
            return messagebox.showerror("Lỗi đọc file",
                f"Không thể đọc file CSV.\n\nChi tiết: {exc}")

        if df.empty:
            return messagebox.showwarning("File rỗng",
                "⚠️ File CSV không có dữ liệu.")

        missing = [c for c in COLUMNS if c not in df.columns]
        if missing:
            return messagebox.showwarning("Thiếu cột",
                f"⚠️ File CSV thiếu các cột: {', '.join(missing)}\n"
                f"Cần có đủ: {', '.join(COLUMNS)}")

        self._current_df = df[COLUMNS].reset_index(drop=True)
        self._refresh_table()
        self._update_stats(self._current_df)
        self.dashboard.update_dashboard(self._current_df)
        self.status_var.set(f"✅ Đã import {len(self._current_df)} bản ghi từ CSV")
        messagebox.showinfo("Import thành công",
            f"✅ Đã import {len(self._current_df)} bản ghi!")

    # ── Export CSV ───────────────────────────────────────────────
    def export_csv(self):#xử lý logic export CSV, kiểm tra nếu chưa có dữ liệu nào trong bảng thì sẽ báo lỗi, nếu có dữ liệu thì sẽ mở file dialog để chọn nơi lưu file CSV, sau đó ghi dữ liệu ra file bằng Pandas, nếu có lỗi thì sẽ hiển thị messagebox lỗi, nếu thành công thì sẽ cập nhật trạng thái thành công
        if self._current_df is None or self._current_df.empty:
            return messagebox.showwarning("Chưa có dữ liệu",
                "⚠️ Chưa có dữ liệu để xuất.\nVui lòng lấy dữ liệu trước.")

        city = self.city_var.get().strip() or "weather"
        default_name = f"{city}_{date.today().strftime('%Y%m%d')}.csv"
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialfile=default_name,
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Lưu file CSV",
        )
        if not file_path:
            return

        try:
            self._current_df.to_csv(file_path, index=False, encoding="utf-8-sig")
            messagebox.showinfo("Export thành công",
                f"✅ Đã xuất dữ liệu ra:\n{file_path}")
            self.status_var.set(f"✅ Đã export: {file_path}")
        except Exception as exc:
            messagebox.showerror("Lỗi xuất file",
                f"Không thể lưu file.\n\nChi tiết: {exc}")

    # ── Thống kê (numpy + pandas) ────────────────────────────────
    def _update_stats(self, df: pd.DataFrame):#xử lý logic cập nhật thống kê, sử dụng Pandas và Numpy để tính toán các giá trị thống kê như nhiệt độ trung bình, cao nhất, thấp nhất, độ ẩm trung bình, gió trung bình và số bản ghi hiện có trong bảng, sau đó cập nhật các Label tương ứng trong thanh thống kê, nếu có lỗi trong quá trình tính toán thì sẽ đặt tất cả thống kê về "--"
        try:
            temps  = pd.to_numeric(df["Nhiệt độ (°C)"],  errors="coerce")
            humids = pd.to_numeric(df["Độ ẩm (%)"],      errors="coerce")
            winds  = pd.to_numeric(df["Mức gió (m/s)"],  errors="coerce")
#tính trung bình cộng nhiệt độ, độ ẩm và gió bằng hàm nanmean của Numpy để bỏ qua giá trị NaN, tính giá trị cao nhất và thấp nhất của nhiệt độ bằng hàm nanmax và nanmin của Numpy, sau đó cập nhật các Label tương ứng trong thanh thống kê với định dạng đẹp mắt, nếu có lỗi trong quá trình tính toán thì sẽ đặt tất cả thống kê về "--" để tránh hiển thị thông tin sai lệch
            self._stat_vars["avg_temp"].set(f"{np.nanmean(temps):.1f} °C")
            self._stat_vars["max_temp"].set(f"{np.nanmax(temps):.1f} °C")
            self._stat_vars["min_temp"].set(f"{np.nanmin(temps):.1f} °C")
            self._stat_vars["avg_humid"].set(f"{np.nanmean(humids):.1f} %")
            self._stat_vars["avg_wind"].set(f"{np.nanmean(winds):.2f} m/s")
            self._stat_vars["count"].set(str(len(df)))
        except Exception:
            for v in self._stat_vars.values():
                v.set("--")

    def _reset_stats(self):#xử lý logic đặt lại thống kê về "--" khi reset ứng dụng, gọi hàm này trong hàm reset_app để đảm bảo rằng khi người dùng bấm nút reset thì tất cả thống kê sẽ được đặt lại về trạng thái ban đầu
        for v in self._stat_vars.values():
            v.set("--")

    # ── Tìm kiếm ────────────────────────────────────────────────
    def _filter_table(self):#xử lý logic tìm kiếm, lấy từ khóa tìm kiếm từ ô nhập liệu, nếu chưa có dữ liệu nào trong bảng thì sẽ báo lỗi, nếu có dữ liệu thì sẽ lọc DataFrame hiện tại dựa trên từ khóa (so sánh không phân biệt hoa thường), sau đó cập nhật bảng chỉ hiển thị các bản ghi khớp với từ khóa, nếu không tìm thấy kết quả nào thì sẽ cập nhật trạng thái thông báo không tìm thấy
        keyword = self.search_var.get().strip().lower()
        if self._current_df is None:
            self.status_var.set("🔎 Chưa có dữ liệu để tìm kiếm. Hãy bấm 'Lấy dữ liệu' trước.")
            return
        if not keyword or keyword == "ví dụ: hanoi, 2025-06-02, mưa":
            self._refresh_table()
            self.status_var.set("✅ Đã hiển thị toàn bộ dữ liệu")
            return

        mask = (self._current_df.astype(str)
                .apply(lambda col: col.str.lower().str.contains(keyword, na=False))
                .any(axis=1))
        filtered = self._current_df[mask]

        self.forecast_chart.clear_table()
        for row in filtered.itertuples(index=False, name=None):
            self.forecast_chart.table.insert("", tk.END,
                values=(row[0], row[1], f"{row[2]} °C",
                        f"{row[3]} %", f"{row[4]} m/s", row[5]))

        if filtered.empty:
            self.status_var.set(f"🔎 Không tìm thấy: '{keyword}'")
        else:
            self.status_var.set(f"🔎 {len(filtered)} kết quả cho '{keyword}'")

    def _clear_search(self):
        self.search_var.set("")
        if self._current_df is not None:
            self._refresh_table()
        self.status_var.set("✅ Đã xóa bộ lọc tìm kiếm")

    # ── Làm mới bảng từ _current_df ─────────────────────────────
    def _refresh_table(self):#xử lý logic làm mới bảng từ DataFrame hiện tại, khi có bất kỳ thay đổi nào về dữ liệu (thêm/sửa/xóa/import) thì sẽ gọi hàm này để cập nhật lại bảng hiển thị, hàm này sẽ xóa hết các dòng hiện tại trong bảng rồi chèn lại tất cả các bản ghi từ DataFrame hiện tại, nếu DataFrame hiện tại là None thì sẽ chỉ xóa bảng mà không chèn gì
        self.forecast_chart.clear_table()
        if self._current_df is None:
            return
        for row in self._current_df.itertuples(index=False, name=None):
            self.forecast_chart.table.insert("", tk.END,
                values=(row[0], row[1], f"{row[2]} °C",
                        f"{row[3]} %", f"{row[4]} m/s", row[5]))

    # ── Danh sách thời tiết hôm nay ─────────────────────────────
    def show_today_cities(self):
        if self._today_thread and self._today_thread.is_alive():
            return messagebox.showwarning("Đang xử lý",
                "⚠️ Đang có một yêu cầu 'Hôm nay' đang chạy. Vui lòng đợi cho đến khi hoàn tất.")

        self._set_controls_state("disabled")
        self.status_var.set("⏳ Đang lấy danh sách thời tiết hôm nay...")
        self.update_idletasks()
        self._today_thread = threading.Thread(target=self._today_cities_worker, daemon=True)
        self._today_thread.start()

    def _today_cities_worker(self):
        try:
            df = fetch_today_cities_vn(VN_CITIES)
            self.after(0, lambda: self._show_today_cities_window(df))
        except Exception as exc:
            self.after(0, lambda: (
                self._set_controls_state("normal"),
                messagebox.showerror("Lỗi",
                    f"Không thể lấy danh sách hôm nay:\n{exc}"),
            ))
        finally:
            self.after(0, lambda: setattr(self, "_today_thread", None))

    def _show_today_cities_window(self, df: pd.DataFrame):#kiểm tra nếu có lỗi trong quá trình lấy dữ liệu thì sẽ hiển thị messagebox lỗi, nếu thành công thì sẽ mở một cửa sổ mới hiển thị danh sách thời tiết hôm nay của các thành phố Việt Nam, sử dụng ttk.Treeview để tạo bảng và scrollbar để cuộn nếu có nhiều dữ liệu hơn không gian hiển thị, sau khi hiển thị xong thì sẽ cập nhật trạng thái thành công
        self._set_controls_state("normal")
        self.status_var.set(f"✅ Đã lấy thời tiết {len(df)} thành phố")

        win = tk.Toplevel(self)
        win.title("🌏 Danh sách thời tiết hôm nay — Việt Nam")
        win.geometry("760x440")

        ttk.Label(win, text="Thời tiết hôm nay — các thành phố Việt Nam",
                  font=("Arial", 13, "bold"), padding=10).pack(anchor="w")

        frame = ttk.Frame(win)
        frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        cols = [("city","Thành phố",140), ("temp","Nhiệt độ (°C)",110),
                ("humidity","Độ ẩm (%)",100), ("wind","Sức gió (m/s)",110),
                ("desc","Mô tả",250)]
        tree = ttk.Treeview(frame, columns=[c[0] for c in cols], show="headings")   #lấy dữ liệu từ DataFrame và hiển thị trong một cửa sổ mới dưới dạng bảng, sử dụng ttk.Treeview để tạo bảng và scrollbar để cuộn nếu có nhiều dữ liệu hơn không gian hiển thị
        for col_id, label, width in cols:
            tree.heading(col_id, text=label)
            tree.column(col_id, width=width, anchor="center")

        sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        for row in df.itertuples(index=False, name=None):
            tree.insert("", tk.END, values=row)

        ttk.Button(win, text="Đóng", command=win.destroy).pack(pady=(0, 8))

    # ── About window ────────────────────────────────────────────
    def show_about(self):
        about = tk.Toplevel(self)
        about.title("ℹ️ Giới thiệu ứng dụng")
        about.geometry("400x310")
        about.resizable(False, False)
        about.grab_set()

        frame = ttk.Frame(about, padding=24)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="🌤 Weather Dashboard",
                  font=("Arial", 16, "bold")).pack(pady=(0, 6))
        ttk.Separator(frame, orient="horizontal").pack(fill="x", pady=8)

        info = [
            ("Phiên bản",       APP_VERSION),
            ("Tác giả",         APP_AUTHOR),
            ("Ngày phát hành",  APP_DATE),
            ("Nguồn dữ liệu",   "OpenWeatherMap API"),
            ("Thư viện",        "Tkinter · Pandas · Numpy · Matplotlib"),
        ]
        for label, value in info:
            row = ttk.Frame(frame)
            row.pack(fill="x", pady=3)
            ttk.Label(row, text=f"{label}:", width=18, anchor="w",
                      font=("Arial", 10, "bold")).pack(side="left")
            ttk.Label(row, text=value, anchor="w").pack(side="left")

        ttk.Separator(frame, orient="horizontal").pack(fill="x", pady=10)
        ttk.Button(frame, text="Đóng", command=about.destroy).pack()

    # ── Hướng dẫn ───────────────────────────────────────────────
    def show_help_form(self):
        win = tk.Toplevel(self)
        win.title("📖 Hướng dẫn sử dụng")
        win.geometry("540x430")
        win.resizable(False, False)

        frame = ttk.Frame(win, padding=16)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Hướng dẫn sử dụng Weather Dashboard",
                  font=("Arial", 14, "bold")).pack(anchor="w", pady=(0, 10))

        instructions = (
            "📡 LẤY DỮ LIỆU\n"
            "  1. Nhập tên thành phố (ví dụ: Hanoi, Da Nang).\n"
            "  2. Nhấn 'Lấy dữ liệu' hoặc Enter để tải dự báo 5 ngày.\n"
            "  3. Nhấn 'Hôm nay' để xem nhiều thành phố Việt Nam.\n\n"
            "📋 THAO TÁC BẢNG DỮ LIỆU\n"
            "  4. Nhấn 'Thêm' để mở form nhập bản ghi mới.\n"
            "  5. Chọn 1 dòng rồi nhấn 'Sửa' để chỉnh sửa.\n"
            "  6. Chọn 1 hoặc nhiều dòng rồi nhấn 'Xóa'.\n\n"
            "📁 FILE CSV\n"
            "  7. Nhấn 'Import CSV' để tải dữ liệu từ file CSV.\n"
            "  8. Nhấn 'Export CSV' để lưu bảng hiện tại ra file.\n\n"
            "🔎 TÌM KIẾM\n"
            "  9. Gõ từ khóa vào ô Tìm kiếm để lọc bảng realtime.\n\n"
            "⚠️  Cần kết nối Internet và API key hợp lệ khi gọi API."
        )

        text = tk.Text(frame, wrap="word", height=16, padx=8, pady=8)
        text.insert("1.0", instructions)
        text.config(state="disabled", bg=self.cget("bg"), relief="flat")
        text.pack(fill="both", expand=True)
        ttk.Button(frame, text="Đóng", command=win.destroy).pack(pady=(10, 0))

    # ── Reset ────────────────────────────────────────────────────
    def reset_app(self):
        self.city_var.set("")
        self.search_var.set("")
        self._current_df = None
        self.status_var.set("Nhập thành phố rồi bấm Lấy dữ liệu API")
        self._reset_stats()
        self.dashboard.reset()
        self.forecast_chart.clear()

    # ── Tiện ích ─────────────────────────────────────────────────
    def _set_controls_state(self, state: str):
        for btn in self._btn.values():
            btn.config(state=state)


if __name__ == "__main__":
    app = WeatherApp()
    app.mainloop()