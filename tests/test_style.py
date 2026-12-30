"""Style ảnh, ghim sản phẩm, nhãn đợt, vẽ một ảnh riêng, và nâng cấp bảng kế hoạch cũ."""

from __future__ import annotations

import json
import sqlite3
import time
import unittest
from datetime import date, timedelta

from db_migrations import KE_HOACH_SQL, run_migrations
from harness.ke_hoach import loi_nhac, style
from harness.ke_hoach.dong_logo import ghi_png
from meta_client import LINK_CHAY_THU
from tests.ho_tro import TestCoMayChu

CHIEN_LUOC = "Đợt Tết bán trà sữa: tuần đầu kể chuyện, tuần sau giới thiệu hộp quà cho gia đình."


def ngay(i: int) -> str:
    return (date.today() + timedelta(days=i)).isoformat()


def mau_style(ma: str, **kw) -> dict:
    return {
        "id": ma, "ten": f"Style {ma}", "vibe": "ấm", "phong_cach": "ảnh chụp",
        "mau": {"giu_co_dinh": ["đỏ son #B3261E"], "luan_phien": ["kem", "vàng #e0a020", "nâu"]}, "prompt": "Ánh sáng mềm", **kw,
    }


class NangCapBangTest(unittest.TestCase):
    def test_bang_cu_mat_khoa_moi_ngay_mot_bai_va_giu_du_lieu(self) -> None:
        conn = sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        run_migrations(conn)
        for bang in ("ke_hoach_ngay", "ke_hoach"):
            conn.execute(f"DROP TABLE {bang}")
        cu = KE_HOACH_SQL[1].replace("ngay TEXT NOT NULL,", "ngay TEXT NOT NULL UNIQUE,")
        for bo in ("        style_id TEXT NOT NULL DEFAULT '',\n", "        mau_phu TEXT NOT NULL DEFAULT '',\n", "        ghim_json TEXT NOT NULL DEFAULT '',\n"):
            cu = cu.replace(bo, "")
        cu = cu.replace("updated_at TEXT NOT NULL,\n        UNIQUE (ke_hoach_id, ngay)", "updated_at TEXT NOT NULL")
        conn.execute(KE_HOACH_SQL[0].replace("        mau TEXT NOT NULL DEFAULT '',\n", ""))
        conn.execute(cu)
        conn.execute("INSERT INTO ke_hoach (id, ten, che_do, chien_luoc, created_at, updated_at) VALUES (1, 'Cũ', 'chien_luoc', 'x', '', '')")
        them = "INSERT INTO ke_hoach_ngay (ke_hoach_id, ngay, noi_dung, updated_at) VALUES (?, '2027-01-05', ?, '')"
        conn.execute(them, (1, "Chữ cũ"))
        conn.commit()
        run_migrations(conn)
        run_migrations(conn)
        conn.execute(them, (2, "Đợt khác"))
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute(them, (1, "Trùng trong một đợt"))
        self.assertEqual([r[0] for r in conn.execute("SELECT noi_dung FROM ke_hoach_ngay ORDER BY id")], ["Chữ cũ", "Đợt khác"])


class ChiaStyleTest(unittest.TestCase):
    def test_ngay_gan_tay_khong_bi_luan_phien_de(self) -> None:
        ds = style.doc_ds_style([mau_style("a"), mau_style("b"), mau_style("tet", dung="ngay", ngay=["2027-02-03"])])
        chia = style.chia_style(ds, [f"2027-02-0{i}" for i in range(1, 7)])
        self.assertEqual([chia[f"2027-02-0{i}"]["style_id"] for i in range(1, 7)], ["a", "b", "tet", "a", "b", "a"])
        self.assertEqual([chia[f"2027-02-0{i}"]["mau_phu"] for i in (1, 4, 6)], ["kem", "vàng (#e0a020)", "nâu"])

    def test_note_chinh_xac_di_nguyen_van(self) -> None:
        note = "Nền ĐỎ, chữ   to\nkhông có người"
        s = style.doc_style(mau_style("a", note=note, note_dung="chinh_xac"))
        self.assertIn(note, style.ta_style(s, "kem"))
        self.assertIn("NGUYÊN VĂN", style.ta_style(s, "kem"))
        self.assertNotIn("NGUYÊN VĂN", style.ta_style({**s, "note_dung": "tu_custom"}, ""))

    def test_doc_goi_y_cua_ai(self) -> None:
        tra = "Đây ạ: " + json.dumps({"styles": [mau_style("a"), {"ten": "rỗng"}, "sai"]}, ensure_ascii=False)
        ds = style.doc_goi_y(tra, 4)
        self.assertEqual([s["ten"] for s in ds], ["Style a"])
        self.assertEqual(ds[0]["mau"]["giu_co_dinh"], [{"ten": "đỏ son", "ma": "#b3261e"}])

    def test_loi_nhac_ve_co_style_va_khoa_san_pham(self) -> None:
        gu = {"styles": style.doc_ds_style([mau_style("a")]), "mau": [], "phong_cach": "", "bo_cuc": "", "khung_canh": "", "kieu_chu": "",
              "ghi_chu_anh": "", "tranh": "", "co_chu": False, "logo_id": 0, "ti_le": "1:1"}
        n = {"chu_de": "A", "goc": "", "canh": "B", "chu_tren_anh": "", "style_id": "a", "mau_phu": "kem"}
        ln = loi_nhac.ve_anh({"gu": gu}, n, co_anh_goc=True, so_ghim=2)
        self.assertIn("Màu phụ của ảnh này: kem", ln)
        self.assertGreater(ln.index("QUY TẮC CAO NHẤT: 2 sản phẩm"), ln.index("STYLE ẢNH"))


class StyleQuaMayChuTest(TestCoMayChu):
    def setUp(self) -> None:
        super().setUp()
        self.rt.bo_dung.bat_dau()
        self.addCleanup(self.rt.bo_dung.dung)
        self.anh = []
        for i in range(4):
            (self.rt.uploads_dir / f"sp{i}.png").write_bytes(ghi_png(8, 8, bytearray(bytes((i, 9, 9, 255)) * 64)))
            self.anh.append(self.store.create_asset(f"Sản phẩm {i}", local_path=f"sp{i}.png")["id"])

    def tao(self, **doi) -> tuple[int, dict]:
        return self.goi("POST", "/api/ke-hoach", {
            "che_do": "chien_luoc", "ten": "Đợt Tết", "chien_luoc": CHIEN_LUOC, "gio": "09:00", "mau": "tim",
            "cac_ngay": [{"ngay": ngay(i)} for i in (1, 2, 3)], "gu": {"styles": [mau_style("a"), mau_style("b")]}, **doi,
        })

    def cho(self, ham) -> dict:
        for _ in range(100):
            if ham(d := self.goi("GET", "/api/lich")[1]):
                return d
            time.sleep(0.05)
        self.fail(f"Chờ quá lâu: {d['ke_hoach']}")

    def test_ghim_chung_va_ghim_rieng(self) -> None:
        a, b, c, _ = self.anh
        cac = [{"ngay": ngay(1)}, {"ngay": ngay(2), "ghim_ids": [c]}, {"ngay": ngay(3), "ghim_ids": []}]
        ma, kq = self.tao(cac_ngay=cac, gu={"styles": [mau_style("a"), mau_style("b")], "ghim_ids": [a, b]})
        self.assertEqual(ma, 201, kq)
        d = self.cho(lambda d: d["ke_hoach"][0]["dem"]["cho_duyet"] == 3)
        self.assertEqual([m["anh_goc_ids"] for m in d["muc"][:2]], [[a, b], [c]])
        self.assertEqual([m["style_id"] for m in d["muc"]], ["a", "b", "a"])
        self.assertEqual((d["ke_hoach"][0]["mau"], len(d["ke_hoach"][0]["styles"])), ("tim", 2))
        self.assertEqual(self.goi("PATCH", f"/api/ke-hoach/{kq['id']}", {"ten": "Tên mới", "mau": "cam"})[0], 200)
        kh = self.goi("GET", "/api/lich")[1]["ke_hoach"][0]
        self.assertEqual((kh["ten"], kh["mau"]), ("Tên mới", "cam"))
        self.assertEqual(self.goi("PATCH", f"/api/ke-hoach/{kq['id']}", {"mau": "la-la"})[0], 400)
        nid = d["muc"][0]["ngay_id"]
        m = self.goi("PATCH", f"/api/ke-hoach/ngay/{nid}", {"style_id": "b", "anh_goc_ids": [c]})[1]["muc"]
        self.assertEqual((m["style_id"], m["ghim_ids"], m["anh_goc_ids"]), ("b", [c], [c]))
        self.assertEqual(self.goi("PATCH", f"/api/ke-hoach/ngay/{nid}", {"style_id": "khong-co"})[0], 400)
        self.assertEqual([s["ten"] for s in self.goi("GET", "/api/style")[1]["styles"]], ["Style a", "Style b"])

    def test_bo_style_luu_theo_san_pham(self) -> None:
        a, b, *_ = self.anh
        bo = {"styles": [mau_style("a", dung="ngay", ngay=["2027-01-05"])], "ghim_ids": [a, 9999], "sp_ids": [a], "giong_van": "ấm", "logo_id": 3}
        ma, kq = self.goi("POST", "/api/bo-style", bo)
        self.assertEqual((ma, kq["ghim_ids"], kq["styles"][0]["ngay"], kq["styles"][0]["dung"]), (200, [a], [], "luan_phien"))
        kq2 = self.goi("POST", "/api/bo-style", {**bo, "ghim_ids": [b], "sp_ids": [b]})[1]
        self.assertNotEqual(kq["ten"], kq2["ten"])
        self.assertEqual(self.goi("PUT", f"/api/bo-style/{kq['id']}", {**bo, "ten": "Yến đỏ"})[1]["ten"], "Yến đỏ")
        ds = self.goi("GET", "/api/bo-style")[1]["bo"]
        self.assertEqual([(x["ten"], x["sp_ids"]) for x in ds], [("Yến đỏ", [a]), (kq2["ten"], [b])])
        self.goi("DELETE", f"/api/bo-style/{kq['id']}")
        self.assertEqual(self.goi("PUT", f"/api/bo-style/{kq['id']}", bo)[0], 404)
        self.assertEqual(len(self.goi("GET", "/api/bo-style")[1]["bo"]), 1)

    def test_bo_style_lay_san_tu_dot_cu_dung_mot_lan(self) -> None:
        a = self.store.create_asset("Hộp", local_path="sp0.png", product_tag="hộp, Okinawa")["id"]
        self.tao(gu={"styles": [mau_style("a")], "ghim_ids": [a], "giong_van": "vui"})
        with sqlite3.connect(self.rt.store.db_path) as conn:
            conn.execute("DROP TABLE bo_style")
            run_migrations(conn)
            run_migrations(conn)
        (bo,) = self.goi("GET", "/api/bo-style")[1]["bo"]
        self.assertEqual((bo["ten"], bo["ghim_ids"], bo["giong_van"], len(bo["styles"])), ("Okinawa", [a], "vui", 1))

    def test_ghim_qua_ba_anh_thi_bao(self) -> None:
        ma, kq = self.tao(gu={"ghim_ids": self.anh})
        self.assertEqual(ma, 400)
        self.assertIn("tối đa 3", kq["error"])
        self.assertEqual(self.tao(gu={"ghim_ids": [9999]})[0], 400)

    def test_san_pham_ghim_mat_thi_dung_lai_khong_ve_bua(self) -> None:
        self.tao(gu={"ghim_ids": [self.anh[0]]}, che_do="tinh_chinh")
        d = self.cho(lambda d: d["ke_hoach"][0]["trang_thai"] == "cho_chot")
        (self.rt.uploads_dir / "sp0.png").unlink()
        self.goi("POST", f"/api/ke-hoach/{d['ke_hoach'][0]['id']}/dung")
        d = self.cho(lambda d: d["ke_hoach"][0]["dem"]["loi"] == 3)
        self.assertIn("ghim", d["muc"][0]["loi"])
        self.assertEqual(d["muc"][0]["image_ref"], "")

    def test_goi_y_style_va_ve_mot_anh(self) -> None:
        self.assertEqual(self.goi("POST", "/api/style/goi-y", {})[0], 400)
        ds = self.goi("POST", "/api/style/goi-y", {"chien_luoc": CHIEN_LUOC})[1]["styles"]
        self.assertEqual(len(ds), 4)
        self.assertEqual(len(self.goi("POST", "/api/style/goi-y", {"mo_ta": "phim cũ"})[1]["styles"]), 1)
        so_anh = len(self.store.list_assets())

        def ve(**them) -> dict:
            ma, kq = self.goi("POST", "/api/ve-anh", {"style": ds[0], "ghim_ids": self.anh[:1], "noi_dung": "Bài lẻ hôm nay", **them})
            self.assertEqual(ma, 202, kq)
            for _ in range(200):
                if (xem := self.goi("GET", f"/api/ve-anh/{kq['ma']}")[1])["trang_thai"] != "dang_ve":
                    return xem
                time.sleep(0.02)
            self.fail("vẽ quá lâu")

        thu = ve()
        self.assertEqual(thu["trang_thai"], "xong", thu)
        ve(luu_kho=True)
        ten = [(a["name"], a["product_tag"], a["local_path"] != "") for a in self.store.list_assets()[so_anh:]]
        self.assertEqual(ten, [("Vẽ thử Bài lẻ hôm nay", "ảnh AI vẽ", True), ("AI vẽ Bài lẻ hôm nay", "ảnh AI vẽ", True)])
        self.assertEqual(self.store.list_assets()[so_anh]["local_path"], thu["image_ref"])
        # Ảnh AI vẽ không được dùng làm ảnh sản phẩm thật.
        self.assertEqual(self.tao(gu={"ghim_ids": [self.store.list_assets()[-1]["id"]]})[0], 400)

    def test_so_lieu_theo_bai_chay_thu_khong_co_so(self) -> None:
        that, thu = self.bai("Thật"), self.bai("Thử")
        with self.store._connect() as conn:
            for i, link in ((that, "https://facebook.com/1"), (thu, LINK_CHAY_THU + "1")):
                conn.execute("UPDATE posts SET status = 'Đã đăng', post_url = ? WHERE id = ?", (link, i))
        so = {"views": 120, "reactions": 9, "comments": 2, "shares": 1}
        self.store.luu_so_lieu(that, "https://facebook.com/1", so)
        self.store.luu_so_lieu(thu, LINK_CHAY_THU + "1", so)
        muc = {m["post_id"]: m for m in self.goi("GET", "/api/lich")[1]["muc"]}
        self.assertEqual(muc[that]["so_lieu"]["views"], 120)
        self.assertIsNone(muc[thu]["so_lieu"])


if __name__ == "__main__":
    unittest.main()
