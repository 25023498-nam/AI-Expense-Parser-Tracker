# AI Expense Parser & Tracker

Dự án của Nhóm 18 · Trí tuệ nhân tạo (CS2046) · Track 1.1 (Application)

## 1. Mô Tả Bài Toán & Phạm Vi Hệ Thống

Ứng dụng ghi nhận và tổng hợp chi tiêu từ ảnh hóa đơn. Khoản chi được trích xuất từ ảnh bằng Gemini hoặc có thể nhập tay, sau đó được kiểm tra trước khi lưu.

Ứng dụng chạy trên máy tính và mở bằng trình duyệt. Dữ liệu chi tiêu được lưu trong `data/database.csv`. Khi dùng chức năng trích xuất, ảnh được gửi đến Gemini để xử lý.

## 2. Yêu Cầu Cài Đặt & Hướng dẫn chạy

1. **Cài Python 3.** Dự án đã được kiểm tra với Python 3.13. Cần Internet để tải thư viện trong lần chạy đầu. [Tải Python](https://www.python.org/downloads/)
2. **Tải dự án.** Chọn **Code → Download ZIP** trên GitHub, giải nén và mở thư mục chứa `start.py`. [Mã nguồn trên GitHub](https://github.com/25023498-nam/AI-Expense-Parser-Tracker)
3. **Chạy ứng dụng.** Trình khởi chạy tự tạo `.venv` và cài các thư viện cần thiết.
   - **Windows:** Bấm đúp [`Chay ung dung.bat`](Chay%20ung%20dung.bat) hoặc chạy `python start.py` trong PowerShell tại thư mục dự án.
   - **macOS/Linux:** Chạy `python3 start.py` trong Terminal tại thư mục dự án.
4. **Cấu hình Gemini để đọc ảnh.** Chọn **Create API key** trong Google AI Studio, sao chép khóa rồi dán khi terminal yêu cầu. Ứng dụng lưu khóa dưới tên `GEMINI_API_KEY` trong `.env`. Nhấn **Enter** để bỏ qua nếu chỉ nhập tay và xem báo cáo. [Trang tạo khóa Gemini](https://aistudio.google.com/apikey)
5. **Mở ứng dụng.** Nếu trình duyệt chưa tự mở, truy cập địa chỉ trong terminal, thường là [http://127.0.0.1:8501](http://127.0.0.1:8501). Nhấn **Ctrl+C** trong terminal để dừng.

## 3. Cấu Trúc Module Chính

| Tệp hoặc thư mục                                                 | Vai trò                                              |
| ---------------------------------------------------------------- | ---------------------------------------------------- |
| [`start.py`](start.py), [`app.py`](app.py)                       | Chuẩn bị môi trường và khởi chạy ứng dụng Streamlit. |
| [`expense_tracker/ui/`](expense_tracker/ui/)                     | Điều hướng, nhập hóa đơn và hiển thị báo cáo.        |
| [`expense_tracker/extraction.py`](expense_tracker/extraction.py) | Gửi ảnh đến Gemini và xử lý kết quả trích xuất.      |
| [`expense_tracker/invoice.py`](expense_tracker/invoice.py)       | Định nghĩa danh mục và chuẩn hóa dữ liệu hóa đơn.    |
| [`expense_tracker/storage.py`](expense_tracker/storage.py)       | Đọc, ghi sổ CSV và kiểm tra ảnh trùng.               |

## 4. Danh Sách Các Tính Năng, Chức Năng

- **Đọc hóa đơn từ ảnh:** Trong **Nhập hóa đơn → Đọc từ ảnh**, chọn tối đa 5 ảnh PNG, JPG hoặc JPEG mỗi lượt. Dùng **Trích xuất bằng AI** cho một ảnh hoặc **Quét tất cả** cho nhiều ảnh. Kiểm tra tổng tiền, ngày và các mặt hàng trước khi bấm **Xác nhận và lưu** cho từng bản nháp. Ứng dụng phát hiện ảnh trùng theo nội dung tệp.
- **Nhập tay:** Trong **Nhập hóa đơn → Nhập tay**, điền tổng tiền, chọn danh mục và bổ sung tên cửa hàng hoặc ngày thanh toán nếu có.
- **Xem báo cáo:** So sánh chi tiêu theo tháng, xem chi theo ngày và xem số tiền, tỷ trọng theo danh mục.
- **Tra cứu, sửa và xóa:** Trong **Chi tiết hóa đơn**, lọc theo ngày hoặc tên cửa hàng, rồi mở hóa đơn và bật **Sửa hoặc xóa**.

**Quy tắc nhập liệu.** Tổng tiền là số nguyên VND không âm, ví dụ `45000`. Khi nhập tay, chọn ngày trên lịch (`DD/MM/YYYY`). Khi duyệt ảnh hoặc sửa hóa đơn, nhập ngày theo dạng `YYYY-MM-DD`, ví dụ `2026-12-06`. Có thể để trống ngày. Hóa đơn thiếu ngày vẫn xuất hiện trong **Chi tiết hóa đơn** và báo cáo danh mục ở kỳ **Mọi thời điểm**.

## 5. Chạy kiểm thử

Sau khi cài các thư viện của dự án, chạy từ thư mục gốc:

- Windows: `.venv\Scripts\python.exe -m unittest discover -s tests -v`
- macOS/Linux: `.venv/bin/python -m unittest discover -s tests -v`

Bộ test dùng ảnh JPEG trong `assets/images/`, phản hồi Gemini giả lập và sổ CSV trong thư mục tạm. Phần giao diện chạy bằng Streamlit AppTest.
