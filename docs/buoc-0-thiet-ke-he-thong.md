> **Tài liệu lịch sử:** Đây là thiết kế ban đầu, có các ý tưởng như canvas nối dây và Notion chưa phản ánh ứng dụng hiện nay. Xem [đặc tả hệ thống hiện tại](dac-ta-he-thong.md).

# Bước 0 — Thiết kế hệ thống Harness Đăng bài Tự động (Upbase)

> Bản thiết kế ban đầu, giữ lại để tham khảo. Hệ thống hiện tại xem ở [README](../README.md).

- **Trạng thái:** Thiết kế thuần (chưa chạy thật, chưa sửa `data/posts.db`, chưa tạo gì trên Notion, chưa đăng bài)
- **Nguyên tắc an toàn:** Mặc định `DRY_RUN=true`; không gửi ra ngoài/Zalo tự động; không khóa cứng model viết bài khi chưa chốt; không lưu token trong code hay chat.

---

## 1. Kiến trúc tổng thể (SQLite trước → Đồng bộ Notion sau)

```mermaid
flowchart LR
    UI["Canvas Node-Graph UI\n(Kéo thả, nối dây, thêm/sửa/xóa bước)"] -->|CRUD graph_json & Chạy thử| API["Local Python Server\n(upbase-dang-bai)"]
    API --> Runner["Harness Step Runner\n(Mặc định DRY_RUN=true)"]
    Runner <--> SQLite[("SQLite Local\n3 lớp DB: Lưu trữ / Chuẩn bị / Đăng bài")]
    SQLite <-. "Đồng bộ 2 chiều\n(Bật khi có Token ở B1)" .-> Notion[("Notion Workspace\n(Lớp xem & duyệt cho team)")]
    Runner --> Writer["AI Writer Adapter\n(DeepSeek / Claude Code / chưa chốt)"]
    Runner --> Meta["Meta Client\n(meta_client.py)"]
```

---

## 2. Thiết kế 3 lớp Database trên SQLite (tương thích ngược `data/posts.db`)

Giữ nguyên toàn bộ dữ liệu cũ trong bảng `posts`; chỉ bổ sung bảng mới bằng `CREATE TABLE IF NOT EXISTS` và thêm cột mới an toàn khi sang Bước 1.

### 2.1. Lớp Lưu trữ (Assets, Prompt mẫu, Lịch sử chạy)
- **`assets`**: `id`, `name`, `asset_type` (`image | video | doc | product_info`), `local_path`, `external_url`, `product_tag`, `notes`, `created_at`
- **`prompt_templates`**: `id`, `name`, `purpose`, `system_prompt`, `user_template`, `version`, `is_active`, `created_at`, `updated_at`
- **`workflow_runs`**: `id`, `workflow_id`, `trigger_type` (`manual | schedule`), `dry_run` (`1 | 0`), `status` (`running | success | failed`), `started_at`, `finished_at`, `summary_json`
- **`step_logs`**: `id`, `run_id`, `node_id`, `node_type`, `status` (`ok | skipped | error`), `input_json`, `output_json`, `error_message`, `duration_ms`, `created_at`

### 2.2. Lớp Chuẩn bị (Đề bài & Bản nháp AI viết)
- **`content_drafts`**:
  - `id`, `brief_title`, `brief_input`, `asset_ids_json`, `prompt_template_id`
  - `writer_provider` (`NULL` cho đến khi chốt: `deepseek | claude_code | custom`)
  - `generated_caption`, `generated_hashtags`, `generated_cta`
  - `review_note`, `reviewer`
  - `status` (`Ý tưởng | AI đang viết | Chờ duyệt | Sẵn sàng`)
  - `notion_page_id`, `notion_synced_at`, `created_at`, `updated_at`

### 2.3. Lớp Đăng bài (Mở rộng bảng `posts` hiện có)
- **Giữ nguyên 9 cột cũ:** `id`, `scheduled_at`, `content`, `image_ref`, `status` (`Nháp | Đã duyệt | Đã đăng | Lỗi`), `post_url`, `error_note`, `created_at`, `updated_at`.
- **Bổ sung cột mở rộng (nullable / có default):**
  - `title TEXT DEFAULT ''`
  - `channel TEXT DEFAULT 'facebook_page'`
  - `draft_id INTEGER` (tham chiếu `content_drafts.id`)
  - `approved_by TEXT DEFAULT ''`
  - `idempotency_key TEXT DEFAULT ''` (chống đăng trùng khi quét lại)
  - `notion_page_id TEXT DEFAULT ''`
  - `notion_synced_at TEXT DEFAULT ''`

---

## 3. Đặc tả Giao diện Canvas Node-Graph (sơ đồ dây nối tự do)

Lưu cấu hình trong bảng **`workflows`** (`id`, `name`, `description`, `is_active`, `graph_json`, `created_at`, `updated_at`).

### Cấu trúc `graph_json`
```json
{
  "version": 1,
  "viewport": { "x": 0, "y": 0, "zoom": 1 },
  "nodes": [
    {
      "id": "node_1",
      "type": "trigger_schedule",
      "label": "Quét lịch mỗi 5 phút",
      "enabled": true,
      "position": { "x": 80, "y": 180 },
      "config": { "interval_seconds": 300 }
    },
    {
      "id": "node_2",
      "type": "source_db",
      "label": "Đọc bài chờ đăng",
      "enabled": true,
      "position": { "x": 340, "y": 180 },
      "config": { "table": "posts", "only_due": true }
    },
    {
      "id": "node_3",
      "type": "gate_approval",
      "label": "Chặn bài chưa duyệt",
      "enabled": true,
      "position": { "x": 600, "y": 180 },
      "config": { "required_status": "Đã duyệt" }
    },
    {
      "id": "node_4",
      "type": "action_publish",
      "label": "Đăng Fanpage (DRY_RUN)",
      "enabled": true,
      "position": { "x": 860, "y": 120 },
      "config": { "force_dry_run": true }
    },
    {
      "id": "node_5",
      "type": "action_writeback",
      "label": "Ghi kết quả & lỗi",
      "enabled": true,
      "position": { "x": 1120, "y": 180 },
      "config": { "sync_notion": false }
    }
  ],
  "edges": [
    { "id": "e1", "source": "node_1", "sourcePort": "out", "target": "node_2", "targetPort": "in", "condition": "always" },
    { "id": "e2", "source": "node_2", "sourcePort": "out", "target": "node_3", "targetPort": "in", "condition": "always" },
    { "id": "e3", "source": "node_3", "sourcePort": "pass", "target": "node_4", "targetPort": "in", "condition": "approved" },
    { "id": "e4", "source": "node_4", "sourcePort": "out", "target": "node_5", "targetPort": "in", "condition": "always" }
  ]
}
```

### Bộ 7 loại node lõi hỗ trợ kéo thả, thêm, sửa, xóa, nối dây tự do
1. `trigger_schedule` — Hẹn giờ / kích tay.
2. `source_db` — Đọc dữ liệu từ DB Lưu trữ / Chuẩn bị / Đăng bài.
3. `ai_writer` — AI viết bài (plugin provider trừu tượng, chưa chọn cứng DeepSeek hay Claude Code).
4. `gate_approval` — Cổng kiểm tra trạng thái `Đã duyệt` (nhánh `pass` / `skip`).
5. `action_publish` — Đăng bài qua `meta_client.py` (kiểm tra `idempotency_key` + `DRY_RUN`).
6. `action_writeback` — Cập nhật `Đã đăng` + link hoặc `Lỗi` + lý do vào SQLite (và đẩy sang Notion khi bật sync).
7. `action_notify_log` — Tạo bản tóm tắt để người dùng chép gửi nhóm qua Zalo (không tự gửi ra ngoài).

---

## 4. Thiết kế Adapter đồng bộ Notion (chưa kết nối ở Bước 0)

- Tách riêng module `notion_sync.py` ở Bước 1 với 3 hàm:
  - `pull_publish_queue()`: kéo các dòng thay đổi từ DB Đăng bài trên Notion về SQLite (ưu tiên trạng thái duyệt từ Notion).
  - `push_publish_result(post_id)`: đẩy `Đã đăng` + `post_url` hoặc `Lỗi` + `error_note` lên lại Notion.
  - `sync_drafts()`: đồng bộ hai chiều bảng `content_drafts` để team xem/góp ý trên Notion.
- Biến môi trường dự kiến (chỉ thêm vào `.env.example`, token thật nạp qua kênh an toàn ở Bước 1):
  - `NOTION_SYNC_ENABLED=false`
  - `NOTION_TOKEN=`
  - `NOTION_DB_STORAGE_ID=`
  - `NOTION_DB_DRAFTS_ID=`
  - `NOTION_DB_PUBLISH_ID=`
  - `AI_WRITER_PROVIDER=` *(để trống đến khi chốt)*

---

## 5. Điều kiện hoàn tất Bước 0 & Việc tiếp theo (Bước 1)

- **Đã xong Bước 0:** Có đầy đủ thiết kế 3 lớp DB SQLite tương thích ngược `upbase-dang-bai`, đặc tả JSON cho Canvas Node-Graph, và giao diện Adapter đồng bộ Notion + AI Writer mở.
- **Sẵn sàng vào Bước 1 (sau khi duyệt):** Viết migration tạo các bảng SQLite mới trong `upbase-dang-bai` (giữ nguyên `posts` cũ) và bộ test đọc/ghi 3 bài mẫu `DRY_RUN=true`.
