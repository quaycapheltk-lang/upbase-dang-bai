"""Khuôn chung cho AI viết bài: ghép đề bài thành lời nhắc, đọc kết quả."""

from __future__ import annotations

import json
from dataclasses import dataclass


class LoiAiViet(Exception):
    pass


@dataclass
class BaiViet:
    caption: str
    hashtags: str = ""
    cta: str = ""


HUONG_DAN = "Bạn viết bài Facebook tiếng Việt cho Fanpage. Viết tự nhiên, ngắn gọn."
# Luôn đi kèm, kể cả khi người dùng thay lời dặn bằng mẫu riêng.
KHONG_BIA = (
    "Chỉ dùng thông tin có trong đề bài; không bịa giá, số liệu, khuyến mãi hay lời khách hàng."
)
DINH_DANG = (
    'Chỉ trả về một đối tượng JSON, không thêm chữ nào khác: '
    '{"caption": "nội dung bài", "hashtags": "#the1 #the2", "cta": "lời kêu gọi"}'
)


def ghep_loi_nhac(tieu_de: str, noi_dung: str, system_prompt: str = "", user_template: str = "") -> str:
    de_bai = f"Tiêu đề: {tieu_de}\nThông tin: {noi_dung or '(không có thêm)'}"
    if user_template:
        # Thay chuỗi thường, không dùng str.format, để dấu { } trong mẫu không gây lỗi.
        than = user_template.replace("{tieu_de}", tieu_de).replace("{noi_dung}", noi_dung)
        de_bai = than if than != user_template else f"{user_template}\n\n{de_bai}"
    return f"{system_prompt.strip() or HUONG_DAN}\n{KHONG_BIA}\n\nĐỀ BÀI\n{de_bai}\n\n{DINH_DANG}"


def doc_ket_qua(text: str) -> BaiViet:
    """Lấy đối tượng JSON đầu tiên có `caption` là chuỗi không rỗng, kể cả khi AI bọc thêm chữ hay ```."""
    decoder = json.JSONDecoder(strict=False)
    pos = text.find("{")
    while pos != -1:
        try:
            data, _ = decoder.raw_decode(text, pos)
        except json.JSONDecodeError:
            data = None
        caption = data.get("caption") if isinstance(data, dict) else None
        if isinstance(caption, str) and caption.strip():
            tags = data.get("hashtags") or ""
            return BaiViet(
                caption=caption.strip(),
                hashtags=(" ".join(map(str, tags)) if isinstance(tags, list) else str(tags)).strip(),
                cta=str(data.get("cta") or "").strip(),
            )
        pos = text.find("{", pos + 1)
    raise LoiAiViet("AI trả lời không đúng mẫu, không đọc được caption.")


class NguoiViet:
    """Lớp cha. Nhà cung cấp mới chỉ cần đặt `ten` và viết hàm `viet`."""

    ten = ""

    def viet(self, loi_nhac: str) -> BaiViet:
        raise NotImplementedError
