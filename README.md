# Upbase Đăng Bài (Nhóm 4)

Ứng dụng chạy trên máy cá nhân, giúp nhóm **nhờ AI viết nháp, duyệt, hẹn giờ và đăng bài lên Fanpage** theo một quy trình kéo thả.

> **An toàn mặc định:** ứng dụng luôn ở chế độ **chạy thử** (`DRY_RUN=true`). Bài "đăng" chỉ là giả lập, không chạm vào Fanpage thật.

**Không biết code?** Đọc [Hướng dẫn sử dụng có ảnh chụp](docs/huong-dan-su-dung.md).

![Trang Bài đăng](docs/anh/bai-dang.png)

## Mở ứng dụng trong 3 lệnh

Cần có Python 3.11 trở lên (và Git). Không phải cài thêm thư viện nào.

```bash
git clone https://github.com/quaycapheltk-lang/upbase-dang-bai.git upbase-harness
cd upbase-harness
python3 app.py
```

Mở trình duyệt vào **http://127.0.0.1:8787**. Dừng ứng dụng bằng `Ctrl + C`. Mac, Linux có thể dùng `./chay-app.sh` thay cho lệnh cuối. Trên Windows, nếu không có lệnh `python3` thì gõ `python app.py`.

Lần mở đầu tiên có sẵn một bản nháp mẫu ở **Viết bài** và 3 bài mẫu ở **Bài đăng**. Khi mở trang chủ, ứng dụng ưu tiên bài mới nhất đã có nội dung.

## Bốn trang trong ứng dụng

| Trang | Dùng để |
| --- | --- |
| **Viết bài** `/` | Nhập một chủ đề, chọn 1 đến 10 bài, AI viết mỗi bài một góc; chỉnh lại, thêm ảnh rồi đăng từng bài |
| **Bài đăng** `/bai-dang` | Thêm bài, duyệt bài, xem link hoặc lỗi, xuất file CSV |
| **Bản nháp AI** `/ban-nhap` | Nhập đề bài, quản lý mẫu lời nhắc, xem bản AI viết, sửa rồi duyệt thành bài đăng |
| **Quy trình** `/quy-trinh` | Kéo thả, thêm, sửa, xoá, bật tắt các bước; tạo nhiều quy trình; chạy thử và xem nhật ký |

### Thử nhanh một lượt

1. Vào trang **Quy trình**, bấm **Chạy thử**.
2. Xem **Nhật ký chạy**: mỗi bước có một dòng Xong, Lỗi hoặc Bỏ qua, bấm **Chi tiết** để xem dữ liệu.
3. Về trang **Bài đăng**: bài Đã duyệt và đến giờ chuyển thành Đã đăng, kèm link giả có chữ `dry-run`.

**Lưu ý:** nếu trang Bản nháp AI có đề bài đang chờ, nút Chạy thử sẽ gọi AI thật (mặc định là lệnh `pi-od`). Máy không có `pi-od`, hoặc không muốn gọi AI, thì mở ứng dụng bằng lệnh này (Mac, Linux):

```bash
AI_WRITER_PROVIDER=gia_lap python3 app.py
```

Cách khác cho mọi máy: ở trang Quy trình, sửa bước **AI viết bản nháp**, chọn **Giả lập**.

## Quy trình mặc định

```mermaid
flowchart LR
    A["Hẹn giờ (tắt)"] --> B["Lấy từ Notion (tắt)"] --> C["AI viết nháp"] --> D["Đọc bài chờ đăng"]
    D --> E["Chặn bài chưa duyệt"] --> F["Đăng Fanpage (chạy thử)"] --> G["Ghi kết quả"] --> H["Soạn tóm tắt"]
```

- Muốn chặn bài quá ngắn, bài có từ cấm hoặc còn chữ `[GIẢ LẬP]`: thêm bước **Kiểm tra nội dung**. Ứng dụng tự đặt nó trước bước Đăng Fanpage.
- Quy trình **không tự chạy** cho tới khi bật bước **Hẹn giờ tự chạy**. Ứng dụng phải đang mở thì hẹn giờ mới có tác dụng.
- AI viết xong thì bài ở trạng thái Chờ duyệt. AI không tự duyệt.
- Dù xếp các bước theo thứ tự nào, bài chỉ được đăng khi: Đã duyệt, đã đến giờ, chưa có link.

## Cái gì là thật, cái gì là giả lập

| Phần | Tình trạng |
| --- | --- |
| Lưu bài, duyệt, quy trình, nhật ký | Chạy thật trên máy (SQLite, file `data/posts.db`) |
| Đăng Fanpage | Giả lập khi `DRY_RUN=true`. Đường đăng thật mới thử với Meta giả |
| AI viết bài qua `pi-od` | Đã nối, mới thử với lệnh giả |
| AI viết bài qua Ollama | Đã nối, mới thử với Ollama giả. Miễn phí khi chạy trên máy, cần cài Ollama và điền `OLLAMA_MODEL` |
| Đồng bộ Notion | Cập nhật sau. Mặc định tắt, hiện mới kiểm thử với Notion giả |
| Đăng video | MP4, MOV tối đa 100 MB, gửi một lần. Mới thử với Meta giả |
| Gửi tóm tắt cho nhóm | Chỉ soạn chữ để tự chép, không tự gửi |

## Cấu trúc thư mục

```text
app.py              điểm mở ứng dụng
meta_client.py      gọi Meta Graph API
db_migrations.py    tạo và nâng cấp bảng SQLite
harness/
  quy_trinh.py      chạy các bước lần lượt, hẹn giờ
  runtime.py        ghép các phần lại với nhau
  buoc/             mỗi file là một bước kéo thả
  ai_viet/          mỗi file là một AI viết bài
  notion/           đọc và ghi Notion
  dang_bai/         đăng bài, có chốt chống đăng nhầm và đăng trùng
  store/            đọc và ghi SQLite
  web/              máy chủ và API
static/             giao diện (HTML, CSS, JS); màu khai báo ở css/chung.css, phông ở font/
tests/              kiểm thử tự động
docs/               hướng dẫn sử dụng, thiết kế và bảng chia việc
```

`docs/buoc-0-thiet-ke-he-thong.md` là bản thiết kế ban đầu. Khi khác với README này thì theo README, ví dụ giao diện hiện là danh sách kéo thả chứ không nối dây.

## Chạy kiểm thử

```bash
python3 -m unittest discover -s tests
```

Thấy chữ `OK` ở dòng cuối là đạt. Kiểm thử không gọi Meta, Notion hay AI thật.

## Nối dịch vụ thật (chỉ khi anh Kiệt duyệt)

Chép `.env.example` thành `.env` rồi điền phần cần dùng và mở lại ứng dụng. File `.env` đã bị chặn khỏi git: **không gửi token lên GitHub hay nhóm chat**.

- **Notion:** `NOTION_SYNC_ENABLED=true`, `NOTION_TOKEN`, `NOTION_DB_PUBLISH_ID`, sau đó bật bước **Lấy bài từ Notion**. Database cần đúng tên cột: `Nội dung`, `Link ảnh/video`, `Ngày giờ đăng` (có cả giờ), `Trạng thái` (Select hoặc Status), `Link bài` (URL), `Ghi chú lỗi` (Text).
- **Notion, bản nháp:** thêm `NOTION_DB_DRAFTS_ID`, rồi thêm bước **Đồng bộ bản nháp Notion** vào quy trình (một bước trước AI viết để lấy đề bài, một bước sau để đẩy bài lên). Cột cần có: `Tiêu đề`, `Thông tin`, `Caption`, `Hashtag`, `Lời kêu gọi` (đều kiểu Text, riêng `Tiêu đề` có thể là Title) và `Trạng thái` (Select hoặc Status, gồm Ý tưởng, Chờ duyệt, Sẵn sàng).
- **Claude viết bài:** `AI_WRITER_PROVIDER=claude`. Máy cần có Claude Code đã đăng nhập; mỗi lần viết dùng lượt của tài khoản đó.
- **Fanpage:** `META_PAGE_ID`, `META_PAGE_ACCESS_TOKEN` (hoặc `META_PAGE_ACCESS_TOKEN_FILE`), `DRY_RUN=false`. Dùng Fanpage thử nghiệm trước. **Lưu ý:** khi `DRY_RUN=false`, nút **Đăng lên Facebook** ở trang Viết bài đăng công khai ngay sau khi xác nhận, còn nút ở trang Bài đăng đổi sang màu cam, tên **Đăng thật bài đến giờ**; bấm và xác nhận là đăng thật ngay. Trong quy trình tự chạy, bước Đăng Fanpage vẫn chạy thử cho tới khi tắt ô chạy thử của bước đó.

## Muốn góp phần

Đọc [CONTRIBUTING.md](CONTRIBUTING.md), rồi chọn việc trong [docs/chia-viec.md](docs/chia-viec.md).
