"""Bảng màu và tài nguyên giao diện: đủ tương phản, đủ icon, không cần mạng."""

from __future__ import annotations

import re
import unittest

from harness.config import BASE_DIR

STATIC = BASE_DIR / "static"
CSS = (STATIC / "css/chung.css").read_text(encoding="utf-8")
MAU = dict(re.findall(r"--([\w-]+):\s*(#[0-9a-f]{6})\b", CSS))


def tuong_phan(a: str, b: str) -> float:
    def sang(ma: str) -> float:
        kenh = [int(ma[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = (k / 12.92 if k <= 0.04045 else ((k + 0.055) / 1.055) ** 2.4 for k in kenh)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    cao, thap = sorted((sang(a), sang(b)), reverse=True)
    return (cao + 0.05) / (thap + 0.05)


class GiaoDienTest(unittest.TestCase):
    def test_chu_tren_nen_dat_4_5(self) -> None:
        cap = [
            *((chu, nen) for chu in ("text", "muted", "link", "err-fg") for nen in ("bg", "card")),
            ("text", "draft-bg"), ("text", "phu"), ("text", "phu-hover"), ("muted", "phu"), ("err-fg", "err-bg"),
            ("primary-fg", "primary"), ("primary-fg", "primary-hover"), ("primary-fg", "err-fg"), ("primary-fg", "err-hover"), ("text", "cam-nhat"),
            ("nhan-fg", "nhan"), ("nhan-fg", "nhan-hover"),
            *((f"{ten}-fg", f"{ten}-bg") for ten in ("thu", "ok", "draft", "cho")),
        ]
        for chu, nen in cap:
            with self.subTest(chu=chu, nen=nen):
                self.assertGreaterEqual(tuong_phan(MAU[chu], MAU[nen]), 4.5)

    def test_mau_chi_khai_bao_mot_cho(self) -> None:
        sau_bien = CSS.split("\n}\n", 1)[1]
        khac = [sau_bien, *(p.read_text(encoding="utf-8") for p in STATIC.rglob("*") if p.suffix in (".html", ".js"))]
        khac += [(STATIC / f"css/{ten}.css").read_text(encoding="utf-8") for ten in ("viet", "bien-tap", "theo-doi", "lich-thang", "ke-hoach", "style-anh", "kho")]
        for text in khac:
            self.assertNotRegex(text, r"#[0-9a-fA-F]{3,8}\b(?=\s*[;,)\"'])|rgba?\(")

    def test_trang_nao_mo_hop_kho_thi_nap_kieu_cua_hop(self) -> None:
        def cac_module(ten: str, da: set[str]) -> set[str]:
            if ten not in da:
                da.add(ten)
                for con in re.findall(r'from "\./([\w-]+)\.js"', (STATIC / f"js/{ten}.js").read_text(encoding="utf-8")):
                    cac_module(con, da)
            return da

        for p in STATIC.glob("*.html"):
            html = p.read_text(encoding="utf-8")
            goc = re.findall(r'src="/static/js/([\w-]+)\.js"', html)
            if any("kho-anh" in cac_module(g, set()) for g in goc):
                with self.subTest(trang=p.name):
                    self.assertIn("/static/css/kho.css", html)

    def test_cac_id_giao_dien_trung_khop_javascript(self) -> None:
        pages = {
            "viet": "viet", "bai-dang": "index", "so-lieu": "so-lieu",
            "nhat-ky-agent": "nhat-ky-agent",
            "kho-anh-trang": "kho-anh", "lich-thang": "lich", "ke-hoach": "ke-hoach",
        }
        for module, page in pages.items():
            with self.subTest(page=page):
                script = (STATIC / f"js/{module}.js").read_text(encoding="utf-8")
                html = (STATIC / f"{page}.html").read_text(encoding="utf-8")
                ids = set(re.findall(r'\$\("([\w-]+)"\)', script))
                found = set(re.findall(r'id="([\w-]+)"', html))
                self.assertEqual(ids - found, set())

    def test_du_icon_va_khong_tai_tu_mang(self) -> None:
        co = set(re.findall(r'<symbol id="([\w-]+)"', (STATIC / "icon.svg").read_text(encoding="utf-8")))
        chung = (STATIC / "js/chung.js").read_text(encoding="utf-8")
        kieu = re.search(r"KIEU_NHAN = \{(.*?)\};", chung, re.S)[1]
        dung = {hinh for _, hinh in re.findall(r'\["([\w-]+)", "([\w-]+)"\]', kieu)}
        for p in STATIC.rglob("*.js"):
            dung |= set(re.findall(r'(?:icon|nutHinh|nut)\("([a-z][a-z-]*)"', p.read_text(encoding="utf-8")))
        for p in STATIC.rglob("*.html"):
            dung |= set(re.findall(r"icon\.svg#([\w-]+)", p.read_text(encoding="utf-8")))
        self.assertTrue(dung)
        self.assertLessEqual(dung, co)
        phong = (STATIC / "font/phong.css").read_text(encoding="utf-8")
        for file in re.findall(r'url\("([^"]+)"\)', phong):
            self.assertTrue((STATIC / "font" / file).is_file(), file)
        for text in (CSS, phong):
            self.assertNotRegex(text, r"url\([\"']?(https?:)?//")


if __name__ == "__main__":
    unittest.main()
