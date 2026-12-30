"""Sổ token: mỗi lượt gọi AI để lại một dòng, đủ số vào và ra. Dùng lệnh AI giả."""

import json
import os
import unittest
from unittest import mock

from ho_tro import TestCoMayChu
from harness.ai_viet.codex import AiCodex
from harness.ai_viet.khung import LoiAiViet
from harness.ai_viet.pi_od import AiPiOd
from harness.ai_viet.so_token import viec_ai
from harness.ke_hoach.ve_anh import goi_codex


class SoTokenTests(TestCoMayChu):
    def lenh(self, ten: str, than: str) -> None:
        tep = self.tmp / ten
        tep.write_text("#!/bin/sh\n" + than)
        tep.chmod(0o755)
        env = mock.patch.dict(os.environ, {"PATH": f"{self.tmp}:/usr/bin:/bin"})
        env.start()
        self.addCleanup(env.stop)

    def bao_cao(self) -> dict:
        return self.goi("GET", "/api/agent-report/7")[1]["token"]

    def test_pi_od_ghi_du_so_va_chi_lay_phan_chu(self) -> None:
        tin = {"type": "message_end", "message": {
            "role": "assistant", "model": "kimi", "stopReason": "stop",
            "content": [{"type": "thinking", "thinking": "nghĩ thầm"}, {"type": "text", "text": '{"caption":"Xong"}'}],
            "usage": {"input": 400, "cacheRead": 80, "cacheWrite": 7, "output": 60},
        }}
        (self.tmp / "ra.txt").write_text('{"type":"agent_start"}\n' + json.dumps(tin, separators=(",", ":"), ensure_ascii=False) + "\n")
        self.lenh("pi-od", f"cat '{self.tmp}/ra.txt'\n")
        with viec_ai(self.store, "Viết bài", "Bài ngày 30/12"):
            self.assertEqual(AiPiOd().viet("đề").caption, "Xong")
        so = self.bao_cao()
        luot, = so["luot"]
        self.assertEqual((luot["viec"], luot["cho"], luot["may"], luot["model"]), ("Viết bài", "Bài ngày 30/12", "pi-od", "kimi"))
        self.assertEqual((luot["token_vao"], luot["token_ra"], luot["loi"]), (487, 60, ""))
        self.assertEqual(so["theo_viec"], [{"viec": "Viết bài", "luot": 1, "vao": 487, "ra": 60, "khong_bao": 0}])

    def test_codex_ghi_so_ke_ca_khi_hong(self) -> None:
        self.lenh("codex", 'echo \'{"type":"turn.completed","usage":{"input_tokens":1200,"cached_input_tokens":900,"output_tokens":6}}\'\n')
        with mock.patch("harness.ke_hoach.ve_anh.tim_codex", return_value=str(self.tmp / "codex")), viec_ai(self.store, "Vẽ ảnh"):
            goi_codex("vẽ", [])
        self.lenh("codex", 'echo \'{"type":"turn.failed","error":{"message":"hỏng rồi"}}\'\nexit 1\n')
        with mock.patch("harness.ai_viet.codex.tim_codex", return_value=str(self.tmp / "codex")), viec_ai(self.store, "Viết bài"):
            with self.assertRaisesRegex(LoiAiViet, "hỏng rồi"):
                AiCodex().viet("đề")
        hong, xong = self.bao_cao()["luot"]
        self.assertEqual((xong["token_vao"], xong["token_ra"]), (1200, 6))
        self.assertEqual((hong["token_vao"], hong["token_ra"]), (None, None))
        self.assertIn("hỏng rồi", hong["loi"])

    def test_so_hong_khong_lam_hong_bai(self) -> None:
        self.lenh("pi-od", "echo '{\"caption\":\"Xong\"}'\n")
        with mock.patch.object(self.store, "ghi_luot_ai", side_effect=OSError("đầy đĩa")), viec_ai(self.store, "Viết bài"):
            self.assertEqual(AiPiOd().viet("đề").caption, "Xong")


if __name__ == "__main__":
    unittest.main()
