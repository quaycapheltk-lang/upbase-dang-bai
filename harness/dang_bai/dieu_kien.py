"""Điều kiện dùng chung giữa kho dữ liệu và dịch vụ đăng bài."""

from __future__ import annotations

from typing import Any


def con_sua_duoc(post: dict[str, Any]) -> bool:
    """Bài chưa lên Trang và không có lượt đăng nào đang giữ."""
    if (post["post_url"] or "").strip():
        return False
    return post["status"] in ("Lỗi", "Nháp") or post["status"] == "Đã duyệt" and not (post["idempotency_key"] or "").strip()
