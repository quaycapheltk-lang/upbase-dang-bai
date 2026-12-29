# Bảng chia việc

> **Tình trạng:** cả 8 mục đã làm xong phần code và tài liệu trong nhánh `hoan-thien-8-muc`. Phần mô tả bên dưới giữ nguyên như lúc giao việc.
>
> **Việc còn lại:** thử với Meta, Notion, Ollama và `pi-od` thật (cần anh Kiệt duyệt), tải video lớn theo từng phần (hiện gửi một lần, tối đa 100 MB), nhờ một người mới làm theo hướng dẫn.

> **Đã gỡ bỏ (29/12/2026):** trang Quy trình, trang Duyệt nháp và các bước kéo thả (việc 4, 6, 7, phần bước Notion của việc 3). Quy trình đăng nay viết cố định trong `harness/runtime.py`. Các tên file bên dưới chỉ còn giá trị lịch sử.

Mỗi mục là một việc độc lập, có thể thành một GitHub issue và một PR. Độ khó: **Dễ** (mới học code), **Vừa** (đã viết Python hoặc JS cơ bản), **Khó** (cần đọc tài liệu API).

| Việc | Cụm | Độ khó | Chờ việc khác |
| --- | --- | --- | --- |
| 1. Đăng video lên Fanpage | Đăng Meta | Khó | Không |
| 2. Chuyển bài chạy thử về chờ đăng | Bài đăng | Vừa | Không |
| 3. Đồng bộ bản nháp với Notion | Notion | Khó | Không |
| 4. Trang quản lý mẫu lời nhắc | AI viết | Vừa | Không |
| 5. Thêm một AI viết bài khác | AI viết | Vừa | Không |
| 6. Nhiều quy trình trên giao diện | Quy trình | Vừa | Không |
| 7. Bước kiểm tra nội dung trước khi đăng | Bước kéo thả | Dễ | Không |
| 8. Hướng dẫn sử dụng có ảnh chụp | Tài liệu | Dễ | Nên làm sau 2, 4, 6 |

**Điều kiện chung cho mọi việc:** `python3 -m unittest discover -s tests` ra `OK`; giữ `DRY_RUN=true`; kiểm thử không gọi dịch vụ thật; không có `.env`, token, `data/`, `uploads/` trong PR.

---

## 1. Đăng video lên Fanpage

**Mô tả:** Hiện bài có link hoặc file video bị báo "Chưa hỗ trợ đăng video". Cần đọc tài liệu chính thức của Meta về đăng video lên Page, rồi thêm nhánh video vào chỗ gọi Meta. Làm video nhỏ trước, video lớn cần tải theo từng phần thì ghi lại thành việc sau.

**File được sửa:** `meta_client.py`, `harness/dang_bai/dich_vu.py`, file mới `tests/test_dang_video.py`.

**Điều kiện xong:**
- [x] Bài video chạy thử ra link giả, không còn báo chưa hỗ trợ.
- [x] Kiểm thử với Meta giả cho thấy video gọi đúng địa chỉ API, còn ảnh và chữ vẫn như cũ.
- [x] Sai định dạng hoặc quá dung lượng thì báo lỗi tiếng Việt dễ hiểu.
- [x] Có link tới trang tài liệu Meta đã dùng: [Page videos](https://developers.facebook.com/docs/graph-api/reference/page/videos/), [Video API](https://developers.facebook.com/docs/video-api/guides/publishing/).

## 2. Chuyển bài chạy thử về chờ đăng

**Mô tả:** Sau khi chạy thử, bài thành Đã đăng với link có chữ `dry-run`, và trang Bài đăng không có nút đưa bài trở lại. Thêm nút **Đưa về Nháp** cho những bài này, xoá link giả và ghi chú chạy thử. Bài đăng thật tuyệt đối không được đưa về bằng nút này, vì sẽ đăng trùng.

**File được sửa:** `static/index.html`, `harness/web/api_bai_dang.py`, `harness/store/posts.py`, file mới `tests/test_dua_ve_nhap.py`.

**Điều kiện xong:**
- [x] Bài chạy thử về Nháp, duyệt lại thì chạy thử được lần nữa.
- [x] Máy chủ từ chối nếu bài có link thật, kể cả khi gọi thẳng API.
- [x] Có kiểm thử cho cả hai trường hợp.

## 3. Đồng bộ bản nháp với Notion

**Mô tả:** Hiện chỉ đồng bộ database Đăng bài. Cần thêm hàm `sync_drafts`: kéo đề bài mới từ database Bản nháp trên Notion về, và đẩy caption AI viết lên lại. Cấu hình `NOTION_DB_DRAFTS_ID` đã có sẵn trong `.env.example`. Xem `harness/notion/dong_bo.py` để làm theo cách cũ.

**File được sửa:** file mới `harness/notion/ban_nhap.py`, file mới `harness/buoc/dong_bo_ban_nhap.py`, `harness/store/drafts.py`, file mới `tests/test_notion_ban_nhap.py`. Bảng bản nháp thiếu cột cần dùng thì báo nhóm trước khi sửa `db_migrations.py`.

**Điều kiện xong:**
- [x] Không có token thì bước báo Bỏ qua, không làm hỏng quy trình.
- [x] Chạy hai lần không tạo đề bài trùng.
- [x] Bản người dùng đã sửa hoặc đã duyệt không bị ghi đè.
- [x] Kiểm thử bằng Notion giả, theo mẫu trong `tests/test_notion.py`.

## 4. Trang quản lý mẫu lời nhắc

**Mô tả:** Mẫu lời nhắc là đoạn dặn AI về giọng văn và cách viết. Cơ sở dữ liệu và phần ghép lời nhắc đã có, nhưng chưa có trang để thêm, sửa, và chưa chọn được mẫu khi tạo đề bài. Trong mẫu, `{tieu_de}` và `{noi_dung}` được thay bằng đề bài.

**File được sửa:** `harness/store/thu_vien.py`, `harness/web/api_ban_nhap.py`, `static/ban-nhap.html`, `static/js/ban-nhap.js`, file mới `tests/test_mau_loi_nhac.py`.

**Điều kiện xong:**
- [x] Thêm, sửa, tắt được mẫu trên trang Bản nháp AI.
- [x] Tạo đề bài chọn được mẫu; không chọn thì dùng lời dặn mặc định.
- [x] Kiểm thử chứng minh lời dặn trong mẫu có mặt trong lời nhắc gửi AI.

## 5. Thêm một AI viết bài khác

**Mô tả:** Hiện có `pi_od` và `gia_lap`. Thêm một nhà cung cấp nữa, chốt với nhóm trước khi làm. Tạo một lớp con của `NguoiViet`, đặt `ten`, viết hàm `viet`, rồi thêm một dòng vào `NHA_CUNG_CAP`. Khoá API đọc từ `.env`. Dịch vụ có tính tiền thì phải hỏi anh Kiệt trước khi gọi thật.

**File được sửa:** một file mới trong `harness/ai_viet/`, `harness/ai_viet/__init__.py`, `.env.example`, một file kiểm thử mới.

**Điều kiện xong:**
- [x] Tên AI mới hiện trong ô chọn của bước AI viết bản nháp.
- [x] Thiếu khoá, hết giờ chờ, trả lời sai mẫu đều báo lỗi tiếng Việt và không lộ khoá.
- [x] Kiểm thử dùng phản hồi giả.

## 6. Nhiều quy trình trên giao diện

**Mô tả:** Cơ sở dữ liệu lưu được nhiều quy trình nhưng trang Quy trình chỉ mở quy trình đầu tiên. Thêm ô chọn, nút tạo mới và đổi tên. Chưa cần xoá.

**File được sửa:** `static/quy-trinh.html`, `static/js/quy-trinh.js`, `static/css/quy-trinh.css`, `harness/web/api_quy_trinh.py`, `harness/store/workflows.py`, file mới `tests/test_nhieu_quy_trinh.py`.

**Điều kiện xong:**
- [x] Tạo, đổi tên, chuyển qua lại giữa hai quy trình; tải lại trang vẫn còn.
- [x] Sửa quy trình này không làm đổi quy trình kia, nhật ký hiện đúng quy trình.
- [x] Quy trình mới tạo không tự chạy.

## 7. Bước kiểm tra nội dung trước khi đăng

**Mô tả:** Thêm một bước kéo thả chặn bài quá ngắn, bài chứa từ cấm do người dùng nhập, hoặc bài còn chữ `[GIẢ LẬP]`. Bài bị chặn thì không đi tiếp và lý do hiện trong nhật ký. Xem `harness/buoc/cong_duyet.py` làm mẫu, và phần Mẹo cuối `CONTRIBUTING.md`.

**File được sửa:** file mới `harness/buoc/kiem_noi_dung.py`, file mới `tests/test_kiem_noi_dung.py`.

**Điều kiện xong:**
- [x] Bước hiện trong ô Thêm bước, chỉnh được độ dài tối thiểu và danh sách từ cấm.
- [x] Bài đạt đi tiếp; bài không đạt bị chặn kèm số bài và lý do.
- [x] Có kiểm thử cho bài đạt và từng lý do chặn.

## 8. Hướng dẫn sử dụng có ảnh chụp

**Mô tả:** Viết hướng dẫn cho người không biết code: từ nhập đề bài, AI viết, duyệt, chạy thử, tới đọc lỗi. Dùng dữ liệu giả, không để lộ tên thật hay token trong ảnh.

**File được sửa:** file mới `docs/huong-dan-su-dung.md`, ảnh trong `docs/anh/`.

**Điều kiện xong:**
- [x] Có ảnh cho cả ba trang và giải thích từng trạng thái bài.
- [x] Có mục "Gặp lỗi thì làm gì" với ít nhất 5 lỗi thường gặp.
- [ ] Một người chưa dùng ứng dụng làm theo được mà không cần hỏi. (Chưa nhờ người mới làm thử.)
