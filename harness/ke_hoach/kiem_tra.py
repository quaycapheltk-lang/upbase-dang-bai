"""Soát chữ bằng luật cứng trước khi nhờ người duyệt: máy bắt được thì không để người phải bắt."""

from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

CAM = (
    r"chữa (?:khỏi|bệnh|lành|được|trị)", r"điều trị", r"đặc trị", r"trị (?:dứt|bệnh|ho|ung)", r"khỏi (?:bệnh|hẳn)", r"thần dược",
    r"phòng (?:chống |ngừa )?(?:bệnh|ung thư)", r"cam kết (?:khỏi|hiệu quả|tăng|giảm)", r"100% (?:hiệu quả|khỏi)",
    r"thay thế thuốc", r"(?:bác sĩ|bệnh viện) khuyên",
)
# Facebook hạ tương tác hoặc phạt bài đổi quà lấy like, share, tag.
KEO_TUONG_TAC = (
    r"(?:like|share|chia sẻ|comment|bình luận|tag|thả tim|follow|theo dõi)[^.!?\n]{0,40}(?:để|sẽ|có cơ hội|là) (?:được )?(?:nhận|trúng|có quà|được tặng)",
    r"\btag (?:ngay )?(?:tên )?\d* ?(?:bạn bè|người bạn|người thân)",
)
# Luật Quảng cáo cấm các từ này khi không có giấy tờ chứng minh; chiến lược có ghi sẵn thì cho qua.
NHAT = (r"duy nhất", r"tốt nhất", r"số (?:một|1)(?= (?:việt nam|thị trường|thế giới))", r"hàng đầu", r"rẻ nhất", r"ngon nhất", r"chất lượng nhất")
CHO_TRONG = re.compile(r"\[[^\]\n]{2,40}\]|\{[^}\n]{2,40}\}|\bXXX+\b|lorem ipsum", re.I)
CON_SO = re.compile(r"(\d[\d.,]*)\s*(%|k\b|đ\b|₫|vnđ|vnd|đồng|nghìn|ngàn|triệu)", re.I)


def _so(chu: str) -> str:
    return re.sub(r"\D", "", chu)


def soat_chu(noi_dung: str, nguon: str, bai_khac: tuple[str, ...] = ()) -> str:
    """Trả câu nêu lỗi để nhờ AI sửa, rỗng khi đạt. `nguon` là toàn bộ chữ người dùng đã cung cấp."""
    chu = unicodedata.normalize("NFC", noi_dung)
    thuong = chu.lower().replace("không phải là thuốc", "").replace("không có tác dụng thay thế thuốc chữa bệnh", "")
    loi = []
    cam = [m[0] for mau in CAM if (m := re.search(mau, thuong))]
    if cam:
        loi.append(f"bỏ lời hứa về sức khoẻ: {', '.join(cam)}")
    if m := CHO_TRONG.search(re.sub(r"\[GIẢ LẬP\]", "", chu)):
        loi.append(f"còn chỗ trống chưa điền: {m[0]}")
    co = {_so(x[0]) for x in CON_SO.finditer(unicodedata.normalize("NFC", nguon))}
    bia = [m[0].strip() for m in CON_SO.finditer(chu) if _so(m[1]) not in co]
    if bia:
        loi.append(f"bỏ con số không có trong chiến lược: {', '.join(dict.fromkeys(bia))}")
    keo = [m[0] for mau in KEO_TUONG_TAC if (m := re.search(mau, thuong))]
    if keo:
        loi.append(f"bỏ câu đổi quà lấy tương tác: {', '.join(keo)}")
    nguon_thuong = unicodedata.normalize("NFC", nguon).lower()
    nhat = [m[0] for mau in NHAT if (m := re.search(mau, thuong)) and m[0] not in nguon_thuong]
    if nhat:
        loi.append(f"bỏ từ so sánh nhất chưa có chứng minh: {', '.join(nhat)}")
    if any(giong_nhau(chu, x) for x in bai_khac):
        loi.append("viết khác hẳn các bài ngày khác, bài này đang gần như trùng")
    if len(chu) < 60:
        loi.append("bài quá ngắn")
    return "; ".join(loi)


def giong_nhau(a: str, b: str) -> bool:
    x, y = a.lower().split(), b.lower().split()
    khop = SequenceMatcher(None, x, y, autojunk=False)
    return bool(x and y) and khop.quick_ratio() >= 0.85 and khop.ratio() >= 0.85


def _tran(chu: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", chu.lower().replace("đ", "d")) if not unicodedata.combining(c))


def sua_chinh_ta(noi_dung: str, cap: object) -> str:
    """Áp các cặp {sai, dung} AI tìm ra. Chỉ nhận chỗ sửa nhỏ, không cho đổi số hay viết lại câu."""
    chu = unicodedata.normalize("NFC", noi_dung)
    for c in cap if isinstance(cap, list) else []:
        if not isinstance(c, dict):
            continue
        sai, dung = (unicodedata.normalize("NFC", str(c.get(k) or "")).strip() for k in ("sai", "dung"))
        if not sai or not dung or sai == dung or len(sai) > 40 or re.search(r"[\d#@]", sai + dung):
            continue
        if len(sai.split()) == len(dung.split()) and SequenceMatcher(None, _tran(sai), _tran(dung)).ratio() >= 0.7:
            chu = re.sub(rf"(?<!\w){re.escape(sai)}(?!\w)", lambda _: dung, chu)
    return chu


def sua_cau(noi_dung: str, cap: object) -> str:
    """Thay cả câu tối nghĩa. Bỏ qua câu không chép đúng, dài ngắn khác hẳn hoặc đổi con số."""
    chu = unicodedata.normalize("NFC", noi_dung)
    for c in cap if isinstance(cap, list) else []:
        if not isinstance(c, dict):
            continue
        sai, dung = (unicodedata.normalize("NFC", str(c.get(k) or "")).strip() for k in ("sai", "dung"))
        if len(sai) < 12 or chu.count(sai) != 1 or "#" in sai + dung or "\n" in sai + dung or not 0.4 <= len(dung) / len(sai) <= 1.7:
            continue
        if sorted(re.findall(r"\d+", sai)) == sorted(re.findall(r"\d+", dung)):
            chu = chu.replace(sai, dung)
    return chu


def ghep_bai(caption: str, cta: str, hashtags: str) -> str:
    """Ghép ba phần AI trả. Đoạn cuối đã mời nhắn tin thì bỏ câu kêu gọi thứ hai."""
    doan = [d.strip() for d in caption.strip().split("\n") if d.strip()]
    cuoi = " ".join(doan[-2:]).lower()
    moi = re.compile(r"nhắn (?:tin |sớm )?(?:cho |ngay cho )?(?:trang|shop|chúng mình)|nhắn tin|inbox|gọi (?:ngay )?(?:số|hotline)|đặt (?:hàng|ngay)")
    lap = bool(cta) and moi.search(cuoi) and moi.search(cta.lower())
    return "\n\n".join([caption, *(x for x in ("" if lap else cta, hashtags) if x and x not in caption)])
