"""AI viết bài qua Ollama: máy chủ giả trên máy, không cần cài Ollama."""

from __future__ import annotations

import json
import os
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from ho_tro import TestCoRuntime

from harness.ai_viet import NHA_CUNG_CAP, LoiAiViet, ollama, tao_nguoi_viet
from harness.buoc import CAC_BUOC

KHOA = "khoa-bi-mat-123"


class Ollama(TestCoRuntime):
    def setUp(self) -> None:
        super().setUp()
        test = self
        test.tra, test.nhan, test.cho = (200, {}), [], 0

        class May(BaseHTTPRequestHandler):
            def log_message(self, *a) -> None: ...

            def do_POST(self) -> None:
                than = self.rfile.read(int(self.headers["Content-Length"]))
                test.nhan.append((self.path, dict(self.headers), json.loads(than)))
                time.sleep(test.cho)
                ma, data = test.tra
                raw = data if isinstance(data, bytes) else json.dumps(data).encode()
                try:
                    self.send_response(ma)
                    if ma == 302:
                        self.send_header("Location", "http://127.0.0.1:1/")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                except OSError:
                    pass

        may = ThreadingHTTPServer(("127.0.0.1", 0), May)
        threading.Thread(target=may.serve_forever, args=(0.02,), daemon=True).start()
        self.addCleanup(may.server_close)
        self.addCleanup(may.shutdown)
        self.url = f"http://127.0.0.1:{may.server_port}"
        self.dat(OLLAMA_URL=self.url, OLLAMA_MODEL="mau", OLLAMA_API_KEY="", AI_WRITER_TIMEOUT="5")

    def dat(self, **env: str) -> None:
        p = mock.patch.dict(os.environ, env)
        p.start()
        self.addCleanup(p.stop)

    def loi(self) -> str:
        with self.assertRaises(LoiAiViet) as c:
            tao_nguoi_viet("ollama")[1].viet("đề bài")
        self.assertNotIn(KHOA, str(c.exception))
        return str(c.exception)

    def test_viet_qua_quy_trinh(self) -> None:
        self.tra = 200, {"message": {"content": '{"caption": "Bài hay", "hashtags": "#a", "cta": "Mua"}'}}
        self.store.create_draft("Trà sen")
        self.chay(self.quy_trinh(("ai_writer", {"provider": "ollama"})))
        [d] = self.store.list_drafts()
        self.assertEqual((d["generated_caption"], d["status"], d["writer_provider"]), ("Bài hay", "Chờ duyệt", "ollama"))
        [(duong, _, body)] = self.nhan
        self.assertEqual((duong, body["model"], body["stream"], body["format"]), ("/api/chat", "mau", False, "json"))
        self.assertIn("Trà sen", body["messages"][0]["content"])

    def test_hien_trong_o_chon(self) -> None:
        self.assertIn(("ollama", NHA_CUNG_CAP["ollama"].ten), CAC_BUOC["ai_writer"].truong[0].lua_chon)

    def test_thieu_khoa_thieu_model_sai_dia_chi(self) -> None:
        self.dat(OLLAMA_URL="https://ollama.example")
        self.assertIn("Thiếu khoá", self.loi())
        self.dat(OLLAMA_URL="http://ollama.example", OLLAMA_API_KEY=KHOA)
        self.assertIn("https", self.loi())
        self.dat(OLLAMA_URL="linh tinh")
        self.assertIn("không hợp lệ", self.loi())
        self.dat(OLLAMA_MODEL="")
        self.assertIn("OLLAMA_MODEL", self.loi())
        self.assertEqual(self.nhan, [])

    def test_khoa_chi_gui_cho_may_o_xa(self) -> None:
        self.dat(OLLAMA_API_KEY=KHOA)
        self.loi()
        self.assertNotIn(KHOA, str(self.nhan))
        self.dat(OLLAMA_URL="https://ollama.example")
        with mock.patch.object(ollama, "_mo", side_effect=OSError("x")) as mo:
            self.loi()
        self.assertEqual(mo.call_args.args[0].get_header("Authorization"), f"Bearer {KHOA}")

    def test_het_gio_va_khong_ket_noi_duoc(self) -> None:
        self.dat(AI_WRITER_TIMEOUT="1")
        self.cho = 1.5
        self.assertIn("không trả lời sau 1 giây", self.loi())
        self.dat(OLLAMA_URL="http://127.0.0.1:1")
        self.assertIn("Không kết nối được", self.loi())

    def test_may_chu_bao_loi(self) -> None:
        self.dat(OLLAMA_API_KEY=KHOA)
        for ma, mong in ((404, "ollama pull mau"), (401, "từ chối khoá"), (429, "hết lượt"), (500, "[đã che]"), (302, "HTTP 302")):
            with self.subTest(ma=ma):
                self.tra = ma, {"error": f"hỏng {KHOA}"}
                self.assertIn(mong, self.loi())

    def test_tra_loi_sai_mau(self) -> None:
        for data in (b"khong phai json", {}, {"message": "x"}, [], {"message": {"content": "chỉ có chữ"}}):
            with self.subTest(data=data):
                self.tra = 200, data
                self.assertRegex(self.loi(), "sai mẫu|không đúng mẫu")


if __name__ == "__main__":
    unittest.main()
