# Đặc tả hệ thống Upbase Đăng Bài

Bản mô tả theo mã nguồn nhánh tài liệu ngày 30/12/2026. Dành cho Nhóm 4, thực tập AI Marketing tại Upbase. Tài liệu phân biệt tính năng có trong mã với kết quả đã thử thực tế.

## 1. Mục tiêu và phạm vi

Ứng dụng giúp nhóm viết, duyệt, hẹn giờ và đăng bài lên Trang Facebook; chuẩn bị một đợt nhiều ngày; quản lý ảnh, xem số liệu và nhật ký AI. Ứng dụng chạy trên máy cá nhân bằng Python và SQLite, giao diện mở trong trình duyệt. Dữ liệu nằm trên máy đó. Mã chính: `app.py`, `harness/runtime.py`, `harness/web/may_chu.py`, `db_migrations.py`.

AI hỗ trợ lên ý, viết, chọn hoặc tạo ảnh và soát theo quy tắc. Người cung cấp thông tin đúng, kiểm tra chữ và ảnh, duyệt và chịu trách nhiệm trước khi đăng. Không có tài khoản hay phân quyền riêng cho từng vai trò. Đồng bộ Notion có mã riêng nhưng chưa nối vào giao diện. Xuất CSV được, chưa tự đẩy lên Google Sheet. Xem `harness/notion/`, `harness/web/api_bai_dang.py`.

## 2. Luồng chính

```mermaid
flowchart TD
 A[Nhập chủ đề hoặc chọn cụm ngày trên lịch] --> B[Chuẩn bị chiến lược, ảnh và phong cách]
 B --> C[AI viết, chọn hoặc tạo ảnh]
 C --> D[Máy soát và báo điểm cần xem lại]
 D --> E[Người kiểm tra, sửa và duyệt]
 E --> F[Đến giờ, bộ hẹn giờ kiểm tra]
 F --> G[Chạy thử hoặc gửi Facebook]
 G --> H[Xem kết quả, số liệu và nhật ký]
```

Với bài lẻ, dùng Viết bài hoặc tự viết rồi hẹn giờ. Với đợt nhiều ngày, chọn ngày trên lịch, đặt tên và màu, đưa chiến lược, chọn bộ style, dặn riêng ngày đặc biệt, dựng bài rồi duyệt. Có thể thử vẽ một ảnh trước. Người duyệt đọc từng bài và cảnh báo trước khi duyệt cả đợt. Mã: `static/js/lich-chon.js`, `static/js/ke-hoach.js`, `harness/ke_hoach/dung.py`.

## 3. Các trang

| Đường dẫn | Công dụng |
| --- | --- |
| `/` | Lịch tháng, chọn cụm ngày, xem kế hoạch và bài. |
| `/viet` | Viết bằng AI hoặc tự viết, sửa, chọn ảnh, hẹn giờ hay đăng ngay. |
| `/bai-dang` | Danh sách bài có phân trang, lọc, sửa, duyệt, đổi giờ, xuất CSV. |
| `/kho-anh` | Xem ảnh, video theo ngày, lọc theo loại, tải lên, gắn tên và thẻ, quản lý tệp. |
| `/so-lieu` | Cập nhật và xem số liệu bài đã đăng từ Meta khi có quyền. |
| `/nhat-ky-agent` | Báo cáo 7, 30 hoặc 90 ngày, ghi nhận, xem lượt AI và token khi công cụ trả số. |
| `/ke-hoach` | Thiết lập và theo dõi đợt nhiều ngày, style, dặn dò, dựng và duyệt. |

Mã: `harness/web/may_chu.py`, `static/`, `harness/web/api_theo_doi.py`.

## 4. Trạng thái và chuyển trạng thái

| Trạng thái bài đăng | Ý nghĩa và chuyển tiếp |
| --- | --- |
| Nháp | Chưa được đăng. Người xem xét rồi duyệt hoặc đặt lịch. |
| Đã duyệt | Chờ giờ. Có thể về Nháp; sửa nội dung hoặc ảnh làm bài cần duyệt lại. Bài đang được xử lý có thể bị khóa sửa. |
| Đã đăng | Đã xử lý thành công. Đường dẫn `dry-run` là kết quả giả; bài đăng thật không được đưa về nháp theo cách thông thường. |
| Lỗi | Xem lý do, sửa và duyệt lại nếu được phép. |

Trường hợp kết quả gửi Meta không rõ, bài có thể vẫn Đã duyệt nhưng bị giữ khóa. Kiểm tra Trang trước khi thao tác lại. Bản nháp AI có trạng thái riêng: Ý tưởng, AI đang viết, Chờ duyệt, Sẵn sàng; không đồng nhất với trạng thái đăng. Mã: `harness/config.py`, `harness/store/posts.py`, `harness/web/api_bai_dang.py`, `harness/dang_bai/dich_vu.py`.

## 5. Quy tắc vận hành

| Quy tắc | Cách thực hiện và mã liên quan |
| --- | --- |
| Chưa duyệt không đăng | Khi đăng, đọc lại bài: phải Đã duyệt, tới giờ, chưa có đường dẫn và chưa bị giữ khóa. `harness/dang_bai/dich_vu.py`. |
| Chống đăng trùng | Giữ khóa trước khi gửi, kiểm tra thay đổi đồng thời; kết quả không rõ giữ khóa để người đối chiếu Trang. Không bảo đảm tuyệt đối trước mọi lỗi bên ngoài. `harness/dang_bai/dich_vu.py`, `harness/store/posts.py`. |
| Đăng bù | Bộ hẹn giờ kiểm tra lúc mở và mỗi 20 giây. Bài lẻ quá giờ có thể đăng bù khi mở lại; bài kế hoạch lỡ sang ngày khác chuyển Lỗi, cần chọn giờ mới và duyệt lại. `harness/hen_gio.py`, `harness/store/ke_hoach.py`, `harness/runtime.py`. |
| Chạy thử | Mặc định `DRY_RUN=true`: không gửi Facebook, kết quả là giả. Chỉ `false` bật đăng thật. Nội dung còn `[GIẢ LẬP]` bị chặn khi đăng thật. `harness/runtime.py`, `harness/dang_bai/dich_vu.py`. |
| Soát chữ | Trong quy trình kế hoạch, dò lời hứa sức khỏe, chỗ trống, một số số liệu không có trong nguồn, câu đổi quà lấy tương tác, từ so sánh nhất và bài gần trùng. Mỗi bài được viết tối đa ba lượt; vẫn còn lỗi thì giữ cảnh báo để người đọc. Soát không chứng minh mọi thông tin đúng. `harness/ke_hoach/kiem_tra.py`, `harness/ke_hoach/dung.py`. |
| Soát ảnh | Ảnh tạo được soát với ảnh gốc, vẽ tối đa hai lượt. Nếu không đạt và có ảnh gốc thì dùng ảnh gốc, kèm cảnh báo. Nếu bước soát lỗi, có thể giữ ảnh và nhắc người xem lại. `harness/ke_hoach/dung.py`. |
| Logo | Nếu chọn logo PNG, ứng dụng đóng logo sau khi ảnh đạt; lỗi đóng logo chỉ cảnh báo. AI được dặn không tự vẽ logo ngoài bao bì. `harness/ke_hoach/dung.py`, `harness/ke_hoach/dong_logo.py`, `harness/ke_hoach/loi_nhac.py`. |

## 6. Dữ liệu

| Bảng SQLite | Nội dung |
| --- | --- |
| `posts` | Bài đăng, giờ, trạng thái, đường dẫn và khóa chống trùng. |
| `assets` | Thông tin ảnh và video trong kho. |
| `content_drafts`, `prompt_templates` | Bản nháp và mẫu lời nhắc. |
| `ke_hoach`, `ke_hoach_ngay`, `bo_style` | Đợt, nội dung từng ngày và bộ phong cách. |
| `post_metrics`, `agent_notes`, `luot_ai` | Số liệu, ghi nhận và lượt AI. |
| `workflows`, `workflow_runs`, `step_logs`, `schema_migrations` | Quy trình, lịch sử chạy, bước và phiên bản cấu trúc dữ liệu. |

Chi tiết cột và thay đổi cấu trúc: `db_migrations.py`, `harness/store/`. Tệp tải lên lưu riêng, không chỉ trong SQLite.

## 7. API nội bộ

API là các địa chỉ giao diện gọi tới máy chủ trên cùng máy; đây không phải dịch vụ công khai cho nhóm từ xa. Mặc định máy chủ nghe `127.0.0.1:8787`. Tham số và kết quả chính xác xem các tệp định tuyến bên dưới.

| Nhóm | Đường dẫn chính và việc làm | Mã |
| --- | --- | --- |
| Bài và kho | `/api/posts`, `/api/posts/{id}`, `/api/posts/{id}/ve-nhap`, `/api/assets`, `/api/uploads`, `/api/run-due`, `/api/export.csv`, `/api/config` | `harness/web/api_bai_dang.py` |
| Viết | `/api/viet`, `/api/viet/tu-viet`, `/api/viet/{id}/nhap`, `/viet`, `/sua`, `/len-lich`, `/dang`, `/api/facebook` | `harness/web/api_viet.py` |
| Kế hoạch | `/api/lich`, `/api/ke-hoach`, `/api/ke-hoach/doc-tep`, `/api/ke-hoach/{id}` cùng các thao tác dựng, dừng, tiếp tục, duyệt; `/api/ke-hoach/ngay/{id}` cùng sửa, duyệt, bỏ duyệt, viết hoặc vẽ lại. | `harness/web/api_ke_hoach.py` |
| Style và ảnh | `/api/style`, `/api/style/goi-y`, `/api/bo-style`, `/api/bo-style/{id}`, `/api/ve-anh`, `/api/ve-anh/{id}` | `harness/web/api_ke_hoach.py` |
| Theo dõi | `/api/insights`, `/api/insights/refresh`, `/api/agent-report/{7,30,90}`, `/api/agent-report/notes` | `harness/web/api_theo_doi.py` |

Những đuôi `/viet`, `/sua`, `/len-lich`, `/dang` trong hàng Viết được nối sau `/api/viet/{id}`. Phương thức GET, POST, PATCH, PUT, DELETE được khai báo trong từng tệp; không phải mọi địa chỉ nhận mọi phương thức. Máy chủ chặn yêu cầu thay đổi có Origin khác Host khi trình duyệt gửi Origin. `harness/web/may_chu.py`.

## 8. AI và công cụ ảnh

AI viết hỗ trợ `pi_od` mặc định, `claude`, `codex`, `ollama`, `gia_lap`. Mỗi lựa chọn thật cần công cụ hoặc máy chủ tương ứng và quyền sử dụng. Chọn ảnh bài lẻ dựa trên tên và thẻ trong kho; cần người xem lại. Bộ tạo ảnh hỗ trợ Codex và giả lập; ảnh tạo thật mới được thử bằng Codex. `harness/ai_viet/`, `harness/ke_hoach/ve_anh.py`.

Nhật ký token lấy số do công cụ trả, thiếu thì để trống, không tự ước lượng. Số Codex có thể chưa bao gồm phần vẽ hình. `harness/ai_viet/so_token.py`, `harness/ke_hoach/ve_anh.py`.

## 9. Cấu hình

Sao chép `.env.example` thành `.env` và nhờ người phụ trách cấu hình. Không gửi tệp này hay khóa vào nhóm. Đổi cấu hình thường cần mở lại ứng dụng; riêng tệp khóa Meta được đọc lại mỗi lần dùng.

| Nhóm | Tên cấu hình | Ý nghĩa |
| --- | --- | --- |
| Chế độ | `DRY_RUN` | Mặc định true; false cho phép gửi thật. |
| Máy | `APP_HOST`, `APP_PORT` | Địa chỉ và cổng; mặc định 127.0.0.1 và 8787. |
| Facebook | `META_PAGE_ID`, `META_PAGE_ACCESS_TOKEN`, `META_PAGE_ACCESS_TOKEN_FILE`, `META_PAGE_NAME`, `META_GRAPH_VERSION` | Trang, khóa hoặc đường dẫn tệp khóa, tên và phiên bản Graph. |
| AI viết | `AI_WRITER_PROVIDER`, `AI_WRITER_TIMEOUT`, `CLAUDE_MODEL`, `CLAUDE_BIN`, `CODEX_MODEL`, `CODEX_BIN` | Chọn AI, thời gian chờ, model hoặc đường dẫn lệnh. |
| Ollama | `OLLAMA_MODEL`, `OLLAMA_URL`, `OLLAMA_API_KEY` | Model, địa chỉ và khóa nếu dịch vụ yêu cầu. |
| Ảnh | `IMAGE_PROVIDER`, `CODEX_HOME` | Chọn bộ vẽ hoặc nơi Codex lưu cấu hình. |
| Notion | `NOTION_SYNC_ENABLED`, `NOTION_TOKEN`, `NOTION_DB_DRAFTS_ID`, `NOTION_DB_PUBLISH_ID` | Có mã nhưng chưa nối giao diện. |

Nguồn: `.env.example`, `harness/config.py`, `harness/runtime.py`, `harness/ai_viet/`, `harness/ke_hoach/ve_anh.py`. Không cần điền tất cả các mục.

## 10. Giới hạn và bằng chứng

- Máy tắt, ngủ hoặc ứng dụng dừng thì không đăng đúng giờ. Chưa chạy trọn 30 ngày liên tục.
- Ngày 29/12/2026 đã có hai bài đăng thật trên Trang thử nghiệm, ghi nhận 43 lượt xem theo thông tin nhóm cung cấp. Không suy rộng thành kết quả vận hành dài ngày.
- Ollama mới thử qua máy chủ giả; ảnh tạo thật mới thử bằng Codex. Video từng thử ở bản trước, chưa xác nhận lại bản này.
- Số liệu Meta phụ thuộc quyền, kết nối và dữ liệu Meta trả về. Chưa đọc được số thì để trống, không hiểu là bằng 0. Mỗi lượt làm mới tất cả xử lý tối đa 20 bài gần nhất. `harness/web/api_theo_doi.py`.
- Không có đồng bộ Google Sheet tự động. Không có quản lý người dùng hay phân quyền. Chưa nối Notion vào ứng dụng.
- Ảnh tối đa 10 MB; video MP4 hoặc MOV tối đa 100 MB. Đọc `.doc` cần LibreOffice. Các tệp chiến lược `.md`, `.docx`, `.doc`, `.pdf` có thể dùng tùy khả năng trích xuất. `harness/ke_hoach/doc_tep.py`, `meta_client.py`.
- Kiểm thử tự động ngày 30/12/2026: 158 bài, kết quả OK; xuất hiện cảnh báo tài nguyên SQLite và HTTP chưa đóng trong quá trình chạy. Cảnh báo này cần được nhóm kỹ thuật xem thêm.

## 11. Tiêu chí nghiệm thu

| Việc cần kiểm tra | Kết quả mong đợi | Tình trạng |
| --- | --- | --- |
| Viết, sửa và duyệt bài | Chưa duyệt không tự đăng; sửa xong duyệt lại. | Cần kiểm tra trên máy nhóm. |
| Lịch và kế hoạch | Chọn ngày, nhập chiến lược, đặt style, dặn riêng và tạo bài; kiểm tra cảnh báo trước khi duyệt. | Có mã và kiểm thử; chưa xác nhận toàn bộ trên dữ liệu nhóm. |
| Hẹn giờ và đăng bù | Chạy thử đến giờ; bài kế hoạch lỡ ngày không đăng dồn. | Có kiểm thử tự động; chưa thử liên tục 30 ngày. |
| Chống trùng | Hai lượt đồng thời hoặc kết quả không rõ không tự đăng lại. | Có kiểm thử tự động; cần đối chiếu thực tế khi xảy ra sự cố. |
| Ảnh và logo | Người xem nhận diện ảnh sản phẩm, cảnh báo và logo đã chọn. | Cần nhóm duyệt từng mẫu. |
| Facebook và số liệu | Bài thật lên đúng Trang, số liệu đối chiếu Meta. | Đã có hai bài thử ngày 29/12; cần tiếp tục đối chiếu. |
| CSV và nhật ký | Tải CSV, mở bằng bảng tính; xem lượt AI và nhận biết số thiếu. | Cần xác nhận trên máy nhóm. |
