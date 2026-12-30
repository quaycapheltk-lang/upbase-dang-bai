# Upbase Đăng Bài

Ứng dụng của Nhóm 4 giúp viết, duyệt, hẹn giờ và đăng bài lên Trang Facebook, chuẩn bị kế hoạch nhiều ngày, quản lý ảnh và xem số liệu. Dữ liệu lưu trên máy chạy ứng dụng.

- [Hướng dẫn sử dụng cho cả nhóm](docs/huong-dan-su-dung.md)
- [Đặc tả hệ thống hiện tại](docs/dac-ta-he-thong.md)
- [Phân công Nhóm 4](docs/chia-viec.md)
- [Chạy liên tục trên Linux](docs/chay-lien-tuc.md)
- [Hướng dẫn đóng góp](CONTRIBUTING.md)
- [Thiết kế ban đầu, chỉ để tham khảo lịch sử](docs/buoc-0-thiet-ke-he-thong.md)

Mặc định `DRY_RUN=true`, ứng dụng chạy thử và không gửi bài lên Facebook. Khi bật đăng thật, bài đã duyệt có thể tự đăng đến giờ. Máy phải bật và ứng dụng phải chạy. Bài lẻ quá giờ có thể đăng bù; bài kế hoạch đã lỡ sang ngày khác cần chọn giờ mới và duyệt lại.

Cần Python 3.11 trở lên. Trong thư mục ứng dụng, chạy `python3 app.py`, rồi mở http://127.0.0.1:8787. Để tập dùng AI giả lập: `AI_WRITER_PROVIDER=gia_lap python3 app.py`. Windows dùng `python app.py`. Xem hướng dẫn để biết cách thao tác và cấu hình.

Ngày 29/12/2026 nhóm đã đăng thật hai bài lên Trang thử nghiệm, ghi nhận 43 lượt xem. Chưa thử vận hành đủ 30 ngày. Ollama mới thử với máy chủ giả, ảnh tạo thật mới thử bằng Codex. Ứng dụng xuất CSV, chưa tự chuyển sang Google Sheet.

Kiểm thử ngày 30/12/2026: `python3 -m unittest discover -s tests`, 158 kiểm thử, kết quả OK; có cảnh báo tài nguyên chưa đóng. Chi tiết và giới hạn trong đặc tả.
