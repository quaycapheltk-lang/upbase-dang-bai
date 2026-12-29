"""Soát chữ bằng luật cứng trước khi nhờ người duyệt: máy bắt được thì không để người phải bắt."""

from __future__ import annotations

import re
import unicodedata

CAM = (
    r"chữa (?:khỏi|bệnh|lành|được|trị)", r"điều trị", r"đặc trị", r"trị (?:dứt|bệnh|ho|ung)", r"khỏi (?:bệnh|hẳn)", r"thần dược",
    r"phòng (?:chống |ngừa )?(?:bệnh|ung thư)", r"cam kết (?:khỏi|hiệu quả|tăng|giảm)", r"100% (?:hiệu quả|khỏi)",
    r"thay thế thuốc", r"(?:bác sĩ|bệnh viện) khuyên",
)
CHO_TRONG = re.compile(r"\[[^\]\n]{2,40}\]|\{[^}\n]{2,40}\}|\bXXX+\b|lorem ipsum", re.I)
CON_SO = re.compile(r"(\d[\d.,]*)\s*(%|k\b|đ\b|₫|vnđ|vnd|đồng|nghìn|ngàn|triệu)", re.I)


def _so(chu: str) -> str:
    return re.sub(r"\D", "", chu)


def soat_chu(noi_dung: str, nguon: str) -> str:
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
    if len(chu) < 60:
        loi.append("bài quá ngắn")
    return "; ".join(loi)
