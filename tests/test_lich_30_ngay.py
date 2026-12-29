"""Chạy lịch 30 ngày bằng đồng hồ giả và SQLite tạm, với mọi lần đăng ở chế độ chạy thử."""

from __future__ import annotations

import os
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from harness.ai_viet.khung import LoiAiViet
from harness.hen_gio import BoHenGio
from harness.ke_hoach.dong_logo import doc_png, ghi_png
from harness.ke_hoach.ve_anh import HetLuot, ThoGiaLap
from harness.runtime import AppRuntime
from harness.web.api_ke_hoach import _doc_gu
from meta_client import publish_to_facebook_page


class ThoHetLuotMotLan(ThoGiaLap):
    def __init__(self) -> None:
        self.so_lan = 0

    def ve(self, loi_nhac, anh_goc):
        self.so_lan += 1
        if self.so_lan == 1:
            raise HetLuot("Codex tạm hết lượt dùng")
        return super().ve(loi_nhac, anh_goc)


class Lich30NgayTest(TestCase):
    def test_lich_30_ngay_co_gian_doan(self) -> None:
        thu_muc = self.enterContext(TemporaryDirectory())
        self.enterContext(mock.patch.dict(os.environ, {"AI_WRITER_PROVIDER": "gia_lap", "IMAGE_PROVIDER": "gia_lap"}))
        ngay_dau = datetime(2031, 1, 8, 9)
        luc = ngay_dau - timedelta(days=1)
        da_gui = []
        tho = ThoHetLuotMotLan()

        class DongHoGia(datetime):
            @classmethod
            def now(cls, tz=None):
                return luc

        for module in ("harness.config", "harness.store.posts", "harness.ke_hoach.dung", "harness.dang_bai.dich_vu"):
            self.enterContext(mock.patch(f"{module}.datetime", DongHoGia))
        self.enterContext(mock.patch("socket.create_connection", side_effect=AssertionError("Không được gọi mạng")))
        self.enterContext(mock.patch("urllib.request.urlopen", side_effect=AssertionError("Không được gọi HTTP")))

        def dang_gia(**tham_so):
            self.assertTrue(tham_so["dry_run"])
            kq = publish_to_facebook_page(**tham_so)
            self.assertTrue(kq.ok, kq.error)
            da_gui.append((tham_so["post_id"], luc, tham_so["content"], tham_so["image_ref"]))
            return kq

        def mo_app():
            rt = AppRuntime(
                data_dir=Path(thu_muc) / "data", uploads_dir=Path(thu_muc) / "uploads",
                dry_run=True, page_id="", access_token="", seed_sample=False,
            )
            rt.khoi_dong()
            rt.bo_dung.tho_ve = tho
            rt.dang_bai.publisher = dang_gia
            self.addCleanup(rt.bo_dung.dung)
            return rt, BoHenGio(rt, ghi=lambda _: None)

        rt, hen_gio = mo_app()
        rgb = bytes((255, 0, 0, 255))
        logo_hai_mau = (rgb * 8 + bytes((0, 255, 0, 255)) * 8) * 16
        logo_ref = rt.save_uploaded_image("logo.png", ghi_png(16, 16, logo_hai_mau))
        logo = rt.store.create_asset("Logo thử", local_path=logo_ref, product_tag="logo")
        ngay_gio = [ngay_dau + timedelta(days=i) for i in range(30)]
        kh = rt.store.tao_ke_hoach(
            "Thử 30 ngày", "chien_luoc", "Giới thiệu 30 cách pha trà, mỗi ngày một bài.", "",
            _doc_gu(rt, {"logo_id": logo["id"]}),
            [{"ngay": k.date().isoformat(), "gio": "", "dan_do": "", "dac_biet": False} for k in ngay_gio],
        )
        with mock.patch.object(rt.bo_dung, "_hoi_len_y", side_effect=LoiAiViet("HTTP 429: rate limit exceeded")) as hoi:
            rt.bo_dung.len_y(kh)
            self.assertEqual(rt.store.get_ke_hoach(kh)["trang_thai"], "len_y")
            luc += timedelta(minutes=29)
            rt.bo_dung.len_y(kh)
            hoi.assert_called_once()
        luc += timedelta(minutes=1)
        rt.bo_dung.len_y(kh)
        ds = rt.store.ngay_cua_ke_hoach(kh)
        self.assertEqual(len(ds), 30)
        self.assertEqual({n["gio"] for n in ds}, {"09:00"})
        dau = ds[0]["id"]
        rt.bo_dung.viet(dau)
        rt.bo_dung.ve(dau)
        self.assertEqual(rt.store.get_ngay(dau)["lan_thu"], 0)
        self.assertEqual(tho.so_lan, 1)

        rt.bo_dung.dung()
        rt, hen_gio = mo_app()
        luc += timedelta(minutes=29)
        self.assertNotIn(dau, {n["id"] for n in rt.store.viec_dang_cho()})
        luc += timedelta(minutes=1)
        self.assertIn(dau, {n["id"] for n in rt.store.viec_dang_cho()})
        while viec := rt.store.viec_dang_cho():
            for n in viec:
                (rt.bo_dung.viet if n["buoc"] == "viet" else rt.bo_dung.ve)(n["id"])
        ds = rt.store.ngay_cua_ke_hoach(kh)
        self.assertEqual({n["buoc"] for n in ds}, {"xong"})
        self.assertEqual(tho.so_lan, 31)
        for n in ds:
            _, _, rgba = doc_png((rt.uploads_dir / n["image_ref"]).read_bytes())
            self.assertTrue(rgb * 8 in rgba, f"Chưa đóng logo cho ngày {n['ngay']}")
        self.assertFalse(rt.store.list_posts())
        rt.store.duyet_ngay([n["id"] for n in ds[:-1]], "Duyệt 29 bài thử")
        rt.store.cap_nhat_ngay_nguoi_dung(ds[1]["id"], {"noi_dung": "Bản mới duyệt lại ngày thứ hai."})
        self.assertIsNone(rt.store.get_ngay(ds[1]["id"])["post_id"])
        rt.store.duyet_ngay([ds[1]["id"]], "Duyệt lại ngày 2")
        da_duyet = sorted(rt.store.list_posts(), key=lambda p: p["scheduled_at"])
        self.assertEqual(len(da_duyet), 29)

        for i, gio in enumerate(ngay_gio):
            luc = gio - timedelta(seconds=20)
            self.assertEqual(hen_gio.chay_mot_luot()["due_count"], 0)
            luc = gio
            if i == 5:
                # Chạy đúng nhánh chặn mất mạng, chỉ trong lượt bị chặn. Publisher vẫn cấm mọi lần đăng thật.
                with mock.patch.object(rt, "dry_run", False), mock.patch("harness.runtime.co_mang", return_value=False):
                    self.assertEqual(hen_gio.chay_mot_luot()["due_count"], 0)
                    self.assertEqual(rt.store.get_post(da_duyet[i]["id"])["status"], "Đã duyệt")
                luc += timedelta(minutes=12)
            elif i in (10, 17):
                rt.bo_dung.dung()
                luc += timedelta(hours=2 if i == 10 else 16)
                rt, hen_gio = mo_app()
            self.assertIsNotNone(hen_gio.chay_mot_luot())
            self.assertEqual(hen_gio.chay_mot_luot()["due_count"], 0)

        dem = Counter(pid for pid, *_ in da_gui)
        self.assertEqual(len(da_gui), 28)
        self.assertEqual(set(dem.values()), {1})
        self.assertEqual(set(dem), {p["id"] for i, p in enumerate(da_duyet) if i != 17})
        self.assertEqual(rt.store.get_post(da_duyet[17]["id"])["status"], "Lỗi")
        self.assertIsNone(rt.store.get_ngay(ds[-1]["id"])["post_id"])
        theo_id = {pid: (gio, chu, anh) for pid, gio, chu, anh in da_gui}
        for i, p in enumerate(da_duyet):
            if i != 17:
                muon = {5: 12, 10: 120}.get(i, 0)
                self.assertEqual(theo_id[p["id"]], (ngay_gio[i] + timedelta(minutes=muon), p["content"], p["image_ref"]))
