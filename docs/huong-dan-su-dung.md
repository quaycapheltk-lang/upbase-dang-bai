# Hướng dẫn sử dụng Upbase Đăng Bài

Nhóm 4 · Thực tập AI Marketing tại Upbase · 30/12/2026

Upbase Đăng Bài giúp nhóm viết bài, vẽ ảnh, duyệt và tự đăng lên Trang Facebook. AI làm phần nặng, người giữ quyền duyệt cuối. Tài liệu này dành cho cả người không biết code.

## Đọc nhanh trong một phút

| Việc | Bạn làm | Ứng dụng làm |
| --- | --- | --- |
| Viết một bài lẻ | Gõ chủ đề, chọn ảnh, hẹn giờ | Viết bài, sửa theo lời bạn |
| Lên cả đợt | Bôi cụm ngày, đưa chiến lược | Chia ý cho từng ngày |
| Chọn gu ảnh | Miêu tả phong cách, vẽ thử | Viết style, vẽ một ảnh xem trước |
| Dặn ngày lễ | Nhắn riêng cho ngày đó | Viết theo lời dặn |
| Duyệt | Đọc, sửa, bấm duyệt | Tự đăng đúng giờ bài đã duyệt |
| Theo dõi | Xem số liệu, xuất bảng tính | Đọc số từ Meta, ghi lại token |

> **Luôn nhìn dải chữ trên đầu trang trước khi bấm.** "CHẠY THỬ": không có gì lên Facebook. "ĐANG BẬT ĐĂNG THẬT": bài đã duyệt sẽ tự lên Trang khi đến giờ.

## 1. Cài và mở trên máy của bạn

1. Cài Python 3.11 trở lên từ python.org. Trên Windows, đánh dấu ô **Add python.exe to PATH**.
2. Vào `github.com/quaycapheltk-lang/upbase-dang-bai`, bấm **Code**, chọn **Download ZIP** rồi giải nén.
3. Mở cửa sổ lệnh trong thư mục vừa giải nén. Trên Windows: gõ `cmd` vào thanh địa chỉ của thư mục rồi nhấn Enter.
4. Windows gõ `python app.py`. Mac hoặc Linux gõ `./chay-app.sh`.
5. Mở trình duyệt, vào `http://127.0.0.1:8787`. Giữ cửa sổ lệnh mở trong lúc dùng.

> **Mỗi máy có dữ liệu riêng.** Bài viết và kho ảnh trên máy người khác không tự có trên máy bạn. Bản mới tải về mở ở chế độ chạy thử, bạn cứ bấm thoải mái.

### Chọn AI để viết bài

Chép file `.env.example` thành `.env`, sửa dòng `AI_WRITER_PROVIDER=` rồi mở lại ứng dụng. Máy chưa cài AI nào thì chọn `gia_lap` trước, vì để trống ứng dụng sẽ tìm lệnh pi-od.

| Ghi | Nghĩa là |
| --- | --- |
| `gia_lap` | Không gọi AI, viết bài mẫu. Hợp nhất để tập dùng |
| `claude` | Dùng Claude Code đã đăng nhập trên máy |
| `codex` | Dùng Codex đã đăng nhập trên máy |
| `pi_od` | Dùng lệnh pi-od trên máy. Đây là mặc định khi để trống |
| `ollama` | AI miễn phí chạy trên máy. Mới thử với máy chủ giả |

Vẽ ảnh mới hiện chỉ dùng được Codex. Máy không có Codex vẫn dùng được ảnh có sẵn trong kho.

## 2. Viết một bài lẻ

1. Vào **Viết bài**, gõ chủ đề rồi bấm **Viết bài**. Muốn tự viết thì gõ thẳng vào khung xem trước.
2. Bấm vào chữ để sửa, hoặc nhờ AI: **Ngắn hơn**, **Vui hơn**, **Bớt quảng cáo**.
3. Trên ảnh, bấm **Chọn từ kho** để đổi ảnh hoặc thay bằng video. Tệp chưa có trong kho thì bấm **Tải từ máy** ở cuối hộp chọn.
4. Bấm **Lên lịch**, chọn ngày và giờ.

![Chọn ảnh sản phẩm từ kho](anh/khochon.jpg)

![Chọn ngày và giờ đăng](anh/hen.jpg)

> **Bấm Lên lịch ở đây nghĩa là bạn đã duyệt bài.** Nếu đang bật đăng thật, tới giờ bài sẽ tự lên Trang.

## 3. Lên chiến lược cho cả đợt

1. Ở **Lịch đăng**, kéo chuột qua các ngày muốn đăng, bấm **Lên chiến lược**.
2. Đặt tên đợt và chọn màu. Mỗi sản phẩm một màu để dễ nhìn trên lịch.
3. Gõ điều muốn nhắn AI, hoặc bấm **Chọn file** để đưa file Word, PDF hay văn bản.
4. Chọn giờ đăng chung, hoặc **Theo chiến lược** để lấy giờ trong file.

![Bôi cụm ngày rồi bấm Lên chiến lược](anh/keo.jpg)

![File chiến lược được đọc thẳng vào ô](anh/cl2.jpg)

**Chiến lược nên ghi rõ:** sản phẩm, khách hàng, thông điệp, giọng văn, điều không được nói. Giá và khuyến mãi phải ghi ra, AI được dặn không tự bịa.

## 4. Chọn gu ảnh

Mỗi sản phẩm có một bộ riêng gồm style ảnh, ảnh sản phẩm, giọng văn và logo. Bấm tên bộ là đổi cả bộ.

- **Muốn gu mới:** bấm **Style mới** rồi miêu tả bằng lời, ví dụ "tối giản, nền sáng, nhiều khoảng trống". Hoặc bấm **Viết thêm mẫu** để Agent viết và đặt tên.
- **Giữ đúng bao bì:** ghim tối đa 3 ảnh sản phẩm thật.
- **Đỡ tốn token:** bấm **Vẽ thử 1 ảnh**, ưng rồi mới chạy cả đợt. Token là lượng chữ và ảnh AI xử lý, dùng nhiều thì nhanh hết hạn mức.

![Các style trong bộ DTNEST](anh/bo.jpg)

## 5. Dặn ngày lễ và lên bài

1. Bấm **Dặn riêng cho vài ngày**.
2. Gõ lời nhắn ở ngày lễ, ví dụ "Hôm nay hãy chúc mừng, đừng bán hàng nhé". Ngày để trống sẽ theo chiến lược chung.
3. Kiểm tra số bài và giờ, rồi bấm nút **Lên … bài**.

![Lời dặn riêng cho ngày 1/1](anh/le.jpg)

Bài hiện dần trên lịch. Trong lần thử, 10 bài dùng ảnh có sẵn mất khoảng 4 phút. Vẽ ảnh mới mất thêm một đến hai phút mỗi ảnh.

## 6. Duyệt bài

1. Bấm **Xem từng bài** hoặc ngày có viền cam.
2. Cuộn chuột để đọc. Kiểm tra chữ, sản phẩm, bao bì, logo.
3. Chưa ưng thì bấm vào chữ để sửa, hoặc mở **Chỉnh bài** để vẽ lại ảnh.
4. Bấm **Duyệt bài này**.

![Đọc, sửa và duyệt tại một chỗ](anh/duyet.jpg)

| Trạng thái | Nghĩa là | Bạn làm gì |
| --- | --- | --- |
| Nháp | Chưa duyệt, không tự đăng | Đọc rồi bấm Duyệt |
| Đã duyệt | Chờ tới giờ để tự đăng | Đổi ý thì bấm Về Nháp |
| Đã đăng | Đã xong, có link bài | Link có chữ dry-run là bài chạy thử |
| Lỗi | Chưa đăng được, có ghi lý do | Sửa theo lý do rồi duyệt lại |

### Đổi ngày giờ đăng

Mở ngày trên lịch, bấm **Đổi lịch** ở bài cần dời, chọn ngày giờ mới rồi bấm **Lưu lịch mới**. Ngày mới đã có bài của cùng đợt thì ứng dụng hỏi đổi chỗ hai bài. Bài đã duyệt vẫn giữ trạng thái duyệt.

![Đổi ngày và giờ đăng ngay trên bài](anh/doilich.jpg)

## 7. Theo dõi sau khi đăng

- **Bài đăng:** xem mọi bài. Bấm **Xuất CSV** để tải bảng tính. Trong Google Sheet, chọn **Tệp**, **Nhập** rồi tải file lên. Ứng dụng chưa tự đẩy lên Sheet.
- **Lịch đăng:** mở một ngày, bấm **Chọn từ kho** hoặc **Tải từ máy** ngay trên ảnh để thay ảnh hay gắn video MP4, MOV (ví dụ TVC). Bài đã duyệt mà đổi tệp thì về **Chờ duyệt**.
- **Kho ảnh:** xếp theo ngày như album, giữ logo, ảnh gốc, video và mọi ảnh AI đã vẽ. Ảnh AI tự chấm chưa ổn có nhãn **Chưa đạt**. Gắn thẻ rõ như "dtnest, hộp" vì AI chọn ảnh theo thẻ.
- **Số liệu Meta:** bấm **Cập nhật từ Meta** để lấy lượt xem, cảm xúc, bình luận.
- **Nhật ký Agent:** xem AI đã làm gì và tốn bao nhiêu token. Phần vẽ hình của Codex có thể chưa nằm trong số.

![Số liệu của Trang thử nghiệm, đọc tối 29/12](anh/solieu.jpg)

## 8. Quy tắc chung của nhóm

- Giữ chế độ chạy thử khi tập. Chỉ bật đăng thật khi cả nhóm đã thống nhất.
- Người duyệt phải đọc hết chữ và nhìn kỹ ảnh. AI vẫn có thể sai bao bì hoặc logo.
- Không gửi file `.env` hay khóa của Trang vào nhóm chat, kể cả ảnh chụp.
- Chỉ một máy bật đăng thật. Hai máy cùng đăng có thể làm trùng bài.

## 9. Gặp lỗi thì làm gì

| Bạn thấy | Cách xử lý |
| --- | --- |
| Không mở được trang | Cửa sổ lệnh đã đóng. Chạy lại lệnh ở mục 1. |
| Cổng đang có chương trình khác dùng | Ghi `APP_PORT=8788` trong file `.env`, mở lại và vào cổng 8788. |
| Đã duyệt mà chưa đăng | Kiểm tra ứng dụng còn mở và đã tới giờ chưa. |
| AI trả lời quá chậm | Bấm **Viết lại**. Vẫn chậm thì tăng `AI_WRITER_TIMEOUT` trong `.env`. |
| Chưa mở được kho ảnh | Tải lại trang. Phần đã viết vẫn được giữ. |
| Ảnh sai bao bì | Vẽ lại, hoặc chọn ảnh thật trong kho. |
| Lần đăng trước bị ngắt giữa chừng | Mở Fanpage xem trước. Đã có bài thì không duyệt lại, để khỏi đăng trùng. |

Vẫn chưa được thì chụp màn hình chỗ báo lỗi và gửi vào nhóm.

## 10. Giới hạn hiện tại

- Máy tắt hoặc ứng dụng đóng thì bài không tự đăng.
- Đã đăng thật 2 bài ngày 29/12 lên Trang thử nghiệm, có 43 lượt xem. Chưa chạy trọn 30 ngày.
- Chưa có tài khoản riêng cho người viết và người duyệt.

## 11. Tài liệu đi kèm

- [Lên lịch theo từng giai đoạn](huong-dan-len-lich-theo-giai-doan.md): chia chiến dịch thành chặng, làm từng bước.
- [Dựng lại trên máy mới](huong-dan-dung-lai.md): cài đặt và đưa dữ liệu cũ vào.
- [Đặc tả hệ thống](dac-ta-he-thong.md): ứng dụng hoạt động thế nào, quy tắc, dữ liệu.
- [Phân công](chia-viec.md): năm phần của hệ thống.
- [Chạy liên tục trên Linux](chay-lien-tuc.md).

### Tự thử trong 10 phút

- [ ] Mở được ứng dụng, thấy dải "CHẠY THỬ"
- [ ] Tải một ảnh vào kho và gắn thẻ
- [ ] Viết một bài, sửa một câu
- [ ] Lên lịch bài đó, thấy bài trên lịch
- [ ] Đưa bài về Nháp rồi duyệt lại
- [ ] Xuất CSV và mở bằng Google Sheet
