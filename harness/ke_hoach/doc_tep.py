"""Đọc tệp chiến lược (.md, .txt, .docx, .doc, .pdf) thành văn bản sạch."""

from __future__ import annotations

import re
import shutil
import struct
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
                    cac_p = [_chu_cua_doan(p) for p in tc.findall(W_NS + "p")]
                    cac_o.append("\n".join(x for x in cac_p if x).strip())
                out.append(" | ".join(cac_o))
        elif con.tag == W_NS + "sdt":
            noi_dung = con.find(W_NS + "sdtContent")
            if noi_dung is not None:
                _doc_khoi(noi_dung, out)


def _doc_docx(du_lieu: bytes) -> str:
    try:
        with zipfile.ZipFile(BytesIO(du_lieu)) as zf:
            xml_data = _giai_nen_zip(zf, "word/document.xml")
    except zipfile.BadZipFile as exc:
        raise LoiDocTep("File .docx bị lỗi hoặc không đúng định dạng.") from exc
    if b"<!DOCTYPE" in xml_data.upper() or b"<!ENTITY" in xml_data.upper():
        raise LoiDocTep("File .docx chứa XML không an toàn (DOCTYPE/ENTITY).")
    try:
        goc = ET.fromstring(xml_data)
    except ET.ParseError as exc:
        raise LoiDocTep("Không đọc được nội dung XML của file .docx.") from exc
    than = goc.find(f"{W_NS}body") or goc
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
        "File .doc đời cũ chưa đọc được trên máy này. Mở bằng Word rồi lưu thành .docx giúp em."
    )


# --- Bộ đọc PDF dự phòng bằng thư viện chuẩn ---

def _giai_nen_huuchan(du_lieu: bytes, gioi_han: int = KICH_THUOC_GIAN_NOI_DUNG) -> bytes:
    obj = zlib.decompressobj()
    try:
        ra = obj.decompress(du_lieu, gioi_han + 1)
    except zlib.error:
        return du_lieu
    return ra[:gioi_han]


def _quet_stream_pdf(du_lieu: bytes) -> list[tuple[bytes, bytes]]:
    """Tìm các object có stream (kể cả trong object stream FlateDecode)."""
    ds: list[tuple[bytes, bytes]] = []
    for m in re.finditer(rb"(\d+)\s+(\d+)\s+obj\b", du_lieu):
        dau = m.end()
        sm = re.search(rb"stream\r?\n", du_lieu[dau:dau + 2000])
        if not sm:
            continue
        dau_stream = dau + sm.end()
        em = re.search(rb"\r?\nendstream", du_lieu[dau_stream:])
        if not em:
            continue
        dich_stream = du_lieu[dau_stream:dau_stream + em.start()]
        header = du_lieu[m.start():dau + sm.start()]
        if b"/FlateDecode" in header:
            noi_dung = _giai_nen_huuchan(dich_stream)
            if b"/ObjStm" in header:
                nm = re.search(rb"/N\s+(\d+)", header)
                fm = re.search(rb"/First\s+(\d+)", header)
                if nm and fm:
                    n, first = int(nm.group(1)), int(fm.group(1))
                    chi_so = [int(x) for x in re.findall(rb"\d+", noi_dung[:first])]
                    ids = chi_so[0:2 * n:2]
                    offs = chi_so[1:2 * n:2]
                    than_om = noi_dung[first:]
                    for i, o in enumerate(offs):
                        cuoi = offs[i + 1] if i + 1 < len(offs) else len(than_om)
                        ds.append((str(ids[i]).encode(), than_om[o:cuoi]))
            else:
                ds.append((b"stream", noi_dung + b"\n<<HEAD>>" + header))
        else:
            ds.append((b"stream", dich_stream + b"\n<<HEAD>>" + header))
    return ds


def _giai_hex(s: bytes) -> str:
    s = re.sub(rb"\s+", b"", s)
    if len(s) % 2:
        s += b"0"
    try:
        b = bytes.fromhex(s.decode())
    except ValueError:
        return ""
    if b.startswith(b"\xfe\xff"):
        return b[2:].decode("utf-16-be", errors="replace")
    if len(b) >= 2 and b[0] == 0:
        try:
            return b.decode("utf-16-be")
        except UnicodeDecodeError:
            pass
    return b.decode("latin-1", errors="replace")


def _doc_cmap(noi_dung: bytes) -> dict[bytes, str]:
    bang: dict[bytes, str] = {}
    for blk in re.findall(rb"beginbfchar(.*?)endbfchar", noi_dung, re.S):
        for a, b in re.findall(rb"<([0-9A-Fa-f\s]+)>\s*<([0-9A-Fa-f\s]+)>", blk):
            bang[bytes.fromhex(re.sub(rb"\s+", b"", a).decode())] = _giai_hex(b)
    for blk in re.findall(rb"beginbfrange(.*?)endbfrange", noi_dung, re.S):
        for m in re.finditer(rb"<([0-9A-Fa-f\s]+)>\s*<([0-9A-Fa-f\s]+)>\s*(<([0-9A-Fa-f\s]+)>|\[(.*?)\])", blk, re.S):
            lo = int(re.sub(rb"\s+", b"", m.group(1)), 16)
            hi = int(re.sub(rb"\s+", b"", m.group(2)), 16)
            nbytes = len(re.sub(rb"\s+", b"", m.group(1))) // 2
            if m.group(4) is not None:
                base = int(re.sub(rb"\s+", b"", m.group(4)), 16)
                for i in range(min(hi - lo + 1, 65536)):
                    k = (lo + i).to_bytes(nbytes, "big")
                    bang[k] = _giai_hex(f"{base + i:0{nbytes * 2}x}".encode())
            else:
                items = re.findall(rb"<([0-9A-Fa-f\s]+)>", m.group(5))
                for i, it in enumerate(items[:hi - lo + 1]):
                    bang[(lo + i).to_bytes(nbytes, "big")] = _giai_hex(it)
    return bang


def _tonic_seq(s: bytes) -> bytes:
    return b"".join(bytes([b]) if 32 <= b < 127 else b"\\%03o" % b for b in s)


def _giai_chuoi_pdf(raw: bytes, cmap: dict[bytes, str] | None) -> str:
    # Tách các chuỗi literal đã unescape thành bytes rồi map
    out: list[str] = []
    if cmap:
        do_dai = sorted({len(k) for k in cmap}, reverse=True)
        i = 0
        while i < len(raw):
            for n in do_dai:
                if raw[i:i + n] in cmap:
                    out.append(cmap[raw[i:i + n]])
                    i += n
                    break
            else:
                b = raw[i]
                out.append(chr(b) if 32 <= b < 127 else "")
                i += 1
    else:
        out.append(raw.decode("cp1252", errors="replace"))
    return "".join(out)


def _parse_literal(buf: bytes, pos: int) -> tuple[bytes, int]:
    pos += 1
    depth = 1
    out = bytearray()
    while pos < len(buf) and depth > 0:
        c = buf[pos]
        if c == 92 and pos + 1 < len(buf):
            nxt = buf[pos + 1]
            mp = {ord("n"): 10, ord("r"): 13, ord("t"): 9, ord("b"): 8, ord("f"): 12,
                  ord("("): 40, ord(")"): 41, ord("\\"): 92}
            if nxt in mp:
                out.append(mp[nxt])
                pos += 2
            elif 48 <= nxt <= 55:
                m = re.match(rb"[0-7]{1,3}", buf[pos + 1:pos + 4])
                out.append(int(m.group(), 8) & 0xFF)
                pos += 1 + len(m.group())
            elif nxt in (10, 13):
                pos += 2 if nxt == 10 and buf[pos + 2:pos + 3] == b"\n" else 1
                pos += 1 if nxt == 13 else 0
            else:
                out.append(nxt)
                pos += 2
            continue
        if c == 40:
            depth += 1
        elif c == 41:
            depth -= 1
            if depth == 0:
                pos += 1
                break
        out.append(c)
        pos += 1
    return bytes(out), pos


def _trich_xuat_luong(noi_dung: bytes, cac_cmap: dict[str, dict[bytes, str]]) -> str:
    """Trích chữ từ content stream theo các toán tử Tj, TJ, ', \" và ToUnicode CMap."""
    kq: list[str] = []
    font_hien_tai: str | None = None
    pos = 0
    n = len(noi_dung)
    stack: list[tuple[str, object]] = []

    def giai_chuoi(raw: bytes) -> str:
        return _giai_chuoi_pdf(raw, cac_cmap.get(font_hien_tai or ""))

    while pos < n:
        c = noi_dung[pos]
        if c in (9, 10, 12, 13, 32):
            pos += 1
            continue
        if c == 37:  # chú thích %...
            nl = noi_dung.find(b"\n", pos)
            pos = n if nl < 0 else nl + 1
            continue
        if c == 40:
            s, pos = _parse_literal(noi_dung, pos)
            stack.append(("chu", s))
            continue
        if c == 60 and noi_dung[pos:pos + 2] != b"<<":
            m = re.match(rb"<([0-9A-Fa-f\s]+)>", noi_dung[pos:])
            if m:
                hx = re.sub(rb"\s+", b"", m.group(1))
                if len(hx) % 2:
                    hx += b"0"
                try:
                    s = bytes.fromhex(hx.decode())
                except ValueError:
                    s = b""
                stack.append(("chu", s))
                pos += m.end()
                continue
        if c == 91:
            pos += 1
            items: list[tuple[str, object]] = []
            while pos < n and noi_dung[pos] != 93:
                if noi_dung[pos] == 40:
                    s, pos = _parse_literal(noi_dung, pos)
                    items.append(("chu", s))
                    continue
                if noi_dung[pos] == 60 and noi_dung[pos:pos + 2] != b"<<":
                    m = re.match(rb"<([0-9A-Fa-f\s]+)>", noi_dung[pos:])
                    if m:
                        hx = re.sub(rb"\s+", b"", m.group(1))
                        if len(hx) % 2:
                            hx += b"0"
                        try:
                            items.append(("chu", bytes.fromhex(hx.decode())))
                        except ValueError:
                            pass
                        pos += m.end()
                        continue
                m = re.match(rb"-?\d+(?:\.\d+)?", noi_dung[pos:])
                if m:
                    if float(m.group()) < -180:
                        items.append(("space", None))
                    pos += m.end()
                    continue
                pos += 1
            pos += 1 if pos < n else 0
            stack.append(("mang", items))
            continue
        m = re.match(rb"/([^\s/<>\[\]()]+)|-?\d+(?:\.\d+)?|[A-Za-z'\"*]+", noi_dung[pos:])
        if m:
            tok = m.group()
            pos += m.end()
            if tok.startswith(b"/"):
                stack.append(("ten", tok[1:].decode("latin-1")))
            elif tok[:1].isdigit() or tok[:1] == b"-":
                stack.append(("so", tok))
            else:
                if tok == b"Tf":
                    for k, v in reversed(stack):
                        if k == "ten":
                            font_hien_tai = v  # type: ignore[assignment]
                            break
                elif tok in (b"Tj", b"'", b'"'):
                    chu = [v for k, v in stack if k == "chu"]
                    if chu:
                        kq.append(giai_chuoi(chu[-1]))  # type: ignore[arg-type]
                    if tok in (b"'", b'"'):
                        kq.append("\n")
                elif tok == b"TJ":
                    for k, v in reversed(stack):
                        if k == "mang":
                            s = ""
                            for ik, iv in v:  # type: ignore[union-attr]
                                s += " " if ik == "space" else giai_chuoi(iv)  # type: ignore[arg-type]
                            kq.append(s)
                            break
                elif tok in (b"T*", b"Td", b"TD", b"ET"):
                    kq.append("\n")
                stack.clear()
            continue
        pos += 1
    van_ban = "".join(kq)
    van_ban = re.sub(r"[ \t]+\n", "\n", van_ban)
    van_ban = re.sub(r"\n{3,}", "\n\n", van_ban)
    return van_ban


def _doc_pdf_du_phong(du_lieu: bytes) -> str:
    if b"/Encrypt" in du_lieu[:4096] or re.search(rb"/Encrypt\s+\d+\s+\d+\s+R", du_lieu):
        raise LoiDocTep("PDF này có mật khẩu bảo vệ. Hãy mở khóa rồi thử lại giúp em.")
    objs = _quet_stream_pdf(du_lieu)
    cac_cmap: dict[str, dict[bytes, str]] = {}
    # Tìm các CMap stream và liên kết với tên font qua ToUnicode của font dict
    font_to_cmap: dict[int, dict[bytes, str]] = {}
    for m in re.finditer(rb"(\d+)\s+0\s+obj\b(.*?)endobj", du_lieu, re.S):
        oid = int(m.group(1))
        body = m.group(2)
        if b"/ToUnicode" in body:
            tm = re.search(rb"/ToUnicode\s+(\d+)\s+\d+\s+R", body)
            if tm:
                target = int(tm.group(1))
                for sm in re.finditer(rb"(\d+)\s+(\d+)\s+obj\b(.*?)endobj", du_lieu, re.S):
                    if int(sm.group(1)) == target:
                        raw_s = re.search(rb"stream\r?\n(.*)\r?\nendstream", sm.group(3), re.S)
                        if raw_s:
                            dec = _giai_nen_huuchan(raw_s.group(1))
                            font_to_cmap[oid] = _doc_cmap(dec)
    # Map resource name (/F1) -> font obj id
    res_to_font: dict[str, int] = {}
    for m in re.finditer(rb"/Font\s*<<(.*?)>>", du_lieu, re.S):
        for nm, oid in re.findall(rb"/([^\s/<>\[\]()]+)\s+(\d+)\s+\d+\s+R", m.group(1)):
            res_to_font[nm.decode("latin-1")] = int(oid)
    # Map mở rộng: tìm mọi /Fxx n R trong dict Font
    for m in re.finditer(rb"/([A-Za-z0-9_.+-]+)\s+(\d+)\s+\d+\s+R", du_lieu):
        oid = int(m.group(2))
        if oid in font_to_cmap:
            res_to_font.setdefault(m.group(1).decode("latin-1"), oid)
    ten_to_cmap = {ten: font_to_cmap[oid] for ten, oid in res_to_font.items() if oid in font_to_cmap}

    kq: list[str] = []
    for _, s in objs:
        if b"<<HEAD>>" in s:
            noi_dung, header = s.split(b"<<HEAD>>", 1)
            if b"/Subtype /Image" in header or b"/Type /XObject" in header and b"/Subtype /Form" not in header:
                continue
            if b"/FontFile" in header or b"beginbfchar" in noi_dung:
                continue
            kq.append(_trich_xuat_luong(noi_dung, ten_to_cmap))
        else:
            # object trong ObjStm (content stream nhỏ hoặc font dict)
            if b"BT" in s:
                kq.append(_trich_xuat_luong(s, ten_to_cmap))
    return "\n".join(x for x in kq if x.strip())


def _doc_pdf(du_lieu: bytes) -> str:
    pdftotext = shutil.which("pdftotext")
    van_ban = ""
    if pdftotext:
        with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
            f.write(du_lieu)
            f.flush()
            try:
                kq = subprocess.run(
                    [pdftotext, "-layout", "-enc", "UTF-8", f.name, "-"],
                    capture_output=True, timeout=60, check=False,
                )
            except (OSError, subprocess.SubprocessError):
                kq = None
            if kq is not None and kq.returncode == 0:
                van_ban = kq.stdout.decode("utf-8", errors="replace")
            elif kq is not None and b"password" in kq.stderr.lower():
                raise LoiDocTep("PDF này có mật khẩu bảo vệ. Hãy mở khóa rồi thử lại giúp em.")
    if not van_ban.strip():
        van_ban = _doc_pdf_du_phong(du_lieu)
    sach = _lam_sach(van_ban)
    chu_dac = sum(1 for ch in sach if ch.isalnum())
    if chu_dac < 20:
        raise LoiDocTep("PDF này có vẻ là ảnh quét nên không có chữ để đọc. Hãy dán nội dung vào ô bên dưới.")
    return sach


def doc_tep(ten: str, du_lieu: bytes) -> str:
    """Đọc tệp kế hoạch và trả về văn bản đã chuẩn hóa."""
    if len(du_lieu) > DUNG_LUONG_TOI_DA:
        raise LoiDocTep("File quá lớn, chỉ nhận tối đa 10 MB.")
    ext = Path(ten).suffix.lower()
    if ext in (".md", ".txt"):
        van_ban = None
        for enc in ("utf-8-sig", "utf-16", "cp1258"):
            if enc == "utf-16" and not (du_lieu.startswith(b"\xff\xfe") or du_lieu.startswith(b"\xfe\xff")):
                continue
            try:
                van_ban = du_lieu.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        if van_ban is None:
            van_ban = du_lieu.decode("cp1258", errors="replace")
        return _lam_sach(van_ban)
    if ext == ".docx":
        return _lam_sach(_doc_docx(du_lieu))
    if ext == ".doc":
        return _lam_sach(_doc_doc(du_lieu))
    if ext == ".pdf":
        return _doc_pdf(du_lieu)
    raise LoiDocTep("Chỉ nhận file .md, .txt, .docx, .doc hoặc .pdf.")
