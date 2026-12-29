"""Quy trình đăng cố định: lên lịch, đến giờ người dùng bấm nút, ghi kết quả."""

from __future__ import annotations

import threading
import unittest
from unittest import mock

from ho_tro import TestCoMayChu, TestCoRuntime, gio

from meta_client import PublishResult


class LenLich(TestCoMayChu):
    def nhap(self) -> int:
        return self.rt.viet_ban_nhap(self.store.create_draft("Trà")["id"])["id"]

    def len_lich(self, ma: int, chu: str, luc: str):
        return self.goi("POST", f"/api/viet/{ma}/len-lich", {"noi_dung": chu, "scheduled_at": luc})

    def test_len_lich_khong_dang_roi_doi_gio(self) -> None:
        ma = self.nhap()
        self.rt.dang_bai.publisher = mock.Mock()
        code, kq = self.len_lich(ma, "Chữ đang thấy", gio(-5))
        self.assertEqual((code, kq["post"]["status"], kq["post"]["content"]), (200, "Đã duyệt", "Chữ đang thấy"))
        code, kq = self.len_lich(ma, "Chữ mới", gio(60))
        self.assertEqual((code, kq["post"]["scheduled_at"], kq["post"]["content"]), (200, gio(60), "Chữ mới"))
        self.assertEqual(len(self.store.list_posts()), 1)
        self.rt.dang_bai.publisher.assert_not_called()

    def test_gio_sai_thi_khong_doi_gi(self) -> None:
        ma = self.nhap()
        truoc = self.store.get_draft(ma)
        for luc in ("", "mai"):
            self.assertEqual(self.len_lich(ma, "x", luc)[0], 400)
        self.assertEqual(self.store.get_draft(ma), truoc)
        self.assertEqual(self.store.list_posts(), [])

    def test_bai_da_dang_khong_len_lich_lai(self) -> None:
        ma = self.nhap()
        self.goi("POST", f"/api/viet/{ma}/dang", {"noi_dung": "a"})
        self.assertEqual(self.len_lich(ma, "b", gio(60))[0], 400)
        self.assertEqual(self.len_lich(99, "b", gio(60))[0], 404)


class QuyTrinhDang(TestCoRuntime):
    def test_mo_ung_dung_khong_tu_dang(self) -> None:
        ma = self.bai()
        truoc = threading.active_count()
        self.rt.khoi_dong()
        self.assertEqual(threading.active_count(), truoc)
        self.assertEqual(self.store.get_post(ma)["status"], "Đã duyệt")

    def test_chi_bai_da_duyet_va_den_gio(self) -> None:
        dung, _, _, loi = self.bai(), self.bai(phut=60), self.bai(status="Nháp"), self.bai("")
        kq = self.rt.run_due_posts()
        self.assertEqual({x["id"]: x["status"] for x in kq["processed"]}, {dung: "Đã đăng", loi: "Lỗi"})
        run_id = self.store.bao_cao_agent(1)["runs"][0]
        self.assertEqual((run_id["status"], run_id["total"]), ("failed", 1))
        self.assertEqual(sorted(x["status"] for x in self.store.list_step_logs(1)), ["error", "ok"])

    def test_khong_co_bai_thi_khong_ghi_luot(self) -> None:
        self.rt.run_due_posts()
        self.assertEqual(self.store.bao_cao_agent(1)["runs"], [])


class DangThat(TestCoRuntime):
    dry_run = False

    def test_chan_bai_gia_lap_truoc_khi_goi_meta(self) -> None:
        ma = self.bai("[GIẢ LẬP] Bài viết mẫu")
        self.rt.dang_bai.publisher = mock.Mock()
        self.assertFalse(self.rt.dang_bai.dang_mot_bai(ma, dry_run=False)["ok"])
        self.rt.dang_bai.publisher.assert_not_called()
        bai = self.store.get_post(ma)
        self.assertEqual((bai["status"], bai["idempotency_key"]), ("Lỗi", ""))
        self.assertIn("[GIẢ LẬP]", bai["error_note"])

    def test_bam_nhieu_lan_cung_luc_chi_dang_mot_lan(self) -> None:
        self.bai()
        self.rt.dang_bai.publisher = mock.Mock(return_value=PublishResult(ok=True, post_url="https://facebook.com/1_2"))
        luong = [threading.Thread(target=self.rt.run_due_posts) for _ in range(4)]
        for t in luong:
            t.start()
        for t in luong:
            t.join()
        self.assertEqual(self.rt.dang_bai.publisher.call_count, 1)

    def test_bi_ngat_giua_chung_thi_khong_dang_lai(self) -> None:
        self.bai()
        self.rt.dang_bai.publisher = mock.Mock(side_effect=KeyboardInterrupt)
        with self.assertRaises(KeyboardInterrupt):
            self.rt.run_due_posts()
        self.rt.khoi_dong()
        self.rt.run_due_posts()
        self.assertEqual(self.rt.dang_bai.publisher.call_count, 1)


if __name__ == "__main__":
    unittest.main()
