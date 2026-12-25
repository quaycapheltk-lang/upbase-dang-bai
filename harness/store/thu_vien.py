"""Lớp Lưu trữ: tư liệu (`assets`) và mẫu lời nhắc (`prompt_templates`)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from harness.config import now_text

COT_MAU_DUOC_SUA = {"name", "purpose", "system_prompt", "user_template", "is_active"}


class ThuVienMixin:
    def create_asset(
        self,
        name: str,
        *,
        asset_type: str = "image",
        local_path: str = "",
        external_url: str = "",
        product_tag: str = "",
        notes: str = "",
    ) -> dict[str, Any]:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO assets (name, asset_type, local_path, external_url, product_tag, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (name.strip(), asset_type.strip(), local_path.strip(), external_url.strip(), product_tag.strip(), notes.strip(), now),
            )
            conn.commit()
            return dict(conn.execute("SELECT * FROM assets WHERE id = ?", (cur.lastrowid,)).fetchone())

    def list_assets(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM assets ORDER BY id ASC").fetchall()]

    def create_prompt_template(
        self,
        name: str,
        *,
        purpose: str = "",
        system_prompt: str = "",
        user_template: str = "",
        version: str = "v1",
        is_active: bool = True,
    ) -> dict[str, Any]:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO prompt_templates (name, purpose, system_prompt, user_template, version, is_active, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (name.strip(), purpose.strip(), system_prompt, user_template, version.strip(), int(is_active), now, now),
            )
            conn.commit()
            return dict(conn.execute("SELECT * FROM prompt_templates WHERE id = ?", (cur.lastrowid,)).fetchone())

    def list_prompt_templates(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM prompt_templates ORDER BY id ASC").fetchall()]

    def get_prompt_template(self, template_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM prompt_templates WHERE id = ?", (template_id,)).fetchone()
            return dict(row) if row else None

    def update_prompt_template(self, template_id: int, updates: dict[str, Any]) -> dict[str, Any] | None:
        fields = {k: v for k, v in updates.items() if k in COT_MAU_DUOC_SUA}
        if fields:
            fields["updated_at"] = now_text()
            set_clause = ", ".join(f"{k} = ?" for k in fields)
            with self._lock, self._connect() as conn:
                conn.execute(f"UPDATE prompt_templates SET {set_clause} WHERE id = ?", [*fields.values(), template_id])
        return self.get_prompt_template(template_id)
