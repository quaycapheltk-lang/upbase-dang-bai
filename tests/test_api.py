"""API qua HTTP thật trên máy (cổng tạm)."""

from __future__ import annotations

import unittest

from ho_tro import TestCoMayChu, gio


class Api(TestCoMayChu):
    def test_khong_con_trang_quy_trinh_va_duyet_nhap(self) -> None:
        for trang in ("/quy-trinh", "/ban-nhap", "/api/workflows", "/api/loai-buoc", "/api/drafts", "/api/templates"):
            self.assertEqual(self.goi("GET", trang)[0], 404, trang)

    def test_xoa_ban_nhap(self) -> None:
        ma = self.store.create_draft("Trà")["id"]
        self.assertEqual(self.goi("DELETE", f"/api/viet/{ma}")[0], 200)
        self.assertEqual(self.goi("DELETE", f"/api/viet/{ma}")[0], 404)
        ma = self.store.create_draft("Trà")["id"]
        self.rt.viet_ban_nhap(ma)
        self.store.approve_draft(ma, scheduled_at=gio(60), reviewer="Lan")
        self.assertEqual(self.goi("DELETE", f"/api/viet/{ma}")[0], 400)

    def test_chan_trang_la_va_doc_file_ngoai(self) -> None:
        self.assertEqual(self.goi("POST", "/api/run-due", headers={"Origin": "https://la.example"})[0], 403)
        self.assertEqual(self.goi("POST", "/api/run-due", headers={"Origin": self.url})[0], 200)
        for path in ("/static/../app.py", "/static/%2e%2e/app.py", "/uploads/%2e%2e/data/posts.db"):
            self.assertEqual(self.goi("GET", path)[0], 404)


if __name__ == "__main__":
    unittest.main()
