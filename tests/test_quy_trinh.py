"""Bộ chạy quy trình, chốt an toàn khi đăng và hẹn giờ."""

from __future__ import annotations

import json
import threading
import unittest
from unittest import mock

from ho_tro import TestCoRuntime

from harness.quy_trinh import DangChay, chuan_hoa_graph, graph_mac_dinh
from meta_client import PublishResult

DANG = ("source_db", "gate_approval", ("action_publish", {"force_dry_run": False}), "action_writeback")


class ChayThu(TestCoRuntime):
    def test_quy_trinh_mac_dinh_voi_nam_bai(self) -> None:
        anh = self.rt.save_uploaded_image("a.png", b"\x89PNG")
        anh1, anh2 = self.bai(image_ref=anh), self.bai(image_ref="https://example.com/a.jpg")
        chu, nhap = self.bai(), self.bai(status="Nháp")
        video = self.bai(image_ref="https://example.com/clip.mp4?x=1")
        tuong_lai = self.bai(phut=60)
        wf = self.store.create_workflow("Mặc định", graph=graph_mac_dinh())["id"]
        run, logs = self.chay(wf)

        self.assertEqual(len(logs), 8)
        self.assertEqual([x["status"] for x in logs], ["skipped", "skipped", "ok", "ok", "ok", "error", "ok", "ok"])
        self.assertEqual(run["status"], "failed")  # video chưa hỗ trợ nên báo lỗi thật, không giả vờ đạt
        trang_thai = {p["id"]: p["status"] for p in self.store.list_posts()}
        self.assertEqual(
            trang_thai,
            {anh1: "Đã đăng", anh2: "Đã đăng", chu: "Đã đăng", nhap: "Nháp", video: "Lỗi", tuong_lai: "Đã duyệt"},
        )
        _, logs2 = self.chay(wf)
        self.assertEqual(json.loads(logs2[5]["output_json"])["du_lieu"]["chi_tiet"], [])

    def test_bo_cong_duyet_van_khong_dang_bai_nhap(self) -> None:
        nhap = self.bai(status="Nháp")
        self.chay(self.quy_trinh(("source_db", {"only_due": False}), "action_publish", "action_writeback"))
        self.assertEqual(self.store.get_post(nhap)["status"], "Nháp")

    def test_buoc_hong_thi_dung_cac_buoc_sau(self) -> None:
        self.bai()
        with mock.patch.object(self.store, "list_posts", side_effect=RuntimeError("DB hỏng")), self.assertLogs(level="ERROR"):
            run, logs = self.chay(self.quy_trinh(*DANG))
        self.assertEqual([x["status"] for x in logs], ["error", "skipped", "skipped", "skipped"])
        self.assertEqual(logs[0]["error_message"], "DB hỏng")
        self.assertEqual(run["status"], "failed")

    def test_ung_dung_chay_thu_thi_khong_the_xin_dang_that(self) -> None:
        self.bai()
        self.rt.dang_bai.publisher = mock.Mock(return_value=PublishResult(True, "x"))
        run, _ = self.chay(self.quy_trinh(*DANG), dry_run=False)
        self.assertEqual(run["dry_run"], 1)
        self.assertTrue(self.rt.dang_bai.publisher.call_args.kwargs["dry_run"])

    def test_khong_chay_hai_luot_cung_luc(self) -> None:
        wf, cho = self.quy_trinh("source_db"), threading.Event()
        with mock.patch.object(self.store, "list_posts", side_effect=lambda: cho.wait(5) and []):
            _, thread = self.rt.bo_chay.bat_dau(wf)
            with self.assertRaises(DangChay):
                self.rt.bo_chay.bat_dau(wf)
            cho.set()
            thread.join()
        self.assertEqual(self.chay(wf)[0]["status"], "success")

    def test_hen_gio_theo_chu_ky(self) -> None:
        self.quy_trinh(("trigger_schedule", {}, False))
        wf = self.quy_trinh(("trigger_schedule", {"interval_seconds": 60}))
        def tick(t):
            runs = self.rt.hen_gio.kiem_tra(t)
            while self.rt.bo_chay._lock.locked():
                threading.Event().wait(0.01)
            return [self.store.get_run(r)["workflow_id"] for r in runs]
        self.assertEqual([tick(0), tick(30), tick(61)], [[wf], [], [wf]])

    def test_kiem_tra_quy_trinh_truoc_khi_luu(self) -> None:
        for nodes in (
            None,
            [{"id": "a", "type": "xoa_het"}],
            [{"id": "a", "type": "source_db"}, {"id": "a", "type": "source_db"}],
            [{"id": "a", "type": "source_db", "config": {"limit": "nhiều"}}],
            [{"id": "a", "type": "trigger_schedule", "config": {"interval_seconds": 1}}],
            [{"id": "a", "type": "action_publish", "config": {"force_dry_run": "false"}}],
        ):
            with self.subTest(nodes=nodes), self.assertRaises(ValueError):
                chuan_hoa_graph({"nodes": nodes})

    def test_don_luot_bi_ngat(self) -> None:
        run = self.store.create_workflow_run(self.quy_trinh("source_db"))
        self.store.recover_interrupted()
        self.assertEqual(self.store.get_run(run["id"])["status"], "failed")


class DangThatGiaLap(TestCoRuntime):
    """Ứng dụng bật đăng thật nhưng Meta được thay bằng hàm giả."""

    dry_run = False

    def setUp(self) -> None:
        super().setUp()
        self.meta = self.rt.dang_bai.publisher = mock.Mock(
            side_effect=lambda **k: PublishResult(True, f"https://facebook.com/{k['post_id']}", dry_run=k["dry_run"])
        )

    def test_nut_chay_thu_khong_lam_mat_luot_dang_that(self) -> None:
        b = self.bai()
        wf = self.quy_trinh(*DANG)
        self.chay(wf)
        self.assertEqual(self.store.get_post(b)["status"], "Đã duyệt")
        self.chay(wf, dry_run=False)
        self.assertEqual([c.kwargs["dry_run"] for c in self.meta.call_args_list], [True, False])
        self.assertEqual(self.store.get_post(b)["status"], "Đã đăng")

    def test_tat_buoc_ghi_van_khong_dang_trung(self) -> None:
        self.bai()
        wf = self.quy_trinh(*DANG[:3])
        self.chay(wf, dry_run=False)
        self.chay(wf, dry_run=False)
        self.assertEqual(self.meta.call_count, 1)

    def test_bi_ngat_giua_chung_thi_cho_nguoi_duyet_lai(self) -> None:
        b = self.bai()
        self.assertTrue(self.store.claim_post(b, "luot-cu"))
        self.rt.run_due_posts()
        self.chay(self.quy_trinh(*DANG), dry_run=False)
        self.meta.assert_not_called()
        self.store.update_post(b, {"status": "Nháp"})
        self.store.update_post(b, {"status": "Đã duyệt"})
        self.rt.run_due_posts()
        self.assertEqual(self.meta.call_count, 1)

    def test_buoc_dang_mac_dinh_luon_chay_thu(self) -> None:
        self.bai()
        self.chay(self.store.create_workflow("Mặc định", graph=graph_mac_dinh())["id"], dry_run=False)
        self.assertTrue(self.meta.call_args.kwargs["dry_run"])


if __name__ == "__main__":
    unittest.main()
