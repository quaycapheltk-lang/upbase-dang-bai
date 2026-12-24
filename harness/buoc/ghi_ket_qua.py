"""Bước ghi trạng thái, link và lỗi về danh sách bài (và Notion nếu bật)."""

from __future__ import annotations

from typing import Any

from harness.buoc.khung import KetQuaBuoc, LoaiBuoc, NguCanh, Truong


def chay(ctx: NguCanh, cfg: dict[str, Any]) -> KetQuaBuoc:
    rt = ctx.runtime
    can_ghi = [r for r in ctx.ket_qua_dang if not r["skipped"]]
    if not can_ghi:
        return KetQuaBuoc("Không có kết quả đăng nào để ghi.")

    # Ứng dụng đang bật đăng thật mà lượt này là chạy thử: ghi "Đã đăng" sẽ làm mất lượt đăng thật.
    bo = [r for r in can_ghi if r["dry_run"] and not rt.dry_run]
    ghi = [r for r in can_ghi if r not in bo]
    loi: list[str] = []
    day_notion = 0
    for r in ghi:
        rt.dang_bai.ghi_ket_qua(r)
        # Kết quả giả lập không đẩy lên Notion, để cả nhóm không tưởng nhầm là đã đăng.
        if cfg["sync_notion"] and rt.notion.san_sang and not r["dry_run"]:
            try:
                day_notion += rt.notion.push_publish_result(r["id"])
            except Exception as exc:  # noqa: BLE001
                loi.append(f"Bài #{r['id']} chưa đẩy được lên Notion: {exc}")
    thong_bao = f"Đã ghi {len(ghi)} bài vào danh sách, đẩy {day_notion} bài lên Notion."
    if bo:
        thong_bao += f" {len(bo)} kết quả chạy thử không ghi, để giữ lượt đăng thật."
    return KetQuaBuoc(thong_bao, {"da_ghi": [r["id"] for r in ghi], "khong_ghi": [r["id"] for r in bo]}, loi=loi)


BUOC = LoaiBuoc(
    loai="action_writeback",
    ten="Ghi kết quả và lỗi",
    mo_ta="Cập nhật Đã đăng kèm link, hoặc Lỗi kèm lý do.",
    chay=chay,
    truong=(Truong("sync_notion", "Đẩy kết quả đăng thật lên Notion", "bool", False),),
    thu_tu=70,
)
