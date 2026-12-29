"""Kiểm thử bộ đọc tệp kế hoạch."""

from __future__ import annotations

import subprocess
import unittest
import zipfile
from io import BytesIO
from unittest import mock

from harness.ke_hoach.doc_tep import LoiDocTep, doc_tep


W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def tao_docx(body_xml: str) -> bytes:
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", f'<?xml version="1.0" encoding="UTF-8"?><w:document {W}><w:body>{body_xml}</w:body></w:document>')
    return buf.getvalue()


class TestDocTepVanBan(unittest.TestCase):
    def test_utf8_bom_nfc_va_dong_trong(self):
        s = "\ufeffTài liệu \u0111\u1ed9i\n\n\n\nDòng sau\r\n\r\n\r\nHết\r"
        ket_qua = doc_tep("ke-hoach.MD", s.encode("utf-8"))
        self.assertEqual(ket_qua, "Tài liệu đội\n\nDòng sau\n\nHết")

    def test_utf16_va_cp1258(self):
        s = "Kế hoạch năm mới: ước mơ & đồng hành"
        self.assertEqual(doc_tep("a.txt", s.encode("utf-16")), s)
        s2 = "Kế hoạch 2026: bán 100 tấn yến & quà Tết"
        self.assertEqual(doc_tep("a.txt", "Kê\u0301 hoa\u0323ch 2026: ba\u0301n 100 tâ\u0301n yê\u0301n & qua\u0300 Tê\u0301t".encode("cp1258")), s2)

    def test_cat_toi_da_o_ranh_gioi_dong_va_qua_dung_luong(self):
        dong = "á" * 1000
        van_ban = "\n".join([dong] * 100)
        ket_qua = doc_tep("dai.txt", van_ban.encode("utf-8"))
        self.assertLessEqual(len(ket_qua), 60_000)
        self.assertTrue(all(len(d) == 1000 for d in ket_qua.split("\n")))
        with self.assertRaises(LoiDocTep):
            doc_tep("a.txt", b"x" * (10 * 1024 * 1024 + 1))

    def test_duoi_lanh_va_doc_zip_trong_doc(self):
        with self.assertRaisesRegex(LoiDocTep, "Chỉ nhận file .md, .txt, .docx, .doc hoặc .pdf."):
            doc_tep("kehoach.xlsx", b"abc")
        d = tao_docx("<w:p><w:r><w:t>Nội dung doc giả mạo</w:t></w:r></w:p>")
        self.assertEqual(doc_tep("cu.doc", d), "Nội dung doc giả mạo")

    def test_doc_cu_khong_co_cong_cu(self):
        with mock.patch("harness.ke_hoach.doc_tep.shutil.which", return_value=None):
            with self.assertRaisesRegex(LoiDocTep, "Mở bằng Word rồi lưu thành .docx."):
                doc_tep("cu.doc", b"\xd0\xcf\x11\xe0" + b"\x00" * 100)


class TestDocTepDocx(unittest.TestCase):
    def test_bang_heading_danh_sach_thu_tu_va_khong_lap(self):
        body = (
            '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Kế hoạch Tết 2026</w:t></w:r></w:p>'
            '<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>'
            '<w:r><w:t>Đầu tiên</w:t></w:r><w:r><w:tab/><w:t>phụ</w:t><w:br/><w:t>dòng 2</w:t></w:r></w:p>'
            '<w:tbl>'
            '<w:tr><w:tc><w:p><w:r><w:t>Tỉnh</w:t></w:r></w:p><w:p><w:r><w:t>phía Nam</w:t></w:r></w:p></w:tc>'
            '<w:tc><w:p><w:r><w:t>Số</w:t><w:t> lượng</w:t></w:r></w:p></w:tc></w:tr>'
            '<w:tr><w:tc><w:p><w:r><w:t>Nha Trang</w:t></w:r></w:p></w:tc>'
            '<w:tc><w:p><w:r><w:t>100 hộp</w:t></w:r></w:p></w:tc></w:tr>'
            '</w:tbl>'
            '<w:p><w:r><w:t>Sau bảng</w:t></w:r></w:p>'
        )
        kq = doc_tep("kh.docx", tao_docx(body))
        self.assertEqual(kq.splitlines(), [
            "# Kế hoạch Tết 2026",
            "- Đầu tiên\tphụ",
            "dòng 2",
            "Tỉnh phía Nam | Số lượng",
            "Nha Trang | 100 hộp",
            "Sau bảng",
        ])

    def test_chan_doctype_va_zip_bomb(self):
        xml = f'<?xml version="1.0"?><!DOCTYPE w:document [<!ENTITY x "hack">]><w:document {W}><w:body/></w:document>'.encode()
        buf = BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("word/document.xml", xml)
        with self.assertRaisesRegex(LoiDocTep, "DOCTYPE/ENTITY"):
            doc_tep("x.docx", buf.getvalue())

        buf2 = BytesIO()
        with zipfile.ZipFile(buf2, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("word/document.xml", b"<w:body>" + b" " * (21 * 1024 * 1024) + b"</w:body>")
        with self.assertRaisesRegex(LoiDocTep, "quá lớn khi giải nén"):
            doc_tep("bomb.docx", buf2.getvalue())

    def test_docx_hong_nen_ma_hoa_va_tep_rong_nhi_phan(self):
        import zlib

        hop_le = tao_docx("<w:p><w:r><w:t>Nội dung đủ dài để nén</w:t></w:r></w:p>")
        with mock.patch("harness.ke_hoach.doc_tep._giai_nen_zip", side_effect=zlib.error("corrupt")):
            with self.assertRaisesRegex(LoiDocTep, "bị lỗi"):
                doc_tep("hong.docx", hop_le)
        with mock.patch("harness.ke_hoach.doc_tep._giai_nen_zip", side_effect=RuntimeError("File is encrypted, password required")):
            with self.assertRaisesRegex(LoiDocTep, "mật khẩu"):
                doc_tep("khoa.docx", hop_le)
        with self.assertRaisesRegex(LoiDocTep, "không có nội dung"):
            doc_tep("rong.docx", tao_docx("<w:p></w:p>"))
        with self.assertRaisesRegex(LoiDocTep, "không có nội dung"):
            doc_tep("rong.txt", b"   \n\t\n")
        with self.assertRaisesRegex(LoiDocTep, "không phải tệp chữ"):
            doc_tep("gia.txt", b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")


class TestDocTepPdf(unittest.TestCase):
    def _doc(self, ra=b"", loi=b"", ma=0):
        kq = subprocess.CompletedProcess([], ma, ra, loi)
        with mock.patch("harness.ke_hoach.doc_tep.shutil.which", return_value="/usr/bin/pdftotext"), \
                mock.patch("harness.ke_hoach.doc_tep.subprocess.run", return_value=kq):
            return doc_tep("vanban.pdf", b"%PDF-1.4 x")

    def test_doc_duoc_chu_tieng_viet(self):
        self.assertIn("quà biếu Tết", self._doc("Chiến lược quà biếu Tết cho bố mẹ".encode()))

    def test_bao_ro_anh_quet_mat_khau_va_thieu_cong_cu(self):
        with self.assertRaisesRegex(LoiDocTep, "ảnh quét"):
            self._doc(b"  ")
        with self.assertRaisesRegex(LoiDocTep, "mật khẩu"):
            self._doc(loi=b"Command Line Error: Incorrect password", ma=1)
        with mock.patch("harness.ke_hoach.doc_tep.shutil.which", return_value=None):
            with self.assertRaisesRegex(LoiDocTep, "thiếu công cụ"):
                doc_tep("a.pdf", b"%PDF-1.4 x")


if __name__ == "__main__":
    unittest.main()
