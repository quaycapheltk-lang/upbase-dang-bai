# Các phần của hệ thống

Hệ thống chia thành 5 phần. Mỗi phần có một người phụ trách: hiểu phần đó, tự chạy thử, ghi lại kết quả và trình bày được với người khác.

| Phần | Phạm vi | Tệp chính |
| --- | --- | --- |
| 1. Quy trình và đăng bài | Điều kiện đăng, hẹn giờ tự đăng, gửi Meta, chống đăng trùng | `harness/runtime.py`, `harness/hen_gio.py`, `harness/dang_bai/`, `meta_client.py` |
| 2. AI viết bài | Lời nhắc, chia góc viết, đọc kết quả AI, kế hoạch nhiều ngày | `harness/ai_viet/`, `harness/ke_hoach/` |
| 3. Dữ liệu và kho ảnh | Bảng dữ liệu, gắn thẻ, chọn ảnh cho bài | `harness/store/`, `db_migrations.py`, `harness/ai_viet/chon_anh.py`, trang Kho ảnh |
| 4. Biên tập và duyệt bài | Lịch đăng, Viết bài, Bài đăng, trạng thái bài | `static/lich.html`, `static/viet.html`, `static/index.html`, `harness/web/api_viet.py`, `harness/web/api_bai_dang.py` |
| 5. Số liệu và kiểm thử | Số liệu Meta, nhật ký, nghiệm thu toàn bộ | `harness/store/theo_doi.py`, `harness/web/api_theo_doi.py`, `tests/` |

Quy tắc chung: giữ `DRY_RUN=true` khi thử, không đưa khóa lên Git, chạy kiểm thử trước khi mở PR.

## 1. Quy trình và đăng bài

- [ ] Nối khóa của Trang thử nghiệm và kiểm tra quyền, hạn dùng.
- [x] Đăng thật bằng bản hiện tại: hai bài ngày 29/12/2026 trên Trang thử nghiệm.
- [ ] Đặt hai bài cùng giờ và xác nhận bộ hẹn giờ chỉ đăng mỗi bài một lần.

## 2. AI viết bài

- [ ] Viết 5 chủ đề thật, chấm từng bài theo ba ý: đúng thông tin, tự nhiên, dùng được ngay hay phải sửa.
- [ ] Ghi lại những chỗ AI bịa hoặc viết sáo, đề xuất sửa lời nhắc trong `khung.py`.
- [ ] So sánh hai AI trên cùng một chủ đề.

## 3. Dữ liệu và kho ảnh

- [ ] Tải ít nhất 10 ảnh sản phẩm thật, thống nhất cách đặt tên và gắn thẻ.
- [ ] Viết 5 bài và ghi lại AI chọn ảnh nào, đúng hay sai, vì sao.
- [ ] Thử kéo thả nhiều tệp cùng lúc trong trang Kho ảnh.

## 4. Biên tập và duyệt bài

- [ ] Nhờ một người chưa từng dùng làm theo hướng dẫn, ghi lại những chỗ bị vướng.
- [ ] Lên thử một đợt 3 ngày bằng AI giả lập, dặn riêng một ngày, duyệt từng bài.
- [ ] Đi hết các trạng thái: Nháp, Đã duyệt, Đã đăng (chạy thử), rồi Về Nháp.
- [ ] Cập nhật hướng dẫn sử dụng theo những chỗ vướng đã ghi.

## 5. Số liệu và kiểm thử

- [ ] Chạy kiểm thử trên máy mình, lưu ảnh kết quả.
- [ ] Đọc số liệu của các bài thử thật và so với số hiện trên Trang.
- [ ] Lập bảng nghiệm thu 5 bài liên tiếp: chủ đề, ảnh, giờ, kết quả, lỗi.

## Để lại cho giai đoạn sau

- Đồng bộ Notion để cả nhóm cùng duyệt bài.
- Phân quyền người viết, người duyệt và người đăng.
- Tải video lớn hơn 100 MB theo từng phần.
