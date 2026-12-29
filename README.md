# Upbase Đăng Bài

Công cụ giúp nhóm viết, duyệt, lên lịch và đăng bài lên Trang Facebook. AI viết bản nháp và gợi ý ảnh, người dùng đọc lại, chọn giờ rồi bấm đăng. Ứng dụng chạy trên máy cá nhân, dữ liệu cũng lưu trên máy đó.

Đây là sản phẩm của Nhóm 4 trong kỳ thực tập AI Marketing tại Upbase.

![Trang Viết bài](docs/anh/viet-bai.png)

Ứng dụng mở ra ở chế độ chạy thử: bấm đăng chỉ tạo kết quả giả lập, không gửi gì lên Facebook.

## Cài và mở

Cần Python 3.11 trở lên và Git, không phải cài thêm thư viện.

```bash
git clone https://github.com/quaycapheltk-lang/upbase-dang-bai.git
cd upbase-dang-bai
python3 app.py
```

Mở trình duyệt vào http://127.0.0.1:8787. Trên Windows, dùng `python app.py` nếu máy không có lệnh `python3`. Bấm `Ctrl + C` để tắt.

Muốn xem giao diện mà chưa cần gọi AI thì mở bằng AI giả lập:

```bash
AI_WRITER_PROVIDER=gia_lap python3 app.py
```

Windows PowerShell: `$env:AI_WRITER_PROVIDER="gia_lap"; python app.py`

Người không viết code có thể đọc [hướng dẫn sử dụng](docs/huong-dan-su-dung.md).

## Cách hoạt động

```mermaid
flowchart LR
    A["Nhập chủ đề"] --> B["AI viết nháp<br/>và chọn ảnh"]
    B --> C["Người dùng<br/>đọc, sửa, duyệt"]
    C --> D["Lên lịch"]
    D --> E["Đến giờ,<br/>bấm đăng"]
    E --> F["Kiểm tra<br/>điều kiện"]
    F --> G["Gửi Meta<br/>hoặc chạy thử"]
    G --> H["Lưu kết quả<br/>và số liệu"]
```

AI chỉ tạo bản nháp, việc duyệt và đăng luôn do người dùng bấm. Ứng dụng không tự đăng ở nền: đến giờ, bài nằm chờ trong trang Bài đăng.

Trước khi gửi, ứng dụng kiểm tra bài đã duyệt, đã đến giờ và chưa từng đăng. Nếu Meta không trả lời rõ, bài được giữ lại để người dùng xem Trang trước, tránh đăng trùng.

## Các trang

| Trang | Dùng để |
| --- | --- |
| Viết bài | Nhờ AI viết hoặc tự viết, sửa thẳng trên bài, lên lịch hoặc đăng |
| Bài đăng | Xem lịch theo tuần, sửa bài, đăng các bài đến giờ, xuất CSV |
| Kho ảnh | Tải ảnh và video, gắn thẻ, tìm theo tên hoặc thẻ |
| Số liệu Meta | Xem lượt xem, cảm xúc, bình luận, chia sẻ của bài đã đăng |
| Nhật ký Agent | Xem các lượt đăng, lỗi hay gặp và những lần nhờ AI sửa bài |

**AI chọn ảnh thế nào?** Ứng dụng so chủ đề với tên và thẻ trong kho, lấy tối đa 8 tệp hợp nhất rồi để AI chọn một. AI không nhìn được nội dung ảnh, nên thẻ càng rõ thì chọn càng đúng. Không có tệp hợp thì bài để trống ảnh. Muốn dùng đúng một ảnh, ghi mã của ảnh vào chủ đề, ví dụ `#ảnh-12`.

## Tình trạng hiện tại

| Phần | Đã kiểm tra đến đâu |
| --- | --- |
| Viết, duyệt, lên lịch, kho ảnh | Dùng được trên máy |
| AI viết bài | Đã viết thật bằng Claude và `pi-od`. Ollama mới thử với máy chủ giả |
| AI chọn ảnh | Đã thử thật với `pi-od` trên ảnh mẫu |
| Đăng bài chữ, ảnh, video | Bản trước đã đăng thật lên Trang thử nghiệm ngày 25/12/2026. Bản hiện tại chưa đăng lại |
| Đọc số liệu từ Meta | Mới thử với dữ liệu giả |
| Đồng bộ Notion | Có mã và kiểm thử, chưa nối vào ứng dụng |

Video nhận định dạng MP4 hoặc MOV, tối đa 100 MB.

## Kết nối dịch vụ thật

Chép `.env.example` thành `.env`, điền phần cần dùng rồi mở lại ứng dụng.

- **AI viết bài:** đặt `AI_WRITER_PROVIDER` là `claude`, `pi_od` hoặc `ollama`. Máy phải cài sẵn công cụ tương ứng.
- **Trang Facebook:** điền `META_PAGE_ID` và `META_PAGE_ACCESS_TOKEN`. Muốn đọc số liệu, khóa cần thêm quyền `read_insights` và `pages_read_engagement`.
- **Đăng thật:** đổi `DRY_RUN=false`. Từ lúc này, bấm đăng và xác nhận là bài lên Trang ngay, nên hãy thử trên Trang thử nghiệm trước.

File `.env` chứa khóa bí mật và đã được chặn khỏi Git. Không gửi file này lên GitHub hay nhóm chat.

## Cấu trúc mã nguồn

```text
app.py              mở ứng dụng
meta_client.py      đăng bài và đọc số liệu qua Meta Graph API
db_migrations.py    tạo và nâng cấp bảng dữ liệu
harness/
  runtime.py        quy trình viết và đăng
  ai_viet/          các AI viết bài, phần chọn ảnh
  dang_bai/         điều kiện trước khi đăng, chống đăng trùng
  store/            đọc và ghi SQLite
  web/              máy chủ và API
  notion/           đồng bộ Notion, chưa dùng
static/             giao diện
tests/              kiểm thử tự động
docs/               tài liệu
```

Chạy kiểm thử bằng lệnh dưới đây. Kiểm thử không gọi Meta, Notion hay AI thật.

```bash
python3 -m unittest discover -s tests
```

## Tham gia phát triển

Xem [các phần của hệ thống](docs/chia-viec.md) để chọn phần phụ trách và [cách gửi code](CONTRIBUTING.md) trước khi mở PR.
