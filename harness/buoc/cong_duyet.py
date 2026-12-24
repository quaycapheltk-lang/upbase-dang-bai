"""Cổng duyệt: chỉ cho bài Đã duyệt đi tiếp."""

from __future__ import annotations

from typing import Any

from harness.buoc.khung import KetQuaBuoc, LoaiBuoc, NguCanh


def chay(ctx: NguCanh, cfg: dict[str, Any]) -> KetQuaBuoc:
    qua = [p for p in ctx.posts if p["status"] == "Đã duyệt"]
    chan = [p["id"] for p in ctx.posts if p["status"] != "Đã duyệt"]
    ctx.posts = qua
    return KetQuaBuoc(
        f"{len(qua)} bài được đi tiếp, chặn {len(chan)} bài chưa duyệt.",
        {"di_tiep": [p["id"] for p in qua], "bi_chan": chan},
    )


BUOC = LoaiBuoc(
    loai="gate_approval",
    ten="Chặn bài chưa duyệt",
    mo_ta="Chỉ bài Đã duyệt được đi tiếp. Bước đăng vẫn tự kiểm tra lại lần nữa.",
    chay=chay,
    thu_tu=50,
)
