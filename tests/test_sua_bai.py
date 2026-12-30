"""Sửa bài, tải file riêng và mở ứng dụng khi cổng bận."""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from ho_tro import TestCoMayChu


class SuaBai(TestCoMayChu):
    def test_doi_noi_dung_bai_da_duyet_thi_phai_duyet_lai(self) -> None:
        ma = self.bai("Cũ", approved_by="Lan")
        code, data = self.goi("PATCH", f"/api/posts/{ma}", {"content": "Cũ", "scheduled_at": "2030-01-01T08:00"})
        self.assertEqual((code, data["post"]["status"]), (200, "Đã duyệt"))
        for sua in ({"content": "Mới"}, {"image_ref": "https://vi.du/a.png", "status": "Đã duyệt"}):
            self.goi("PATCH", f"/api/posts/{ma}", {"status": "Đã duyệt"})
            post = self.goi("PATCH", f"/api/posts/{ma}", sua)[1]["post"]
            self.assertEqual((post["status"], post["approved_by"]), ("Nháp", ""))

    def test_khong_doi_bai_da_duyet_ve_gio_da_qua(self) -> None:
        ma = self.bai()
        self.goi("PATCH", f"/api/posts/{ma}", {"scheduled_at": "2030-01-01 08:00"})
        self.assertEqual(self.goi("PATCH", f"/api/posts/{ma}", {"scheduled_at": "2020-01-01 08:00"})[0], 400)
        self.assertEqual(self.store.get_post(ma)["scheduled_at"], "2030-01-01 08:00")
        self.assertEqual(self.goi("PATCH", f"/api/posts/{ma}", {"status": "Nháp", "scheduled_at": "2020-01-01 08:00"})[0], 200)

    def test_khong_nhan_noi_dung_trong(self) -> None:
        ma = self.bai()
        self.assertEqual(self.goi("PATCH", f"/api/posts/{ma}", {"content": " "})[0], 400)
        self.assertEqual(self.goi("POST", "/api/posts", {"content": "", "scheduled_at": "2030-01-01 08:00"})[0], 400)

    def gui_file(self, ten: str, raw: bytes) -> int:
        body = b'--x\r\nContent-Disposition: form-data; name="file"; filename="%s"\r\n\r\n%s\r\n--x--\r\n' % (ten.encode(), raw)
        req = urllib.request.Request(
            self.url + "/api/uploads", data=body, headers={"Content-Type": "multipart/form-data; boundary=x"}
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status
        except urllib.error.HTTPError as exc:
            with exc:
                return exc.code

    def test_tai_file(self) -> None:
        self.assertEqual(self.gui_file("a.png", b"anh"), 201)
        self.assertEqual([p.read_bytes() for p in self.rt.uploads_dir.iterdir()], [b"anh"])
        self.assertEqual(self.gui_file("a.exe", b"x"), 400)
        self.assertEqual(self.gui_file("a.png", b""), 400)

    def test_cong_ban_thi_bao_de_hieu(self) -> None:
        cong = self.server.server_address[1]
        ma = (
            "import sys, app; from pathlib import Path; from unittest import mock\n"
            "app.load_dotenv = lambda p: None\n"
            "app.AppRuntime = lambda: mock.Mock()\n"
            "app.main()"
        )
        kq = subprocess.run(
            [sys.executable, "-c", ma], cwd=Path(__file__).resolve().parent.parent, capture_output=True, text=True,
            env={**os.environ, "APP_PORT": str(cong), "PYTHONIOENCODING": "utf-8"}, timeout=20, encoding="utf-8",
        )
        self.assertEqual(kq.returncode, 1)
        self.assertIn(f"Cổng {cong} đang có chương trình khác dùng", kq.stderr)
        self.assertNotIn("Traceback", kq.stderr)


if __name__ == "__main__":
    unittest.main()
