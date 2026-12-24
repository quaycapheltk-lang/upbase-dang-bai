"""Bước đăng lên Fanpage (mặc định chỉ chạy thử)."""

from __future__ import annotations

from typing import Any

from harness.buoc.khung import KetQuaBuoc, LoaiBuoc, NguCanh, Truong


def chay(ctx: NguCanh, cfg: dict[str, Any]) -> KetQuaBuoc:
    dry_run = ctx.dry_run or cfg["force_dry_run"]
    ket_qua = [ctx.runtime.dang_bai.dang_mot_bai(p["id"], dry_run=dry_run) for p in ctx.posts]
    ctx.ket_qua_dang.extend(ket_qua)
    ok = sum(r["ok"] for r in ket_qua)
    bo_qua = [r for r in ket_qua if r["skipped"]]
    loi = [f"Bài #{r['id']}: {r['error']}" for r in ket_qua if not r["ok"] and not r["skipped"]]
    che_do = "Chạy thử, không đăng thật" if dry_run else "ĐĂNG THẬT"
    return KetQuaBuoc(
        f"{che_do}: {ok} bài thành công, {len(loi)} lỗi, {len(bo_qua)} bỏ qua.",
        {"chay_thu": dry_run, "chi_tiet": ket_qua},
        loi=loi,
    )


BUOC = LoaiBuoc(
    loai="action_publish",
    ten="Đăng Fanpage",
    mo_ta="Đăng các bài đã qua cổng duyệt. Khi ứng dụng ở chế độ chạy thử thì luôn chỉ giả lập.",
    chay=chay,
    truong=(Truong("force_dry_run", "Luôn chạy thử, kể cả khi ứng dụng bật đăng thật", "bool", True),),
    thu_tu=60,
)
