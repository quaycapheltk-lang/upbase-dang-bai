"""AI viết bài: dùng bản giả lập và lệnh pi-od giả, không gọi AI thật."""

from __future__ import annotations

import os
import unittest
from unittest import mock

from ho_tro import TestCoRuntime, gio

from harness.ai_viet import AiPiOd, LoiAiViet
from harness.ai_viet.khung import doc_ket_qua, ghep_loi_nhac


class AiViet(TestCoRuntime):
    def test_ba_de_bai_thanh_ban_nhap_cho_duyet(self) -> None:
        for i in range(4):
            self.store.create_draft(f"Đề {i}")
        self.chay(self.quy_trinh("ai_writer"))
        self.assertEqual([d["status"] for d in self.store.list_drafts()], ["Chờ duyệt"] * 3 + ["Ý tưởng"])
        self.assertIn("[GIẢ LẬP]", self.store.list_drafts()[0]["generated_caption"])
        self.assertEqual(self.store.list_posts(), [])

    def test_loi_ai_khong_goi_lap_lai(self) -> None:
        self.store.create_draft("Đề")
        wf = self.quy_trinh("ai_writer")
        with mock.patch("harness.ai_viet.gia_lap.AiGiaLap.viet", side_effect=LoiAiViet("hết hạn mức")) as viet:
            run, logs = self.chay(wf)
            self.chay(wf)
            self.assertEqual(viet.call_count, 1)
        self.assertEqual((run["status"], logs[0]["status"]), ("failed", "error"))
        self.assertEqual(self.store.list_drafts()[0]["review_note"], "[Lỗi AI] hết hạn mức")

    def test_duyet_thanh_bai_dung_mot_lan(self) -> None:
        d = self.store.create_draft("Đề")["id"]
        with self.assertRaises(ValueError):
            self.store.approve_draft(d, scheduled_at=gio(), reviewer="Lan")
        self.rt.viet_ban_nhap(d)
        with self.assertRaises(ValueError):
            self.store.approve_draft(d, scheduled_at=gio(), reviewer=" ")
        post = self.store.approve_draft(d, scheduled_at=gio(), reviewer="Lan")
        self.assertEqual((post["status"], post["approved_by"], post["draft_id"]), ("Đã duyệt", "Lan", d))
        self.assertIn("#GiaLap", post["content"])
        with self.assertRaises(ValueError):
            self.store.approve_draft(d, scheduled_at=gio(), reviewer="Lan")

    def test_doc_ket_qua(self) -> None:
        bai = doc_ket_qua('Đây {nhé}:\n```json\n{"caption": "Chào {bạn}", "hashtags": ["#a", "#b"]}\n```')
        self.assertEqual((bai.caption, bai.hashtags, bai.cta), ("Chào {bạn}", "#a #b", ""))
        for sai in ("", "không có", '{"caption": ""}'):
            with self.assertRaises(LoiAiViet):
                doc_ket_qua(sai)

    def test_doc_ket_qua_tu_choi_caption_sai_kieu(self) -> None:
        for sai in (
            '{"caption": true}', '{"caption": 123}',
            '{"caption": ["Xin chào"]}', '{"caption": {"text": "Xin chào"}}',
            '{"caption": null}', '{"caption": "   "}',
        ):
            with self.subTest(phan_hoi=sai):
                with self.assertRaises(LoiAiViet):
                    doc_ket_qua(sai)

    def test_doc_ket_qua_bo_qua_caption_sai_kieu(self) -> None:
        bai = doc_ket_qua('{"caption": 123} rồi {"caption": "  Bài hợp lệ  "}')
        self.assertEqual(bai.caption, "Bài hợp lệ")

    def test_caption_sai_kieu_khong_chuyen_cho_duyet(self) -> None:
        draft_id = self.store.create_draft("Đề")["id"]
        with mock.patch("harness.ai_viet.gia_lap.AiGiaLap.viet",
                        side_effect=lambda _: doc_ket_qua('{"caption": true}')):
            with self.assertRaises(LoiAiViet):
                self.rt.viet_ban_nhap(draft_id)
        draft = self.store.get_draft(draft_id)
        self.assertEqual(draft["status"], "Ý tưởng")
        self.assertTrue(draft["review_note"].startswith("[Lỗi AI]"))
        self.assertEqual(draft["generated_caption"], "")
        self.assertEqual(self.store.list_posts(), [])

    def test_mau_loi_nhac(self) -> None:
        self.assertIn("Viết về Trà, giữ {ngoặc}", ghep_loi_nhac("Trà", "", "", "Viết về {tieu_de}, giữ {ngoặc}"))
        self.assertIn("Tiêu đề: Trà", ghep_loi_nhac("Trà", "", "", "Viết vui"))

    def test_pi_od_goi_lenh_khong_cong_cu_va_khong_lo_token(self) -> None:
        lenh = self.tmp / "pi-od"
        lenh.write_text(
            '#!/bin/sh\n[ -z "$META_PAGE_ACCESS_TOKEN" ] || exit 9\n'
            'case " $* " in *" --no-tools "* -- "*) echo \'{"caption":"Xong"}\';; *) exit 8;; esac\n'
        )
        lenh.chmod(0o755)
        with mock.patch.dict(os.environ, {"PATH": f"{self.tmp}:/usr/bin:/bin", "META_PAGE_ACCESS_TOKEN": "bi-mat"}):
            self.assertEqual(AiPiOd().viet("đề bài").caption, "Xong")
            lenh.write_text("#!/bin/sh\necho hong >&2\nexit 3\n")
            with self.assertRaisesRegex(LoiAiViet, "mã 3.*hong"):
                AiPiOd().viet("đề bài")


if __name__ == "__main__":
    unittest.main()
