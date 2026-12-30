# Hướng dẫn dựng lại Upbase Đăng Bài trên máy mới

Nhóm 4 · Thực tập AI Marketing tại Upbase · 30/12/2026

Làm xong tài liệu này, máy bạn có ứng dụng bản mới nhất cùng toàn bộ bài, lịch và kho ảnh trong gói dữ liệu của nhóm. Tất cả chạy ở chế độ thử, không đăng gì lên Facebook.

## Cần có gì

| Thứ | Lấy ở đâu |
| --- | --- |
| Mã nguồn | `github.com/quaycapheltk-lang/upbase-dang-bai` |
| Gói dữ liệu | File `Du-lieu-va-kho-anh-…zip` trong thư mục Drive của nhóm |
| Python 3.11 trở lên | python.org/downloads |
| Git | git-scm.com. Không có Git thì tải ZIP từ GitHub |
| Khóa của Trang Facebook | Hỏi riêng người quản lý Trang. Chỉ cần khi đăng thật |

## 1. Lấy mã nguồn

Cài Python trước. Trên Windows, đánh dấu ô **Add python.exe to PATH** khi cài. Mở cửa sổ lệnh ở nơi muốn đặt ứng dụng rồi chạy:

```text
git clone https://github.com/quaycapheltk-lang/upbase-dang-bai.git
cd upbase-dang-bai
```

Không dùng Git thì vào trang GitHub, bấm **Code**, chọn **Download ZIP** rồi giải nén.

> **Máy đang có bản cũ thì đặt bản mới ở thư mục khác.** Đừng chép đè. Bản cũ còn nguyên để quay lại khi cần.

## 2. Đưa dữ liệu vào

Làm bước này khi ứng dụng đang tắt.

1. Tải gói dữ liệu từ Drive rồi giải nén.
2. Chép hai thư mục `data` và `uploads` vào thư mục `upbase-dang-bai`, nằm cạnh file `app.py`.
3. Kiểm tra lại vị trí như dưới đây.

```text
upbase-dang-bai/
  app.py
  data/posts.db
  uploads/ (ảnh và video)
```

Muốn bắt đầu với ứng dụng trống thì bỏ qua bước này.

## 3. Tạo file cấu hình

Windows:

```text
copy .env.example .env
notepad .env
```

Mac hoặc Linux:

```text
cp .env.example .env
```

Mở file `.env`, giữ hoặc sửa hai dòng sau:

```text
DRY_RUN=true
AI_WRITER_PROVIDER=gia_lap
```

`DRY_RUN=true` là chạy thử. `gia_lap` là bài mẫu, không cần cài AI. Khi đã mở được ứng dụng, đổi `gia_lap` thành `claude` hoặc `codex` nếu máy đã đăng nhập công cụ đó. Vẽ ảnh mới cần Codex.

## 4. Mở ứng dụng

| Máy | Lệnh |
| --- | --- |
| Windows | `python app.py` |
| Mac, Linux | `./chay-app.sh` |

Mở trình duyệt vào `http://127.0.0.1:8787`. Giữ cửa sổ lệnh mở trong lúc dùng, bấm Ctrl + C để tắt.

## 5. Kiểm tra đã dựng đúng

- [ ] Đầu trang có dải chữ **CHẠY THỬ**
- [ ] Lịch đăng có bài từ tháng 12/2026 sang tháng 01/2027
- [ ] Số bài và số tệp trong kho khớp với file `DOC-TRUOC.txt` trong gói
- [ ] Mở một bài thấy ảnh, mở Kho ảnh thấy ảnh và video
- [ ] Mở một bài chờ duyệt, bấm **Đổi lịch**, thấy ô chọn ngày và giờ

Muốn kiểm tra mã nguồn, chạy lệnh này. Kết quả đúng kết thúc bằng chữ OK:

```text
python -m unittest discover -s tests
```

Mac hoặc Linux dùng `python3`. Dòng "Facebook: chưa nối được" là bình thường khi chưa điền khóa của Trang.

> **Bài Đã duyệt tới giờ sẽ được đánh dấu đã đăng thử trên máy này.** Link có chữ dry-run nghĩa là chưa lên Facebook. Muốn quay về dữ liệu ban đầu thì tắt ứng dụng và chép lại `data` từ gói.

## 6. Khi muốn chuyển sang đăng thật

Dữ liệu trong gói là bản sao. Máy cũ vẫn giữ các bài đó, nên phải làm đúng thứ tự:

1. Thống nhất máy nào sẽ đăng. Tắt ứng dụng trên máy còn lại, hoặc đổi máy đó về `DRY_RUN=true`.
2. Xin gói dữ liệu mới nhất từ máy cũ, vì bài có thể đã đăng thêm sau ngày đóng gói.
3. Mở máy mới ở chế độ thử trước. Mở từng bài Đã duyệt, bài nào đã lên Trang rồi thì đưa **Về Nháp** hoặc **Bỏ duyệt**.
4. Điền `META_PAGE_ID` và `META_PAGE_ACCESS_TOKEN` trong `.env`, đổi `DRY_RUN=false`, rồi mở lại.
5. Đăng một bài thử lên Trang thử nghiệm trước.

> **Hai máy cùng bật đăng thật thì bài sẽ lên Trang hai lần.** Mỗi máy chỉ biết bài do chính nó đăng.

Không gửi file `.env` hay khóa của Trang vào nhóm chat, Drive hoặc GitHub.

## 7. Cập nhật bản mới và sao lưu

Tắt ứng dụng. Chép thư mục `data` và `uploads` sang nơi khác để sao lưu, rồi chạy:

```text
git pull
```

Mở lại như bước 4. Dữ liệu và file `.env` không bị đổi khi cập nhật. Nếu tải bằng ZIP, giải nén bản mới ra thư mục khác rồi chép `data`, `uploads` và `.env` sang.

## Gặp lỗi khi dựng

| Bạn thấy | Cách xử lý |
| --- | --- |
| Máy không nhận lệnh `python` | Cài lại Python, đánh dấu Add python.exe to PATH, mở cửa sổ lệnh mới. Windows có thể thử `py app.py` |
| Cần Python 3.11 trở lên | Cài bản mới từ python.org |
| Cổng đang có chương trình khác dùng | Ghi `APP_PORT=8788` trong `.env`, mở lại và vào cổng 8788 |
| Lịch trống trơn | Thư mục `data` đặt sai chỗ. Phải có `data/posts.db` nằm cạnh `app.py` |
| Bài có chữ nhưng mất ảnh | Chưa chép thư mục `uploads`, hoặc giải nén thành `uploads/uploads` |
| Viết bài báo không tìm thấy AI | Đặt `AI_WRITER_PROVIDER=gia_lap`, hoặc cài và đăng nhập AI đã chọn |
| Không đọc được file .doc | Cài LibreOffice, hoặc lưu file thành .docx |

Đã thử dựng lại trên Linux ngày 30/12/2026 với đúng gói dữ liệu này. Chưa thử trên Windows và Mac.

Dựng xong, đọc tiếp [hướng dẫn lên lịch theo giai đoạn](huong-dan-len-lich-theo-giai-doan.md) và [hướng dẫn sử dụng](huong-dan-su-dung.md).
