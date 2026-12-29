"""Mẫu lời nhắc đã lưu vẫn tới được AI; không có mẫu thì dùng lời dặn mặc định."""

from __future__ import annotations

import unittest
from unittest import mock

from ho_tro import TestCoRuntime

from harness.ai_viet.khung import HUONG_DAN, KHONG_BIA, BaiViet


class MauLoiNhac(TestCoRuntime):
    def loi_nhac(self, **de_bai) -> str:
        ma = self.store.create_draft("Trà", brief_input="Hộp 100 g", **de_bai)["id"]
        with mock.patch("harness.ai_viet.gia_lap.AiGiaLap.viet", return_value=BaiViet("x")) as viet:
            self.rt.viet_ban_nhap(ma)
        return viet.call_args.args[0]

    def test_mau_va_mac_dinh(self) -> None:
        ma = self.store.create_prompt_template(
            "Vui", system_prompt="Viết thật vui", user_template="Giới thiệu {tieu_de}, nhắc {noi_dung}")["id"]
        nhac = self.loi_nhac(prompt_template_id=ma)
        self.assertIn("Viết thật vui", nhac)
        self.assertIn("Giới thiệu Trà, nhắc Hộp 100 g", nhac)
        self.assertNotIn(HUONG_DAN, nhac)
        self.assertIn(KHONG_BIA, nhac)
        self.assertIn(HUONG_DAN, self.loi_nhac())


if __name__ == "__main__":
    unittest.main()
