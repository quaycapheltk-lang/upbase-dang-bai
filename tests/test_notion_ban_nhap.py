"""Đồng bộ bản nháp với Notion giả: nhớ các trang trong bộ nhớ, không gọi mạng."""

from __future__ import annotations

import sqlite3
import unittest

from ho_tro import TestCoRuntime

from db_migrations import run_migrations
from harness.notion.ban_nhap import DongBoBanNhap


class NotionGia:
    def __init__(self) -> None:
        self.trang: dict[str, dict] = {}
        self.so_lan_ghi = 0

    def dat(self, ma: str, status: str | None = "Ý tưởng", **cot: str) -> None:
        cu = {k: v for k, v in self.trang.get(ma, {}).items()}
        self.trang[ma] = {"Tiêu đề": "", "Thông tin": "", "Caption": "", "Hashtag": "", "Lời kêu gọi": "", **cu, **cot}
        self.trang[ma]["Trạng thái"] = status

    def doc_database(self, database_id: str):
        for ma, cot in self.trang.items():
            props = {
                k: {"type": "rich_text", "rich_text": [{"plain_text": v}]} for k, v in cot.items() if k != "Trạng thái"
            }
            tt = cot["Trạng thái"]
            props["Trạng thái"] = {"type": "status", "status": {"name": tt} if tt else None}
            yield {"id": ma, "last_edited_time": "t", "properties": props}

    def sua_trang(self, ma: str, props: dict) -> dict:
        self.so_lan_ghi += 1
        for cot, gt in props.items():
            self.trang[ma][cot] = gt["status"]["name"] if "status" in gt else "".join(
                x["text"]["content"] for x in gt["rich_text"]
            )
        return {"last_edited_time": "t2"}


class NotionBanNhap(TestCoRuntime):
    def setUp(self) -> None:
        super().setUp()
        self.nt = NotionGia()
        self.rt.notion_ban_nhap = DongBoBanNhap(self.store, self.nt, "db", bat=True)
        self.nt.dat("p1", **{"Tiêu đề": "Trà sen", "Thông tin": "Hộp 100 g"})

    def dong_bo(self) -> dict:
        return self.rt.notion_ban_nhap.sync_drafts()

    def viet(self) -> int:
        self.dong_bo()
        [d] = self.store.list_drafts()
        self.rt.viet_ban_nhap(d["id"])
        return d["id"]

    def test_khong_co_token_thi_bo_qua(self) -> None:
        self.rt.notion_ban_nhap = DongBoBanNhap(self.store, bat=True)
        run, logs = self.chay(self.quy_trinh("sync_notion_drafts", "source_db"))
        self.assertEqual([x["status"] for x in logs], ["skipped", "ok"])
        self.assertEqual(run["status"], "success")

    def test_mot_luot_keo_ve_viet_roi_day_len(self) -> None:
        run, logs = self.chay(self.quy_trinh("sync_notion_drafts", "ai_writer", "sync_notion_drafts"))
        self.assertEqual(run["status"], "success", logs)
        trang = self.nt.trang["p1"]
        self.assertIn("Trà sen", trang["Caption"])
        self.assertEqual((trang["Hashtag"], trang["Trạng thái"]), ("#GiaLap", "Chờ duyệt"))

    def test_chay_hai_lan_khong_trung(self) -> None:
        self.assertEqual(self.dong_bo()["them"], 1)
        self.assertEqual(self.dong_bo()["giu_nguyen"], 1)
        self.assertEqual(len(self.store.list_drafts()), 1)
        self.rt.viet_ban_nhap(1)
        self.assertEqual(self.dong_bo()["day_len"], 1)
        self.assertEqual(self.dong_bo()["giu_nguyen"], 1)
        self.assertEqual((len(self.store.list_drafts()), self.nt.so_lan_ghi), (1, 1))

    def test_nguoi_sua_tren_notion_khong_bi_ghi_de(self) -> None:
        ma = self.viet()
        self.dong_bo()
        self.nt.dat("p1", "Chờ duyệt", Caption="Lan sửa trên Notion")
        self.store.update_draft(ma, {"generated_caption": "Máy sửa"})
        self.assertEqual(self.dong_bo()["nguoi_sua"], [ma])
        self.assertEqual(self.nt.trang["p1"]["Caption"], "Lan sửa trên Notion")
        self.assertEqual(self.store.get_draft(ma)["generated_caption"], "Máy sửa")

    def test_da_duyet_tren_notion_khong_bi_ha_trang_thai(self) -> None:
        self.viet()
        self.dong_bo()
        self.nt.dat("p1", "Sẵn sàng")
        self.dong_bo()
        self.assertEqual(self.nt.trang["p1"]["Trạng thái"], "Sẵn sàng")

    def test_da_viet_hoac_da_duyet_tren_may_khong_bi_de_bai_moi_ghi_de(self) -> None:
        ma = self.viet()
        self.store.update_draft(ma, {"generated_caption": "Người đã sửa"})
        self.nt.dat("p1", Thông_tin="", **{"Tiêu đề": "Đổi tiêu đề"})
        self.dong_bo()
        d = self.store.get_draft(ma)
        self.assertEqual((d["brief_title"], d["generated_caption"]), ("Trà sen", "Người đã sửa"))
        self.assertEqual(self.nt.trang["p1"]["Caption"], "Người đã sửa")

    def test_sua_de_bai_chua_viet(self) -> None:
        self.dong_bo()
        self.nt.dat("p1", **{"Thông tin": "Hộp 200 g"})
        self.assertEqual(self.dong_bo()["cap_nhat"], 1)
        self.assertEqual(self.store.get_draft(1)["brief_input"], "Hộp 200 g")
        self.store.update_draft(1, {"brief_input": "Sửa trên máy"})
        self.nt.dat("p1", **{"Thông tin": "Hộp 300 g"})
        self.assertEqual(self.dong_bo()["giu_nguyen"], 1)
        self.assertEqual(self.store.get_draft(1)["brief_input"], "Sửa trên máy")

    def test_viet_lai_thi_day_ban_moi(self) -> None:
        ma = self.viet()
        self.dong_bo()
        self.store.update_draft(ma, {"generated_caption": "Bản viết lại " * 300})
        self.assertEqual(self.dong_bo()["day_len"], 1)
        self.assertEqual(self.nt.trang["p1"]["Caption"], ("Bản viết lại " * 300).strip())

    def test_dong_sai_khong_chan_dong_dung(self) -> None:
        self.nt.trang = {}
        self.nt.dat("a")  # thiếu tiêu đề
        self.nt.dat("b", "Sẵn sàng", **{"Tiêu đề": "Đã xong từ trước"})
        self.nt.dat("c", None, **{"Tiêu đề": "Trạng thái trống"})
        kq = self.dong_bo()
        self.assertEqual((kq["them"], kq["giu_nguyen"], len(kq["loi"])), (1, 1, 1))
        self.assertIn("chưa có tiêu đề", kq["loi"][0])

    def test_db_cu_duoc_them_cot(self) -> None:
        conn = sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        run_migrations(conn)
        conn.execute("ALTER TABLE content_drafts DROP COLUMN notion_snapshot")
        run_migrations(conn)
        run_migrations(conn)
        self.assertIn("notion_snapshot", {r[1] for r in conn.execute("PRAGMA table_info(content_drafts)")})


if __name__ == "__main__":
    unittest.main()
