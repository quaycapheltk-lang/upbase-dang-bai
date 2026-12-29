"""Đọc tệp chiến lược (.md, .txt, .docx, .doc, .pdf) thành văn bản sạch."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import unicodedata
import zipfile
import zlib
from io import BytesIO
from pathlib import Path
import xml.etree.ElementTree as ET

class LoiDocTep(ValueError):
    """Lỗi khi đọc tệp đầu vào."""


DUNG_LUONG_TOI_DA = 10 * 1024 * 1024
KY_TU_TOI_DA = 60_000
KICH_THUOC_GIAN_NOI_DUNG = 20 * 1024 * 1024
W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _lam_sach(van_ban: str) -> str:
    van_ban = unicodedata.normalize("NFC", van_ban.lstrip("\ufeff"))
    van_ban = van_ban.replace("\r\n", "\n").replace("\r", "\n")
    dong = [d.rstrip() for d in van_ban.split("\n")]
    ket_qua: list[str] = []
    trong = 0
    for d in dong:
        if d.strip():
            ket_qua.append(d)
            trong = 0
        else:
            trong += 1
            if trong <= 1 and ket_qua:
                ket_qua.append("")
    while ket_qua and not ket_qua[-1]:
        ket_qua.pop()
    van_ban = "\n".join(ket_qua)
    if len(van_ban) > KY_TU_TOI_DA:
        cat = van_ban.rfind("\n", 0, KY_TU_TOI_DA + 1)
        van_ban = van_ban[:cat if cat > 0 else KY_TU_TOI_DA]
    return van_ban.strip("\n")


def _giai_nen_zip(zf: zipfile.ZipFile, ten: str) -> bytes:
    try:
        info = zf.getinfo(ten)
    except KeyError as exc:
        raise LoiDocTep("File .docx bị lỗi: thiếu nội dung văn bản.") from exc
    if info.file_size > KICH_THUOC_GIAN_NOI_DUNG:
        raise LoiDocTep("File .docx quá lớn khi giải nén.")
    with zf.open(info) as f:
        du_lieu = f.read(KICH_THUOC_GIAN_NOI_DUNG + 1)
    if len(du_lieu) > KICH_THUOC_GIAN_NOI_DUNG:
        raise LoiDocTep("File .docx quá lớn khi giải nén.")
    return du_lieu


def _chu_cua_doan(p: ET.Element) -> str:
    phan: list[str] = []
    for el in p.iter():
        tag = el.tag
        if tag == W_NS + "t":
            phan.append(el.text or "")
        elif tag == W_NS + "tab":
            phan.append("\t")
        elif tag in (W_NS + "br", W_NS + "cr"):
            phan.append("\n")
    chu = "".join(phan)
    ppr = p.find(W_NS + "pPr")
    if ppr is not None:
        if ppr.find(W_NS + "numPr") is not None and chu.strip():
            chu = "- " + chu
        else:
            ps = ppr.find(W_NS + "pStyle")
            val = ps.get(W_NS + "val", "") if ps is not None else ""
            if val.lower().startswith(("heading", "title")) and chu.strip():
                chu = "# " + chu
    return chu


def _doc_khoi(el: ET.Element, out: list[str]) -> None:
    for con in el:
        if con.tag == W_NS + "p":
            out.append(_chu_cua_doan(con))
        elif con.tag == W_NS + "tbl":
            for tr in con.findall(W_NS + "tr"):
                cac_o = []
                for tc in tr.findall(W_NS + "tc"):
                    cac_p = [_chu_cua_doan(p).replace("\n", " ") for p in tc.findall(W_NS + "p")]
                    cac_o.append(" ".join(x for x in cac_p if x.strip()))
                out.append(" | ".join(cac_o))
        elif con.tag == W_NS + "sdt":
            noi_dung = con.find(W_NS + "sdtContent")
            if noi_dung is not None:
                _doc_khoi(noi_dung, out)


def _doc_docx(du_lieu: bytes) -> str:
    try:
        with zipfile.ZipFile(BytesIO(du_lieu)) as zf:
            xml_data = _giai_nen_zip(zf, "word/document.xml")
    except RuntimeError as exc:
        if "encrypted" in str(exc).lower() or "password" in str(exc).lower():
            raise LoiDocTep("File .docx có mật khẩu bảo vệ. Hãy mở khóa rồi thử lại.") from exc
        raise LoiDocTep("File .docx bị lỗi hoặc không đúng định dạng.") from exc
    except (zipfile.BadZipFile, zipfile.LargeZipFile, zlib.error, EOFError) as exc:
        raise LoiDocTep("File .docx bị lỗi hoặc không đúng định dạng.") from exc
    if b"<!DOCTYPE" in xml_data.upper() or b"<!ENTITY" in xml_data.upper():
        raise LoiDocTep("File .docx chứa XML không an toàn (DOCTYPE/ENTITY).")
    try:
        goc = ET.fromstring(xml_data)
    except ET.ParseError as exc:
        raise LoiDocTep("Không đọc được nội dung XML của file .docx.") from exc
    than = goc.find(f"{W_NS}body")
    if than is None:
        than = goc
    out: list[str] = []
    _doc_khoi(than, out)
    return "\n".join(out)


def _chay_lenh(lenh: list[str]) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(lenh, capture_output=True, timeout=60, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise LoiDocTep(f"Không chạy được công cụ chuyển đổi: {exc}") from exc


def _doc_doc(du_lieu: bytes) -> str:
    if du_lieu[:4] == b"PK\x03\x04":
        return _doc_docx(du_lieu)
    if du_lieu[:4] != b"\xd0\xcf\x11\xe0":
        raise LoiDocTep("File .doc không đúng định dạng nhị phân hoặc docx.")
    if shutil.which("soffice"):
        with tempfile.TemporaryDirectory() as tmp:
            goc = Path(tmp) / "dau_vao.doc"
            goc.write_bytes(du_lieu)
            kq = _chay_lenh(["soffice", "--headless", "--convert-to", "docx", "--outdir", tmp, str(goc)])
            dich = Path(tmp) / "dau_vao.docx"
            if kq.returncode == 0 and dich.is_file():
                return _doc_docx(dich.read_bytes())
    antiword = shutil.which("antiword")
    if antiword:
        with tempfile.NamedTemporaryFile(suffix=".doc") as f:
            f.write(du_lieu)
            f.flush()
            kq = _chay_lenh([antiword, f.name])
            if kq.returncode == 0:
                return kq.stdout.decode("utf-8", errors="replace")
    raise LoiDocTep(
        "File .doc đời cũ chưa đọc được trên máy này. Mở bằng Word rồi lưu thành .docx."
    )


# --- Bộ đọc PDF dự phòng bằng thư viện chuẩn ---

def _doc_pdf(du_lieu: bytes) -> str:
    pdftotext = shutil.which("pdftotext")
    if not pdftotext:
        raise LoiDocTep("Máy này thiếu công cụ đọc PDF. Hãy mở file rồi dán nội dung vào ô chiến lược.")
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(du_lieu)
        f.flush()
        try:
            kq = subprocess.run(
                [pdftotext, "-layout", "-enc", "UTF-8", f.name, "-"],
                capture_output=True, timeout=60, check=False,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            raise LoiDocTep("Không đọc được PDF này. Hãy dán nội dung vào ô chiến lược.") from exc
    if b"password" in kq.stderr.lower():
        raise LoiDocTep("PDF này có mật khẩu bảo vệ. Hãy mở khóa rồi thử lại.")
    if kq.returncode:
        raise LoiDocTep("PDF này bị hỏng hoặc không đúng định dạng.")
    sach = _lam_sach(kq.stdout.decode("utf-8", errors="replace"))
    if sum(ch.isalnum() for ch in sach) < 20:
        raise LoiDocTep("PDF này có vẻ là ảnh quét nên không có chữ để đọc. Hãy dán nội dung vào ô chiến lược.")
    return sach


def doc_tep(ten: str, du_lieu: bytes) -> str:
    """Đọc tệp kế hoạch và trả về văn bản đã chuẩn hóa."""
    if len(du_lieu) > DUNG_LUONG_TOI_DA:
        raise LoiDocTep("File quá lớn, chỉ nhận tối đa 10 MB.")
    ext = Path(ten).suffix.lower()
    if ext in (".md", ".txt"):
        la_utf16 = du_lieu.startswith(b"\xff\xfe") or du_lieu.startswith(b"\xfe\xff")
        if not la_utf16 and b"\x00" in du_lieu:
            raise LoiDocTep("File văn bản bị lỗi hoặc không phải tệp chữ.")
        van_ban = None
        for enc in ("utf-8-sig", "utf-16", "cp1258"):
            if enc == "utf-16" and not la_utf16:
                continue
            try:
                van_ban = du_lieu.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        if van_ban is None:
            van_ban = du_lieu.decode("cp1258", errors="replace")
        sach = _lam_sach(van_ban)
    elif ext == ".docx":
        sach = _lam_sach(_doc_docx(du_lieu))
    elif ext == ".doc":
        sach = _lam_sach(_doc_doc(du_lieu))
    elif ext == ".pdf":
        return _doc_pdf(du_lieu)
    else:
        raise LoiDocTep("Chỉ nhận file .md, .txt, .docx, .doc hoặc .pdf.")
    if not sach.strip():
        raise LoiDocTep("File không có nội dung văn bản.")
    return sach
