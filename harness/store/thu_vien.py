"""Lớp Lưu trữ: tư liệu (`assets`) và mẫu lời nhắc (`prompt_templates`)."""

from __future__ import annotations

import unicodedata
from datetime import datetime
from typing import Any

TOI_DA_THE = 12


def chuan_the(chu: str) -> str:
    """"#Tết, thạch  dâu,tết" thành "Tết, thạch dâu". Thẻ nằm trong cột `product_tag`, cách nhau bằng dấu phẩy."""
    the: dict[str, str] = {}
    for muc in unicodedata.normalize("NFC", chu).replace("\n", ",").replace(";", ",").split(","):
        muc = " ".join(muc.split()).lstrip("#").strip()
        if len(muc) > 40:
            raise ValueError("Mỗi thẻ dài tối đa 40 ký tự. Dùng dấu phẩy để tách các thẻ.")
        if muc:
            the.setdefault(muc.lower(), muc)
    if len(the) > TOI_DA_THE:
        raise ValueError(f"Mỗi tệp gắn tối đa {TOI_DA_THE} thẻ.")
    return ", ".join(the.values())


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
                (name.strip(), asset_type.strip(), local_path.strip(), external_url.strip(), chuan_the(product_tag), notes.strip(), now),
            )
            conn.commit()
            return dict(conn.execute("SELECT * FROM assets WHERE id = ?", (cur.lastrowid,)).fetchone())

    def get_asset(self, asset_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM assets WHERE id = ?", (asset_id,)).fetchone()
            return dict(row) if row else None

    def list_assets(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM assets ORDER BY id ASC").fetchall()]

    def update_asset(self, asset_id: int, *, name: str | None = None, product_tag: str | None = None) -> dict[str, Any] | None:
        moi: dict[str, str] = {}
        if name is not None:
            moi["name"] = " ".join(unicodedata.normalize("NFC", name).split())[:200]
            if not moi["name"]:
                raise ValueError("Tên ảnh không được để trống.")
        if product_tag is not None:
            moi["product_tag"] = chuan_the(product_tag)
        if moi:
            with self._lock, self._connect() as conn:
                conn.execute(f"UPDATE assets SET {', '.join(f'{k} = ?' for k in moi)} WHERE id = ?", (*moi.values(), asset_id))
                conn.commit()
        return self.get_asset(asset_id)

    def delete_asset(self, asset_id: int) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM assets WHERE id = ?", (asset_id,))
            conn.commit()
            return cur.rowcount == 1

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
