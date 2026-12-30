# Phân công Nhóm 4

Mỗi người phụ trách hiểu phần việc, ghi bằng chứng khi thử và báo nhóm phần còn vướng. Danh sách này là phân công, không xác nhận việc đã hoàn thành.

| Người | Phần phụ trách | Việc cần phối hợp | Tệp tham khảo |
| --- | --- | --- | --- |
| Kiệt | Quy trình và đăng bài | Kiểm tra điều kiện đăng, giờ, chạy thử, chống trùng và kết quả trên Trang thử nghiệm. | `harness/dang_bai/`, `harness/hen_gio.py`, `meta_client.py` |
| Phương | AI viết bài | Thử chủ đề, kiểm tra thông tin và cách diễn đạt, ghi điểm cần sửa. | `harness/ai_viet/`, `harness/ke_hoach/` |
| Vịnh | Dữ liệu và kho ảnh | Chuẩn bị ảnh đúng sản phẩm, tên và thẻ; kiểm tra lưu và tìm. | `harness/store/`, `db_migrations.py` |
| Nghi | Biên tập và duyệt | Đọc chữ, ảnh, cảnh báo; kiểm tra trải nghiệm duyệt và hướng dẫn. | `static/viet.html`, `static/index.html`, `docs/huong-dan-su-dung.md` |
| Như | Số liệu và kiểm thử | Đối chiếu số liệu Meta, thử CSV, chạy kiểm thử, ghi kết quả. | `harness/web/api_theo_doi.py`, `tests/` |

Cùng dùng [đặc tả](dac-ta-he-thong.md) và [hướng dẫn](huong-dan-su-dung.md). Khi thử thông thường giữ chế độ chạy thử. Không chia sẻ khóa hoặc file `.env`.
