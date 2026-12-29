"""Lớp Đăng bài: bảng `posts`."""

from __future__ import annotations

import csv
import io
from datetime import datetime
from pathlib import Path
from typing import Any

from harness.config import VALID_STATUSES, normalize_schedule, now_text
from meta_client import LINK_CHAY_THU

KHOA_CHAY_THU = "chay-thu:"


class PostsMixin:
    def _seed_if_empty(self, sample_csv: Path) -> None:
        with self._lock, self._connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM posts").fetchone()[0]
            if count > 0:
                return
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with sample_csv.open("r", encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    status = (row.get("Trạng thái") or "Nháp").strip()
                    if status not in VALID_STATUSES:
                        status = "Nháp"
                    try:
                        sched = normalize_schedule(row.get("Ngày giờ đăng") or "")
                    except ValueError:
                        sched = datetime.now().strftime("%Y-%m-%d %H:%M")
                    conn.execute(
                        """
                        INSERT INTO posts (scheduled_at, content, image_ref, status, post_url, error_note, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            sched,
                            (row.get("Nội dung") or "").strip(),
                            (row.get("Link ảnh/video") or "").strip(),
                            status,
                            (row.get("Link bài") or "").strip(),
                            (row.get("Ghi chú lỗi") or "").strip(),
                            now,
                            now,
                        ),
                    )
            conn.commit()

    def list_posts(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM posts ORDER BY scheduled_at ASC, id ASC").fetchall()
            return [dict(r) for r in rows]

    def get_post(self, post_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
            return dict(row) if row else None

    def get_post_by_notion_id(self, page_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM posts WHERE notion_page_id = ?", (page_id,)).fetchone()
            return dict(row) if row else None

    def create_post(
        self,
        scheduled_at: str,
        content: str,
        image_ref: str = "",
        status: str = "Nháp",
        *,
        title: str = "",
        channel: str = "facebook_page",
        draft_id: int | None = None,
        approved_by: str = "",
        idempotency_key: str = "",
        notion_page_id: str = "",
        notion_synced_at: str = "",
    ) -> dict[str, Any]:
        if status not in VALID_STATUSES:
            raise ValueError(f"Trạng thái không hợp lệ. Chỉ nhận: {', '.join(VALID_STATUSES)}")
        sched = normalize_schedule(scheduled_at)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO posts (
                    scheduled_at, content, image_ref, status, post_url, error_note,
                    title, channel, draft_id, approved_by, idempotency_key,
                    notion_page_id, notion_synced_at, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, '', '', ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sched,
                    (content or "").strip(),
                    (image_ref or "").strip(),
                    status,
                    (title or "").strip(),
                    (channel or "facebook_page").strip(),
                    draft_id,
                    (approved_by or "").strip(),
                    (idempotency_key or "").strip(),
                    notion_page_id,
                    notion_synced_at,
                    now,
                    now,
                ),
            )
            conn.commit()
            post_id = cur.lastrowid
            row = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
            return dict(row)

    def update_post(
        self, post_id: int, updates: dict[str, Any], *, ban_da_doc: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        allowed = {
            "scheduled_at",
            "content",
            "image_ref",
            "status",
            "post_url",
            "error_note",
            "title",
            "channel",
            "draft_id",
            "approved_by",
            "idempotency_key",
            "notion_page_id",
            "notion_synced_at",
        }
        fields: dict[str, Any] = {}
        for k, v in updates.items():
            if k not in allowed:
                continue
            if k == "status" and v not in VALID_STATUSES:
                raise ValueError(f"Trạng thái không hợp lệ. Chỉ nhận: {', '.join(VALID_STATUSES)}")
            if k == "scheduled_at":
                v = normalize_schedule(str(v))
            if k == "draft_id":
                fields[k] = int(v) if v is not None else None
            else:
                fields[k] = str(v).strip()

        if not fields:
            return self.get_post(post_id)

        if fields.get("status") == "Đã duyệt" and "idempotency_key" not in fields:
            # Người duyệt lại bài Nháp/Lỗi nghĩa là cho phép đăng lại: nhả chỗ đã giữ.
            current = self.get_post(post_id)
            if current and current["status"] in ("Nháp", "Lỗi"):
                fields["idempotency_key"] = ""

        fields["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        values = list(fields.values()) + [post_id]

        with self._lock, self._connect() as conn:
            if ban_da_doc is not None:
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
                if row is None:
                    return None
                cot_kiem = ("status", "idempotency_key", "post_url", "scheduled_at", "content", "image_ref", "updated_at")
                if any(row[k] != ban_da_doc[k] for k in cot_kiem):
                    raise ValueError("Bài vừa được cập nhật ở lượt khác. Tải lại trước khi sửa.")
            cur = conn.execute(f"UPDATE posts SET {set_clause} WHERE id = ?", values)
            conn.commit()
            if cur.rowcount == 0:
                return None
            row = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
            return dict(row)

    def dua_ve_nhap(self, post_id: int) -> dict[str, Any] | None:
        """Đưa bài đã chạy thử về Nháp. Điều kiện nằm ngay trong câu lệnh ghi để bài đăng thật không bao giờ lọt."""
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                """
                UPDATE posts SET status = 'Nháp', post_url = '', error_note = '', approved_by = '',
                                 idempotency_key = '', updated_at = ?
                WHERE id = ? AND status = 'Đã đăng' AND substr(post_url, 1, ?) = ?
                """,
                (now_text(), post_id, len(LINK_CHAY_THU), LINK_CHAY_THU),
            )
            row = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
        if row is None:
            return None
        if cur.rowcount != 1:
            raise ValueError("Chỉ đưa về Nháp được bài đã chạy thử. Bài đăng thật phải giữ nguyên để không đăng trùng.")
        return dict(row)

    def delete_post(self, post_id: int) -> bool:
        with self._lock, self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if conn.execute(
                "SELECT 1 FROM posts WHERE id = ? AND status = 'Đã duyệt' AND idempotency_key != ''", (post_id,),
            ).fetchone():
                raise ValueError("Bài đang giữ chỗ đăng, hãy kiểm tra Fanpage trước khi xoá.")
            conn.execute("UPDATE ke_hoach_ngay SET post_id = NULL WHERE post_id = ?", (post_id,))
            cur = conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
            conn.commit()
            return cur.rowcount > 0

    def claim_post(self, post_id: int, key: str, *, ban_da_doc: dict[str, Any] | None = None) -> bool:
        """Giữ đúng bản vừa đọc. Bài đã đổi lịch, chữ hoặc ảnh phải được kiểm tra lại."""
        dieu_kien_ban = " AND scheduled_at = ? AND content = ? AND image_ref = ?" if ban_da_doc is not None else ""
        ban = tuple(ban_da_doc[k] for k in ("scheduled_at", "content", "image_ref")) if ban_da_doc is not None else ()
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                """
                UPDATE posts SET idempotency_key = ?, error_note = ''
                WHERE id = ? AND status = 'Đã duyệt'
                  AND TRIM(COALESCE(post_url, '')) = '' AND idempotency_key = ''
                """ + dieu_kien_ban,
                (key, post_id, *ban),
            )
            return cur.rowcount == 1

    def find_due_posts(self, now_str: str | None = None) -> list[dict[str, Any]]:
        """Chỉ lấy bài thỏa đủ 3 điều kiện: Đã duyệt + đến giờ + chưa có link bài."""
        cutoff = now_str or datetime.now().strftime("%Y-%m-%d %H:%M")
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM posts
                WHERE status = 'Đã duyệt'
                  AND scheduled_at <= ?
                  AND TRIM(COALESCE(post_url, '')) = ''
                  AND idempotency_key = ''
                ORDER BY scheduled_at ASC, id ASC
                """,
                (cutoff,),
            ).fetchall()
            return [dict(r) for r in rows]

    def export_csv(self) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["ID", "Ngày giờ đăng", "Nội dung", "Link ảnh/video", "Trạng thái", "Link bài", "Ghi chú lỗi"])
        for p in self.list_posts():
            writer.writerow(
                [
                    p["id"],
                    p["scheduled_at"],
                    p["content"],
                    p["image_ref"],
                    p["status"],
                    p["post_url"],
                    p["error_note"],
                ]
            )
        return buf.getvalue()
