# Hướng dẫn sử dụng Upbase Đăng Bài

Dành cho Nhóm 4. Ứng dụng mở ở **Lịch đăng**. Muốn tập dùng, kiểm tra dải thông báo là **chạy thử** trước khi duyệt. Khi bật đăng thật, bài đã duyệt có thể tự lên Trang đến giờ.

## 1. Mở ứng dụng

Nhờ người phụ trách cài Python 3.11 trở lên. Trong thư mục ứng dụng, mở cửa sổ lệnh và chạy `python3 app.py` trên Linux hoặc Mac, `python app.py` trên Windows. Mở http://127.0.0.1:8787. Giữ máy và cửa sổ ứng dụng đang chạy. Đóng cửa sổ thì ứng dụng dừng; bài đã lưu vẫn còn.

Muốn tập mà không gọi AI thật, người cài đặt chọn `AI_WRITER_PROVIDER=gia_lap`. Cấu hình thường nằm trong `.env`; không gửi tệp này cho nhóm vì có thể chứa khóa. Nhờ Kiệt hoặc người phụ trách kiểm tra nếu không thấy chế độ chạy thử.

## 2. Chuẩn bị kho ảnh

Vào **Kho ảnh**, tải ảnh hoặc video và ghi tên, thẻ dễ hiểu theo sản phẩm. Ảnh tối đa 10 MB; video MP4 hoặc MOV tối đa 100 MB. Kiểm tra ảnh đúng sản phẩm trước khi dùng. Để AI chọn đúng hơn, đặt tên và thẻ rõ ràng.

## 3. Viết một bài

1. Vào **Viết bài**, nhập chủ đề và thông tin có thật, sau đó nhờ AI viết; hoặc chọn tự viết.
2. Đọc và sửa nội dung. Có thể yêu cầu AI sửa bằng lời dặn.
3. Chọn ảnh từ kho, đổi hoặc bỏ ảnh nếu cần. AI chọn theo tên và thẻ nên có thể chọn sai.
4. Đọc lại chữ, ảnh, thời gian và Trang. Chọn **Lên lịch** và xác nhận: thao tác này duyệt bài để chờ đăng. Có thể chọn đăng ngay và làm theo xác nhận trên màn hình.

## 4. Lập kế hoạch nhiều ngày

1. Về **Lịch đăng**, kéo chọn cụm ngày và chọn lên chiến lược. Đặt tên và màu cho đợt.
2. Nhập chiến lược hoặc tải tệp `.md`, `.docx`, `.doc`, `.pdf`. Nhờ người phụ trách hỗ trợ nếu máy không đọc được tệp; `.doc` cần LibreOffice.
3. Chọn bộ style phù hợp sản phẩm. Có thể mô tả gu mong muốn, chọn ảnh sản phẩm và logo PNG, rồi vẽ thử một ảnh trước.
4. Dặn riêng ngày lễ hoặc ngày cần nội dung đặc biệt. Bắt đầu dựng bài và chờ ứng dụng xử lý.
5. Mở từng ngày, đọc chữ, xem ảnh và cảnh báo; sửa hoặc yêu cầu làm lại khi cần. Chỉ duyệt cả đợt sau khi đã kiểm tra.

Việc soát tự động giúp phát hiện một số vấn đề, không thay người duyệt. Nếu không soát được ảnh hoặc không đóng được logo, ứng dụng có thể giữ ảnh kèm cảnh báo.

## 5. Theo dõi và xử lý

- **Bài đăng:** danh sách có phân trang. Xem trạng thái, sửa, duyệt, đổi giờ hoặc xuất CSV. CSV mở được bằng phần mềm bảng tính; ứng dụng chưa tự gửi sang Google Sheet.
- **Nháp:** chưa được duyệt. **Đã duyệt:** chờ giờ. **Đã đăng:** xử lý thành công; đường dẫn `dry-run` chỉ là kết quả giả. **Lỗi:** xem lý do rồi sửa và duyệt lại.
- **Lịch đăng:** xem bài và đợt theo ngày. Bài lẻ quá giờ có thể đăng bù khi mở lại. Bài thuộc kế hoạch đã lỡ sang ngày khác cần chọn giờ mới và duyệt lại.
- **Số liệu:** cập nhật số Meta khi đã nối đúng Trang và đủ quyền. Số chưa có không phải lúc nào cũng là 0.
- **Nhật ký Agent:** xem báo cáo, ghi nhận và lượt AI. Token là đơn vị đo lượng xử lý; có lượt không trả số, và số Codex có thể thiếu phần vẽ ảnh.

Nếu báo lần đăng trước bị ngắt hoặc kết quả không rõ, **mở Trang Facebook kiểm tra trước**. Chỉ đưa về nháp và duyệt lại khi xác nhận bài chưa xuất hiện. Nếu máy tắt hoặc ngủ, ứng dụng không thể đăng; bật lại và kiểm tra trạng thái. Gặp lỗi chưa rõ, gửi ảnh màn hình lỗi cho nhóm, không gửi khóa hay `.env`.

Xem [đặc tả](dac-ta-he-thong.md) để biết giới hạn và kết quả đã kiểm tra.
