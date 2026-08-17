import requests
import pandas as pd
import sys

API_KEY = "45296858da08a043f326210576ac19a3"

# Tên thành phố lấy từ tham số dòng lệnh khi gọi script.
if len(sys.argv) < 2:
    raise SystemExit("Bạn phải chạy script với tên thành phố, ví dụ: python writeExcel.py Hanoi")

input_city = sys.argv[1]


def get_weather_data(city: str):#Gọi OpenWeatherMap API rồi trả về dữ liệu forecast và lưu CSV.
    """Gọi OpenWeatherMap API rồi trả về dữ liệu forecast và lưu CSV."""

    url = f"https://api.openweathermap.org/data/2.5/forecast?q={city}&appid={API_KEY}&units=metric"
    response = requests.get(url)

    if response.status_code == 200:
        # Nếu API trả về thành công thì lấy JSON.
        data = response.json()

        forecast_list = []

        weather_translate = {
            "clear sky": "☀️ Trời quang",
            "few clouds": "🌤️ Ít mây",
            "scattered clouds": "⛅ Mây rải rác",
            "broken clouds": "☁️ Nhiều mây",
            "overcast clouds": "☁️ Trời nhiều mây",
            "light rain": "🌦️ Mưa nhẹ",
            "moderate rain": "🌧️ Mưa vừa",
            "heavy intensity rain": "⛈️ Mưa lớn",
        }

        # Lặp qua dữ liệu forecast và chỉ lấy các bản ghi vào lúc 12:00 mỗi ngày.
        for item in data["list"]:
            if "12:00:00" in item["dt_txt"]:
                description = item["weather"][0]["description"]
                description_vi = weather_translate.get(description, description)

                forecast = {
                    "Thành phố": data["city"]["name"],
                    "Ngày": item["dt_txt"].split(" ")[0],
                    "Nhiệt độ (°C)": item["main"]["temp"],
                    "Độ ẩm (%)": item["main"]["humidity"],
                    "Mức gió (m/s)": item["wind"]["speed"],
                    "Mô tả": description_vi,
                }
                forecast_list.append(forecast)

        # Tạo DataFrame từ danh sách dự báo.
        df = pd.DataFrame(forecast_list)
        print(df)

        # In ra bảng forecast để xem nhanh trên console.
        print("\nDự báo thời tiết 5 ngày tiếp theo:\n")
        print(df)

        # Lưu dữ liệu forecast vào file CSV để giao diện chính đọc lại.
        df.to_csv("danhsachtt5ngay.csv", index=False, encoding="utf-8-sig")
        print("\nLưu forecast thành công!")

        return df

    # Nếu API trả lỗi thì ném ngoại lệ để phần gọi script xử lý.
    error_msg = f"Lỗi API (Status {response.status_code}): {response.text}"
    raise Exception(error_msg)


get_weather_data(input_city)
