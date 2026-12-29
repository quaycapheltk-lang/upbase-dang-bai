# Hướng dẫn sử dụng Upbase Đăng Bài

Dành cho người không biết code. Làm theo từ trên xuống, bạn sẽ đi hết một vòng: AI viết, sửa, lên lịch, chạy thử.

> **Yên tâm khi thử:** ứng dụng mặc định ở chế độ **chạy thử**. Thấy dải vàng "CHẾ ĐỘ CHẠY THỬ" ở đầu trang là không có gì lên Facebook thật. Nếu thấy dải đỏ báo **ĐĂNG THẬT** hoặc nút màu cam **Đăng thật bài đến giờ**, bài sẽ lên Trang ngay khi bấm đăng và xác nhận.

## 1. Mở ứng dụng

1. Cài [Python](https://www.python.org/downloads/) 3.11 trở lên nếu máy chưa có. Trên Windows, nhớ đánh dấu ô **Add python.exe to PATH** khi cài.
2. Mở cửa sổ lệnh (Terminal) **trong thư mục ứng dụng**. Trên Windows: mở thư mục đó, gõ `cmd` vào thanh địa chỉ rồi nhấn Enter.
3. Gõ một lệnh rồi nhấn Enter:

   | Máy | Lệnh |
   | --- | --- |
   | Mac, Linux | `./chay-app.sh` |
   | Windows | `python app.py` |

4. Mở trình duyệt, vào **http://127.0.0.1:8787**.

Giữ cửa sổ lệnh mở suốt lúc dùng. Muốn tắt ứng dụng thì bấm `Ctrl + C` trong cửa sổ đó. Bài đã lưu vẫn còn cho lần sau.

## 2. Chọn AI viết bài

AI được chọn ở dòng `AI_WRITER_PROVIDER=` trong file `.env`:

| Ghi | Nghĩa là |
| --- | --- |
| `gia_lap` | Không gọi AI. Viết ngay bài mẫu có chữ `[GIẢ LẬP]`, hợp để tập dùng |
| `pi_od` hoặc để trống | Dùng lệnh `pi-od` trên máy |
| `claude` | Dùng Claude Code đã đăng nhập trên máy |
| `ollama` | Miễn phí, chạy trên máy. Cần cài Ollama, tải một model và điền tên vào `OLLAMA_MODEL=` |

File `.env` là file cài đặt riêng của máy bạn. Chưa có thì chép file `.env.example` thành `.env`. Sửa xong phải tắt và mở lại ứng dụng. Không gửi file này cho ai.

## 3. Viết bài

Vào trang **Viết bài**, trang mở ra đầu tiên.

- **Nhờ AI viết:** nhập chủ đề, chọn số bài, bấm **Viết**. AI được dặn không bịa giá, số liệu hay khuyến mãi, nên thông tin nào cần có trong bài thì phải ghi ra.
- **Tự viết:** bấm **Tự viết bài** rồi gõ thẳng vào khung xem trước.

Bấm vào chữ để sửa. Muốn AI sửa giúp thì ghi lời dặn vào ô **Muốn chỉnh gì?** rồi bấm **Sửa**. Nếu trang **Kho ảnh** có ảnh mang tên hoặc thẻ hợp chủ đề, AI tự ghép vào bài và ghi rõ ghép theo thẻ nào. Chưa ưng thì bấm **Đổi ảnh**, **Chọn từ kho** hoặc **Bỏ ảnh** ngay trên ảnh. Bài chưa có ảnh thì kéo thả ảnh hoặc video vào bài. Ảnh tối đa 10 MB, video MP4 hoặc MOV tối đa 100 MB.

![Kho ảnh có gắn thẻ](anh/kho-anh.png)

## 4. Lên lịch

Đọc kỹ bài rồi bấm **Lên lịch**, chọn ngày giờ và bấm **Lên lịch** lần nữa. Bấm nút này nghĩa là bạn đã duyệt bài. Chưa có gì được đăng. Đổi ý thì bấm **Đổi giờ**, hoặc bấm **Về Nháp** (có ở cả hai trang). Chữ, ảnh và giờ vẫn giữ nguyên.

Muốn đăng ngay không cần lịch thì bấm **Đăng thử** (ở chế độ đăng thật, nút này tên **Đăng lên Facebook** và sẽ hỏi lại).

## 5. Đăng bài đến giờ

Ứng dụng **không tự đăng**. Đến giờ, vào trang **Bài đăng** và bấm **Chạy thử bài đến giờ**.

![Trang Bài đăng](anh/bai-dang.png)

Bài đã duyệt và đến giờ sẽ thành **Đã đăng**, kèm link có chữ `dry-run`. Đó là link giả, bấm vào không có bài. Muốn thử lại bài đó: bấm **Về Nháp**, rồi **Duyệt**.

## Ý nghĩa các trạng thái

**Bài đăng**

| Trạng thái | Nghĩa là | Bạn làm gì |
| --- | --- | --- |
| **Nháp** | Chưa ai duyệt, không đăng được | Đọc lại rồi bấm **Duyệt** |
| **Đã duyệt** | Chờ đến giờ để bạn bấm nút đăng | Đổi ý thì bấm **Về Nháp**; muốn xoá hẳn cũng về Nháp trước. Sửa chữ hoặc ảnh thì bài tự về Nháp để duyệt lại |
| **Đã đăng** | Đã xử lý xong, có link ở cột Kết quả | Link có chữ `dry-run` là chạy thử, đưa về Nháp được. Bài đăng thật thì không |
| **Lỗi** | Đăng không được, lý do ghi bằng chữ đỏ | Bấm **Sửa** theo lý do, rồi **Duyệt** lại |

**Ở trang Viết bài còn có thêm**

| Trạng thái | Nghĩa là | Bạn làm gì |
| --- | --- | --- |
| **Đang chờ**, **AI đang viết** | AI đang làm | Chờ, trang tự cập nhật |
| **Chưa viết** | Có chủ đề nhưng chưa có chữ | Bấm **Viết bài này** |
| **Viết lỗi** | AI không viết được, lý do ghi ở cuối trang | Xem mục dưới rồi bấm **Viết lại** |

Muốn xem lại các lượt đăng và lỗi hay gặp, vào trang **Nhật ký Agent**.

## Gặp lỗi thì làm gì

| Bạn thấy | Vì sao | Cách xử lý |
| --- | --- | --- |
| "Cổng 8787 đang có chương trình khác dùng" | Ứng dụng đã mở sẵn, hoặc chương trình khác chiếm chỗ | Vào thử http://127.0.0.1:8787. Không phải ứng dụng này thì ghi `APP_PORT=8788` trong file `.env`, mở lại và vào http://127.0.0.1:8788 |
| "Không kết nối được ứng dụng" | Cửa sổ lệnh đã bị đóng | Mở lại ứng dụng như mục 1, rồi tải lại trang |
| "Cần Python 3.11 trở lên" hoặc "Chưa có Python" | Python cũ hoặc chưa cài | Cài bản mới từ trang Python, mở lại cửa sổ lệnh |
| "Máy này chưa có lệnh pi-od" | Đang chọn AI mà máy không có | Đổi sang AI khác như mục 2, mở lại ứng dụng rồi bấm **Viết lại** |
| "Chưa chọn model cho Ollama" | Thiếu `OLLAMA_MODEL` | Điền tên model đã tải vào file `.env`, mở lại ứng dụng |
| "Không kết nối được Ollama" | Ollama chưa mở | Mở Ollama, bấm **Viết lại** |
| "AI không trả lời sau ... giây" | AI quá chậm | Bấm **Viết lại**. Vẫn chậm thì tăng số ở `AI_WRITER_TIMEOUT` trong file `.env` |
| "Chưa có bài nào vừa Đã duyệt, vừa đến giờ và chưa có link" | Bài còn là Nháp, hoặc chưa tới giờ | Bấm **Duyệt**, hoặc **Sửa** lại giờ đăng |
| "Còn chữ [GIẢ LẬP]" | Bài do AI giả lập viết, chưa thay nội dung | Bấm **Sửa**, viết lại phần đó, rồi **Duyệt** |
| "Video vượt quá 100 MB" hoặc "Chưa hỗ trợ video" | Video quá nặng hoặc sai loại | Nén hay cắt ngắn, xuất lại thành MP4 |
| "Lần đăng trước bị ngắt giữa chừng" | Ứng dụng tắt đúng lúc đang đăng thật | **Mở Fanpage kiểm tra trước.** Chưa có bài thì bấm **Về Nháp** rồi **Duyệt** lại. Có rồi thì đừng duyệt, để khỏi đăng trùng |

Vẫn chưa được thì chụp màn hình chỗ báo lỗi và gửi vào nhóm. Đừng gửi file `.env`, vì trong đó có thể có khoá bí mật.
