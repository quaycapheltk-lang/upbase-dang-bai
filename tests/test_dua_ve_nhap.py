"""Đưa bài chạy thử về Nháp; bài đăng thật thì tuyệt đối không."""

from __future__ import annotations

import unittest

from ho_tro import TestCoMayChu


class DuaVeNhap(TestCoMayChu):
    def test_bai_chay_thu_ve_nhap_roi_chay_thu_lai(self) -> None:
        b = self.bai()
        self.rt.run_due_posts()
        code, data = self.goi("POST", f"/api/posts/{b}/ve-nhap")
        self.assertEqual(code, 200)
        self.assertEqual(
            {k: data["post"][k] for k in ("status", "post_url", "error_note", "approved_by")},
            {"status": "Nháp", "post_url": "", "error_note": "", "approved_by": ""},
        )
        self.assertEqual(self.rt.run_due_posts()["due_count"], 0)  # chưa duyệt lại thì chưa chạy
        self.assertEqual(self.goi("PATCH", f"/api/posts/{b}", {"status": "Đã duyệt"})[0], 200)
        self.assertEqual(self.rt.run_due_posts()["due_count"], 1)
        self.assertIn("dry-run", self.store.get_post(b)["post_url"])

    def test_bai_that_bi_tu_choi_ke_ca_goi_thang_api(self) -> None:
        for link in ("https://www.facebook.com/123_1", "https://www.facebook.com/x?next=https://facebook.com/dry-run/", ""):
            with self.subTest(link=link):
                b = self.bai()
                self.store.update_post(b, {"status": "Đã đăng", "post_url": link})
                truoc = self.store.get_post(b)
                self.assertEqual(self.goi("POST", f"/api/posts/{b}/ve-nhap")[0], 400)
                # Đường vòng: tự xoá link, tự ghi link giả hoặc tự đổi trạng thái.
                for body in ({"status": "Nháp"}, {"post_url": ""}, {"post_url": "https://facebook.com/dry-run/1"}):
                    self.assertEqual(self.goi("PATCH", f"/api/posts/{b}", body)[0], 400)
                self.assertEqual(self.store.get_post(b), truoc)

    def test_bai_chua_dang_va_khong_ton_tai(self) -> None:
        self.assertEqual(self.goi("POST", f"/api/posts/{self.bai()}/ve-nhap")[0], 400)
        self.assertEqual(self.goi("POST", "/api/posts/999/ve-nhap")[0], 404)

    def test_khong_tu_ghi_trang_thai_da_dang(self) -> None:
        self.assertEqual(self.goi("PATCH", f"/api/posts/{self.bai()}", {"status": "Đã đăng"})[0], 400)
        self.assertEqual(self.goi("POST", "/api/posts", {"content": "x", "status": "Đã đăng"})[0], 400)


if __name__ == "__main__":
    unittest.main()
