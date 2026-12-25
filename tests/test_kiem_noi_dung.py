"""Bước kiểm tra nội dung và chốt không đăng thật bài giả lập."""

from __future__ import annotations

import json
import unicodedata
import unittest
from unittest import mock

from ho_tro import TestCoRuntime

from harness.buoc import CAC_BUOC
from harness.buoc.kiem_noi_dung import ly_do_chan


class LyDoChan(unittest.TestCase):
    def test_do_dai(self) -> None:
        self.assertEqual(ly_do_chan("a" * 20, 20, ""), [])
        self.assertIn("quá ngắn (3 ký tự", ly_do_chan("  abc \n\n ", 20, "")[0])

    def test_tu_cam_nguyen_tu_khong_ke_hoa_thuong_va_kieu_dau(self) -> None:
        self.assertEqual(ly_do_chan("Đồ cho trẻ em", 0, "rẻ, , sale"), [])
        self.assertEqual(ly_do_chan("GIÁ  RẺ nhất!", 0, "giá rẻ, sale"), ["có từ cấm: giá rẻ"])
        self.assertTrue(ly_do_chan(unicodedata.normalize("NFD", "Giá rẻ"), 0, "giá rẻ"))
        self.assertTrue(ly_do_chan("Giảm 50% (hôm nay)", 0, "50%"))

    def test_chu_gia_lap(self) -> None:
        self.assertEqual(ly_do_chan("x [giả lập] y", 0, ""), ["còn chữ [GIẢ LẬP]"])


class KiemNoiDung(TestCoRuntime):
    def test_bai_dat_di_tiep_bai_hong_bi_chan(self) -> None:
        dat = self.bai("Trà sen thơm nhẹ, uống lúc nào cũng hợp.")
        ngan = self.bai("Ngắn")
        cam = self.bai("Cam kết khỏi bệnh sau ba ngày dùng thử")
        gia = self.bai("[GIẢ LẬP] Bài viết mẫu cho: Trà sen")
        run, logs = self.chay(
            self.quy_trinh("source_db", ("check_content", {"tu_cam": "khỏi bệnh"}), "action_publish", "action_writeback")
        )
        self.assertEqual(run["status"], "success")
        out = json.loads(logs[1]["output_json"])
        self.assertEqual(out["du_lieu"]["di_tiep"], [dat])
        self.assertIn("1 bài đạt, chặn 3 bài", out["thong_bao"])
        for ma, chu in ((ngan, "quá ngắn"), (cam, "khỏi bệnh"), (gia, "[GIẢ LẬP]")):
            self.assertRegex(out["thong_bao"], rf"Bài #{ma}: .*{chu.replace('[', '.').replace(']', '.')}")
            self.assertEqual(self.store.get_post(ma)["status"], "Đã duyệt")
        self.assertEqual(self.store.get_post(dat)["status"], "Đã đăng")

    def test_chinh_duoc_tren_giao_dien(self) -> None:
        mo_ta = CAC_BUOC["check_content"].mo_ta_json()
        self.assertEqual([t["ten"] for t in mo_ta["truong"]], ["do_dai_toi_thieu", "tu_cam"])
        with self.assertRaises(ValueError):
            CAC_BUOC["check_content"].chuan_hoa_cau_hinh({"tu_cam": "x" * 2001})


class KhongDangThatBaiGiaLap(TestCoRuntime):
    dry_run = False

    def test_chan_truoc_khi_goi_meta(self) -> None:
        ma = self.bai("[GIẢ LẬP] Bài viết mẫu")
        self.rt.dang_bai.publisher = mock.Mock()
        self.assertFalse(self.rt.dang_bai.dang_mot_bai(ma, dry_run=False)["ok"])
        self.rt.dang_bai.publisher.assert_not_called()
        bai = self.store.get_post(ma)
        self.assertEqual((bai["status"], bai["idempotency_key"]), ("Lỗi", ""))
        self.assertIn("[GIẢ LẬP]", bai["error_note"])


if __name__ == "__main__":
    unittest.main()
