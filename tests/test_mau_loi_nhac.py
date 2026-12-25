"""Mẫu lời nhắc: thêm, sửa, tắt, chọn cho đề bài và có mặt trong lời nhắc gửi AI."""

from __future__ import annotations

import unittest
from unittest import mock

from ho_tro import TestCoMayChu

from harness.ai_viet.khung import HUONG_DAN, KHONG_BIA, BaiViet


class MauLoiNhac(TestCoMayChu):
    def mau(self, **kw) -> int:
        return self.goi("POST", "/api/templates", {"name": "Vui", "system_prompt": "Viết thật vui", **kw})[1]["template"]["id"]

    def loi_nhac(self, **de_bai) -> str:
        """Tạo đề bài qua API, cho AI giả viết, trả về lời nhắc AI nhận được."""
        code, data = self.goi("POST", "/api/drafts", {"brief_title": "Trà", "brief_input": "Hộp 100 g", **de_bai})
        self.assertEqual(code, 201)
        with mock.patch("harness.ai_viet.gia_lap.AiGiaLap.viet", return_value=BaiViet("x")) as viet:
            self.rt.viet_ban_nhap(data["draft"]["id"])
        return viet.call_args.args[0]

    def test_loi_dan_trong_mau_den_duoc_ai(self) -> None:
        ma = self.mau(user_template="Giới thiệu {tieu_de}, nhắc {noi_dung}")
        nhac = self.loi_nhac(prompt_template_id=ma)
        self.assertIn("Viết thật vui", nhac)
        self.assertIn("Giới thiệu Trà, nhắc Hộp 100 g", nhac)
        self.assertNotIn(HUONG_DAN, nhac)
        self.assertIn(KHONG_BIA, nhac)

    def test_khong_chon_thi_dung_mac_dinh(self) -> None:
        self.mau()
        nhac = self.loi_nhac()
        self.assertIn(HUONG_DAN, nhac)
        self.assertNotIn("Viết thật vui", nhac)

    def test_sua_va_tat(self) -> None:
        ma = self.mau()
        self.assertEqual(self.goi("PATCH", f"/api/templates/{ma}", {"system_prompt": "Viết nghiêm túc"})[0], 200)
        self.assertIn("Viết nghiêm túc", self.loi_nhac(prompt_template_id=ma))
        dang_dung = self.store.create_draft("Đề", prompt_template_id=ma)["id"]
        self.assertEqual(self.goi("PATCH", f"/api/templates/{ma}", {"is_active": False})[0], 200)
        self.assertEqual(self.goi("GET", "/api/templates")[1]["templates"][0]["is_active"], 0)
        self.assertEqual(self.goi("POST", "/api/drafts", {"brief_title": "Trà", "prompt_template_id": ma})[0], 400)
        # Đề bài đã chọn mẫu này từ trước vẫn sửa được các ô khác.
        code, _ = self.goi("PATCH", f"/api/drafts/{dang_dung}", {"brief_title": "Đề mới", "prompt_template_id": ma})
        self.assertEqual(code, 200)

    def test_doi_mau_cua_de_bai(self) -> None:
        ma, d = self.mau(), self.store.create_draft("Đề")["id"]
        self.goi("PATCH", f"/api/drafts/{d}", {"prompt_template_id": str(ma)})
        self.assertEqual(self.store.get_draft(d)["prompt_template_id"], ma)
        self.goi("PATCH", f"/api/drafts/{d}", {"prompt_template_id": None})
        self.assertIsNone(self.store.get_draft(d)["prompt_template_id"])

    def test_du_lieu_sai(self) -> None:
        for body in ({"name": " ", "system_prompt": "x"}, {"name": "x"}, {"name": "x", "system_prompt": "y" * 8001}):
            self.assertEqual(self.goi("POST", "/api/templates", body)[0], 400)
        ma = self.mau()
        self.assertEqual(self.goi("PATCH", f"/api/templates/{ma}", {"system_prompt": ""})[0], 400)
        self.assertEqual(self.goi("PATCH", "/api/templates/99", {"name": "x"})[0], 404)
        for sai in (99, "abc"):
            self.assertEqual(self.goi("POST", "/api/drafts", {"brief_title": "x", "prompt_template_id": sai})[0], 400)


if __name__ == "__main__":
    unittest.main()
