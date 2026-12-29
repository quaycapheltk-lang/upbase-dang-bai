"""Quy trình đăng cố định: lên lịch, bộ hẹn giờ tự đăng khi đến giờ, ghi kết quả."""

from __future__ import annotations

import threading
import time
import unittest
from unittest import mock

from ho_tro import TestCoMayChu, TestCoRuntime, gio

from harness.hen_gio import BoHenGio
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


class BaoVeBaiDangGui(TestCoMayChu):
    def test_bai_dang_gui_khong_the_sua_hoac_xoa(self) -> None:
        ma = self.bai("Chữ đã duyệt")
        path = f"/api/posts/{ma}"

        def dang(**tham_so):
            self.assertEqual(self.goi("PATCH", path, {"content": "Chữ khác"})[0], 400)
            self.assertEqual(self.goi("PATCH", path, {"status": "Nháp"})[0], 400)
            self.assertEqual(self.goi("DELETE", path)[0], 400)
            self.assertEqual(tham_so["content"], "Chữ đã duyệt")
            return PublishResult(ok=True)

        self.rt.dang_bai.publisher = dang
        self.assertTrue(self.rt.dang_bai.dang_mot_bai(ma, dry_run=True)["ok"])


class QuyTrinhDang(TestCoRuntime):
    def test_khoi_dong_khong_tu_bat_hen_gio(self) -> None:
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

    def test_chay_thu_dong_thoi_khong_dang_trung(self) -> None:
        self.bai()
        self.rt.dang_bai.publisher = mock.Mock(return_value=PublishResult(ok=True, post_url="https://facebook.com/dry-run/page/posts/1"))
        luong = [threading.Thread(target=self.rt.run_due_posts) for _ in range(4)]
        for t in luong:
            t.start()
        for t in luong:
            t.join()
        self.assertEqual(self.rt.dang_bai.publisher.call_count, 1)

    def test_bai_vua_doi_gio_luc_giu_cho_khong_dang_som(self) -> None:
        ma = self.bai()
        self.rt.dang_bai.publisher = mock.Mock()
        claim = self.store.claim_post

        def doi_gio(*args, **kwargs):
            self.store.update_post(ma, {"scheduled_at": gio(60)})
            return claim(*args, **kwargs)

        for dry_run in (True, False):
            with self.subTest(dry_run=dry_run), mock.patch.object(self.store, "claim_post", side_effect=doi_gio):
                self.store.update_post(ma, {"scheduled_at": gio(-5)})
                self.assertTrue(self.rt.dang_bai.dang_mot_bai(ma, dry_run=dry_run)["skipped"])
        self.rt.dang_bai.publisher.assert_not_called()

    def test_mo_lai_sau_khi_luot_chay_thu_bi_ngat(self) -> None:
        ma = self.bai()
        self.rt.dang_bai.publisher = mock.Mock(side_effect=RuntimeError("Ứng dụng tắt giữa lượt đăng"))
        with self.assertRaises(RuntimeError):
            self.rt.run_due_posts()
        self.assertEqual(self.store.find_due_posts(), [])
        ma_that = self.bai()
        self.store.claim_post(ma_that, "dang-that-chua-biet-ket-qua")

        self.rt.khoi_dong()
        self.rt.dang_bai.publisher = mock.Mock(return_value=PublishResult(ok=True))
        self.assertEqual([b["id"] for b in self.rt.run_due_posts()["processed"]], [ma])
        self.assertEqual(self.store.get_post(ma_that)["status"], "Đã duyệt")
        self.assertTrue(self.store.get_post(ma_that)["idempotency_key"])


class HenGio(TestCoRuntime):
    def test_tu_dang_bai_den_gio_khong_dung_bai_tuong_lai(self) -> None:
        dung, sau = self.bai(), self.bai(phut=60)
        bo = BoHenGio(self.rt, chu_ky=60, ghi=lambda _: None)
        kq = bo.chay_mot_luot()
        self.assertEqual({x["id"]: x["status"] for x in kq["processed"]}, {dung: "Đã đăng"})
        self.assertEqual(self.store.get_post(sau)["status"], "Đã duyệt")

    def test_hai_luot_lien_tiep_khong_dang_hai_lan(self) -> None:
        self.bai()
        bo = BoHenGio(self.rt, ghi=lambda _: None)
        self.rt.dang_bai.publisher = mock.Mock(return_value=PublishResult(ok=True, post_url="https://facebook.com/1_2"))
        bo.chay_mot_luot()
        bo.chay_mot_luot()
        self.assertEqual(self.rt.dang_bai.publisher.call_count, 1)

    def test_loi_mot_luot_khong_lam_chet_bo_hen_gio(self) -> None:
        dong = []
        bo = BoHenGio(self.rt, ghi=dong.append)
        with mock.patch.object(self.rt, "run_due_posts", side_effect=RuntimeError("hỏng")):
            self.assertIsNone(bo.chay_mot_luot())
        self.assertTrue(any("hỏng" in x for x in dong))

    def test_bat_dau_va_dung_luong_nen(self) -> None:
        ma = self.bai()
        bo = BoHenGio(self.rt, chu_ky=0.05, ghi=lambda _: None)
        bo.bat_dau()
        for _ in range(100):
            if self.store.get_post(ma)["status"] == "Đã đăng":
                break
            time.sleep(0.02)
        bo.dung()
        self.assertEqual(self.store.get_post(ma)["status"], "Đã đăng")
        self.assertFalse(any(t.name == "hen-gio-dang-bai" and t.is_alive() for t in threading.enumerate()))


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

    def test_mat_mang_thi_giu_bai_cho_luot_sau(self) -> None:
        bai = self.bai()
        self.rt.dang_bai.publisher = mock.Mock(return_value=PublishResult(ok=True, post_url="https://facebook.com/1_2"))
        with mock.patch.object(self.rt, "dry_run", False), mock.patch("harness.runtime.co_mang", side_effect=[False, True]):
            self.assertEqual(self.rt.run_due_posts()["due_count"], 0)
            self.assertEqual(self.store.get_post(bai)["status"], "Đã duyệt")
            self.assertEqual(self.rt.run_due_posts()["due_count"], 1)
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
