# Nghiên cứu: luồng AI viết bài dùng Claude Code (bản nháp, chưa chạy thật)

- **Trạng thái:** nghiên cứu, chưa nối vào code, chưa gọi Claude Code thật.
- **Chốt của anh Kiệt (21/12):** AI viết dùng Claude Code (chưa phải DeepSeek).
- **Nguyên tắc giữ nguyên:** `DRY_RUN=true` mặc định; AI chỉ tạo nháp, không tự duyệt, không đăng.

## 1. Luồng tổng

```mermaid
flowchart LR
    A["Đề bài\n(form web / Notion sau này)"] --> B["ai_writer\n(adapter Claude Code)"]
    B --> C["content_drafts\nstatus = Chờ duyệt"]
    C --> D{"Anh duyệt?"}
    D -- "Chưa" --> E["Giữ nháp, ghi review_note"]
    D -- "Duyệt" --> F["posts\nstatus = Đã duyệt"]
    F --> G["Harness: gate → publish (DRY_RUN) → writeback"]
```

## 2. Các bước trong adapter

1. Lấy đề bài và mẫu lời nhắc đang bật (`prompt_templates`, `is_active = 1`).
2. Gọi Claude Code ở chế độ không tương tác (dự kiến `claude -p`), truyền prompt đã ghép.
3. Tách kết quả thành caption, hashtag, CTA, rồi ghi vào `content_drafts`.
4. Gắn `writer_provider = 'claude_code'` và `status = 'Chờ duyệt'`.
5. Không bao giờ đặt `Đã duyệt`: việc đó chỉ do người duyệt.

## 3. Cần kiểm chứng trước khi viết code

- **Cách gọi:** `claude -p` có đúng trên máy này không, và đầu ra có ổn định để tách theo mẫu không.
- **Tài khoản và hạn mức:** Claude Code dùng tài khoản nào, có giới hạn tốc độ không.
- **Chi phí:** mỗi bản nháp tốn bao nhiêu, anh đã chốt ngân sách chưa.
- **Lỗi:** nếu Claude Code lỗi hoặc hết hạn mức thì bản nháp ghi `status` lỗi, không đăng.

## 4. Chưa rõ

- Anh có muốn Claude Code chạy trên máy này hay trên máy khác.
- Bước đối chiếu chất lượng (ai kiểm bản nháp đầu tiên).
