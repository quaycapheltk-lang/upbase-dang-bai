"""Bước AI viết bản nháp từ đề bài. AI không bao giờ tự duyệt bài."""

from __future__ import annotations

from typing import Any

from harness.ai_viet import NHA_CUNG_CAP
from harness.buoc.khung import KetQuaBuoc, LoaiBuoc, NguCanh, Truong


def chay(ctx: NguCanh, cfg: dict[str, Any]) -> KetQuaBuoc:
    store = ctx.runtime.store
    cho_viet = store.list_drafts_to_write(cfg["so_bai_toi_da"])
    if not cho_viet:
        return KetQuaBuoc("Không có đề bài nào đang chờ AI viết.")

    loi: list[str] = []
    for draft in cho_viet:
        try:
            ctx.drafts.append(ctx.runtime.viet_ban_nhap(draft["id"], cfg["provider"]))
        except Exception as exc:  # noqa: BLE001 - một đề bài lỗi không được chặn đề bài khác
            loi.append(f"Đề bài #{draft['id']}: {exc}")
    return KetQuaBuoc(
        f"AI viết xong {len(ctx.drafts)}/{len(cho_viet)} bản nháp, đang Chờ duyệt.",
        {"ban_nhap": [d["id"] for d in ctx.drafts]},
        loi=loi,
    )


BUOC = LoaiBuoc(
    loai="ai_writer",
    ten="AI viết bản nháp",
    mo_ta="Viết caption cho các đề bài ở trang Bản nháp AI. Bản viết xong luôn chờ người duyệt. "
    "Chạy thử cũng gọi AI thật nếu có đề bài đang chờ.",
    chay=chay,
    truong=(
        Truong(
            "provider",
            "AI dùng để viết",
            "select",
            "mac_dinh",
            (("mac_dinh", "Theo cài đặt ứng dụng"), *((k, v.ten) for k, v in NHA_CUNG_CAP.items())),
        ),
        Truong("so_bai_toi_da", "Số đề bài tối đa mỗi lượt", "number", 3, nho_nhat=1, lon_nhat=10),
    ),
    thu_tu=30,
)
