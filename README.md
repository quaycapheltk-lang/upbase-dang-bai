# Upbase Đăng Bài

Công cụ giúp nhóm viết, duyệt, lên lịch và đăng bài lên Trang Facebook. AI viết bản nháp và gợi ý ảnh, người dùng đọc lại, duyệt rồi chọn giờ để ứng dụng tự đăng (hoặc bấm đăng ngay). Ứng dụng chạy trên máy cá nhân, dữ liệu cũng lưu trên máy đó.

Đây là sản phẩm của Nhóm 4 trong kỳ thực tập AI Marketing tại Upbase.

![Trang Viết bài](docs/anh/viet-bai.png)

Ứng dụng mở ra ở chế độ chạy thử: mọi lượt đăng, kể cả tự động khi đến giờ, chỉ tạo kết quả giả lập và không gửi gì lên Facebook.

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
    D --> E["Đến giờ,<br/>tự đăng"]
    E --> F["Kiểm tra<br/>điều kiện"]
    F --> G["Gửi Meta<br/>hoặc chạy thử"]
    G --> H["Lưu kết quả<br/>và số liệu"]
```

AI chỉ tạo bản nháp; người dùng đọc, sửa, duyệt và chọn giờ. Khi đã duyệt và đến giờ, bộ hẹn giờ trong ứng dụng tự đăng bài (hoặc chạy thử nếu đang ở chế độ chạy thử). Bộ hẹn giờ kiểm tra mỗi 20 giây và chỉ chạy khi ứng dụng đang mở; tắt ứng dụng thì mở lại sẽ đăng bù các bài đã quá giờ (riêng bài thuộc kế hoạch nhiều ngày chỉ đăng bù trong đúng ngày đó).

Trước khi gửi, ứng dụng kiểm tra bài đã duyệt, đã đến giờ và chưa từng đăng. Nếu Meta không trả lời rõ, bài được giữ lại để người dùng xem Trang trước, tránh đăng trùng.

## Lập lịch nhiều ngày

Trang đầu là lịch cả tháng: ngày nào đã có bài, ngày nào còn trống nhìn là thấy. Kéo chuột chọn một cụm ngày, một tuần hoặc cả tháng rồi chọn cách làm:

| Chế độ | Cách chạy |
| --- | --- |
| Lên chiến lược | Đưa file chiến lược (`.md`, `.docx`, `.doc`, `.pdf`) hoặc gõ thẳng, chọn gu hình ảnh. AI lên ý, viết bài, vẽ ảnh cho từng ngày. Bạn duyệt một lần cho cả đợt |
| Tinh chỉnh | Như trên, thêm bước chỉnh ý và dặn riêng từng ngày trước khi viết. Bạn duyệt từng ngày |

- **Ảnh** do Codex vẽ từ ảnh sản phẩm thật trong kho, rồi được soát lại với ảnh gốc. Ứng dụng tự đóng logo từ kho, AI không vẽ logo. Vẽ hai lần chưa đạt thì dùng ảnh gốc và ghi cảnh báo.
- **Chữ** được soát lời hứa sức khoẻ, con số không có trong chiến lược, câu đổi quà lấy tương tác, bài trùng nhau và lỗi chính tả.
- **Bài chờ duyệt** có viền cam trên lịch, kèm nút dẫn người duyệt đi lần lượt từng bài. Chưa duyệt thì không tự đăng; quá giờ thì báo đỏ để chọn giờ mới.
- **Tắt máy giữa chừng** thì mở lại làm tiếp. Bài lỡ hẳn sang ngày khác không bị đăng dồn, mà chờ bạn chọn ngày mới.
- **Mất mạng đúng giờ đăng** thì ứng dụng chờ có mạng rồi đăng trong ngày. Bài lỗi hiện thông báo trên màn hình máy (Linux).

Đọc file `.doc` cần LibreOffice trên máy. Muốn ứng dụng tự mở cùng máy Linux, xem [docs/chay-lien-tuc.md](docs/chay-lien-tuc.md).

## Các trang

| Trang | Dùng để |
| --- | --- |
| Lịch đăng | Xem cả tháng, chọn cụm ngày để lập kế hoạch, xem và duyệt từng ngày |
| Viết bài | Nhờ AI viết hoặc tự viết, sửa thẳng trên bài, lên lịch hoặc đăng |
| Bài đăng | Xem lịch theo tuần, sửa bài, theo dõi bài tự đăng khi đến giờ, xuất CSV |
| Kho ảnh | Tải ảnh và video, gắn thẻ, tìm theo tên hoặc thẻ |
| Số liệu Meta | Xem lượt xem, cảm xúc, bình luận, chia sẻ của bài đã đăng |
| Nhật ký Agent | Xem các lượt đăng, lỗi hay gặp và những lần nhờ AI sửa bài |

**AI chọn ảnh thế nào?** Ứng dụng so chủ đề với tên và thẻ trong kho, lấy tối đa 8 tệp hợp nhất rồi để AI chọn một. AI không nhìn được nội dung ảnh, nên thẻ càng rõ thì chọn càng đúng. Không có tệp hợp thì bài để trống ảnh. Muốn dùng đúng một ảnh, ghi mã của ảnh vào chủ đề, ví dụ `#ảnh-12`.

## Tình trạng hiện tại

| Phần | Đã kiểm tra đến đâu |
| --- | --- |
| Viết, duyệt, lên lịch, tự đăng khi đến giờ, kho ảnh | Dùng được trên máy, 153/153 kiểm thử đạt |
| AI viết bài | Đã viết thật bằng Claude và `pi-od`. Ollama mới thử với máy chủ giả |
| AI chọn ảnh | Đã thử thật với `pi-od` trên ảnh mẫu |
| Đăng bài chữ, ảnh | Đã đăng thật bài chữ kèm ảnh lên Trang thử nghiệm ngày 29/12/2026. Video mới đăng thật ở bản trước ngày 25/12/2026, chưa thử lại ở bản này |
| Đọc số liệu từ Meta | Đã đọc thật lượt xem, cảm xúc, bình luận của bài đăng ngày 29/12/2026; bài mới nên số liệu còn 0, chưa kiểm tra chỉ số chia sẻ |
| Đồng bộ Notion | Có mã và kiểm thử, chưa nối vào ứng dụng |

Video nhận định dạng MP4 hoặc MOV, tối đa 100 MB.

## Kết nối dịch vụ thật

Chép `.env.example` thành `.env`, điền phần cần dùng rồi mở lại ứng dụng.

- **AI viết bài:** đặt `AI_WRITER_PROVIDER` là `claude`, `codex`, `pi_od` hoặc `ollama`. Máy phải cài sẵn công cụ tương ứng.
- **Trang Facebook:** điền `META_PAGE_ID` và `META_PAGE_ACCESS_TOKEN`. Muốn đọc số liệu, khóa cần thêm quyền `read_insights` và `pages_read_engagement`.
- **Đăng thật:** đổi `DRY_RUN=false`. Từ lúc này, bài đã duyệt sẽ tự lên Trang khi đến giờ, còn nút Đăng lên Facebook đăng ngay sau khi xác nhận; hãy thử trên Trang thử nghiệm trước.

File `.env` chứa khóa bí mật và đã được chặn khỏi Git. Không gửi file này lên GitHub hay nhóm chat.

## Cấu trúc mã nguồn

```text
app.py              mở ứng dụng
meta_client.py      đăng bài và đọc số liệu qua Meta Graph API
db_migrations.py    tạo và nâng cấp bảng dữ liệu
harness/
  runtime.py        quy trình viết và đăng
  hen_gio.py        bộ hẹn giờ tự đăng bài đã duyệt khi đến giờ
  ai_viet/          các AI viết bài, phần chọn ảnh
  ke_hoach/         lập kế hoạch nhiều ngày: đọc file, lên ý, viết, vẽ, đóng logo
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
