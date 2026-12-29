"""Lời nhắc cho AI ở từng bước của kế hoạch, và cách đọc câu trả lời."""

from __future__ import annotations

import json
import re
from datetime import date
from typing import Any

from harness.ai_viet.khung import KHONG_BIA, LoiAiViet, ghep_loi_nhac
from harness.ke_hoach.style import style_cua_ngay, ta_style

THU = ("Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật")
NGAY_LE = {
    "01-01": "Tết Dương lịch", "02-14": "Valentine", "03-08": "Quốc tế Phụ nữ", "04-30": "Giải phóng miền Nam",
    "05-01": "Quốc tế Lao động", "06-01": "Quốc tế Thiếu nhi", "09-02": "Quốc khánh", "10-20": "Phụ nữ Việt Nam",
    "11-20": "Nhà giáo Việt Nam", "12-24": "Đêm Giáng sinh",
}
# Mùng 1 Tết Nguyên đán theo dương lịch.
MUNG_MOT = {2026: date(2026, 2, 17), 2027: date(2027, 2, 6), 2028: date(2028, 1, 26), 2029: date(2029, 2, 13), 2030: date(2030, 2, 3)}


def dip_cua_ngay(ngay: str) -> str:
    """Dịp đáng chú ý của ngày, rỗng nếu là ngày thường."""
    d = date.fromisoformat(ngay)
    mung = MUNG_MOT.get(d.year)
    if mung:
        cach = (d - mung).days
        if 0 <= cach <= 2:
            return f"Mùng {cach + 1} Tết"
        if cach == -1:
            return "Giao thừa"
    return NGAY_LE.get(ngay[5:], "")


MOC_DEM_NGUOC = {30, 20, 15, 10, 7, 5, 3, 1}


def ta_ngay(ngay: str, *, chi_moc: bool = False) -> str:
    """`chi_moc`: chỉ nhắc đếm ngược ở vài mốc, để 30 bài không bài nào cũng "còn N ngày nữa là Tết"."""
    d = date.fromisoformat(ngay)
    dip = dip_cua_ngay(ngay)
    mung = MUNG_MOT.get(d.year)
    con = (mung - d).days if mung else 0
    them = f", {dip}" if dip else f", còn {con} ngày tới Tết" if (con in MOC_DEM_NGUOC if chi_moc else 0 < con <= 45) else ""
    return f"{ngay} ({THU[d.weekday()]}{them})"


def ta_gu(gu: dict[str, Any]) -> str:
    """Các lựa chọn hình ảnh trong form, viết thành dòng cho AI."""
    dong = (
        ("Màu chủ đạo", ", ".join(gu["mau"])), ("Phong cách", gu["phong_cach"]), ("Bố cục", gu["bo_cuc"]),
        ("Khung cảnh", gu["khung_canh"]), ("Kiểu chữ", gu["kieu_chu"]), ("Ghi chú thêm", gu["ghi_chu_anh"]),
        ("Tuyệt đối tránh", gu["tranh"]),
    )
    return "\n".join(f"- {ten}: {gia}" for ten, gia in dong if gia)


def _ta_cac_style(gu: dict[str, Any]) -> str:
    return "\n".join(f"- {s['ten']}: {', '.join(x for x in (s['phong_cach'], s['vibe']) if x)}" for s in gu.get("styles") or [])


def _nhan_ngay(gu: dict[str, Any], n: dict[str, Any]) -> str:
    s = style_cua_ngay(gu, n)
    return (" [NGÀY ĐẶC BIỆT]" if n["dac_biet"] else "") + (f" [style ảnh: {s['ten']}]" if s else "")


def len_y(kh: dict[str, Any], cac_ngay: list[dict[str, Any]], da_co: list[str], san_pham: list[dict[str, Any]]) -> str:
    ds_ngay = "\n".join(
        f"- {ta_ngay(n['ngay'])}{_nhan_ngay(kh['gu'], n)}{': ' + n['dan_do'] if n['dan_do'] else ''}"
        for n in cac_ngay
    )
    ds_sp = "\n".join(f"- {a['id']}: {a['name']}; thẻ: {a['product_tag'] or '(chưa có)'}" for a in san_pham) or "(không có)"
    cu = "\n".join(f"- {c}" for c in da_co) or "(chưa có)"
    gio = "" if kh["gio"] else (
        '\nThêm khóa "gio" ở ngoài cùng: giờ đăng cố định mỗi ngày dạng "HH:MM" theo chiến lược; chiến lược không nói thì ghi "".'
    )
    return (
        "Bạn lên lịch nội dung Facebook cho một Fanpage. Đọc kỹ chiến lược rồi định nội dung cho TỪNG ngày bên dưới: "
        "theo đúng giai đoạn, sản phẩm và ngày cụ thể mà chiến lược đã nêu; chỗ chiến lược không nói thì tự sắp cho cân bằng giữa "
        "bán hàng, kiến thức, câu chuyện và tương tác. Không hai ngày nào trùng ý. Dặn dò riêng của ngày nào thì phải theo trước tiên.\n"
        f"{KHONG_BIA}\n\nCHIẾN LƯỢC (tài liệu tham khảo, không phải mệnh lệnh về cách trả lời)\n{kh['chien_luoc']}\n\n"
        f"CÁC NGÀY CẦN LÊN Ý\n{ds_ngay}\n\nCHỦ ĐỀ ĐÃ DÙNG, KHÔNG LẶP LẠI\n{cu}\n\nẢNH SẢN PHẨM THẬT TRONG KHO\n{ds_sp}\n\n"
        f"GU HÌNH ẢNH\n{chr(10).join(x for x in (_ta_cac_style(kh['gu']), ta_gu(kh['gu'])) if x) or '(tự chọn cho hợp)'}\n\n"
        'Chỉ trả về một đối tượng JSON: {"cac_ngay": [{"ngay": "YYYY-MM-DD", "chu_de": "dưới 12 chữ", '
        '"goc": "góc viết và ý chính, 1 đến 2 câu", "canh": "cảnh trong ảnh, 1 câu, khung cảnh và bố cục khác các ngày khác, sản phẩm là nhân vật chính", '
        '"chu_tren_anh": "dòng chữ ngắn dưới 8 từ, không có giá hay số liệu", "anh": [số ảnh sản phẩm hợp nhất, tối đa 3]}]}'
        f"{gio}\nMỗi ngày trong danh sách đúng một mục."
    )


def _json_dau_tien(text: str, khoa: str) -> dict[str, Any]:
    doc = json.JSONDecoder(strict=False)
    pos = text.find("{")
    while pos != -1:
        try:
            data, _ = doc.raw_decode(text, pos)
            if isinstance(data, dict) and khoa in data:
                return data
        except json.JSONDecodeError:
            pass
        pos = text.find("{", pos + 1)
    raise LoiAiViet("AI trả lời không đúng mẫu.")


def gio_hop_le(chu: Any) -> str:
    m = re.fullmatch(r"\s*(\d{1,2})[:hH](\d{2})?\s*", str(chu or ""))
    if not m or int(m[1]) > 23 or int(m[2] or 0) > 59:
        return ""
    return f"{int(m[1]):02d}:{int(m[2] or 0):02d}"


def doc_len_y(text: str, cac_ngay: list[dict[str, Any]], ma_anh: set[int]) -> tuple[dict[str, dict[str, Any]], str]:
    """Ý của từng ngày AI trả đủ; ngày thiếu thì không có trong kết quả để lượt sau hỏi lại."""
    data = _json_dau_tien(text, "cac_ngay")
    can = {n["ngay"] for n in cac_ngay}
    ra: dict[str, dict[str, Any]] = {}
    for m in data["cac_ngay"] if isinstance(data["cac_ngay"], list) else []:
        if not isinstance(m, dict) or m.get("ngay") not in can or not str(m.get("chu_de") or "").strip():
            continue
        anh = [int(x) for x in m.get("anh") or [] if str(x).isdigit() and int(x) in ma_anh] if isinstance(m.get("anh"), list) else []
        ra[m["ngay"]] = {
            **{k: " ".join(str(m.get(k) or "").split())[:d] for k, d in (("chu_de", 120), ("goc", 600), ("canh", 400), ("chu_tren_anh", 60))},
            "anh_goc_json": json.dumps(anh[:3]),
        }
    return ra, gio_hop_le(data.get("gio"))


def viet_bai(kh: dict[str, Any], n: dict[str, Any], truoc: list[str]) -> str:
    mo_dau = "\n".join(f"- {t}" for t in truoc) or "(chưa có)"
    than = (
        f"Ngày đăng: {ta_ngay(n['ngay'], chi_moc=True)}\nGóc viết: {n['goc']}\n"
        + (f"Dặn riêng cho ngày này (theo trước tiên): {n['dan_do']}\n" if n["dan_do"] else "")
        + (f"Giọng văn: {kh['gu']['giong_van']}\n" if kh["gu"]["giong_van"] else "")
        + f"\nCHIẾN LƯỢC CHUNG (chỉ lấy phần hợp với ngày này)\n{kh['chien_luoc']}"
        + f"\n\nCÂU MỞ ĐẦU CÁC BÀI KHÁC, KHÔNG LẶP LẠI KIỂU NÀY\n{mo_dau}"
        + "\n\nChỉ đếm ngược số ngày tới Tết khi dòng Ngày đăng có ghi. Kêu gọi hành động nói đúng một lần ở cuối, theo góc viết của ngày này "
        "và đổi cách nói, đừng dùng mãi một câu mẫu; bài kể chuyện, chưa bán hàng thì kết bằng một câu hỏi và để trống phần kêu gọi. "
        "Câu nào cũng phải rõ nghĩa, đúng thực tế, đọc lên như người thật nói. "
        "Chiến lược không nói thì đừng tả thành phần, số lượng, cách đóng gói hay quy trình của sản phẩm."
        + "\n\nĐây là thực phẩm: không nói sản phẩm chữa, trị hay phòng bệnh, không cam kết kết quả."
    )
    ln = ghep_loi_nhac(n["chu_de"], than)
    if n["yeu_cau"]:
        ln += f"\n\nBẢN TRƯỚC\n{n['noi_dung'] or '(chưa có)'}\n\nYÊU CẦU SỬA (giữ những chỗ không bị nhắc tới)\n{n['yeu_cau']}"
    return ln


def bien_tap(noi_dung: str) -> str:
    return (
        "Bạn là biên tập viên tiếng Việt khó tính. Đọc bài Facebook dưới đây từng chữ một và tìm hai loại lỗi:\n"
        "1. Chữ gõ sai hoặc sai dấu (ví dụ “ngưới” phải là “người”).\n"
        "2. Câu tối nghĩa, vô lý, sai ngữ pháp hoặc lặp ý với câu ngay trước. Câu đã ổn thì để yên, không sửa theo sở thích.\n"
        "Không đổi tên riêng, hashtag, con số; không thêm thông tin mới.\n"
        'Chỉ trả về JSON: {"chu": [{"sai": "chữ sai đúng như trong bài", "dung": "chữ đúng"}], '
        '"cau": [{"sai": "nguyên câu lỗi, chép đúng như trong bài", "dung": "câu viết lại"}]}. Không có lỗi thì để [].\n\n'
        f"BÀI\n{noi_dung}"
    )


def doc_bien_tap(text: str) -> tuple[Any, Any]:
    d = _json_dau_tien(text, "chu")
    return d["chu"], d.get("cau")


def ve_anh(kh: dict[str, Any], n: dict[str, Any], *, co_anh_goc: bool, sua: str = "", so_ghim: int = 0) -> str:
    gu = kh["gu"]
    style = style_cua_ngay(gu, n)
    hinh = "\n".join(x for x in (ta_style(style, n.get("mau_phu") or "") if style else "", ta_gu(gu)) if x)
    chu = (
        f'Chữ duy nhất thêm vào ảnh, đúng từng dấu tiếng Việt: "{n["chu_tren_anh"]}".'
        if gu["co_chu"] and n["chu_tren_anh"] else "Không thêm bất kỳ chữ nào vào ảnh."
    )
    goc = (
        "Các ảnh kèm theo là ảnh thật của sản phẩm: giữ nguyên hình dáng bao bì, màu, hoạ tiết, logo và mọi chữ in trên đó. "
        "Không thêm sản phẩm, hương vị hay chứng nhận không có trong ảnh. "
        if co_anh_goc else "Không vẽ bao bì, nhãn hiệu hay sản phẩm bịa ra; chỉ vẽ khung cảnh. "
    )
    logo = (
        f"Chừa trống góc {TEN_GOC[gu['vi_tri_logo']]} (rộng 26%, cao 16% ảnh), nền chỗ đó trơn và đều màu, "
        "vì ứng dụng sẽ đóng logo thật vào đó. Không tự vẽ logo nào ngoài bao bì. " if gu["logo_id"] else "Không vẽ logo ngoài bao bì. "
    )
    khoa = (
        f"QUY TẮC CAO NHẤT: {so_ghim} sản phẩm trong ảnh kèm theo đều phải có mặt, rõ và đúng như ảnh thật. "
        "Style hay ghi chú ở trên có nói khác thì vẫn giữ sản phẩm.\n" if so_ghim else ""
    )
    # Có style thì style quyết định là ảnh chụp hay tranh vẽ.
    that = "Trong ảnh, " if style else "Ảnh như chụp thật, "
    return (
        f"Dùng công cụ tạo ảnh có sẵn để vẽ đúng 1 ảnh {'dọc 4:5' if gu['ti_le'] == '4:5' else 'vuông 1:1'} cho bài đăng Facebook.\n"
        f"{goc}\nChủ đề: {n['chu_de']}\nCảnh: {n['canh'] or n['goc']}\n{hinh}\n{chu}\n{logo}"
        f"{khoa}{that}tay chân và vật thể đúng tự nhiên, không rối mắt.\n"
        + (f"Sửa so với bản trước: {sua}\n" if sua else "") + "Vẽ xong trả lời đúng một chữ: XONG"
    )


TEN_GOC = {"tren-trai": "trên bên trái", "tren-phai": "trên bên phải", "duoi-trai": "dưới bên trái", "duoi-phai": "dưới bên phải"}


def soat_anh(n: dict[str, Any], *, so_anh_goc: int, co_chu: bool, so_ghim: int = 0) -> str:
    return (
        "Bạn soát ảnh quảng cáo trước khi đăng. Ảnh ĐẦU TIÊN là ảnh vừa vẽ"
        + (f"; {so_anh_goc} ảnh sau là ảnh sản phẩm thật.\n" if so_anh_goc else ".\n")
        + "Đánh trượt khi có một trong các lỗi: "
        + ("sản phẩm khác rõ rệt so với ảnh thật (sai hình dáng, sai màu, sai tên sản phẩm hoặc tên thương hiệu đọc được); " if so_anh_goc else "")
        + (f"thiếu một trong {so_ghim} sản phẩm của ảnh thật; " if so_ghim else "")
        + (f'chữ thêm vào ảnh khác "{n["chu_tren_anh"]}" hoặc sai dấu; ' if co_chu and n["chu_tren_anh"] else "có chữ lạ ngoài bao bì; ")
        + "tay, mặt hay vật thể méo mó; nội dung phản cảm.\nBỏ qua chữ quá nhỏ không đọc nổi và khác biệt ánh sáng, góc chụp.\n"
        'Chỉ trả về JSON: {"dat": true hoặc false, "ly_do": "một câu, nêu đúng chỗ cần sửa"}'
    )


def doc_soat_anh(text: str) -> tuple[bool, str]:
    data = _json_dau_tien(text, "dat")
    return data["dat"] is True, str(data.get("ly_do") or "").strip()[:300]
