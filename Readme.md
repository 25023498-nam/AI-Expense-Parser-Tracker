# AI Expense Parser & Tracker

Ứng dụng quản lý chi tiêu chạy trên máy tính và mở trong trình duyệt. Bạn có thể tự nhập khoản chi hoặc dùng Gemini để đọc ảnh hóa đơn rồi kiểm tra bản nháp trước khi lưu vào sổ CSV. Các báo cáo giúp theo dõi chi tiêu theo thời gian, so sánh danh mục và tra cứu từng hóa đơn.

Dự án của Nhóm 18 cho học phần Trí tuệ nhân tạo (CS2046), Track 1.1 (Application).

## Cài đặt và chạy

Cài Python 3 trước khi bắt đầu. Dự án đã được kiểm tra với Python 3.13. Cần Internet để cài thư viện lần đầu. Khóa Gemini API và kết nối Internet chỉ cần cho chức năng đọc ảnh sau khi cài xong. Clone dự án bằng Git hoặc tải ZIP từ GitHub rồi giải nén.

### Mở ứng dụng

- **Windows.** Bấm đúp [`Chay ung dung.bat`](Chay%20ung%20dung.bat). Nếu đang dùng terminal tại thư mục dự án, bạn cũng có thể chạy `python start.py`.
- **macOS và Linux.** Mở terminal tại thư mục dự án rồi chạy `python3 start.py`. Nếu Python báo thiếu `venv` hoặc `ensurepip`, cài thành phần hỗ trợ môi trường ảo của bản phân phối rồi chạy lại.

Lần đầu, trình khởi chạy tự tạo `.venv` và cài thư viện. Khi terminal hỏi khóa Gemini API, dán khóa rồi nhấn Enter. Bạn cũng có thể nhấn Enter để bỏ qua khóa nếu chỉ nhập tay và xem báo cáo. Ký tự được ẩn khi nhập, và khóa được lưu trong `.env` để dùng lại. Nếu cần đổi khóa, chỉnh `GEMINI_API_KEY` trong `.env` rồi khởi động lại.

Các lần sau dùng cùng cách mở ứng dụng. Thư viện được kiểm tra lại khi `requirements.txt` thay đổi hoặc lần cài trước chưa hoàn tất.

Mở ứng dụng trên chính máy tính đang chạy trình khởi chạy. Nếu trình duyệt chưa tự mở, truy cập địa chỉ hiển thị trong terminal, thường là `http://127.0.0.1:8501`. Để dừng ứng dụng, nhấn Ctrl+C trong terminal.

## Sử dụng

**Tự nhập khoản chi.** Vào **Nhập hóa đơn → Tự tạo hóa đơn**, điền tổng tiền, chọn danh mục và bổ sung cửa hàng hoặc ngày thanh toán nếu nhớ. Bấm **Lưu hóa đơn** để ghi khoản chi vào sổ và các báo cáo.

**Nhập từ ảnh**

1. Mở **Nhập hóa đơn → Từ ảnh hóa đơn** và chọn tối đa 5 ảnh PNG, JPG hoặc JPEG mỗi lượt. Bấm nút trích xuất để tạo bản nháp. Ứng dụng phát hiện ảnh trùng dựa trên nội dung tệp.
2. Đối chiếu tên cửa hàng, ngày thanh toán, tổng tiền, danh mục và các mặt hàng với ảnh gốc. Nhập ngày theo dạng `YYYY-MM-DD` hoặc để trống nếu chưa xác định được. Tổng tiền phải là số nguyên VND không âm.
3. Bấm **Xác nhận và lưu** cho từng hóa đơn. Sau khi lưu thành công, hóa đơn xuất hiện trong sổ chi tiêu.

Khi duyệt ảnh, ứng dụng nhắc kiểm tra ngày, tổng tiền, giá món còn thiếu và chênh lệch giữa tổng các món với tổng hóa đơn.

Trong **Chi tiết hóa đơn**, mở hóa đơn rồi bật **Sửa hoặc xóa** để sửa cửa hàng, ngày, tổng tiền và danh mục. Để xóa, đánh dấu xác nhận rồi bấm **Xóa hóa đơn**. Báo cáo dùng số liệu sau cập nhật.

### Xem báo cáo

Dùng thanh bên để mở báo cáo sau khi lưu khoản chi. **Chi tiêu theo tháng** so sánh các tháng và xem chi theo ngày. **Chi tiêu theo danh mục** hiển thị số tiền và tỷ trọng. **Chi tiết hóa đơn** hỗ trợ lọc theo khoảng ngày hoặc tên cửa hàng và xem danh sách mặt hàng.

Hóa đơn thiếu ngày có thể tra cứu trong **Chi tiết hóa đơn** và vẫn được tính trong báo cáo danh mục khi chọn **Mọi thời điểm**. Các báo cáo theo thời gian dùng ngày thanh toán hợp lệ.

## Vận hành và dữ liệu

- **Trích xuất.** Ứng dụng gửi ảnh đến Gemini khi người dùng yêu cầu đọc hóa đơn. Dùng ảnh đã che thông tin cá nhân khi thử nghiệm hoặc trình diễn.
- **Lưu trữ.** Sổ được tạo tự động tại `data/database.csv` khi ứng dụng đọc dữ liệu lần đầu. Các báo cáo đọc từ CSV và có thể xem dữ liệu đã lưu mà không cần gọi Gemini. Mỗi bản cài đặt sử dụng sổ CSV trên máy chạy Streamlit.
- **Sao lưu.** Dừng ứng dụng rồi sao chép `data/database.csv` sang nơi lưu trữ riêng. Để khôi phục, đặt bản sao vào đường dẫn này trước khi chạy lại. Giữ CSV và `.env` ngoài Git.

## Cấu trúc mã nguồn

| Đường dẫn                                                                              | Trách nhiệm                                                                                               |
| -------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| [`Chay ung dung.bat`](Chay%20ung%20dung.bat), [`start.py`](start.py) | Lối tắt Windows và trình khởi chạy dùng chung cho cả ba hệ                                                          |
| [`app.py`](app.py)                                                                     | Điểm khởi chạy Streamlit                                |
| [`expense_tracker/extraction.py`](expense_tracker/extraction.py)                       | Đọc ảnh, gọi Gemini và ghép kết quả với từng ảnh                                                          |
| [`expense_tracker/invoice.py`](expense_tracker/invoice.py)                             | Danh mục và quy tắc chuẩn hóa ngày, số tiền, bản nháp                                                     |
| [`expense_tracker/storage.py`](expense_tracker/storage.py)                             | Đọc và ghi CSV, kiểm tra ảnh đã lưu                                                                       |
| [`expense_tracker/ui/`](expense_tracker/ui/)                                           | `shell.py` quản lý điều hướng, `intake.py` phụ trách nhập tay và nhập từ ảnh, `reports.py` hiển thị báo cáo |
| [`assets/`](assets/)                                                                   | CSS, ảnh nền và ảnh mẫu để kiểm tra trích xuất                                                            |
| [`requirements.txt`](requirements.txt), [`.env.example`](.env.example)                 | Danh sách thư viện và mẫu cấu hình môi trường                                                             |

## Xử lý sự cố

| Hiện tượng                                      | Cách kiểm tra                                                                                                                  |
| ----------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| Windows báo không tìm thấy Python               | Cài Python 3 và bật tùy chọn thêm Python vào PATH khi cài, sau đó bấm đúp lại tệp `.bat`.                                      |
| Cài thư viện thất bại                           | Kiểm tra kết nối Internet rồi chạy lại. Nếu môi trường `.venv` bị hỏng, đổi tên thư mục đó rồi chạy lại để tạo môi trường mới. |
| Ứng dụng báo thiếu khóa hoặc không đọc được ảnh | Kiểm tra `GEMINI_API_KEY`, kết nối mạng và lỗi Gemini hiển thị. Thử lại với một ảnh rõ nét.                                    |
| Có bản nháp nhưng chưa lưu được                 | Kiểm tra ngày và tổng tiền. Nếu CSV đang mở trong Excel, đóng tệp rồi thử lại.                                                 |
| Hóa đơn đã lưu chưa xuất hiện trong báo cáo     | Kiểm tra kỳ báo cáo và bộ lọc. Với hóa đơn thiếu ngày, mở mục **Chưa có ngày** trong **Chi tiết hóa đơn**.                     |

Để kiểm tra riêng kết nối và khả năng đọc ảnh mà không ghi vào sổ, chạy `.venv\Scripts\python.exe -m expense_tracker.extraction` trên Windows hoặc `.venv/bin/python -m expense_tracker.extraction` trên macOS và Linux. Lệnh gửi ảnh mẫu đi kèm tới Gemini và in kết quả trong terminal.
