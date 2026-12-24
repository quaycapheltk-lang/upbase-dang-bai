"""Bước soạn tóm tắt để người dùng tự chép báo nhóm. Không gửi đi đâu."""

from __future__ import annotations

from typing import Any

from harness.buoc.khung import KetQuaBuoc, LoaiBuoc, NguCanh, Truong
from harness.config import now_text


def chay(ctx: NguCanh, cfg: dict[str, Any]) -> KetQuaBuoc:
    dong = [f"{cfg['tieu_de']} ({now_text()[:16]})"]
    for r in ctx.ket_qua_dang:
        if r["ok"]:
            dong.append(f"- Bài #{r['id']}: " + ("chạy thử đạt" if r["dry_run"] else f"đã đăng {r['post_url']}"))
        else:
            dong.append(f"- Bài #{r['id']}: {'bỏ qua' if r['skipped'] else 'lỗi'}, {r['error']}")
    if ctx.drafts:
        dong.append(f"- {len(ctx.drafts)} bản nháp mới chờ duyệt")
    if len(dong) == 1:
        dong.append("- Không có bài nào được xử lý")
    return KetQuaBuoc("Đã soạn tóm tắt, chưa gửi cho ai.", {"tom_tat": "\n".join(dong)})


BUOC = LoaiBuoc(
    loai="action_notify_log",
    ten="Soạn tóm tắt báo nhóm",
    mo_ta="Soạn đoạn tóm tắt để tự chép gửi nhóm. Ứng dụng không tự gửi.",
    chay=chay,
    truong=(Truong("tieu_de", "Dòng mở đầu", "text", "Kết quả đăng bài Nhóm 4"),),
    thu_tu=80,
)
