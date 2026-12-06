# Hướng dẫn làm việc với dự án

## Mục đích và công nghệ

AI Expense Parser & Tracker là ứng dụng quản lý chi tiêu chạy cục bộ. Người dùng có thể nhập tay hoặc dùng Gemini để trích xuất dữ liệu từ ảnh hóa đơn, kiểm tra bản nháp trước khi lưu và xem báo cáo theo thời gian, danh mục hoặc từng hóa đơn.

Dự án dùng Python 3 (README ghi nhận đã kiểm tra với 3.13), Streamlit cho giao diện, `google-genai` cho Gemini, Pillow để đọc ảnh, pandas để xử lý dữ liệu CSV và `python-dotenv` để đọc cấu hình.

## Cấu trúc

- `start.py` tạo môi trường ảo, cài thư viện từ `requirements.txt` và chạy Streamlit qua `app.py`. `Chay ung dung.bat` là lối tắt Windows.
- `expense_tracker/ui/` chứa điều hướng (`shell.py`), nhập hóa đơn (`intake.py`) và báo cáo (`reports.py`).
- `expense_tracker/invoice.py` chứa danh mục và quy tắc chuẩn hóa hóa đơn. `extraction.py` gọi Gemini và chuẩn hóa kết quả. `storage.py` đọc, ghi và kiểm tra trùng ảnh trong `data/database.csv`.
- `assets/` chứa CSS, ảnh nền và ảnh mẫu. `.env.example` là mẫu cấu hình khóa Gemini.

## Quy ước và ràng buộc

- Dùng `snake_case` cho hàm và biến, `UPPER_CASE` cho hằng số như trong mã hiện tại. Giữ nhãn và thông báo giao diện bằng tiếng Việt.
- Dùng lại danh mục và hàm chuẩn hóa trong `invoice.py`. Tổng tiền là số nguyên VND không âm. Ngày thanh toán dùng dạng `YYYY-MM-DD` hoặc để trống.
- Khi sửa lưu trữ, giữ khả năng đọc CSV cũ thiếu cột `image_hash` và giữ thao tác kiểm tra trùng ảnh cùng lần cập nhật CSV.
- Giữ `.env` và `data/database.csv` ngoài Git. Dùng ảnh đã che thông tin cá nhân khi thử trích xuất.

## Chạy và kiểm thử

- Từ thư mục gốc, chạy `python start.py` trên Windows hoặc `python3 start.py` trên macOS/Linux. Windows cũng có thể mở `Chay ung dung.bat`. Địa chỉ mặc định là `http://127.0.0.1:8501`.
- Kiểm tra thủ công luồng nhập tay, lưu hóa đơn và xem bản ghi trong báo cáo. Luồng này chạy được khi bỏ qua khóa Gemini.
- Để kiểm tra riêng chức năng đọc ảnh, chạy `.venv\Scripts\python.exe -m expense_tracker.extraction` trên Windows hoặc `.venv/bin/python -m expense_tracker.extraction` trên macOS/Linux. Lệnh cần `GEMINI_API_KEY` và kết nối mạng, gửi ảnh mẫu tới Gemini và in kết quả. Lệnh không ghi vào sổ CSV.
