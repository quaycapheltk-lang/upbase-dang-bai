"""Lớp Chuẩn bị: đề bài và bản nháp AI (`content_drafts`)."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from harness.config import VALID_DRAFT_STATUSES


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
    ) -> dict[str, Any]:
        if status not in VALID_DRAFT_STATUSES:
            raise ValueError(f"Trạng thái nháp không hợp lệ. Chỉ nhận: {', '.join(VALID_DRAFT_STATUSES)}")
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO content_drafts (
                    brief_title, brief_input, asset_ids_json, prompt_template_id, writer_provider,
                    generated_caption, generated_hashtags, generated_cta, status, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                    now,
                    now,
                ),
            )
            conn.commit()
            return dict(conn.execute("SELECT * FROM content_drafts WHERE id = ?", (cur.lastrowid,)).fetchone())

    def list_drafts(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM content_drafts ORDER BY id ASC").fetchall()]
