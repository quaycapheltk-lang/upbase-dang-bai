"""Trang Viết bài: Claude giả, Meta giả. Không gọi mạng ngoài."""

from __future__ import annotations

import io
import json
import os
import time
import unittest
import urllib.error
from unittest import mock

from ho_tro import TestCoMayChu, TestCoRuntime

from harness.ai_viet import LoiAiViet
from harness.ai_viet.claude import AiClaude
from harness.ai_viet.khung import BaiViet
from harness.runtime import AppRuntime
from meta_client import kiem_tra_trang, lay_khoa_trang, publish_to_facebook_page


def loi_190(*_a, **_k):
    than = json.dumps({"error": {"code": 190, "message": "expired bi-mat"}}).encode()
    raise urllib.error.HTTPError("u", 401, "x", {}, io.BytesIO(than))


class Claude(TestCoRuntime):
    def lenh(self, than: str) -> None:
        f = self.tmp / "claude"
        f.write_text("#!/bin/sh\n" + than)
        f.chmod(0o755)
        p = mock.patch.dict(os.environ, {
            "CLAUDE_BIN": str(f), "META_PAGE_ACCESS_TOKEN": "bi-mat", "ANTHROPIC_BASE_URL": "http://noi-khac", "CLAUDECODE": "1",
        })
        p.start()
        self.addCleanup(p.stop)

    def test_goi_thang_khong_cong_cu_khong_lo_khoa(self) -> None:
        self.lenh(
            '[ -z "$META_PAGE_ACCESS_TOKEN$ANTHROPIC_BASE_URL$CLAUDECODE" ] || exit 9\n'
            'case " $* " in *" --tools  --setting-sources "*) ;; *) exit 8;; esac\n'
            '[ "$(cat)" = "đề bài" ] || exit 7\n'
            """printf '%s' '{"is_error":false,"result":"{\\"caption\\":\\"Xong\\"}"}'\n"""
        )
        self.assertEqual(AiClaude().viet("đề bài").caption, "Xong")

    def test_bao_loi_de_hieu(self) -> None:
        self.lenh("""echo '{"is_error":true,"result":"Hết hạn mức"}'; exit 1\n""")
        with self.assertRaisesRegex(LoiAiViet, "Hết hạn mức"):
            AiClaude().viet("x")
        self.lenh("echo hong >&2; exit 3\n")
        with self.assertRaisesRegex(LoiAiViet, "mã 3.*hong"):
            AiClaude().viet("x")
        with mock.patch.dict(os.environ, {"CLAUDE_BIN": "/khong/co"}), self.assertRaisesRegex(LoiAiViet, "chưa có Claude"):
            AiClaude().viet("x")


class VietBai(TestCoMayChu):
    def viet(self) -> int:
        ma, kq = self.goi("POST", "/api/viet", {"yeu_cau": "Bài về thạch\nvị dâu"})
        self.cho_xong()
        d = self.store.get_draft(kq["ids"][0])
        self.assertEqual((ma, d["status"], d["brief_title"]), (201, "Chờ duyệt", "Bài về thạch"))
        return d["id"]

    def cho_xong(self) -> None:
        het = time.monotonic() + 5
        while self.rt.cho_viet:
            self.assertLess(time.monotonic(), het)
            time.sleep(0.01)

    def ds(self) -> list[dict]:
        return self.goi("GET", "/api/viet")[1]["bai"]

    def test_mot_chu_de_ra_nhieu_bai_khac_goc_va_loi_mot_bai_khong_keo_bai_khac(self) -> None:
        nhac = []

        def ai(_self, loi_nhac: str) -> BaiViet:
            nhac.append(loi_nhac)
            if "CHỦ ĐỀ" in loi_nhac:
                return BaiViet("1. Góc sáng\n- Góc trưa\n\nGóc tối")
            if "theo góc: Góc trưa" in loi_nhac:
                raise LoiAiViet("bận")
            return BaiViet("Xong")

        with mock.patch("harness.ai_viet.gia_lap.AiGiaLap.viet", ai):
            ma, kq = self.goi("POST", "/api/viet", {"yeu_cau": "Thạch 3 vị", "so_bai": 3})
            self.cho_xong()
        self.assertEqual((ma, len(kq["ids"])), (201, 3))
        self.assertEqual(
            [(b["tieu_de"], b["trang_thai"], b["loi"]) for b in self.ds()],
            [("Góc tối", "Nháp", ""), ("Góc trưa", "Viết lỗi", "bận"), ("Góc sáng", "Nháp", "")],
        )
        self.assertTrue(all("Thạch 3 vị" in n for n in nhac))
        self.assertEqual(self.store.list_posts(), [])  # viết nhiều bài không bao giờ tự đăng

        self.assertEqual(self.goi("POST", f"/api/viet/{kq['ids'][1]}/viet")[0], 202)
        self.cho_xong()
        self.assertEqual({b["trang_thai"] for b in self.ds()}, {"Nháp"})
        self.assertEqual(self.goi("POST", f"/api/viet/{kq['ids'][1]}/viet")[0], 400)

    def test_so_bai_sai_hoac_chia_y_loi_thi_khong_tao_gi(self) -> None:
        for so in (0, 11, "3", True):
            self.assertEqual(self.goi("POST", "/api/viet", {"yeu_cau": "a", "so_bai": so})[0], 400)
        with mock.patch("harness.ai_viet.gia_lap.AiGiaLap.viet", side_effect=LoiAiViet("bận")):
            self.assertEqual(self.goi("POST", "/api/viet", {"yeu_cau": "a", "so_bai": 3})[0], 502)
        self.assertEqual(self.store.list_drafts(), [])

    def test_chia_y_thieu_van_du_so_bai(self) -> None:
        self.assertEqual(self.goi("POST", "/api/viet", {"yeu_cau": "a", "so_bai": 4})[0], 201)
        self.cho_xong()
        self.assertEqual([b["trang_thai"] for b in self.ds()], ["Nháp"] * 4)

    def test_yeu_cau_trong_bi_tu_choi(self) -> None:
        self.assertEqual(self.goi("POST", "/api/viet", {"yeu_cau": " "})[0], 400)
        self.assertEqual(self.store.list_drafts(), [])

    def test_dang_dung_chu_dang_thay_va_khong_dang_hai_lan(self) -> None:
        ma = self.viet()
        kq = self.goi("POST", f"/api/viet/{ma}/dang", {"noi_dung": "Chữ đã sửa"})[1]
        self.assertEqual((kq["post"]["content"], kq["post"]["status"]), ("Chữ đã sửa", "Đã đăng"))
        self.assertEqual(self.goi("POST", f"/api/viet/{ma}/dang", {"noi_dung": "Lần hai"})[0], 400)
        self.assertEqual(self.goi("POST", f"/api/viet/{ma}/sua", {"noi_dung": "a", "loi_dan": "b"})[0], 400)
        self.assertEqual(len(self.store.list_posts()), 1)

    def test_sua_gui_ban_hien_tai_va_loi_khong_mat_chu(self) -> None:
        ma = self.viet()
        with mock.patch("harness.ai_viet.gia_lap.AiGiaLap.viet", side_effect=LoiAiViet("bận")) as ai:
            code, kq = self.goi("POST", f"/api/viet/{ma}/sua", {"noi_dung": "Bản tay", "loi_dan": "ngắn hơn"})
        self.assertEqual((code, kq["error"]), (502, "bận"))
        self.assertIn("Bản tay", ai.call_args[0][0])
        self.assertIn("ngắn hơn", ai.call_args[0][0])
        d = self.store.get_draft(ma)
        self.assertEqual((d["status"], d["generated_caption"]), ("Chờ duyệt", "Bản tay"))

    def test_bai_duyet_lai_o_trang_khac_van_sua_va_dang_duoc(self) -> None:
        ma = self.viet()
        post = self.store.approve_draft(ma, scheduled_at="2020-01-01 09:00", reviewer="A")
        self.assertTrue(self.ds()[0]["sua_duoc"])
        self.assertEqual(self.goi("POST", f"/api/viet/{ma}/sua", {"noi_dung": "a", "loi_dan": "b"})[0], 200)
        self.assertEqual(self.store.get_post(post["id"])["status"], "Nháp")  # đổi chữ thì phải duyệt lại
        self.store.update_post(post["id"], {"status": "Đã duyệt"})
        self.store.claim_post(post["id"], "luot-khac")
        self.assertFalse(self.ds()[0]["sua_duoc"])
        self.assertEqual(self.goi("POST", f"/api/viet/{ma}/dang", {"noi_dung": "b"})[0], 400)

    def test_khong_tim_thay(self) -> None:
        self.assertEqual(self.goi("POST", "/api/viet/99/dang", {"noi_dung": "a"})[0], 404)


class DangThat(TestCoMayChu):
    dry_run = False

    def test_khoa_het_han_giu_bai_sua_tiep_roi_dang_lai_duoc(self) -> None:
        ch = self.rt.dang_bai.cau_hinh
        ch.page_id, ch.token_file = "123", self.tmp / "khoa"
        ch.token_file.write_text("bi-mat\n")
        ma = self.store.create_draft("Đề", generated_caption="Bài", status="Chờ duyệt")["id"]
        with mock.patch("meta_client.urllib.request.urlopen", side_effect=loi_190):
            post = self.rt.dang_bai  # giữ dịch vụ thật, chỉ giả mạng
            from harness.web.api_viet import dang
            from harness.web.khung import YeuCau
            kq = dang(YeuCau(self.rt, (str(ma),), "", json.dumps({"noi_dung": "Bài"}).encode())).data["post"]
        self.assertIs(post, self.rt.dang_bai)
        self.assertEqual(kq["status"], "Lỗi")
        self.assertIn("hết hạn", kq["error_note"])
        self.assertNotIn("bi-mat", kq["error_note"])

        code, sua = self.goi("POST", f"/api/viet/{ma}/sua", {"noi_dung": "Bài", "loi_dan": "vui hơn"})
        self.assertEqual((code, sua["draft"]["status"]), (200, "Sẵn sàng"))
        self.assertIn(sua["draft"]["generated_caption"], self.goi("GET", "/api/viet")[1]["bai"][0]["chu"])

        ch.token_file.write_text("khoa-moi")
        tra_loi = [mock.MagicMock(), mock.MagicMock()]
        for r, d in zip(tra_loi, ({"access_token": "khoa-trang"}, {"id": "123_9"})):
            r.__enter__.return_value.read.return_value = json.dumps(d).encode()
        with mock.patch("meta_client.urllib.request.urlopen", side_effect=tra_loi) as mo:
            kq = dang(YeuCau(self.rt, (str(ma),), "", json.dumps({"noi_dung": "Bài mới"}).encode())).data["post"]
        self.assertIn(b"access_token=khoa-trang", mo.call_args_list[1][0][0].data)
        self.assertEqual((kq["status"], kq["post_url"], kq["error_note"]), ("Đã đăng", "https://www.facebook.com/123_9", ""))
        self.assertEqual(len(self.store.list_posts()), 1)


class KhoaTrang(TestCoRuntime):
    def test_het_han_bao_ro_va_che_khoa(self) -> None:
        with mock.patch("meta_client.urllib.request.urlopen", side_effect=loi_190):
            self.assertIn("mã 190", kiem_tra_trang("1", "bi-mat")[1])
            self.assertEqual(lay_khoa_trang("1", "bi-mat"), "bi-mat")
            self.assertIn("mã 190", publish_to_facebook_page(1, "a", dry_run=False, page_id="1", access_token="bi-mat").error)

    def test_doc_khoa_tu_file(self) -> None:
        f = self.tmp / "khoa"
        with mock.patch.dict(os.environ, {"META_PAGE_ACCESS_TOKEN_FILE": str(f)}):
            rt = AppRuntime(data_dir=self.tmp / "d", uploads_dir=self.tmp / "u", auto_scan_seconds=0, seed_sample=False)
        self.assertEqual(rt.dang_bai.cau_hinh.khoa(), "")
        f.write_text("moi\n")
        self.assertEqual(rt.dang_bai.cau_hinh.khoa(), "moi")


class KhoMoi(unittest.TestCase):
    def test_mau_co_chu_va_khong_tao_lai_khi_da_xoa(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from harness.store import PostStore

        with TemporaryDirectory() as tmp:
            db = Path(tmp) / "posts.db"
            csv = Path(__file__).resolve().parents[1] / "sample_posts.csv"
            store = PostStore(db, csv)
            draft, = store.list_drafts()
            self.assertTrue(draft["generated_caption"].strip())
            self.assertEqual(draft["status"], "Chờ duyệt")
            store.delete_draft(draft["id"])
            self.assertEqual(PostStore(db, csv).list_drafts(), [])


if __name__ == "__main__":
    unittest.main()
