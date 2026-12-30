# Cùng cập nhật Upbase Đăng Bài

Xem [phân công](docs/chia-viec.md), [đặc tả](docs/dac-ta-he-thong.md) và thống nhất việc với nhóm trước khi sửa. Người không viết mã có thể ghi lỗi, ảnh màn hình và các bước tái hiện để người phụ trách kiểm tra.

Người sửa mã hoặc tài liệu làm trên nhánh riêng, kiểm tra thay đổi, chạy `python3 -m unittest discover -s tests`, rồi tạo yêu cầu để người khác xem trước khi gộp. Ghi rõ đã sửa gì, đã thử gì, kết quả và phần chưa xác minh. Không tự ghi việc đã xong khi thiếu bằng chứng.

Khi thử, giữ `DRY_RUN=true`; dùng `AI_WRITER_PROVIDER=gia_lap` nếu không cần AI thật. Không đưa `.env`, khóa, dữ liệu cá nhân hoặc ảnh riêng lên Git. Chỉ đăng thật khi người phụ trách đồng ý và đã xác nhận đúng Trang. Không tự xóa dữ liệu của người khác. Kiểm thử không nên gọi Meta hay AI thật.

Các tệp dùng chung như `harness/runtime.py`, `harness/config.py`, `db_migrations.py` và giao diện chung cần được trao đổi khi sửa để tránh đè việc nhau. Xem [hướng dẫn sử dụng](docs/huong-dan-su-dung.md) để hiểu luồng trước khi thử.
