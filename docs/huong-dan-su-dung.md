# Hướng dẫn sử dụng Upbase Đăng Bài

Dành cho người không biết code. Làm theo từ trên xuống, bạn sẽ đi hết một vòng: nhập đề bài, AI viết, duyệt, chạy thử, đọc nhật ký.

> **Yên tâm khi thử:** ứng dụng mặc định ở chế độ **chạy thử**. Thấy dải vàng "CHẾ ĐỘ CHẠY THỬ" ở đầu trang là không có gì lên Facebook thật. Nếu thấy dải đỏ báo **ĐĂNG THẬT** hoặc nút màu cam **Đăng thật bài đến giờ**, hãy dừng lại và hỏi anh Kiệt.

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

## 2. Chọn AI giả lập cho lần thử đầu

AI giả lập không gọi AI nào. Nó viết ngay một bài mẫu có chữ `[GIẢ LẬP]`, đủ để bạn tập các bước.

1. Vào trang **Quy trình**.
2. Ở bước **AI viết bản nháp**, bấm hình cây bút (**Sửa**).
3. Ô **AI dùng để viết**: chọn **Giả lập (không gọi AI)**. Thay đổi tự lưu, bấm dấu **×** để đóng.

Khi muốn AI viết thật, quay lại ô này và chọn:

- **pi-od trên máy:** máy phải có sẵn lệnh `pi-od`.
- **Ollama (miễn phí, chạy trên máy):** cài Ollama, tải một model, rồi điền tên model vào dòng `OLLAMA_MODEL=` trong file `.env`.

File `.env` là file cài đặt riêng của máy bạn. Chưa có thì chép file `.env.example` thành `.env`. Sửa xong phải tắt và mở lại ứng dụng. Không gửi file này cho ai.

## 3. Nhập đề bài

Vào trang **Bản nháp AI**.

**Tạo mẫu lời nhắc (không bắt buộc).** Mẫu là lời dặn AI về giọng văn, viết một lần dùng nhiều lần. Bấm nút **Mẫu lời nhắc** ở đầu trang, điền **Tên mẫu** và **Lời dặn**, bấm **Thêm mẫu**.

![Hộp Mẫu lời nhắc, có một mẫu tên Giọng vui, kể chuyện](anh/mau-loi-nhac.png)

**Thêm đề bài.** Bấm nút **Thêm đề bài** ở đầu trang, ghi tiêu đề và những điều AI cần biết: sản phẩm, giá, giọng văn. AI được dặn không bịa giá, số liệu hay khuyến mãi, nên thông tin nào cần có trong bài thì phải ghi ra. Chọn mẫu nếu muốn, rồi bấm **Thêm đề bài**.

![Hộp Thêm đề bài đã điền tiêu đề, thông tin và chọn mẫu](anh/them-de-bai.png)

Đề bài mới nằm ở trạng thái **Ý tưởng**.

## 4. Cho AI viết

Sang trang **Quy trình**, bấm **Chạy thử**. Các bước chạy lần lượt từ trên xuống. Cột **Nhật ký chạy** cho biết từng bước làm được gì.

![Trang Quy trình, bên trái là các bước, bên phải là nhật ký](anh/quy-trinh.png)

Ở trang này bạn còn có thể:

- Kéo thả để đổi thứ tự bước, hoặc bấm mũi tên lên, xuống (trên máy tính, mũi tên hiện khi rê chuột tới dòng đó). Gạt công tắc sang **Tắt** để tạm dừng một bước.
- Thêm bước **Kiểm tra nội dung** để chặn bài quá ngắn, có từ cấm hoặc còn chữ `[GIẢ LẬP]`.
- Bấm **Tạo mới** để có thêm quy trình riêng, không ảnh hưởng quy trình cũ.
- Bấm **Khôi phục mặc định** nếu lỡ xếp rối.

## 5. Sửa và duyệt

Quay lại trang **Bản nháp AI**. Bài đã chuyển sang **Chờ duyệt**. Bấm vào dòng đó (**Đọc và duyệt**) để mở ra.

![Bản nháp Chờ duyệt, có ô sửa caption, giờ đăng, người duyệt](anh/duyet-ban-nhap.png)

1. Đọc kỹ và sửa **Caption** (lời bài đăng), **Lời kêu gọi**, **Hashtag**. Nếu dùng AI giả lập, hãy thay hết phần có chữ `[GIẢ LẬP]`.
2. Chọn **Ngày giờ đăng**. Muốn thử ngay thì giữ giờ hiện sẵn.
3. Ghi tên bạn vào ô **Người duyệt**. Ô này bắt buộc.
4. Chọn ảnh hoặc video nếu có. Ảnh tối đa 10 MB, video MP4 hoặc MOV tối đa 100 MB.
5. Bấm **Duyệt thành bài đăng**.

Chưa ưng thì bấm **Cho AI viết lại**, rồi chạy quy trình thêm lần nữa.

## 6. Chạy thử việc đăng

Vào trang **Bài đăng**, bấm **Chạy thử bài đến giờ**. Bấm **Chạy thử** ở trang Quy trình cũng được.

![Trang Bài đăng, có bài ở đủ bốn trạng thái](anh/bai-dang.png)

Bài đã duyệt và đến giờ sẽ thành **Đã đăng**, kèm link có chữ `dry-run`. Đó là link giả, bấm vào không có bài. Muốn thử lại bài đó: bấm **Đưa về Nháp**, rồi **Duyệt**.

Bài viết tay thì không cần AI: bấm **Thêm bài** ở chính trang này. Bài dài chỉ hiện ba dòng đầu, bấm **Xem hết** để đọc cả bài. Hình thùng rác là nút **Xoá**, bấm vào sẽ hỏi lại trước khi xoá.

## Ý nghĩa các trạng thái

**Bài đăng**

| Trạng thái | Nghĩa là | Bạn làm gì |
| --- | --- | --- |
| **Nháp** | Chưa ai duyệt, không bao giờ tự đăng | Đọc lại rồi bấm **Duyệt** |
| **Đã duyệt** | Chờ đến giờ để đăng | Đổi ý thì bấm **Về Nháp**. Sửa chữ hoặc ảnh thì bài tự về Nháp để duyệt lại |
| **Đã đăng** | Đã xử lý xong, có link ở cột Kết quả | Link có chữ `dry-run` là chạy thử, đưa về Nháp được. Bài đăng thật thì không |
| **Lỗi** | Đăng không được, lý do ghi bằng chữ đỏ | Bấm **Sửa** theo lý do, rồi **Duyệt** lại |

**Bản nháp AI**

| Trạng thái | Nghĩa là | Bạn làm gì |
| --- | --- | --- |
| **Ý tưởng** | Đề bài đang chờ AI viết | Chạy quy trình. Nếu có chữ đỏ **[Lỗi AI]** thì xem mục dưới |
| **AI đang viết** | AI đang làm | Chờ, trang tự cập nhật |
| **Chờ duyệt** | AI viết xong, cần người đọc | Sửa rồi bấm **Duyệt thành bài đăng** |
| **Sẵn sàng** | Đã duyệt, đã có mặt ở trang Bài đăng | Muốn sửa thì sửa ở trang Bài đăng |

## Đọc nhật ký chạy

Mỗi bước có một nhãn. Lượt cũ vẫn xem lại được ở ô chọn ngay dưới chữ **Nhật ký chạy**.

- **Xong:** bước đã chạy. Vẫn nên đọc dòng chữ bên dưới, vì "Lấy 0 bài" nghĩa là không có bài nào để đăng.
- **Bỏ qua:** bước đang tắt, hoặc chưa có cài đặt cần thiết. Thường không phải lỗi.
- **Lỗi:** đọc dòng chữ bên dưới để biết lý do. Bấm **Chi tiết** khi cần gửi cho người hỗ trợ.

## Gặp lỗi thì làm gì

| Bạn thấy | Vì sao | Cách xử lý |
| --- | --- | --- |
| "Cổng 8787 đang có chương trình khác dùng" | Ứng dụng đã mở sẵn, hoặc chương trình khác chiếm chỗ | Vào thử http://127.0.0.1:8787. Không phải ứng dụng này thì ghi `APP_PORT=8788` trong file `.env`, mở lại và vào http://127.0.0.1:8788 |
| "Không kết nối được ứng dụng" | Cửa sổ lệnh đã bị đóng | Mở lại ứng dụng như mục 1, rồi tải lại trang |
| "Cần Python 3.11 trở lên" hoặc "Chưa có Python" | Python cũ hoặc chưa cài | Cài bản mới từ trang Python, mở lại cửa sổ lệnh |
| "[Lỗi AI] Máy này chưa có lệnh pi-od" | Quy trình đang chọn AI mà máy không có | Đổi sang **Giả lập** hoặc **Ollama** như mục 2, rồi mở bản nháp đó, bấm **Thử lại** và chạy quy trình |
| "[Lỗi AI] Chưa chọn model cho Ollama" | Thiếu `OLLAMA_MODEL` | Điền tên model đã tải vào file `.env`, mở lại ứng dụng |
| "[Lỗi AI] Không kết nối được Ollama" | Ollama chưa mở | Mở Ollama, bấm **Thử lại**, chạy quy trình |
| "[Lỗi AI] AI không trả lời sau ... giây" | AI quá chậm | Bấm **Thử lại** rồi chạy quy trình. Vẫn chậm thì tăng số ở `AI_WRITER_TIMEOUT` trong file `.env` |
| "Chưa có bài nào vừa Đã duyệt, vừa đến giờ và chưa có link" | Bài còn là Nháp, hoặc chưa tới giờ | Bấm **Duyệt**, hoặc **Sửa** lại giờ đăng |
| "Còn chữ [GIẢ LẬP]" | Bài do AI giả lập viết, chưa thay nội dung | Bấm **Sửa**, viết lại phần đó, rồi **Duyệt** |
| "Video vượt quá 100 MB" hoặc "Chưa hỗ trợ video" | Video quá nặng hoặc sai loại | Nén hay cắt ngắn, xuất lại thành MP4 |
| "Lần đăng trước bị ngắt giữa chừng" | Ứng dụng tắt đúng lúc đang đăng thật | **Mở Fanpage kiểm tra trước.** Chưa có bài thì bấm **Về Nháp** rồi **Duyệt** lại. Có rồi thì đừng duyệt, để khỏi đăng trùng |

Vẫn chưa được thì chụp màn hình chỗ báo lỗi và gửi vào nhóm. Đừng gửi file `.env`, vì trong đó có thể có khoá bí mật.
