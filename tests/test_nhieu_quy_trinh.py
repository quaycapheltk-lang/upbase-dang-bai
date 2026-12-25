"""Nhiều quy trình: tạo, đổi tên, không lẫn vào nhau, không tự chạy."""

from __future__ import annotations

import unittest

from ho_tro import TestCoMayChu


class NhieuQuyTrinh(TestCoMayChu):
    def ds(self) -> list[dict]:
        return self.goi("GET", "/api/workflows")[1]["workflows"]

    def tao(self, name: str = "Bản thứ hai") -> dict:
        code, data = self.goi("POST", "/api/workflows", {"name": name})
        self.assertEqual(code, 201)
        return data["workflow"]

    def test_tao_doi_ten_va_con_sau_khi_tai_lai(self) -> None:
        dau = self.ds()[0]
        moi = self.tao("  Bài   cuối tuần ")
        self.assertEqual(moi["name"], "Bài cuối tuần")
        self.assertEqual(self.goi("PATCH", f"/api/workflows/{moi['id']}", {"name": "Bài lễ"})[0], 200)
        self.assertEqual([w["name"] for w in self.ds()], [dau["name"], "Bài lễ"])
        # Giữ nguyên tên hoặc chỉ đổi chữ hoa của chính nó thì được.
        self.assertEqual(self.goi("PATCH", f"/api/workflows/{moi['id']}", {"name": "BÀI LỄ"})[0], 200)

    def test_sua_quy_trinh_nay_khong_dung_quy_trinh_kia(self) -> None:
        dau, moi = self.ds()[0], self.tao()
        nodes = [n for n in moi["graph"]["nodes"] if n["type"] == "source_db"]
        self.goi("PUT", f"/api/workflows/{moi['id']}", {"graph": {"nodes": nodes}})
        sau = {w["id"]: w for w in self.ds()}
        self.assertEqual(sau[dau["id"]], dau)
        self.assertEqual(len(sau[moi["id"]]["graph"]["nodes"]), 1)

    def test_nhat_ky_dung_quy_trinh(self) -> None:
        dau, moi = self.ds()[0], self.tao()
        run = self.rt.bo_chay.chay(moi["id"])
        self.assertEqual([r["id"] for r in self.goi("GET", f"/api/workflows/{moi['id']}/runs")[1]["runs"]], [run["id"]])
        self.assertEqual(self.goi("GET", f"/api/workflows/{dau['id']}/runs")[1]["runs"], [])

    def test_moi_tao_khong_tu_chay(self) -> None:
        moi = self.tao()
        self.assertEqual(self.rt.hen_gio.kiem_tra(1e9), [])
        self.assertEqual(self.store.list_runs(moi["id"]), [])

    def test_ten_sai(self) -> None:
        self.ds()
        ma = self.tao("Một")["id"]
        for ten in ("", "  ", "x" * 121, "quy trình ĐĂNG bài"):
            with self.subTest(ten=ten[:10]):
                self.assertEqual(self.goi("POST", "/api/workflows", {"name": ten})[0], 400)
                self.assertEqual(self.goi("PATCH", f"/api/workflows/{ma}", {"name": ten})[0], 400)
        self.assertEqual(self.goi("PATCH", "/api/workflows/99", {"name": "Mới"})[0], 404)
        self.assertEqual(len(self.ds()), 2)


if __name__ == "__main__":
    unittest.main()
