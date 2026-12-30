"""Album kho ảnh: ảnh AI nào cũng được giữ, ảnh cũ được đưa vào một lần, bài trên lịch gắn được video, xem video tua được."""

from __future__ import annotations

import urllib.error
import urllib.request

from harness.ke_hoach.dung import BoDung
from tests.ho_tro import TestCoMayChu
from tests.test_ke_hoach import NenKeHoach, ThoThu, ngay

MP4 = b"\x00\x00\x00\x18ftypmp42" + bytes(range(200))


class AlbumTest(NenKeHoach, TestCoMayChu):
    def test_anh_chua_dat_van_nam_trong_kho_nhung_khong_gan_vao_bai(self) -> None:
        bo = BoDung(self.rt, tho_ve=ThoThu(['{"dat": false, "ly_do": "thừa một tay"}']))
        self.addCleanup(bo.dung)
        n = self.chay(bo, self.tao(1))[0]
        hong, dat = self.store.list_assets()
        self.assertEqual((hong["product_tag"], hong["notes"]), ("ảnh AI vẽ, chưa đạt", "thừa một tay"))
        self.assertEqual((dat["product_tag"], dat["local_path"]), ("ảnh AI vẽ", n["image_ref"]))
        self.assertTrue((self.rt.uploads_dir / hong["local_path"]).is_file())

    def test_anh_ai_cu_vao_kho_dung_ngay_va_chi_mot_lan(self) -> None:
        for ten in ("20261229_233648_a2bdb7_ke-hoach-2026-12-31.png", "20261230_110735_8340c1_generated-image.png", "20261230_110735_8340c1_anh-cua-toi.png"):
            (self.rt.uploads_dir / ten).write_bytes(b"x")
        self.rt.khoi_dong()
        ds = self.store.list_assets()
        self.assertEqual([(a["name"], a["created_at"], a["product_tag"]) for a in ds], [
            ("Ảnh vẽ cho 31/12", "2026-12-29 23:36:48", "ảnh AI vẽ"), ("Ảnh AI vẽ", "2026-12-30 11:07:35", "ảnh AI vẽ")])
        self.store.delete_asset(ds[0]["id"])
        self.rt.khoi_dong()
        self.assertEqual(len(self.store.list_assets()), 1)  # đã xoá khỏi kho thì không tự quay lại

    def test_bai_tren_lich_gan_video_roi_duyet(self) -> None:
        bo = BoDung(self.rt, tho_ve=ThoThu())
        self.addCleanup(bo.dung)
        n = self.chay(bo, self.tao(1))[0]
        self.store.duyet_ngay([n["id"]], "thử")
        ref = self.rt.save_uploaded_image("tvc.mp4", MP4)
        ma, kq = self.goi("PATCH", f"/api/ke-hoach/ngay/{n['id']}", {"image_ref": ref})
        self.assertEqual((ma, kq["muc"]["image_ref"], kq["muc"]["trang_thai"]), (200, ref, "cho_duyet"))
        self.goi("POST", f"/api/ke-hoach/ngay/{n['id']}/duyet")
        self.assertEqual([(p["image_ref"], p["status"], p["scheduled_at"][:10]) for p in self.store.list_posts()], [(ref, "Đã duyệt", ngay(1))])

    def test_xem_video_theo_khuc(self) -> None:
        ref = self.rt.save_uploaded_image("tvc.mp4", MP4)

        def lay(khoang):
            with urllib.request.urlopen(urllib.request.Request(f"{self.url}/uploads/{ref}", headers={"Range": khoang})) as r:
                return r.status, r.headers["Content-Range"], r.read()

        co = len(MP4)
        self.assertEqual(lay("bytes=4-7"), (206, f"bytes 4-7/{co}", b"ftyp"))
        self.assertEqual(lay("bytes=0-"), (206, f"bytes 0-{co - 1}/{co}", MP4))
        self.assertEqual(lay("bytes=-3")[2], MP4[-3:])
        with self.assertRaises(urllib.error.HTTPError) as loi:
            lay(f"bytes={co}-")
        self.assertEqual(loi.exception.code, 416)
        loi.exception.close()
