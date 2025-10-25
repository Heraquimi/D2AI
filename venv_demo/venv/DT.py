import os
import openai
import pandas as pd
import requests
from io import BytesIO, StringIO
from dotenv import load_dotenv

# 🔑 Tự động load API key từ file .env
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")

if not OPENAI_API_KEY:
    print("❌ Thiếu OPENAI_API_KEY trong file .env")
    exit()

openai.api_key = OPENAI_API_KEY

# ========================
# HÀM LÀM SẠCH ĐƯỜNG DẪN FILE (xử lý kéo thả)
# ========================
def clean_path(path):
    # Loại bỏ các ký tự PowerShell thêm vào khi kéo thả
    path = path.strip().strip('"').strip("'")
    if path.startswith("& "):
        path = path[2:].strip().strip('"').strip("'")
    return path

# ========================
# HÀM TẢI FILE CSV/EXCEL
# ========================
def load_file(path_or_url):
    try:
        if path_or_url.startswith("http"):
            r = requests.get(path_or_url)
            r.raise_for_status()
            data = BytesIO(r.content)
        else:
            data = path_or_url

        if str(path_or_url).endswith(".csv"):
            return pd.read_csv(data, on_bad_lines="skip")
        else:
            return pd.read_excel(data)
    except Exception as e:
        print(f"⚠️ Lỗi đọc file: {e}")
        return None

# ========================
# HÀM GỌI GPT-5 LÀM SẠCH
# ========================
def clean_with_gpt(df):
    try:
        sample = df.head(10).to_csv(index=False)
        res = openai.chat.completions.create(
            model="gpt-5",
            messages=[
                {"role": "system", "content": "Bạn là trợ lý AI giúp làm sạch dữ liệu."},
                {"role": "user", "content": f"Dưới đây là dữ liệu mẫu:\n{sample}\nHãy làm sạch nó và trả về dưới dạng CSV."}
            ]
        )
        return res.choices[0].message.content
    except Exception as e:
        print(f"⚠️ GPT lỗi: {e}")
        return None

# ========================
# HÀM KIỂM TRA DỮ LIỆU SAU KHI LÀM SẠCH (DEEPSEEK)
# ========================
def deepseek_check(clean_csv):
    if not DEEPSEEK_API_KEY:
        print("🔍 Kết quả kiểm tra DeepSeek: ⏭️ Bỏ qua kiểm tra (không có API key DeepSeek).")
        return

    try:
        res = openai.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": "Bạn là hệ thống kiểm tra dữ liệu bẩn."},
                {"role": "user", "content": f"Hãy kiểm tra dữ liệu sau đây và cho biết có còn lỗi không:\n{clean_csv[:3000]}"}  # Giới hạn gửi dữ liệu
            ],
            api_key=DEEPSEEK_API_KEY
        )
        print(f"🔍 Kết quả kiểm tra DeepSeek: {res.choices[0].message.content}")
    except Exception as e:
        print(f"⚠️ DeepSeek lỗi: {e}")

# ========================
# CHƯƠNG TRÌNH CHÍNH
# ========================
if __name__ == "__main__":
    raw_path = input("📂 Nhập đường dẫn file CSV/Excel hoặc link HTTPS: ").strip()
    file_path = clean_path(raw_path)

    df = load_file(file_path)

    if df is not None:
        print("\n📥 GPT đang làm sạch dữ liệu...\n")
        clean_csv = clean_with_gpt(df)

        if clean_csv:
            output_name = "output_clean.xlsx"
            counter = 1
            while os.path.exists(output_name):
                output_name = f"output_clean_{counter}.xlsx"
                counter += 1

            try:
                clean_df = pd.read_csv(StringIO(clean_csv))
                clean_df.to_excel(output_name, index=False)
                print(f"📂 File sạch đã lưu: {output_name}")
            except Exception as e:
                print(f"⚠️ Lỗi khi lưu file sạch: {e}")

            # DeepSeek kiểm tra sau GPT
            deepseek_check(clean_csv)

        else:
            print("⚠️ Không làm sạch được dữ liệu.")
    else:
        print("❌ Không thể tải file.")

