"""Bước kéo bài từ Notion về máy."""

from __future__ import annotations

from typing import Any

from harness.buoc.khung import KetQuaBuoc, LoaiBuoc, NguCanh


def chay(ctx: NguCanh, cfg: dict[str, Any]) -> KetQuaBuoc:
    notion = ctx.runtime.notion
    if not notion.san_sang:
        return KetQuaBuoc(f"{notion.ly_do_chua_san_sang} Dùng dữ liệu trên máy.", bo_qua=True)
    ket_qua = notion.pull_publish_queue()
    return KetQuaBuoc(
        f"Notion: thêm {ket_qua['them']}, cập nhật {ket_qua['cap_nhat']}, giữ nguyên {ket_qua['giu_nguyen']} bài.",
        ket_qua,
        loi=ket_qua["loi"],
    )


BUOC = LoaiBuoc(
    loai="source_notion",
    ten="Lấy bài từ Notion",
    mo_ta="Kéo bài và trạng thái duyệt từ Notion về máy. Chưa có token thì tự bỏ qua.",
    chay=chay,
    thu_tu=20,
)
