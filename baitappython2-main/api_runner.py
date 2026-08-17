"""
File trung gian để tích hợp API gốc vào giao diện.
KHÔNG sửa writeExcel.py.

Cách hoạt động:
1. Gọi OpenWeatherMap API trực tiếp (nhanh, không qua subprocess).
2. Nếu API thất bại (lỗi mạng, key hỏng, tên có dấu...) → dữ liệu giả lập.
3. Lưu CSV để tương thích với luồng cũ.
"""

from __future__ import annotations

import os
import re
import random
import subprocess
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
API_FILE  = BASE_DIR / "writeExcel.py"
CSV_FILE  = BASE_DIR / "danhsachtt5ngay.csv"

# ── Dịch mô tả thời tiết ────────────────────────────────────────
WEATHER_TRANSLATIONS = {
    "clear sky":           "☀️ Trời quang",
    "few clouds":          "🌤️ Ít mây",
    "scattered clouds":    "⛅ Mây rải rác",
    "broken clouds":       "☁️ Nhiều mây",
    "overcast clouds":     "☁️ Trời nhiều mây",
    "light rain":          "🌦️ Mưa nhẹ",
    "moderate rain":       "🌧️ Mưa vừa",
    "heavy intensity rain": "⛈️ Mưa lớn",
    "thunderstorm":        "⛈️ Giông bão",
    "snow":                "❄️ Tuyết",
    "mist":                "🌫️ Sương mù",
    "fog":                 "🌫️ Sương mù dày",
    "haze":                "🌫️ Khói mù",
    "drizzle":             "🌦️ Mưa phùn",
}

# ── Dữ liệu mock theo thành phố ─────────────────────────────────
CITY_PROFILE: dict[str, dict] = {
    "hanoi":           {"temp": 30, "tr": 4, "hum": 75, "wind": 3.5},
    "ha noi":          {"temp": 30, "tr": 4, "hum": 75, "wind": 3.5},
    "hà nội":          {"temp": 30, "tr": 4, "hum": 75, "wind": 3.5},
    "hai phong":       {"temp": 29, "tr": 4, "hum": 80, "wind": 5.0},
    "hải phòng":       {"temp": 29, "tr": 4, "hum": 80, "wind": 5.0},
    "da nang":         {"temp": 31, "tr": 3, "hum": 72, "wind": 4.0},
    "đà nẵng":         {"temp": 31, "tr": 3, "hum": 72, "wind": 4.0},
    "hue":             {"temp": 28, "tr": 5, "hum": 85, "wind": 3.0},
    "huế":             {"temp": 28, "tr": 5, "hum": 85, "wind": 3.0},
    "nha trang":       {"temp": 32, "tr": 2, "hum": 70, "wind": 5.5},
    "phan thiet":      {"temp": 33, "tr": 2, "hum": 65, "wind": 6.0},
    "phan thiết":      {"temp": 33, "tr": 2, "hum": 65, "wind": 6.0},
    "ho chi minh":     {"temp": 33, "tr": 3, "hum": 68, "wind": 3.0},
    "hồ chí minh":     {"temp": 33, "tr": 3, "hum": 68, "wind": 3.0},
    "ho chi minh city": {"temp": 33, "tr": 3, "hum": 68, "wind": 3.0},
    "saigon":          {"temp": 33, "tr": 3, "hum": 68, "wind": 3.0},
    "can tho":         {"temp": 32, "tr": 3, "hum": 74, "wind": 2.5},
    "cần thơ":         {"temp": 32, "tr": 3, "hum": 74, "wind": 2.5},
    "vung tau":        {"temp": 31, "tr": 2, "hum": 72, "wind": 5.0},
    "vũng tàu":        {"temp": 31, "tr": 2, "hum": 72, "wind": 5.0},
    "bien hoa":        {"temp": 33, "tr": 3, "hum": 66, "wind": 2.8},
    "biên hòa":        {"temp": 33, "tr": 3, "hum": 66, "wind": 2.8},
    "buon ma thuot":   {"temp": 26, "tr": 5, "hum": 80, "wind": 2.0},
    "buôn ma thuột":   {"temp": 26, "tr": 5, "hum": 80, "wind": 2.0},
    "rach gia":        {"temp": 30, "tr": 3, "hum": 78, "wind": 3.5},
    "rạch giá":        {"temp": 30, "tr": 3, "hum": 78, "wind": 3.5},
    "quang ninh":      {"temp": 28, "tr": 3, "hum": 82, "wind": 4.5},
    "quảng ninh":      {"temp": 28, "tr": 3, "hum": 82, "wind": 4.5},
}

MOCK_DESCS = [
    "🌦️ Mưa nhẹ", "⛅ Mây rải rác", "☁️ Nhiều mây",
    "🌤️ Ít mây", "☀️ Trời quang", "🌧️ Mưa vừa", "☁️ Trời nhiều mây",
]


@dataclass
class ApiResult:
    dataframe: pd.DataFrame
    message: str


# ── Trích API key từ writeExcel.py ───────────────────────────────
def _extract_api_key() -> str:
    try:
        text = API_FILE.read_text(encoding="utf-8")
        m = re.search(r'API_KEY\s*=\s*["\']([0-9a-fA-F]+)["\']', text)
        if m:
            return m.group(1)
    except Exception:
        pass
    return ""


API_KEY = _extract_api_key()


# ── Gọi API forecast trực tiếp (không qua subprocess) ───────────
def _fetch_forecast_direct(city: str) -> pd.DataFrame | None:
    """Gọi OpenWeatherMap /forecast trực tiếp, trả về DataFrame hoặc None nếu lỗi."""
    if not API_KEY:
        return None
    try:
        import requests  # noqa: PLC0415
        url = (
            f"https://api.openweathermap.org/data/2.5/forecast"
            f"?q={city}&appid={API_KEY}&units=metric"
        )
        resp = requests.get(url, timeout=10)
        if resp.status_code != 200:
            return None
        data = resp.json()
        rows = []
        for item in data.get("list", []):
            if "12:00:00" in item.get("dt_txt", ""):
                desc_en = item["weather"][0]["description"]
                desc_vi = WEATHER_TRANSLATIONS.get(desc_en, desc_en)
                rows.append({
                    "Thành phố":     data["city"]["name"],
                    "Ngày":          item["dt_txt"].split(" ")[0],
                    "Nhiệt độ (°C)": round(item["main"]["temp"], 2),
                    "Độ ẩm (%)":     int(item["main"]["humidity"]),
                    "Mức gió (m/s)": round(item["wind"]["speed"], 2),
                    "Mô tả":         desc_vi,
                })
        if not rows:
            return None
        df = pd.DataFrame(rows)
        df.to_csv(CSV_FILE, index=False, encoding="utf-8-sig")
        return df
    except Exception:
        return None


# ── Tạo dữ liệu giả lập ─────────────────────────────────────────
def _generate_mock_data(city_name: str) -> pd.DataFrame:
    key = city_name.strip().lower()
    p = CITY_PROFILE.get(key, {"temp": 28, "tr": 5, "hum": 72, "wind": 3.5})
    rng = random.Random(sum(ord(c) for c in key))
    display = city_name.strip().title()
    today = date.today()
    rows = []
    for i in range(5):
        rows.append({
            "Thành phố":     display,
            "Ngày":          (today + timedelta(days=i)).strftime("%Y-%m-%d"),
            "Nhiệt độ (°C)": round(p["temp"] + rng.uniform(-p["tr"], p["tr"]), 2),
            "Độ ẩm (%)":     int(p["hum"] + rng.uniform(-8, 8)),
            "Mức gió (m/s)": round(p["wind"] + rng.uniform(-1.5, 1.5), 2),
            "Mô tả":         rng.choice(MOCK_DESCS),
        })
    df = pd.DataFrame(rows)
    df.to_csv(CSV_FILE, index=False, encoding="utf-8-sig")
    return df


# ── Hàm chính ────────────────────────────────────────────────────
def run_original_api(city: str) -> ApiResult:
    """Lấy dữ liệu thời tiết 5 ngày.

    Ưu tiên: API thật → dữ liệu giả lập (offline).
    Không bao giờ ném ngoại lệ — luôn trả về dữ liệu.
    """
    city = city.strip()
    if not city:
        raise ValueError("Vui lòng nhập tên thành phố.")

    # 1. Thử API thật (gọi trực tiếp, timeout 10 giây)
    df = _fetch_forecast_direct(city)
    if df is not None and not df.empty:
        return ApiResult(dataframe=df, message="API thật")

    # 2. Fallback: dữ liệu giả lập
    df = _generate_mock_data(city)
    return ApiResult(
        dataframe=df,
        message=f"[offline] Dữ liệu giả lập cho '{city.title()}'",
    )


# ── Thời tiết hôm nay cho nhiều thành phố ───────────────────────
def _build_subprocess_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def fetch_today_cities_vn(cities: list[str]) -> pd.DataFrame:
    """Lấy thời tiết hôm nay của các thành phố. Luôn trả về DataFrame."""
    try:
        import requests  # noqa: PLC0415
        has_requests = True
    except ImportError:
        has_requests = False

    results = []
    for city in cities:
        fetched = False
        if has_requests and API_KEY:
            try:
                import requests  # noqa: PLC0415
                resp = requests.get(
                    f"https://api.openweathermap.org/data/2.5/weather"
                    f"?q={city},VN&appid={API_KEY}&units=metric",
                    timeout=8,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    desc_en = data.get("weather", [{}])[0].get("description", "")
                    results.append({
                        "Thành phố":     data.get("name", city),
                        "Nhiệt độ (°C)": data.get("main", {}).get("temp"),
                        "Độ ẩm (%)":     data.get("main", {}).get("humidity"),
                        "Mức gió (m/s)": data.get("wind", {}).get("speed"),
                        "Mô tả":         WEATHER_TRANSLATIONS.get(desc_en, desc_en),
                    })
                    fetched = True
            except Exception:
                pass

        if not fetched:
            mock = _generate_mock_data(city)
            row = mock.iloc[0]
            results.append({
                "Thành phố":     city.title(),
                "Nhiệt độ (°C)": row["Nhiệt độ (°C)"],
                "Độ ẩm (%)":     row["Độ ẩm (%)"],
                "Mức gió (m/s)": row["Mức gió (m/s)"],
                "Mô tả":         row["Mô tả"],
            })

    return pd.DataFrame(results)
