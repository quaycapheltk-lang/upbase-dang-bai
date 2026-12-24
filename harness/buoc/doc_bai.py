"""Bước đọc bài chưa đăng từ danh sách trên máy."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from harness.buoc.khung import KetQuaBuoc, LoaiBuoc, NguCanh, Truong


def chay(ctx: NguCanh, cfg: dict[str, Any]) -> KetQuaBuoc:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    posts = [
        p
        for p in ctx.runtime.store.list_posts()
        if p["status"] in ("Nháp", "Đã duyệt") and not p["post_url"].strip()
    ]
    chua_den_gio = 0
    if cfg["only_due"]:
        den_gio = [p for p in posts if p["scheduled_at"] <= now]
        chua_den_gio = len(posts) - len(den_gio)
        posts = den_gio
    ctx.posts = posts[: cfg["limit"]]
    them = f" Còn {chua_den_gio} bài chưa đến giờ." if chua_den_gio else ""
    return KetQuaBuoc(f"Lấy {len(ctx.posts)} bài.{them}", {"bai": [p["id"] for p in ctx.posts]})


BUOC = LoaiBuoc(
    loai="source_db",
    ten="Đọc bài chờ đăng",
    mo_ta="Lấy các bài Nháp và Đã duyệt chưa có link từ danh sách bài đăng.",
    chay=chay,
    truong=(
        Truong("only_due", "Chỉ lấy bài đã đến giờ", "bool", True),
        Truong("limit", "Số bài tối đa mỗi lượt", "number", 20, nho_nhat=1, lon_nhat=200),
    ),
    thu_tu=40,
)
