"""Kiểm tra nội dung: chặn bài quá ngắn, có từ cấm hoặc còn chữ do AI giả lập viết."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from harness.ai_viet.gia_lap import DAU_GIA_LAP
from harness.buoc.khung import KetQuaBuoc, LoaiBuoc, NguCanh, Truong


def _gon(text: str) -> str:
    """Đưa về một cách viết để so sánh: cùng kiểu dấu tiếng Việt, chữ thường, một dấu cách."""
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def ly_do_chan(content: str, toi_thieu: int, tu_cam: str) -> list[str]:
    gon = _gon(content)
    ly_do = []
    if len(gon) < toi_thieu:
        ly_do.append(f"quá ngắn ({len(gon)} ký tự, cần ít nhất {toi_thieu})")
    # So nguyên từ, để cấm “rẻ” không chặn nhầm “trẻ”.
    dinh = [t.strip() for t in tu_cam.split(",") if _gon(t) and re.search(rf"(?<!\w){re.escape(_gon(t))}(?!\w)", gon)]
    if dinh:
        ly_do.append("có từ cấm: " + ", ".join(dinh))
    if _gon(DAU_GIA_LAP) in gon:
        ly_do.append(f"còn chữ {DAU_GIA_LAP}")
    return ly_do


def chay(ctx: NguCanh, cfg: dict[str, Any]) -> KetQuaBuoc:
    chan = {p["id"]: ly_do_chan(p["content"], cfg["do_dai_toi_thieu"], cfg["tu_cam"]) for p in ctx.posts}
    chan = {ma: ly_do for ma, ly_do in chan.items() if ly_do}
    ctx.posts = [p for p in ctx.posts if p["id"] not in chan]
    dong = [f"{len(ctx.posts)} bài đạt, chặn {len(chan)} bài."]
    dong += [f"Bài #{ma}: {'; '.join(ly_do)}." for ma, ly_do in chan.items()]
    return KetQuaBuoc(
        "\n".join(dong),
        {"di_tiep": [p["id"] for p in ctx.posts], "bi_chan": [{"id": ma, "ly_do": ly_do} for ma, ly_do in chan.items()]},
    )


BUOC = LoaiBuoc(
    loai="check_content",
    ten="Kiểm tra nội dung",
    mo_ta="Chặn bài quá ngắn, có từ cấm hoặc còn chữ [GIẢ LẬP]. Đặt sau bước Đọc bài và trước bước Đăng Fanpage.",
    chay=chay,
    truong=(
        Truong("do_dai_toi_thieu", "Độ dài tối thiểu (ký tự)", "number", 20, nho_nhat=0, lon_nhat=5000),
        Truong("tu_cam", "Từ cấm (cách nhau bằng dấu phẩy)"),
    ),
    thu_tu=55,
)
