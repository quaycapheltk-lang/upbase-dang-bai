"""Bước hẹn giờ: cho phép quy trình tự chạy theo chu kỳ."""

from __future__ import annotations

from typing import Any

from harness.buoc.khung import KetQuaBuoc, LoaiBuoc, NguCanh, Truong


def chay(ctx: NguCanh, cfg: dict[str, Any]) -> KetQuaBuoc:
    if ctx.trigger == "schedule":
        return KetQuaBuoc("Đến giờ hẹn, quy trình tự chạy.")
    return KetQuaBuoc(f"Bấm tay. Khi để bật, quy trình tự chạy mỗi {cfg['interval_seconds']} giây.")


BUOC = LoaiBuoc(
    loai="trigger_schedule",
    ten="Hẹn giờ tự chạy",
    mo_ta="Bật bước này thì quy trình tự chạy theo chu kỳ khi ứng dụng đang mở. Tắt thì chỉ chạy khi bấm tay.",
    chay=chay,
    truong=(Truong("interval_seconds", "Chạy lại sau mỗi (giây)", "number", 300, nho_nhat=60, lon_nhat=86400),),
    thu_tu=10,
)
