# AI Expense Parser & Tracker

Ứng dụng Streamlit của Nhóm 18 cho học phần Trí tuệ nhân tạo (CS2046), Track 1.1 (Application). Gemini đọc ảnh hóa đơn và điền bản nháp chi tiêu. Người dùng đối chiếu, sửa và xác nhận trước khi lưu vào sổ CSV trên máy.

## Cài đặt và chạy

Cần Python 3.10 trở lên và khóa Gemini API. Từ thư mục gốc dự án, chạy các lệnh sau trên PowerShell.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Điền khóa vào biến `GEMINI_API_KEY` trong file `.env`, sau đó chạy ứng dụng.

```powershell
.venv\Scripts\python.exe -m streamlit run app.py
```

Mở `http://localhost:8501` nếu trình duyệt chưa tự mở. Trên macOS hoặc Linux, dùng `.venv/bin/python` thay cho `.venv\Scripts\python.exe` và dùng `cp .env.example .env` để tạo file cấu hình.

Để kiểm tra riêng kết nối Gemini và trích xuất trên ảnh mẫu, chạy lệnh sau từ thư mục gốc.

```powershell
.venv\Scripts\python.exe -m expense_tracker.extraction
```

## Nhập và kiểm tra hóa đơn

1. Tải tối đa 5 ảnh PNG, JPG hoặc JPEG. Hệ thống nhận diện ảnh trùng theo nội dung file.
2. Bấm **Trích xuất bằng AI** hoặc **Quét tất cả**. Gemini đọc tên cửa hàng, ngày thanh toán, tổng tiền, danh mục và danh sách món nếu có.
3. Kiểm tra rồi sửa các trường theo ảnh. Nhập ngày thanh toán theo dạng `YYYY-MM-DD` nếu xác định được. Nếu thiếu ngày, có thể để trống. Tổng tiền là số nguyên VND không âm và cần được điền trước khi lưu.
4. Chọn một trong 8 danh mục gồm Ăn uống, Mua sắm, Di chuyển, Hóa đơn & tiện ích, Y tế, Giáo dục, Giải trí và Khác.
5. Bấm **Xác nhận và lưu**, rồi mở **Dashboard** để xem lịch sử và thống kê. Hóa đơn thiếu ngày được tính vào tổng chi và biểu đồ danh mục. Biểu đồ ngày và tháng dùng các hóa đơn có ngày hợp lệ.

## Dữ liệu và mã nguồn

Lịch sử được lưu tại `data/database.csv`. Ảnh tải lên được gửi đến Gemini để trích xuất. Dùng ảnh mẫu đã che thông tin cá nhân khi trình diễn. Giữ `.env` và sổ chi tiêu ngoài Git. Khi cần sao lưu, sao chép file CSV. Nếu Excel đang mở file và ứng dụng báo lỗi ghi, đóng Excel rồi thử lưu lại.

| Vị trí | Vai trò |
| --- | --- |
| `app.py` | Điểm vào Streamlit, kết nối giao diện với Gemini và sổ CSV |
| `expense_tracker/invoice.py` | Danh mục và quy tắc chuẩn hóa, kiểm tra hóa đơn |
| `expense_tracker/extraction.py` | Đọc ảnh hóa đơn bằng Gemini, hỗ trợ đọc nhiều ảnh |
| `expense_tracker/storage.py` | Đọc, ghi CSV và kiểm tra ảnh đã lưu |
| `expense_tracker/ui/` | Điều hướng và nền trang trong `shell.py`, màn hình nhập trong `intake.py`, các báo cáo trong `reports.py` |
| `assets/` | CSS dùng chung và thư mục `images/` chứa ảnh nền, ảnh hóa đơn mẫu |
| `preview/` | Điểm vào demo và dữ liệu mẫu dùng trong phiên |
| `data/` | Sổ CSV được tạo khi chạy ứng dụng |

Để xem bản demo với dữ liệu mẫu, chạy `.venv\Scripts\python.exe -m streamlit run preview/demo.py` từ thư mục gốc.
