"""Lớp Chuẩn bị: đề bài và bản nháp AI (`content_drafts`)."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from harness.config import VALID_DRAFT_STATUSES, normalize_schedule, now_text

LOI_AI = "[Lỗi AI] "
COT_DUOC_SUA = {
    "brief_title", "brief_input", "prompt_template_id", "writer_provider", "generated_caption",
    "generated_hashtags", "generated_cta", "review_note", "reviewer", "status",
    "notion_synced_at", "notion_snapshot", "asset_ids_json",
}


class DraftsMixin:
    def create_draft(
        self,
        brief_title: str,
        *,
        brief_input: str = "",
        asset_ids: list[int] | None = None,
        prompt_template_id: int | None = None,
        writer_provider: str | None = None,
        generated_caption: str = "",
        generated_hashtags: str = "",
        generated_cta: str = "",
        status: str = "Ý tưởng",
        notion_page_id: str = "",
        notion_synced_at: str = "",
        notion_snapshot: str = "",
    ) -> dict[str, Any]:
        if status not in VALID_DRAFT_STATUSES:
            raise ValueError(f"Trạng thái nháp không hợp lệ. Chỉ nhận: {', '.join(VALID_DRAFT_STATUSES)}")
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO content_drafts (
                    brief_title, brief_input, asset_ids_json, prompt_template_id, writer_provider,
                    generated_caption, generated_hashtags, generated_cta, status,
                    notion_page_id, notion_synced_at, notion_snapshot, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    brief_title.strip(),
                    brief_input.strip(),
                    json.dumps(asset_ids or []),
                    prompt_template_id,
                    writer_provider,
                    generated_caption.strip(),
                    generated_hashtags.strip(),
                    generated_cta.strip(),
                    status,
                    notion_page_id,
                    notion_synced_at,
                    notion_snapshot,
                    now,
                    now,
                ),
            )
            conn.commit()
            return dict(conn.execute("SELECT * FROM content_drafts WHERE id = ?", (cur.lastrowid,)).fetchone())

    def list_drafts(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM content_drafts ORDER BY id ASC").fetchall()]

    def get_draft(self, draft_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM content_drafts WHERE id = ?", (draft_id,)).fetchone()
            return dict(row) if row else None

    def get_draft_by_notion_id(self, page_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM content_drafts WHERE notion_page_id = ?", (page_id,)).fetchone()
            return dict(row) if row else None

    def update_draft(self, draft_id: int, updates: dict[str, Any]) -> dict[str, Any] | None:
        fields = {k: v.strip() if isinstance(v, str) else v for k, v in updates.items() if k in COT_DUOC_SUA}
        if fields.get("status", "Ý tưởng") not in VALID_DRAFT_STATUSES:
            raise ValueError(f"Trạng thái nháp không hợp lệ. Chỉ nhận: {', '.join(VALID_DRAFT_STATUSES)}")
        if fields:
            fields["updated_at"] = now_text()
            set_clause = ", ".join(f"{k} = ?" for k in fields)
            with self._lock, self._connect() as conn:
                conn.execute(f"UPDATE content_drafts SET {set_clause} WHERE id = ?", [*fields.values(), draft_id])
        return self.get_draft(draft_id)

    def delete_draft(self, draft_id: int) -> bool:
        with self._lock, self._connect() as conn:
            return conn.execute("DELETE FROM content_drafts WHERE id = ?", (draft_id,)).rowcount > 0

    def claim_draft(self, draft_id: int) -> bool:
        """Đổi Ý tưởng sang AI đang viết. Chỉ một lượt giành được."""
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "UPDATE content_drafts SET status = 'AI đang viết', updated_at = ? WHERE id = ? AND status = 'Ý tưởng'",
                (now_text(), draft_id),
            )
            return cur.rowcount == 1

    def approve_draft(self, draft_id: int, *, scheduled_at: str, reviewer: str, image_ref: str | None = None) -> dict[str, Any]:
        """Người duyệt chuyển bản nháp thành bài Đã duyệt. Làm trọn trong một giao dịch."""
        reviewer = reviewer.strip()
        if not reviewer:
            raise ValueError("Cần ghi tên người duyệt.")
        if not scheduled_at.strip():
            raise ValueError("Cần chọn ngày giờ đăng.")
        sched, now = normalize_schedule(scheduled_at), now_text()
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                """
                UPDATE content_drafts SET status = 'Sẵn sàng', reviewer = ?, updated_at = ?
                WHERE id = ? AND status = 'Chờ duyệt' AND TRIM(generated_caption) != ''
                """,
                (reviewer, now, draft_id),
            )
            if cur.rowcount != 1:
                raise ValueError("Chỉ duyệt được bản nháp đang Chờ duyệt và có caption.")
            d = conn.execute("SELECT * FROM content_drafts WHERE id = ?", (draft_id,)).fetchone()
            content = "\n\n".join(
                x for x in (d["generated_caption"], d["generated_cta"], d["generated_hashtags"]) if x.strip()
            )
            if image_ref is None:
                asset_ids = json.loads(d["asset_ids_json"])
                if asset_ids:
                    asset = conn.execute("SELECT local_path FROM assets WHERE id = ?", (asset_ids[0],)).fetchone()
                    image_ref = asset["local_path"] if asset else ""
            cur = conn.execute(
                """
                INSERT INTO posts (scheduled_at, content, image_ref, status, title, draft_id, approved_by, created_at, updated_at)
                VALUES (?, ?, ?, 'Đã duyệt', ?, ?, ?, ?, ?)
                """,
                (sched, content, (image_ref or "").strip(), d["brief_title"], draft_id, reviewer, now, now),
            )
            return dict(conn.execute("SELECT * FROM posts WHERE id = ?", (cur.lastrowid,)).fetchone())
