"""Kế hoạch nhiều ngày: dựng nền, nối tiếp, duyệt, sửa, lỡ ngày, API. Không gọi AI thật."""

from __future__ import annotations

import json
import threading
import time
from datetime import date, datetime, timedelta
from unittest import mock

from harness.ai_viet.khung import LoiAiViet
from harness.ke_hoach import loi_nhac
from harness.ke_hoach.dung import BoDung
from harness.ke_hoach.kiem_tra import ghep_bai, soat_chu, sua_cau, sua_chinh_ta
from harness.ke_hoach.ve_anh import HetLuot
from tests.ho_tro import TestCoMayChu, TestCoRuntime

CHIEN_LUOC = "Đợt Tết 2027: bán yến sữa DTNEST làm quà biếu, giọng ấm áp, đăng lúc 9 giờ sáng."


def ngay(n: int) -> str:
    return (date.today() + timedelta(days=n)).isoformat()


class ThoThu:
    """Thợ vẽ giả: đếm số lần gọi, soát theo kịch bản cho trước."""

    def __init__(self, soat=(), loi=None) -> None:
        self.ds_soat, self.loi, self.lan_ve, self.nhac = list(soat), loi, 0, []

    def ve(self, nhac, goc):
        self.lan_ve += 1
        self.nhac.append(nhac)
        if self.loi:
            raise self.loi
        return b"\x89PNG anh gia"

    def soat(self, nhac, anh):
        return self.ds_soat.pop(0) if self.ds_soat else '{"dat": true}'


class NenKeHoach(TestCoRuntime):
    def setUp(self) -> None:
        super().setUp()
        self.addCleanup(self.rt.bo_dung.dung)

    def tao(self, so=3, che_do="chien_luoc", gio="09:00", **gu) -> int:
        from harness.web.api_ke_hoach import _doc_gu

        return self.store.tao_ke_hoach("Thử", che_do, CHIEN_LUOC, gio, _doc_gu(self.rt, gu), [
            {"ngay": ngay(i + 1), "gio": "", "dan_do": "", "dac_biet": False} for i in range(so)
        ])

    def chay(self, bo: BoDung, kh: int) -> list[dict]:
        """Chạy tuần tự trong luồng test tới khi hết việc."""
        if self.store.get_ke_hoach(kh)["trang_thai"] == "len_y":
            bo.len_y(kh)
        while viec := self.store.viec_dang_cho():
            for n in viec:
                (bo.viet if n["buoc"] == "viet" else bo.ve)(n["id"])
        return self.store.ngay_cua_ke_hoach(kh)

    def bo(self, tho=None) -> BoDung:
        bo = BoDung(self.rt, tho_ve=tho or ThoThu())
        self.addCleanup(bo.dung)
        return bo


class DungKeHoachTest(NenKeHoach):
    def test_chien_luoc_dung_du_bai_roi_duyet_mot_lan(self) -> None:
        kh = self.tao(12)
        ds = self.chay(self.bo(), kh)
        self.assertEqual({n["buoc"] for n in ds}, {"xong"})
        self.assertTrue(all(n["noi_dung"] and n["image_ref"] for n in ds))
        self.assertEqual(self.store.list_posts(), [])  # chưa duyệt thì chưa có bài nào chờ đăng
        kq = self.store.duyet_ngay([n["id"] for n in ds], "thử")
        self.assertEqual(kq, {"da_duyet": 12, "bo_qua": []})
        self.assertEqual({p["status"] for p in self.store.list_posts()}, {"Đã duyệt"})
        self.assertEqual({p["scheduled_at"][11:] for p in self.store.list_posts()}, {"09:00"})
        self.assertEqual(self.store.duyet_ngay([n["id"] for n in ds], "thử")["da_duyet"], 0)  # bấm lại không tạo trùng
        self.assertEqual(len(self.store.list_posts()), 12)

    def test_tinh_chinh_dung_lai_cho_chot_y(self) -> None:
        kh = self.tao(2, "tinh_chinh")
        tho = ThoThu()
        ds = self.chay(self.bo(tho), kh)
        self.assertEqual({n["buoc"] for n in ds}, {"chot_y"})
        self.assertEqual(self.store.get_ke_hoach(kh)["trang_thai"], "cho_chot")
        self.assertEqual(tho.lan_ve, 0)

    def test_mo_lai_ung_dung_lam_tiep_khong_ve_lai(self) -> None:
        kh = self.tao(3)
        bo, tho = self.bo(), ThoThu()
        bo.len_y(kh)
        dau = self.store.viec_dang_cho()[0]["id"]
        bo.viet(dau)
        bo.ve(dau)
        self.chay(self.bo(tho), kh)  # bộ dựng mới tinh, như vừa mở lại máy
        self.assertEqual(tho.lan_ve, 2)

    def test_nguoi_dung_sua_luc_ai_dang_ve_thi_bo_ket_qua_cu(self) -> None:
        kh = self.tao(1)
        store = self.store
        nid = store.ngay_cua_ke_hoach(kh)[0]["id"]

        class ThoCham(ThoThu):
            def ve(self, nhac, goc):
                store.sua_ngay(nid, {"image_ref": "cua-toi.png", "buoc": "xong"})
                return super().ve(nhac, goc)

        self.chay(self.bo(ThoCham()), kh)
        self.assertEqual(store.get_ngay(nid)["image_ref"], "cua-toi.png")

    def test_anh_truot_thi_ve_lai_kem_ly_do_roi_lui_ve_anh_goc(self) -> None:
        truot = '{"dat": false, "ly_do": "sai dấu chữ Tết"}'
        kh = self.tao(1)
        tho = ThoThu([truot])
        n = self.chay(self.bo(tho), kh)[0]
        self.assertEqual((tho.lan_ve, n["canh_bao"]), (2, ""))
        self.assertIn("sai dấu chữ Tết", tho.nhac[1])

        ref = self.rt.save_uploaded_image("goc.png", b"\x89PNG goc")
        a = self.store.create_asset("DTNEST", local_path=ref, product_tag="yến")
        ma = a["id"] if isinstance(a, dict) else a
        kh2 = self.store.tao_ke_hoach("Hai", "chien_luoc", CHIEN_LUOC, "09:00", self.store.get_ke_hoach(kh)["gu"],
                                      [{"ngay": ngay(9), "gio": "", "dan_do": "", "dac_biet": False}])
        n2 = self.chay(self.bo(ThoThu([truot, truot])), kh2)[0]
        self.assertEqual(json.loads(n2["anh_goc_json"]), [ma])
        self.assertEqual(n2["image_ref"], ref)
        self.assertIn("ảnh gốc", n2["canh_bao"])

    def test_nhan_ra_cau_bao_het_luot_cua_claude(self) -> None:
        from harness.ai_viet.khung import LoiAiViet
        from harness.ke_hoach.dung import _het_luot
        for cau in ("You've hit your limit · resets 3pm", "You've hit your session limit", "5-hour limit reached", "Claude AI usage limit reached"):
            self.assertTrue(_het_luot(LoiAiViet(f"Claude báo lỗi: {cau}")), cau)
        self.assertFalse(_het_luot(LoiAiViet("Claude không trả lời sau 180 giây.")))

    def test_het_luot_codex_thi_cho_khong_tinh_la_loi(self) -> None:
        kh = self.tao(1)
        n = self.chay(self.bo(ThoThu(loi=HetLuot("Codex tạm hết lượt dùng"))), kh)[0]
        self.assertEqual((n["buoc"], n["lan_thu"]), ("ve", 0))
        self.assertGreater(n["hen_lai"], datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def test_ai_viet_het_luot_thi_tu_thu_lai(self) -> None:
        kh = self.tao(1)
        bo = self.bo()
        bo.len_y(kh)
        nid = self.store.viec_dang_cho()[0]["id"]
        with mock.patch("harness.ke_hoach.dung.tao_nguoi_viet", side_effect=LoiAiViet("429: rate_limit_error")):
            bo.viet(nid)
        n = self.store.get_ngay(nid)
        self.assertEqual((n["buoc"], n["lan_thu"]), ("viet", 0))
        self.assertEqual(self.store.viec_dang_cho(), [])
        with mock.patch("harness.store.ke_hoach.now_text", return_value=n["hen_lai"]):
            self.assertEqual([n["id"] for n in self.store.viec_dang_cho()], [nid])
        bo.viet(nid)
        self.assertEqual(self.store.get_ngay(nid)["buoc"], "ve")

    def test_loi_lien_tiep_thi_dung_o_loi_va_thu_lai_duoc(self) -> None:
        kh = self.tao(1)
        bo = self.bo(ThoThu(loi=LoiAiViet("hỏng")))
        self.chay(bo, kh)
        nid = self.store.ngay_cua_ke_hoach(kh)[0]["id"]
        for _ in range(3):
            bo.ve(nid)
        self.assertEqual(self.store.get_ngay(nid)["buoc"], "loi")
        self.store.thu_lai_ngay_loi(kh)
        self.assertEqual(self.store.get_ngay(nid)["buoc"], "ve")  # chữ đã có thì chỉ vẽ lại

    def test_tam_dung_thi_khong_con_viec(self) -> None:
        kh = self.tao(2)
        self.bo().len_y(kh)
        self.store.dat_trang_thai_ke_hoach(kh, "tam_dung")
        self.assertEqual(self.store.viec_dang_cho(), [])

    def test_chi_bao_dang_lam_khi_ai_lam_that(self) -> None:
        bo, mo, vao = self.bo(), threading.Event(), threading.Semaphore(0)
        self.addCleanup(mo.set)

        def viec(_ma: int) -> None:
            vao.release()
            mo.wait(5)

        for ma in range(1, 6):
            bo._giao(bo._ve, ("ngay", ma), viec, ma)
        for _ in range(2):
            self.assertTrue(vao.acquire(timeout=5))
        lam = bo.dang_lam()
        self.assertEqual(set(lam), {1, 2})  # thợ vẽ làm 2 bài một lúc, 3 bài còn lại đang xếp hàng
        self.assertTrue(all(luc > 0 for luc in lam.values()))

    def test_hai_dot_chung_ngay_deu_ra_bai(self) -> None:
        a, b = self.tao(2), self.tao(1, gio="19:00")
        bo = self.bo()
        ds = [*self.chay(bo, a), *self.chay(bo, b)]
        self.assertEqual(self.store.duyet_ngay([n["id"] for n in ds], "thử")["da_duyet"], 3)
        gio = sorted(p["scheduled_at"] for p in self.store.list_posts() if p["scheduled_at"].startswith(ngay(1)))
        self.assertEqual(gio, [f"{ngay(1)} 09:00", f"{ngay(1)} 19:00"])

    def test_lo_ngay_thi_bao_loi_khong_dang_don(self) -> None:
        kh = self.tao(2)
        ds = self.chay(self.bo(), kh)
        self.store.duyet_ngay([n["id"] for n in ds], "thử")
        hom_qua, bay_gio = ngay(-1), datetime.now() - timedelta(minutes=1)
        a, b = (n["post_id"] for n in self.store.ngay_cua_ke_hoach(kh))
        self.store.update_post(a, {"scheduled_at": f"{hom_qua} 09:00"})
        self.store.update_post(b, {"scheduled_at": bay_gio.strftime("%Y-%m-%d %H:%M")})
        rieng = self.bai("Bài lẻ hôm qua", phut=-60 * 30)
        self.store.danh_dau_lo_ngay(ngay(0))
        tt = {p["id"]: p["status"] for p in self.store.list_posts()}
        self.assertEqual((tt[a], tt[b], tt[rieng]), ("Lỗi", "Đã duyệt", "Đã duyệt"))

    def test_huy_giu_bai_da_dang(self) -> None:
        kh = self.tao(2)
        ds = self.chay(self.bo(), kh)
        self.store.duyet_ngay([n["id"] for n in ds], "thử")
        da_dang = self.store.ngay_cua_ke_hoach(kh)[0]["post_id"]
        self.store.update_post(da_dang, {"status": "Đã đăng"})
        with self.store._connect() as conn:
            conn.execute("UPDATE posts SET post_url = 'https://facebook.com/1' WHERE id = ?", (da_dang,))
        self.assertEqual(self.store.huy_ke_hoach(kh), 1)
        self.assertEqual([p["id"] for p in self.store.list_posts()], [da_dang])
        # Đợt vào lưu trữ để bài đã đăng còn tên và màu nhãn.
        self.assertEqual(self.store.get_ke_hoach(kh)["trang_thai"], "luu_tru")
        self.assertEqual([n["post_id"] for n in self.store.ngay_cua_ke_hoach(kh)], [da_dang])

    def test_huy_dot_chua_dang_thi_xoa_han(self) -> None:
        kh = self.tao(2)
        self.assertEqual(self.store.huy_ke_hoach(kh), 2)
        self.assertIsNone(self.store.get_ke_hoach(kh))


class LoiNhacVaSoatTest(NenKeHoach):
    def test_doc_y_bo_ngay_la_va_ma_anh_la(self) -> None:
        cac = [{"ngay": "2027-02-01"}, {"ngay": "2027-02-02"}]
        tra = 'Đây: {"gio": "19h30", "cac_ngay": [{"ngay": "2027-02-01", "chu_de": "A", "anh": [3, 99, "3"]}, {"ngay": "2030-01-01", "chu_de": "B"}]}'
        y, gio = loi_nhac.doc_len_y(tra, cac, {3})
        self.assertEqual(list(y), ["2027-02-01"])
        self.assertEqual(json.loads(y["2027-02-01"]["anh_goc_json"]), [3, 3][:len(json.loads(y["2027-02-01"]["anh_goc_json"]))])
        self.assertEqual(gio, "19:30")

    def test_dip_tet(self) -> None:
        self.assertEqual(loi_nhac.dip_cua_ngay("2027-02-06"), "Mùng 1 Tết")
        self.assertEqual(loi_nhac.dip_cua_ngay("2027-02-05"), "Giao thừa")

    def test_soat_chu(self) -> None:
        dai = " Món quà nhỏ gửi người thân trong những ngày cuối năm, gói gọn sự quan tâm."
        self.assertEqual(soat_chu("Yến sữa DTNEST." + dai, ""), "")
        self.assertIn("sức khoẻ", soat_chu("Yến giúp chữa bệnh mất ngủ." + dai, ""))
        self.assertIn("chỗ trống", soat_chu("Gọi [số điện thoại] nhé." + dai, ""))
        self.assertIn("250.000", soat_chu("Chỉ 250.000đ." + dai, ""))
        self.assertEqual(soat_chu("Chỉ 250.000đ." + dai, "Giá 250000 đồng"), "")
        self.assertIn("tương tác", soat_chu("Share bài này để nhận quà." + dai, ""))
        self.assertIn("so sánh nhất", soat_chu("Yến sữa ngon nhất." + dai, ""))
        self.assertIn("trùng", soat_chu("Yến sữa." + dai, "", ("Yến sữa DTNEST." + dai,)))
        self.assertEqual(soat_chu("Chia sẻ cùng gia đình." + dai, ""), "")

    def test_sua_chinh_ta_chi_nhan_cho_sua_nho(self) -> None:
        cap = [{"sai": "ngưới", "dung": "người"}, {"sai": "Ngường", "dung": "Người"}, {"sai": "quà", "dung": "hộp quà đắt tiền"},
               {"sai": "250.000đ", "dung": "150.000đ"}, "rác"]
        self.assertEqual(sua_chinh_ta("Ngường nhà tặng ngưới thân quà 250.000đ", cap), "Người nhà tặng người thân quà 250.000đ")

    def test_sua_cau_va_ghep_bai(self) -> None:
        bai = "Mẹ thích trà. Thói quen của hai mẹ chồng là uống sớm. Còn 5 ngày nữa."
        ra = sua_cau(bai, [{"sai": "Thói quen của hai mẹ chồng là uống sớm.", "dung": "Sáng nào mẹ cũng uống sớm."},
                           {"sai": "Còn 5 ngày nữa.", "dung": "Còn 6 ngày nữa."}])
        self.assertEqual(ra, "Mẹ thích trà. Sáng nào mẹ cũng uống sớm. Còn 5 ngày nữa.")
        self.assertEqual(ghep_bai("Quà đẹp.\n\nBạn nhắn tin cho Trang nhé.", "Nhắn tin cho Trang để được tư vấn.", "#A"), "Quà đẹp.\n\nBạn nhắn tin cho Trang nhé.\n\n#A")
        self.assertEqual(ghep_bai("Quà đẹp.", "Nhắn tin cho Trang.", "#A"), "Quà đẹp.\n\nNhắn tin cho Trang.\n\n#A")

    def test_logo_khong_bi_phong_to_va_giu_dung_mau(self) -> None:
        from harness.ke_hoach.dong_logo import doc_png, dong_logo, ghi_png

        nen = ghi_png(400, 400, bytearray(bytes((250, 250, 250, 255)) * 160000))
        logo = ghi_png(40, 20, bytearray(bytes((180, 20, 30, 255)) * 800))
        w, h, px = doc_png(dong_logo(nen, logo))
        self.assertEqual((w, h), (400, 400))
        do = [i // 4 for i in range(0, len(px), 4) if px[i] < 220 and px[i + 1] < 100]
        self.assertTrue(700 <= len(do) <= 800, len(do))
        self.assertEqual(tuple(px[do[len(do) // 2] * 4:][:3]), (180, 20, 30))


class ApiKeHoachTest(TestCoMayChu):
    def setUp(self) -> None:
        super().setUp()
        self.rt.bo_dung.tho_ve = ThoThu()
        self.rt.bo_dung.bat_dau()
        self.addCleanup(self.rt.bo_dung.dung)

    def tao(self, che_do="chien_luoc", so=2, **them):
        return self.goi("POST", "/api/ke-hoach", {
            "che_do": che_do, "chien_luoc": CHIEN_LUOC, "gio": "09:00", "cac_ngay": [{"ngay": ngay(i + 1)} for i in range(so)], **them,
        })

    def cho(self, dieu_kien) -> dict:
        for _ in range(200):
            lich = self.goi("GET", "/api/lich")[1]
            if dieu_kien(lich):
                return lich
            time.sleep(0.02)
        self.fail(f"Chờ quá lâu: {lich['ke_hoach']}")

    def test_luong_chien_luoc_tu_dau_toi_cuoi(self) -> None:
        self.bai("Bài lẻ", phut=60)
        ma, kq = self.tao()
        self.assertEqual((ma, kq["so_ngay"]), (201, 2))
        lich = self.cho(lambda d: d["ke_hoach"][0]["dem"]["cho_duyet"] == 2)
        self.assertEqual(len(lich["muc"]), 3)
        self.assertEqual(self.goi("POST", f"/api/ke-hoach/{kq['id']}/duyet")[1]["da_duyet"], 2)
        muc = [m for m in self.goi("GET", "/api/lich")[1]["muc"] if m["ke_hoach_id"]]
        self.assertEqual({m["trang_thai"] for m in muc}, {"da_duyet"})

        nid = muc[0]["ngay_id"]
        # Dời giờ vẫn giữ duyệt; sửa chữ thì phải duyệt lại.
        self.assertEqual(self.goi("PATCH", f"/api/ke-hoach/ngay/{nid}", {"gio": "20:15"})[1]["muc"]["trang_thai"], "da_duyet")
        sua = self.goi("PATCH", f"/api/ke-hoach/ngay/{nid}", {"noi_dung": "Chữ mới do người dùng sửa"})[1]["muc"]
        self.assertEqual((sua["trang_thai"], sua["gio"], sua["noi_dung"]), ("cho_duyet", "20:15", "Chữ mới do người dùng sửa"))
        self.assertEqual(self.goi("POST", f"/api/ke-hoach/ngay/{nid}/duyet")[1]["muc"]["trang_thai"], "da_duyet")
        self.assertEqual(self.goi("POST", f"/api/ke-hoach/ngay/{nid}/bo-duyet")[1]["muc"]["trang_thai"], "cho_duyet")
        self.assertEqual(self.goi("POST", f"/api/ke-hoach/ngay/{nid}/viet-lai", {"loi_dan": "ngắn hơn"})[0], 200)
        self.cho(lambda d: all(m["trang_thai"] in ("cho_duyet", "da_duyet") for m in d["muc"]))
        self.assertEqual(self.goi("DELETE", f"/api/ke-hoach/{kq['id']}")[0], 200)
        self.assertEqual(len(self.goi("GET", "/api/lich")[1]["muc"]), 1)

    def test_tinh_chinh_phai_chot_y_va_duyet_tung_ngay(self) -> None:
        kh = self.tao("tinh_chinh")[1]["id"]
        lich = self.cho(lambda d: d["ke_hoach"][0]["trang_thai"] == "cho_chot")
        nid = lich["muc"][0]["ngay_id"]
        self.assertEqual(self.goi("PATCH", f"/api/ke-hoach/ngay/{nid}", {"chu_de": "Ý của tôi", "dac_biet": True})[0], 200)
        self.assertEqual(self.goi("POST", f"/api/ke-hoach/{kh}/dung")[0], 200)
        lich = self.cho(lambda d: d["ke_hoach"][0]["dem"]["cho_duyet"] == 2)
        self.assertEqual(lich["muc"][0]["chu_de"], "Ý của tôi")
        self.assertEqual(self.goi("POST", f"/api/ke-hoach/{kh}/duyet")[0], 400)
        self.assertEqual(self.goi("POST", f"/api/ke-hoach/ngay/{nid}/duyet")[0], 200)

    def test_chan_dau_vao_sai(self) -> None:
        for sai in ({"che_do": "x"}, {"chien_luoc": "ngắn"}, {"cac_ngay": []}, {"cac_ngay": [{"ngay": ngay(-2)}]},
                    {"gio": "25:00"}, {"cac_ngay": [{"ngay": "hôm nay"}]}, {"cac_ngay": [{"ngay": ngay(i)} for i in range(1, 70)]}):
            with self.subTest(sai=sai):
                ma, kq = self.tao(**sai)
                self.assertEqual(ma, 400)
                self.assertTrue(kq["error"])

    def test_duyet_lai_sau_khi_sua_o_bai_dang_khong_dang_ban_cu(self) -> None:
        kh = self.tao(so=1)[1]["id"]
        lich = self.cho(lambda d: d["ke_hoach"][0]["dem"]["cho_duyet"] == 1)
        nid = lich["muc"][0]["ngay_id"]
        self.assertEqual(self.goi("POST", f"/api/ke-hoach/ngay/{nid}/duyet")[0], 200)
        pid = self.store.get_ngay(nid)["post_id"]
        # Sửa chữ ở trang Bài đăng -> bài về Nháp với nội dung mới
        moi = "Nội dung mới đã sửa ở trang Bài đăng"
        ma, kq = self.goi("PATCH", f"/api/posts/{pid}", {"content": moi})
        self.assertEqual((ma, kq["post"]["status"]), (200, "Nháp"))
        # Duyệt lại trên lịch -> phải giữ nội dung mới, không ghi đè lại bản cũ
        ma, kq = self.goi("POST", f"/api/ke-hoach/ngay/{nid}/duyet")
        self.assertEqual((ma, kq["muc"]["trang_thai"], kq["muc"]["noi_dung"]), (200, "da_duyet", moi))
        self.assertEqual(self.store.get_post(pid)["content"], moi)
        self.assertEqual(self.store.get_ngay(nid)["noi_dung"], moi)

    def test_sua_chu_tren_lich_giu_ngay_gio_da_doi_o_bai_dang(self) -> None:
        self.tao(so=1)
        lich = self.cho(lambda d: d["ke_hoach"][0]["dem"]["cho_duyet"] == 1)
        nid = lich["muc"][0]["ngay_id"]
        self.assertEqual(self.goi("POST", f"/api/ke-hoach/ngay/{nid}/duyet")[0], 200)
        pid = self.store.get_ngay(nid)["post_id"]
        self.assertEqual(self.goi("PATCH", f"/api/posts/{pid}", {"scheduled_at": f"{ngay(18)} 16:40"})[0], 200)

        ma, kq = self.goi("PATCH", f"/api/ke-hoach/ngay/{nid}", {"noi_dung": "Bản đã sửa trên lịch"})
        muc = kq["muc"]
        self.assertEqual((ma, muc["ngay"], muc["gio"], muc["post_id"]), (200, ngay(18), "16:40", None))
        self.assertEqual(self.goi("POST", f"/api/ke-hoach/ngay/{nid}/duyet")[0], 200)
        post, = self.store.list_posts()
        self.assertEqual((post["content"], post["scheduled_at"]), ("Bản đã sửa trên lịch", f"{ngay(18)} 16:40"))

    def test_doi_cho_hai_bai_cung_dot(self) -> None:
        kh = self.tao(so=3)[1]["id"]
        self.cho(lambda d: d["ke_hoach"][0]["dem"]["cho_duyet"] == 3)
        a, b, c = self.store.ngay_cua_ke_hoach(kh)
        for x in (a, b):
            self.assertEqual(self.goi("POST", f"/api/ke-hoach/ngay/{x['id']}/duyet")[0], 200)
        duong = f"/api/ke-hoach/ngay/{a['id']}"
        ma, kq = self.goi("PATCH", duong, {"ngay": b["ngay"], "gio": "15:00", "doi_cho": True})
        self.assertEqual((ma, kq["muc"]["ngay"], kq["muc"]["gio"], kq["muc"]["trang_thai"]), (200, b["ngay"], "15:00", "da_duyet"))
        self.assertEqual({(p["content"], p["scheduled_at"], p["status"]) for p in self.store.list_posts()}, {
            (a["noi_dung"], f"{b['ngay']} 15:00", "Đã duyệt"), (b["noi_dung"], f"{a['ngay']} 09:00", "Đã duyệt"),
        })
        # Đổi với bài chưa duyệt, và bài kia đã lên Trang thì giữ nguyên cả hai
        self.assertEqual(self.goi("PATCH", duong, {"ngay": c["ngay"], "gio": "15:00", "doi_cho": True})[0], 200)
        self.assertEqual(self.store.get_ngay(c["id"])["ngay"], b["ngay"])
        self.store.update_post(self.store.get_ngay(b["id"])["post_id"], {"post_url": "https://facebook.com/1", "status": "Đã đăng"})
        truoc = self.store.ngay_cua_ke_hoach(kh)
        self.assertEqual(self.goi("PATCH", duong, {"ngay": a["ngay"], "gio": "15:00", "doi_cho": True})[0], 400)
        self.assertEqual(self.store.ngay_cua_ke_hoach(kh), truoc)

    def test_sua_ngay_trung_khong_lam_hong_post_va_chan_doi_gio_qua_khu(self) -> None:
        kh = self.tao(so=2)[1]["id"]
        lich = self.cho(lambda d: d["ke_hoach"][0]["dem"]["cho_duyet"] == 2)
        self.assertEqual(self.goi("POST", f"/api/ke-hoach/{kh}/duyet")[1]["da_duyet"], 2)
        ds = self.store.ngay_cua_ke_hoach(kh)
        nid1, ngay2, pid1 = ds[0]["id"], ds[1]["ngay"], ds[0]["post_id"]
        post_truoc = self.store.get_post(pid1)
        # Dời sang ngày đã có bài khác -> 400 và post cũ còn nguyên
        self.assertEqual(self.goi("PATCH", f"/api/ke-hoach/ngay/{nid1}", {"ngay": ngay2, "gio": "10:00"})[0], 400)
        self.assertEqual(self.store.get_post(pid1)["scheduled_at"], post_truoc["scheduled_at"])
        self.assertEqual(self.store.get_post(pid1)["status"], "Đã duyệt")
        # Dời bài đã duyệt về quá khứ -> 400 và post cũ còn nguyên
        self.assertEqual(self.goi("PATCH", f"/api/ke-hoach/ngay/{nid1}", {"ngay": ngay(-1), "gio": "08:00"})[0], 400)
        self.assertEqual(self.store.get_post(pid1)["scheduled_at"], post_truoc["scheduled_at"])
        # Ảnh không hợp lệ (thư mục hoặc không tồn tại) -> 400
        for ref_sai in (".", "../bi-mat.png", "khong-ton-tai.png"):
            self.assertEqual(self.goi("PATCH", f"/api/ke-hoach/ngay/{nid1}", {"image_ref": ref_sai})[0], 400)

    def test_co_logo_va_du_lieu_gu_la_khong_loi_500(self) -> None:
        ma1, kq1 = self.tao(so=1, cac_ngay=[{"ngay": ngay(15)}], gu={"co_logo": 0.14})
        self.assertEqual(ma1, 201)
        self.assertEqual(self.store.get_ke_hoach(kq1["id"])["gu"]["co_logo"], 0.14)
        ma2, kq2 = self.tao(
            so=1,
            cac_ngay=[{"ngay": ngay(16)}],
            gu={"co_logo": "lon", "vi_tri_logo": ["la"], "logo_id": {"x": 1}, "san_pham_ids": [True, {}, "abc"]},
        )
        self.assertEqual(ma2, 201)
        gu2 = self.store.get_ke_hoach(kq2["id"])["gu"]
        self.assertEqual((gu2["co_logo"], gu2["vi_tri_logo"], gu2["logo_id"], gu2["san_pham_ids"]), (0.26, "tren-trai", 0, []))

    def test_duyet_bai_dang_giu_cho_bi_bo_qua(self) -> None:
        kh = self.tao(so=1)[1]["id"]
        lich = self.cho(lambda d: d["ke_hoach"][0]["dem"]["cho_duyet"] == 1)
        nid = lich["muc"][0]["ngay_id"]
        self.assertEqual(self.goi("POST", f"/api/ke-hoach/ngay/{nid}/duyet")[0], 200)
        pid = self.store.get_ngay(nid)["post_id"]
        self.store.update_post(pid, {"idempotency_key": "dang-giu-cho"})
        kq = self.store.duyet_ngay([nid], "thử")
        self.assertEqual(kq["da_duyet"], 0)
        self.assertEqual(len(kq["bo_qua"]), 1)
        self.assertIn("giữ chỗ", kq["bo_qua"][0]["ly_do"])

    def test_trang_moi_mo_duoc(self) -> None:
        import urllib.request

        for duong in ("/", "/ke-hoach", "/viet", "/bai-dang"):
            with urllib.request.urlopen(self.url + duong, timeout=5) as r:
                self.assertEqual(r.status, 200)
