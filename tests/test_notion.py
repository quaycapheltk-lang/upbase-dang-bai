"""Đồng bộ Notion với client giả: không cần token, không gọi mạng."""

from __future__ import annotations

import unittest
from unittest import mock

from ho_tro import TestCoRuntime

from harness.notion.client import NotionClient
from harness.notion.dong_bo import DongBoNotion


def trang(ma="p1", status="Đã duyệt", noi_dung="Bài Notion", ngay="2026-12-24T09:00:00.000", sua="2026-12-24T01:00:00.000Z"):
    return {
        "id": ma,
        "last_edited_time": sua,
        "properties": {
            "Nội dung": {"type": "rich_text", "rich_text": [{"plain_text": noi_dung}]},
            "Trạng thái": {"type": "select", "select": {"name": status}},
            "Ngày giờ đăng": {"type": "date", "date": {"start": ngay} if ngay else None},
            "Link ảnh/video": {"type": "url", "url": None},
        },
    }


class Notion(TestCoRuntime):
    def setUp(self) -> None:
        super().setUp()
        self.client = mock.Mock()
        self.client.goi.return_value = trang()
        self.client.sua_trang.return_value = {"last_edited_time": "2026-12-24T03:00:00.000Z"}
        self.nt = self.rt.notion = DongBoNotion(self.store, self.client, "db", bat=True)

    def keo(self, *pages):
        self.client.doc_database.return_value = list(pages)
        return self.nt.pull_publish_queue()

    def test_khong_co_token_thi_bo_qua(self) -> None:
        self.rt.notion = DongBoNotion(self.store, bat=True)
        run, logs = self.chay(self.quy_trinh("source_notion", "source_db"))
        self.assertEqual([x["status"] for x in logs], ["skipped", "ok"])
        self.assertEqual(run["status"], "success")

    def test_keo_ve_them_va_cap_nhat(self) -> None:
        self.assertEqual(self.keo(trang())["them"], 1)
        self.assertEqual(self.keo(trang())["giu_nguyen"], 1)
        self.assertEqual(self.keo(trang(noi_dung="Sửa"))["cap_nhat"], 1)
        [bai] = self.store.list_posts()
        self.assertEqual((bai["content"], bai["scheduled_at"], bai["status"]), ("Sửa", "2026-12-24 09:00", "Đã duyệt"))

    def test_dong_sai_khong_chan_dong_dung(self) -> None:
        kq = self.keo(trang("a", ngay=None), trang("b", ngay="2026-12-24"), trang("c", status="Lạ"), trang("d"))
        self.assertEqual((kq["them"], len(kq["loi"])), (1, 3))

    def test_khong_tu_dang_lai_bai_loi_hoac_da_dang(self) -> None:
        self.keo(trang())
        [bai] = self.store.list_posts()
        self.store.update_post(bai["id"], {"status": "Lỗi"})
        self.keo(trang())
        self.assertEqual(self.store.get_post(bai["id"])["status"], "Lỗi")
        self.keo(trang(sua="2026-12-24T05:00:00.000Z"))
        self.assertEqual(self.store.get_post(bai["id"])["status"], "Đã duyệt")
        self.store.update_post(bai["id"], {"status": "Đã đăng"})
        self.keo(trang(noi_dung="Sửa", sua="2026-12-24T06:00:00.000Z"))
        self.assertEqual(self.store.get_post(bai["id"])["status"], "Đã đăng")

    def test_day_ket_qua(self) -> None:
        self.keo(trang())
        [bai] = self.store.list_posts()
        self.store.update_post(bai["id"], {"status": "Đã đăng", "post_url": "https://facebook.com/1"})
        self.assertTrue(self.nt.push_publish_result(bai["id"]))
        ma, props = self.client.sua_trang.call_args.args
        self.assertEqual((ma, props["Trạng thái"]), ("p1", {"select": {"name": "Đã đăng"}}))
        self.assertEqual(props["Link bài"], {"url": "https://facebook.com/1"})
        self.assertFalse(self.nt.push_publish_result(self.bai()))

    def test_chay_thu_khong_day_len_notion(self) -> None:
        self.keo(trang())
        self.chay(self.quy_trinh("source_db", "action_publish", ("action_writeback", {"sync_notion": True})))
        self.client.sua_trang.assert_not_called()

    def test_client_doc_het_cac_trang(self) -> None:
        tra = [
            {"data_sources": [{"id": "ds"}]},
            {"results": [1, 2], "has_more": True, "next_cursor": "c"},
            {"results": [3], "has_more": False},
        ]
        with mock.patch.object(NotionClient, "goi", side_effect=tra) as goi:
            self.assertEqual(list(NotionClient("t").doc_database("db")), [1, 2, 3])
        self.assertEqual(goi.call_args.args[:2], ("POST", "/data_sources/ds/query"))


if __name__ == "__main__":
    unittest.main()
