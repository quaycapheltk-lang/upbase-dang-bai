"""Giải mã PNG thuần Python và đóng logo lên ảnh."""

from __future__ import annotations

import struct
import zlib
from operator import mul

CHU_KY_PNG = b"\x89PNG\r\n\x1a\n"


def _ung_filter(raw: bytes, rong: int, cao: int, bpp: int, bo_dem: bytearray | None = None) -> bytearray:
    """Giải bộ lọc PNG 5 kiểu cho dữ liệu scanline đã giải nén zlib."""
    stride = rong * bpp
    if len(raw) < (stride + 1) * cao:
        raise ValueError("Dữ liệu PNG bị thiếu sau khi giải nén.")
    out = bo_dem if bo_dem is not None else bytearray(cao * stride)
    prev = bytearray(stride)
    pos = 0
    for y in range(cao):
        f = raw[pos]
        pos += 1
        row = bytearray(raw[pos:pos + stride])
        pos += stride
        if f == 1:
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 255
        elif f == 2:
            row = bytearray((a + b) & 255 for a, b in zip(row, prev))
        elif f == 3:
            for i in range(bpp):
                row[i] = (row[i] + (prev[i] >> 1)) & 255
            for i in range(bpp, stride):
                row[i] = (row[i] + ((row[i - bpp] + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(bpp):
                row[i] = (row[i] + prev[i]) & 255
            for i in range(bpp, stride):
                a = row[i - bpp]
                b = prev[i]
                c = prev[i - bpp]
                p = a + b - c
                pa = p - a
                pb = p - b
                pc = p - c
                if pa < 0:
                    pa = -pa
                if pb < 0:
                    pb = -pb
                if pc < 0:
                    pc = -pc
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                row[i] = (row[i] + pr) & 255
        elif f != 0:
            raise ValueError(f"Bộ lọc PNG không hợp lệ: {f}.")
        out[y * stride:(y + 1) * stride] = row
        prev = row
    return out


def _doc_png_chunk_header(du_lieu: bytes) -> tuple[int, int, int, list[bytes], bytes | None, bytes | None]:
    if not du_lieu.startswith(CHU_KY_PNG):
        raise ValueError("File không phải ảnh PNG (sai chữ ký).")
    pos = 8
    ihdr: tuple[int, int, int, int, int] | None = None
    plte: bytes | None = None
    trns: bytes | None = None
    idat = bytearray()
    while pos + 8 <= len(du_lieu):
        length, ctype = struct.unpack_from(">I4s", du_lieu, pos)
        pos += 8
        if pos + length + 4 > len(du_lieu):
            raise ValueError("Khối dữ liệu PNG bị cắt cụt.")
        data = du_lieu[pos:pos + length]
        crc = struct.unpack_from(">I", du_lieu, pos + length)[0]
        if zlib.crc32(ctype + data) & 0xFFFFFFFF != crc:
            raise ValueError(f"Khối PNG {ctype.decode('latin-1', 'replace')} bị lỗi CRC.")
        pos += length + 4
        if ctype == b"IHDR":
            if length != 13:
                raise ValueError("Khối IHDR của PNG không hợp lệ.")
            ihdr = struct.unpack(">IIBBBBB", data)
        elif ctype == b"PLTE":
            plte = data
        elif ctype == b"tRNS":
            trns = data
        elif ctype == b"IDAT":
            idat.extend(data)
        elif ctype == b"IEND":
            break
    if ihdr is None:
        raise ValueError("File PNG thiếu thông tin kích thước (IHDR).")
    w, h, bd, ct, comp, filt, inter = ihdr
    if bd != 8:
        raise ValueError(f"Chỉ hỗ trợ PNG 8-bit (ảnh này {bd}-bit).")
    if ct not in (0, 2, 3, 4, 6):
        raise ValueError(f"Không hỗ trợ kiểu màu PNG {ct}.")
    if inter != 0:
        raise ValueError("Không hỗ trợ PNG đan xen (interlace).")
    if comp != 0 or filt != 0:
        raise ValueError("Thông số nén/lọc PNG không hợp lệ.")
    if w <= 0 or h <= 0 or w * h > 100_000_000:
        raise ValueError("Kích thước ảnh PNG không hợp lệ.")
    try:
        raw = zlib.decompress(bytes(idat))
    except zlib.error as exc:
        raise ValueError(f"Không giải nén được dữ liệu ảnh PNG: {exc}") from exc
    return w, h, ct, [raw], trns, plte


def doc_png(du_lieu: bytes) -> tuple[int, int, bytearray]:
    """Giải mã PNG 8-bit không interlace thành mảng RGBA."""
    w, h, ct, [raw], trns, plte = _doc_png_chunk_header(du_lieu)
    kenh = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ct]
    rgbx = _ung_filter(raw, w, h, kenh)
    out = bytearray(w * h * 4)
    n = w * h
    if ct == 6:
        out[:] = rgbx
    elif ct == 2:
        out[0::4] = rgbx[0::3]
        out[1::4] = rgbx[1::3]
        out[2::4] = rgbx[2::3]
        out[3::4] = b"\xff" * n
    elif ct == 0:
        out[0::4] = rgbx
        out[1::4] = rgbx
        out[2::4] = rgbx
        out[3::4] = b"\xff" * n
    elif ct == 4:
        out[0::4] = rgbx[0::2]
        out[1::4] = rgbx[0::2]
        out[2::4] = rgbx[0::2]
        out[3::4] = rgbx[1::2]
    elif ct == 3:
        if plte is None:
            raise ValueError("PNG bảng màu (loại 3) thiếu PLTE.")
        bang = bytearray(256 * 4)
        for i in range(min(256, len(plte) // 3)):
            bang[i * 4:i * 4 + 3] = plte[i * 3:i * 3 + 3]
            bang[i * 4 + 3] = trns[i] if (trns is not None and i < len(trns)) else 255
        for i, idx in enumerate(rgbx):
            j = idx * 4
            out[i * 4:i * 4 + 4] = bang[j:j + 4]
    return w, h, out


def _chunk_png(ctype: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)


def ghi_png(rong: int, cao: int, rgba: bytes | bytearray) -> bytes:
    """Ghi mảng RGBA ra PNG màu RGB nén zlib mức 6."""
    if rong <= 0 or cao <= 0 or len(rgba) != rong * cao * 4:
        raise ValueError("Kích thước hoặc dữ liệu RGBA không khớp khi ghi PNG.")
    raw = bytearray(cao * (rong * 3 + 1))
    stride_out = rong * 3 + 1
    for y in range(cao):
        base = y * stride_out
        row = rgba[y * rong * 4:(y + 1) * rong * 4]
        raw[base] = 0
        for k in range(3):
            raw[base + 1 + k:base + stride_out:3] = row[k::4]
    ihdr = struct.pack(">IIBBBBB", rong, cao, 8, 2, 0, 0, 0)
    return CHU_KY_PNG + _chunk_png(b"IHDR", ihdr) + _chunk_png(b"IDAT", zlib.compress(bytes(raw), 6)) + _chunk_png(b"IEND", b"")


def _cat_vien(rong: int, cao: int, rgba: bytearray) -> tuple[int, int, int, int]:
    a = rgba[3::4]
    non_zero = [i for i, v in enumerate(a) if v > 0]
    if not non_zero:
        raise ValueError("Logo không có điểm ảnh nào hiển thị (toàn trong suốt).")
    miny, maxy = divmod(non_zero[0], rong)[0], divmod(non_zero[-1], rong)[0]
    minx, maxx = rong, 0
    for y in range(miny, maxy + 1):
        row = a[y * rong:(y + 1) * rong]
        for x, v in enumerate(row):
            if v > 0:
                if x < minx:
                    minx = x
                if x > maxx:
                    maxx = x
                break
    # Tìm maxx từ phải sang cho nhanh
    maxx = 0
    for y in range(miny, maxy + 1):
        row = a[y * rong:(y + 1) * rong]
        for x in range(rong - 1, -1, -1):
            if row[x] > 0:
                if x > maxx:
                    maxx = x
                break
    return minx, miny, maxx + 1, maxy + 1


def _thu_nho_vung(rong: int, cao: int, rgba: bytearray, box: tuple[int, int, int, int],
                  tw: int, th: int) -> bytearray:
    """Area average có nhân alpha trước (tách theo trục ngang rồi dọc cho nhanh)."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    bins_x = [(x0 + (i * bw) // tw, x0 + ((i + 1) * bw) // tw) for i in range(tw)]
    # Dữ liệu trung gian: mỗi dòng nguồn giảm về tw cột dạng (r*a, g*a, b*a, a)
    mids: list[tuple[int, int, int, int]] = []
    for y in range(y0, y1):
        row = rgba[y * rong * 4:(y + 1) * rong * 4]
        for xa, xb in bins_x:
            ra = row[xa * 4:xb * 4]
            aa = row[xa * 4 + 3:xb * 4:4]
            sa = sum(aa)
            if sa:
                mids.append((sum(map(mul, ra[0::4], aa)), sum(map(mul, ra[1::4], aa)),
                             sum(map(mul, ra[2::4], aa)), sa))
            else:
                mids.append((0, 0, 0, 0))
    out = bytearray(tw * th * 4)
    dien_tich_o = [max(1, (xb - xa)) for xa, xb in bins_x]
    for j in range(th):
        ya = y0 + (j * bh) // th
        yb = max(ya + 1, y0 + ((j + 1) * bh) // th)
        yb = min(y1, yb)
        n = yb - ya
        for i in range(tw):
            sr = sg = sb = sa = 0
            k = (ya - y0) * tw + i
            for _ in range(n):
                r, g, b, a = mids[k]
                sr += r
                sg += g
                sb += b
                sa += a
                k += tw
            o = (j * tw + i) * 4
            dien_tich = n * dien_tich_o[i]
            out[o + 3] = min(255, round(sa / dien_tich))
            if sa:
                out[o] = min(255, sr // sa)
                out[o + 1] = min(255, sg // sa)
                out[o + 2] = min(255, sb // sa)
    return out


def _do_sang(r: float, g: float, b: float) -> float:
    def lin(c: float) -> float:
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def _tuong_phan(c1: tuple[float, float, float], c2: tuple[float, float, float]) -> float:
    l1, l2 = _do_sang(*c1), _do_sang(*c2)
    if l1 < l2:
        l1, l2 = l2, l1
    return (l1 + 0.05) / (l2 + 0.05)


def _xu_ly_mau_logo(tw: int, th: int, logo: bytearray, bg: bytearray, ox: int, oy: int, W: int) -> None:
    """Nếu logo đơn sắc và chìm nền thì chuyển trắng hoặc giữ màu theo tương phản."""
    r_s = g_s = b_s = cnt = 0
    mau: list[tuple[int, int, int]] = []
    for i in range(0, len(logo), 4):
        a = logo[i + 3]
        if a >= 128:
            r, g, b = logo[i], logo[i + 1], logo[i + 2]
            r_s += r
            g_s += g
            b_s += b
            cnt += 1
            if len(mau) < 400:
                mau.append((r, g, b))
    if cnt < 4:
        return
    mr, mg, mb = r_s / cnt, g_s / cnt, b_s / cnt
    if any(abs(r - mr) > 18 or abs(g - mg) > 18 or abs(b - mb) > 18 for r, g, b in mau):
        return  # Logo nhiều màu, giữ nguyên
    br = bg_s = bb_s = b_cnt = 0
    for y in range(0, th, max(1, th // 12)):
        row_base = ((oy + y) * W + ox) * 4
        for x in range(0, tw, max(1, tw // 12)):
            p = row_base + x * 4
            br += bg[p]
            bg_s += bg[p + 1]
            bb_s += bg[p + 2]
            b_cnt += 1
    mau_nen = (br / max(1, b_cnt), bg_s / max(1, b_cnt), bb_s / max(1, b_cnt))
    if _tuong_phan((mr, mg, mb), mau_nen) >= 3:
        return
    # Nền sáng thì logo đậm, nền tối thì logo trắng; hình dáng giữ nguyên.
    trang, dam = (255, 255, 255), (28, 28, 30)
    moi = max((trang, dam), key=lambda m: _tuong_phan(m, mau_nen))
    for i in range(0, len(logo), 4):
        if logo[i + 3]:
            logo[i:i + 3] = bytes(moi)


def dong_logo(anh_png: bytes, logo_png: bytes, vi_tri: str = "tren-trai", ti_le: float = 0.2) -> bytes:
    """Đóng logo lên ảnh nền rồi trả về PNG RGB."""
    if vi_tri not in ("tren-trai", "tren-phai", "duoi-trai", "duoi-phai"):
        raise ValueError("Vị trí logo phải là tren-trai, tren-phai, duoi-trai hoặc duoi-phai.")
    if ti_le <= 0:
        raise ValueError("Tỉ lệ logo phải lớn hơn 0.")
    W, H, base = doc_png(anh_png)
    lw, lh, lraw = doc_png(logo_png)
    x0, y0, x1, y1 = _cat_vien(lw, lh, lraw)
    bw, bh = x1 - x0, y1 - y0
    tw = max(1, min(bw, round(ti_le * W)))  # logo nhỏ hơn thì giữ cỡ gốc, phóng lên sẽ vỡ
    th = max(1, round(tw * bh / bw))
    max_h = max(1, int(0.12 * H))
    if th > max_h:
        th = max_h
        tw = max(1, round(th * bw / bh))
    mx, my = round(0.04 * W), round(0.04 * H)
    if vi_tri == "tren-trai":
        ox, oy = mx, my
    elif vi_tri == "tren-phai":
        ox, oy = W - tw - mx, my
    elif vi_tri == "duoi-trai":
        ox, oy = mx, H - th - my
    else:
        ox, oy = W - tw - mx, H - th - my
    ox, oy = max(0, min(W - tw, ox)), max(0, min(H - th, oy))
    logo = _thu_nho_vung(lw, lh, lraw, (x0, y0, x1, y1), tw, th)
    _xu_ly_mau_logo(tw, th, logo, base, ox, oy, W)
    for y in range(th):
        src = y * tw * 4
        dst = ((oy + y) * W + ox) * 4
        for x in range(tw):
            a = logo[src + x * 4 + 3]
            if not a:
                continue
            d = dst + x * 4
            s = src + x * 4
            if a == 255:
                base[d] = logo[s]
                base[d + 1] = logo[s + 1]
                base[d + 2] = logo[s + 2]
            else:
                inv = 255 - a
                base[d] = (logo[s] * a + base[d] * inv + 127) // 255
                base[d + 1] = (logo[s + 1] * a + base[d + 1] * inv + 127) // 255
                base[d + 2] = (logo[s + 2] * a + base[d + 2] * inv + 127) // 255
    return ghi_png(W, H, base)    # Nền sáng thì logo đậm, nền tối thì logo trắng; hình dáng giữ nguyên.
    trang, dam = (255, 255, 255), (28, 28, 30)
    moi = max((trang, dam), key=lambda m: _tuong_phan(m, mau_nen))
    for i in range(0, len(logo), 4):
        if logo[i + 3]:
            logo[i:i + 3] = bytes(moi)


def dong_logo(anh_png: bytes, logo_png: bytes, vi_tri: str = "tren-trai", ti_le: float = 0.2) -> bytes:
    """Đóng logo lên ảnh nền rồi trả về PNG RGB."""
    if vi_tri not in ("tren-trai", "tren-phai", "duoi-trai", "duoi-phai"):
        raise ValueError("Vị trí logo phải là tren-trai, tren-phai, duoi-trai hoặc duoi-phai.")
    if ti_le <= 0:
        raise ValueError("Tỉ lệ logo phải lớn hơn 0.")
    W, H, base = doc_png(anh_png)
    lw, lh, lraw = doc_png(logo_png)
    x0, y0, x1, y1 = _cat_vien(lw, lh, lraw)
    bw, bh = x1 - x0, y1 - y0
    tw = max(1, min(bw, round(ti_le * W)))  # logo nhỏ hơn thì giữ cỡ gốc, phóng lên sẽ vỡ
    th = max(1, round(tw * bh / bw))
    max_h = max(1, int(0.12 * H))
    if th > max_h:
        th = max_h
        tw = max(1, round(th * bw / bh))
    mx, my = round(0.04 * W), round(0.04 * H)
    if vi_tri == "tren-trai":
        ox, oy = mx, my
    elif vi_tri == "tren-phai":
        ox, oy = W - tw - mx, my
    elif vi_tri == "duoi-trai":
        ox, oy = mx, H - th - my
    else:
        ox, oy = W - tw - mx, H - th - my
    ox, oy = max(0, min(W - tw, ox)), max(0, min(H - th, oy))
    logo = _thu_nho_vung(lw, lh, lraw, (x0, y0, x1, y1), tw, th)
    _xu_ly_mau_logo(tw, th, logo, base, ox, oy, W)
    for y in range(th):
        src = y * tw * 4
        dst = ((oy + y) * W + ox) * 4
        for x in range(tw):
            a = logo[src + x * 4 + 3]
            if not a:
                continue
            d = dst + x * 4
            s = src + x * 4
            if a == 255:
                base[d] = logo[s]
                base[d + 1] = logo[s + 1]
                base[d + 2] = logo[s + 2]
            else:
                inv = 255 - a
                base[d] = (logo[s] * a + base[d] * inv + 127) // 255
                base[d + 1] = (logo[s + 1] * a + base[d + 1] * inv + 127) // 255
                base[d + 2] = (logo[s + 2] * a + base[d + 2] * inv + 127) // 255
    return ghi_png(W, H, base)    # Nền sáng thì logo đậm, nền tối thì logo trắng; hình dáng giữ nguyên.
    trang, dam = (255, 255, 255), (28, 28, 30)
    moi = max((trang, dam), key=lambda m: _tuong_phan(m, mau_nen))
    for i in range(0, len(logo), 4):
        if logo[i + 3]:
            logo[i:i + 3] = bytes(moi)


def dong_logo(anh_png: bytes, logo_png: bytes, vi_tri: str = "tren-trai", ti_le: float = 0.2) -> bytes:
    """Đóng logo lên ảnh nền rồi trả về PNG RGB."""
    if vi_tri not in ("tren-trai", "tren-phai", "duoi-trai", "duoi-phai"):
        raise ValueError("Vị trí logo phải là tren-trai, tren-phai, duoi-trai hoặc duoi-phai.")
    if ti_le <= 0:
        raise ValueError("Tỉ lệ logo phải lớn hơn 0.")
    W, H, base = doc_png(anh_png)
    lw, lh, lraw = doc_png(logo_png)
    x0, y0, x1, y1 = _cat_vien(lw, lh, lraw)
    bw, bh = x1 - x0, y1 - y0
    tw = max(1, min(bw, round(ti_le * W)))  # logo nhỏ hơn thì giữ cỡ gốc, phóng lên sẽ vỡ
    th = max(1, round(tw * bh / bw))
    max_h = max(1, int(0.12 * H))
    if th > max_h:
        th = max_h
        tw = max(1, round(th * bw / bh))
    mx, my = round(0.04 * W), round(0.04 * H)
    if vi_tri == "tren-trai":
        ox, oy = mx, my
    elif vi_tri == "tren-phai":
        ox, oy = W - tw - mx, my
    elif vi_tri == "duoi-trai":
        ox, oy = mx, H - th - my
    else:
        ox, oy = W - tw - mx, H - th - my
    ox, oy = max(0, min(W - tw, ox)), max(0, min(H - th, oy))
    logo = _thu_nho_vung(lw, lh, lraw, (x0, y0, x1, y1), tw, th)
    _xu_ly_mau_logo(tw, th, logo, base, ox, oy, W)
    for y in range(th):
        src = y * tw * 4
        dst = ((oy + y) * W + ox) * 4
        for x in range(tw):
            a = logo[src + x * 4 + 3]
            if not a:
                continue
            d = dst + x * 4
            s = src + x * 4
            if a == 255:
                base[d] = logo[s]
                base[d + 1] = logo[s + 1]
                base[d + 2] = logo[s + 2]
            else:
                inv = 255 - a
                base[d] = (logo[s] * a + base[d] * inv + 127) // 255
                base[d + 1] = (logo[s + 1] * a + base[d + 1] * inv + 127) // 255
                base[d + 2] = (logo[s + 2] * a + base[d + 2] * inv + 127) // 255
    return ghi_png(W, H, base)    # Nền sáng thì logo đậm, nền tối thì logo trắng; hình dáng giữ nguyên.
    trang, dam = (255, 255, 255), (28, 28, 30)
    moi = max((trang, dam), key=lambda m: _tuong_phan(m, mau_nen))
    for i in range(0, len(logo), 4):
        if logo[i + 3]:
            logo[i:i + 3] = bytes(moi)


def dong_logo(anh_png: bytes, logo_png: bytes, vi_tri: str = "tren-trai", ti_le: float = 0.2) -> bytes:
    """Đóng logo lên ảnh nền rồi trả về PNG RGB."""
    if vi_tri not in ("tren-trai", "tren-phai", "duoi-trai", "duoi-phai"):
        raise ValueError("Vị trí logo phải là tren-trai, tren-phai, duoi-trai hoặc duoi-phai.")
    if ti_le <= 0:
        raise ValueError("Tỉ lệ logo phải lớn hơn 0.")
    W, H, base = doc_png(anh_png)
    lw, lh, lraw = doc_png(logo_png)
    x0, y0, x1, y1 = _cat_vien(lw, lh, lraw)
    bw, bh = x1 - x0, y1 - y0
    tw = max(1, min(bw, round(ti_le * W)))  # logo nhỏ hơn thì giữ cỡ gốc, phóng lên sẽ vỡ
    th = max(1, round(tw * bh / bw))
    max_h = max(1, int(0.12 * H))
    if th > max_h:
        th = max_h
        tw = max(1, round(th * bw / bh))
    mx, my = round(0.04 * W), round(0.04 * H)
    if vi_tri == "tren-trai":
        ox, oy = mx, my
    elif vi_tri == "tren-phai":
        ox, oy = W - tw - mx, my
    elif vi_tri == "duoi-trai":
        ox, oy = mx, H - th - my
    else:
        ox, oy = W - tw - mx, H - th - my
    ox, oy = max(0, min(W - tw, ox)), max(0, min(H - th, oy))
    logo = _thu_nho_vung(lw, lh, lraw, (x0, y0, x1, y1), tw, th)
    _xu_ly_mau_logo(tw, th, logo, base, ox, oy, W)
    for y in range(th):
        src = y * tw * 4
        dst = ((oy + y) * W + ox) * 4
        for x in range(tw):
            a = logo[src + x * 4 + 3]
            if not a:
                continue
            d = dst + x * 4
            s = src + x * 4
            if a == 255:
                base[d] = logo[s]
                base[d + 1] = logo[s + 1]
                base[d + 2] = logo[s + 2]
            else:
                inv = 255 - a
                base[d] = (logo[s] * a + base[d] * inv + 127) // 255
                base[d + 1] = (logo[s + 1] * a + base[d + 1] * inv + 127) // 255
                base[d + 2] = (logo[s + 2] * a + base[d + 2] * inv + 127) // 255
    return ghi_png(W, H, base)
