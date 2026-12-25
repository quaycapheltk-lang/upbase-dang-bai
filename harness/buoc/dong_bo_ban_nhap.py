"""Bước đồng bộ đề bài và bản nháp với Notion."""

from __future__ import annotations

from typing import Any

from harness.buoc.khung import KetQuaBuoc, LoaiBuoc, NguCanh


def chay(ctx: NguCanh, cfg: dict[str, Any]) -> KetQuaBuoc:
    notion = ctx.runtime.notion_ban_nhap
    if not notion.san_sang:
        return KetQuaBuoc(f"{notion.ly_do_chua_san_sang} Dùng dữ liệu trên máy.", bo_qua=True)
    kq = notion.sync_drafts()
    thong_bao = (
        f"Notion: thêm {kq['them']} đề bài, cập nhật {kq['cap_nhat']}, "
        f"đẩy lên {kq['day_len']} bản nháp, giữ nguyên {kq['giu_nguyen']}."
    )
    if kq["nguoi_sua"]:
        ma = ", ".join(f"#{i}" for i in kq["nguoi_sua"])
        thong_bao += f" Bản nháp {ma} đã có người sửa trên Notion nên không ghi đè."
    return KetQuaBuoc(thong_bao, kq, loi=kq["loi"])


BUOC = LoaiBuoc(
    loai="sync_notion_drafts",
    ten="Đồng bộ bản nháp Notion",
    mo_ta="Lấy đề bài mới từ Notion về và đẩy bài AI viết lên lại. Đặt trước bước AI viết để lấy đề bài, "
    "đặt thêm một bước nữa phía sau để đẩy bài lên ngay. Chưa có token thì tự bỏ qua. "
    "Lưu ý: khi đã bật Notion, Chạy thử vẫn ghi bản nháp lên Notion.",
    chay=chay,
    thu_tu=25,
)
