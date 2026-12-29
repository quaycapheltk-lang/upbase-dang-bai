# Upbase Đăng Bài (Nhóm 4)

Ứng dụng chạy trên máy cá nhân, giúp nhóm **nhờ AI viết nháp, duyệt, lên lịch và đăng bài lên Fanpage** theo một quy trình cố định.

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

## Các trang trong ứng dụng

| Trang | Dùng để |
| --- | --- |
| **Viết bài** `/` | Tự soạn hoặc nhờ AI viết, chỉnh, gắn ảnh, rồi lên lịch hoặc đăng |
| **Bài đăng** `/bai-dang` | Xem trước và sửa từng bài, kiểm tra lịch theo tuần, đăng bài đến giờ hoặc xuất CSV |
| **Kho ảnh** `/kho-anh` | Tải ảnh/video, đặt tên, gắn thẻ, tìm nhanh theo tên, thẻ hoặc mã |
| **Số liệu Meta** `/so-lieu` | Đọc lượt xem, cảm xúc, bình luận và chia sẻ của bài đã đăng từ ứng dụng |
| **Nhật ký Agent** `/nhat-ky-agent` | Xem lượt đăng, lỗi thường gặp, lời dặn sửa bài và ghi chú theo kỳ 7, 30 hoặc 90 ngày |

Khi viết bài, ứng dụng lọc kho theo tên và thẻ (`harness/ai_viet/chon_anh.py`) rồi đưa tối đa 8 tệp hợp nhất cho AI chọn. AI chỉ đọc tên và thẻ, không nhìn ảnh; không tệp nào hợp thì bài để trống ảnh.

Ảnh hoặc video tải từ trang Viết bài có ID trong kho. Dùng cú pháp `#ảnh-12` trong chủ đề để tự gắn ảnh ID 12 vào các bài tạo từ chủ đề đó.

Số liệu Meta cần khóa Trang có quyền `read_insights`, `pages_read_engagement` và người cấp khóa có quyền phân tích Trang. Bài giả lập không có số liệu. Nút cập nhật chỉ đọc từ Meta, kể cả khi đang ở chế độ chạy thử.

### Thử nhanh một lượt

1. Mở ứng dụng bằng AI giả lập nếu không muốn gọi AI thật (Mac, Linux): `AI_WRITER_PROVIDER=gia_lap python3 app.py`
2. Ở **Viết bài**, nhập chủ đề, bấm **Viết**, đọc và sửa bài.
3. Bấm **Lên lịch**, chọn hôm nay và một giờ đã qua để thử ngay.
4. Sang **Bài đăng**, bấm **Chạy thử bài đến giờ**: bài thành Đã đăng, kèm link giả có chữ `dry-run`.

## Quy trình đăng bài

```mermaid
flowchart LR
    A["Viết bài"] --> B["Người đọc và bấm Lên lịch"] --> C["Đến giờ, người bấm nút"] --> D["Kiểm tra điều kiện"] --> E["Đăng (hoặc chạy thử)"] --> F["Ghi kết quả"]
    A --> G["Người bấm Đăng"] --> D
```

- Quy trình viết cố định trong `harness/runtime.py`, không sắp xếp hay tắt bước được.
- **Không có gì tự đăng ở nền.** Đến giờ, bài nằm chờ cho tới khi có người bấm nút.
- AI viết xong thì bài là bản nháp. AI không tự duyệt.
- Bài chỉ được đăng khi: Đã duyệt, đã đến giờ, chưa có link. Bài còn chữ `[GIẢ LẬP]` bị chặn khi đăng thật.

## Cái gì là thật, cái gì là giả lập

| Phần | Tình trạng |
| --- | --- |
| Lưu bài, duyệt, lên lịch, nhật ký | Chạy thật trên máy (SQLite, file `data/posts.db`) |
| Đăng Fanpage | Giả lập khi `DRY_RUN=true`. Đường đăng thật mới thử với Meta giả |
| AI viết bài qua `pi-od` | Đã nối, mới thử với lệnh giả |
| AI viết bài qua Ollama | Đã nối, mới thử với Ollama giả. Miễn phí khi chạy trên máy, cần cài Ollama và điền `OLLAMA_MODEL` |
| Đồng bộ Notion | Chưa dùng được trong ứng dụng. Mã nằm ở `harness/notion/`, mới kiểm thử với Notion giả |
| Đăng video | MP4, MOV tối đa 100 MB, gửi một lần. Mới thử với Meta giả |

## Cấu trúc thư mục

```text
app.py              điểm mở ứng dụng
meta_client.py      gọi Meta Graph API
db_migrations.py    tạo và nâng cấp bảng SQLite
harness/
  runtime.py        ghép các phần lại, chứa quy trình đăng cố định
  ai_viet/          mỗi file là một AI viết bài
  notion/           đọc và ghi Notion
  dang_bai/         đăng bài, có chốt chống đăng nhầm và đăng trùng
  store/            đọc và ghi SQLite
  web/              máy chủ và API
static/             giao diện (HTML, CSS, JS); màu khai báo ở css/chung.css, phông ở font/
tests/              kiểm thử tự động
docs/               hướng dẫn sử dụng, thiết kế và bảng chia việc
```

`docs/buoc-0-thiet-ke-he-thong.md` là bản thiết kế ban đầu. Khi khác với README này thì theo README, ví dụ quy trình hiện viết cố định trong mã, không còn màn hình cấu hình.

## Chạy kiểm thử

```bash
python3 -m unittest discover -s tests
```

Thấy chữ `OK` ở dòng cuối là đạt. Kiểm thử không gọi Meta, Notion hay AI thật.

## Nối dịch vụ thật (chỉ khi anh Kiệt duyệt)

Chép `.env.example` thành `.env` rồi điền phần cần dùng và mở lại ứng dụng. File `.env` đã bị chặn khỏi git: **không gửi token lên GitHub hay nhóm chat**.

- **Claude viết bài:** `AI_WRITER_PROVIDER=claude`. Máy cần có Claude Code đã đăng nhập; mỗi lần viết dùng lượt của tài khoản đó.
- **Fanpage:** `META_PAGE_ID`, `META_PAGE_ACCESS_TOKEN` (hoặc `META_PAGE_ACCESS_TOKEN_FILE`), `DRY_RUN=false`. Dùng Fanpage thử nghiệm trước. **Lưu ý:** khi `DRY_RUN=false`, nút **Đăng lên Facebook** ở trang Viết bài đăng công khai ngay sau khi xác nhận, còn nút ở trang Bài đăng đổi sang màu cam, tên **Đăng thật bài đến giờ**; bấm và xác nhận là đăng thật ngay.

## Muốn góp phần

Đọc [CONTRIBUTING.md](CONTRIBUTING.md), rồi chọn việc trong [docs/chia-viec.md](docs/chia-viec.md).
