"""Kho ảnh có thẻ và AI tự ghép ảnh khi viết bài."""

from __future__ import annotations

import json
import time
import unittest
from unittest import mock

from ho_tro import TestCoMayChu, gio

from harness.ai_viet.chon_anh import chot_anh, loc_anh, loi_nhac_chon_anh
from harness.ai_viet.khung import BaiViet, doc_ket_qua
from harness.ai_viet.gia_lap import AiGiaLap


def anh(ma: int, ten: str, the: str = "") -> dict:
    return {"id": ma, "name": ten, "product_tag": the, "local_path": f"{ma}.png"}


class LocAnhTest(unittest.TestCase):
    def ma(self, kho, de_bai, luot=0):
        return [a["id"] for a in loc_anh(kho, de_bai, luot)]

    def test_loc_theo_the_va_ten(self):
        kho = [anh(1, "generated-image.png"), anh(2, "a.png", "Tết"), anh(3, "thach-okinawa.png"), anh(4, "b.png", "thạch Okinawa, Tết")]
        self.assertEqual(self.ma(kho, "Thạch Okinawa đãi khách dịp Tết"), [4, 2, 3])
        self.assertEqual(self.ma(kho, "thach okinawa"), [4, 3])
        self.assertEqual(self.ma(kho, "Generated image đẹp"), [])

    def test_khong_khop_nham_dau_hay_giua_tu(self):
        kho = [anh(1, "a.png", "dâu"), anh(2, "b.png", "trà")]
        self.assertEqual(self.ma(kho, "Lần đầu mở cửa hàng, trả lời khách"), [])

    def test_loat_bai_xoay_vong_anh_ngang_diem(self):
        kho = [anh(1, "a.png", "thạch"), anh(2, "b.png", "thạch")]
        self.assertEqual([self.ma(kho, "thạch", i)[0] for i in range(3)], [2, 1, 2])

    def test_chi_nhan_ma_co_trong_danh_sach(self):
        goi_y = loc_anh([anh(1, "a.png", "thạch"), anh(2, "b.png", "thạch")], "thạch")
        self.assertEqual(chot_anh(goi_y, 1)["id"], 1)
        self.assertIsNone(chot_anh(goi_y, 99))
        self.assertIsNone(chot_anh(goi_y, 0))
        self.assertEqual(chot_anh(goi_y, None)["id"], 2)
        self.assertIsNone(chot_anh([], None))
        self.assertEqual(loi_nhac_chon_anh([]), "")

    def test_doc_ma_anh_tu_cau_tra_loi(self):
        for gia_tri, mong in (("3", 3), ('"#ảnh-3"', 3), ("null", 0)):
            self.assertEqual(doc_ket_qua(f'{{"caption": "x", "anh_id": {gia_tri}}}').anh_id, mong)
        self.assertIsNone(doc_ket_qua('{"caption": "x"}').anh_id)


class KhoAnhVaVietTest(TestCoMayChu):
    def viet(self, chu_de, **kw):
        _, data = self.goi("POST", "/api/viet", {"yeu_cau": chu_de, **kw})
        for _ in range(200):
            if not self.rt.cho_viet:
                break
            time.sleep(0.02)
        bai = {b["id"]: b for b in self.goi("GET", "/api/viet")[1]["bai"]}
        return [bai[i] for i in data["ids"]]

    def test_sua_the_va_ten(self):
        ma = self.store.create_asset("a.png", local_path="a.png")["id"]
        status, data = self.goi("PATCH", f"/api/assets/{ma}", {"the": "#Tết, thạch  dâu,tết", "ten": "Đĩa thạch"})
        self.assertEqual((status, data["asset"]["product_tag"], data["asset"]["name"]), (200, "Tết, thạch dâu", "Đĩa thạch"))
        self.assertEqual(self.goi("PATCH", f"/api/assets/{ma}", {"ten": " "})[0], 400)
        self.assertEqual(self.goi("PATCH", f"/api/assets/{ma}", {"the": "x" * 41})[0], 400)
        self.assertEqual(self.goi("PATCH", "/api/assets/999", {"the": "x"})[0], 404)

    def test_ai_ghep_anh_hop_de_bai(self):
        self.store.create_asset("khac.png", local_path="khac.png", product_tag="cà phê")
        a = self.store.create_asset("a.png", local_path="a.png", product_tag="thạch")
        with mock.patch.object(AiGiaLap, "viet", return_value=BaiViet("Bài", anh_id=a["id"])) as goi_ai:
            bai, = self.viet("Thạch mát lạnh")
        self.assertIn(f"- {a['id']}: a.png; thẻ: thạch", goi_ai.call_args[0][0])
        self.assertNotIn("cà phê", goi_ai.call_args[0][0])
        self.assertEqual((bai["anh"], bai["trang_thai"]), ("a.png", "Nháp"))
        self.assertIn(f"#ảnh-{a['id']} theo thẻ thạch", bai["ghi_chu_anh"])
        # Người dùng bỏ ảnh rồi nhờ AI sửa chữ: ảnh không tự quay lại.
        self.goi("PATCH", f"/api/viet/{bai['id']}/nhap", {"noi_dung": "Bài", "image_ref": ""})
        self.goi("POST", f"/api/viet/{bai['id']}/sua", {"noi_dung": "Bài", "loi_dan": "Ngắn hơn"})
        sau = self.goi("GET", "/api/viet")[1]["bai"][0]
        self.assertEqual((sau["anh"], sau["ghi_chu_anh"]), ("", ""))

    def test_khong_hop_thi_de_trong_va_ma_chi_dinh_duoc_uu_tien(self):
        a = self.store.create_asset("a.png", local_path="a.png", product_tag="thạch")
        b = self.store.create_asset("b.png", local_path="b.png")
        self.assertEqual(self.viet("Cà phê sáng")[0]["anh"], "")
        self.assertEqual(self.viet(f"Thạch #ảnh-{b['id']}")[0]["anh"], "b.png")
        self.assertEqual({x["anh"] for x in self.viet("Thạch", so_bai=3)}, {a["local_path"]})

    def test_bai_da_duyet_ve_nhap_giu_nguyen_chu_va_anh(self):
        d = self.store.create_draft("T", status="Chờ duyệt")
        _, data = self.goi("POST", f"/api/viet/{d['id']}/len-lich", {"noi_dung": "Chữ", "image_ref": "a.png", "scheduled_at": gio(60)})
        self.goi("PATCH", f"/api/posts/{data['post']['id']}", {"status": "Nháp"})
        bai = self.goi("GET", "/api/viet")[1]["bai"][0]
        self.assertEqual((bai["trang_thai"], bai["chu"], bai["anh"], bai["sua_duoc"]), ("Nháp", "Chữ", "a.png", True))
        self.assertEqual(json.loads(self.store.get_draft(d["id"])["asset_ids_json"]), [])


if __name__ == "__main__":
    unittest.main()
