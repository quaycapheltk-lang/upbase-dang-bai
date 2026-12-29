"""Khuôn chung cho AI viết bài: ghép đề bài thành lời nhắc, đọc kết quả."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass


class LoiAiViet(Exception):
    pass


@dataclass
class BaiViet:
    caption: str
    hashtags: str = ""
    cta: str = ""
    anh_id: int | None = None  # None: AI không nhắc tới ảnh; 0: AI nói không ảnh nào hợp


HUONG_DAN = (
    "Bạn viết bài Facebook tiếng Việt cho Fanpage. Viết như người thật đang kể cho bạn bè: câu ngắn, "
    "có chi tiết cụ thể, câu đầu đủ hay để người ta dừng lại đọc. Mặc định 60 đến 120 chữ, chia đoạn thoáng, "
    "tối đa 3 biểu tượng cảm xúc và 3 hashtag; đề bài yêu cầu khác thì theo đề bài. "
    "Tránh câu sáo rỗng kiểu quảng cáo và không để chỗ trống cần điền."
)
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


def loi_nhac_chia_y(chu_de: str, so_bai: int) -> str:
    return (
        f"Chia chủ đề dưới đây thành đúng {so_bai} góc viết bài Facebook khác hẳn nhau: khác tình huống, khác người đọc "
        f"hoặc khác cách kể. Mỗi góc một dòng, dưới 12 chữ, không đánh số.\n{KHONG_BIA}\n\nCHỦ ĐỀ\n{chu_de}\n\n"
        'Chỉ trả về một đối tượng JSON: {"caption": "góc thứ nhất\\ngóc thứ hai"}'
    )


def doc_cac_y(text: str, so_bai: int) -> list[str]:
    """Mỗi dòng một góc viết, bỏ số thứ tự hay gạch đầu dòng. Thiếu thì thêm cho đủ số bài."""
    cac_y = [re.sub(r"^\s*(?:[-*•]|\d+[.):])\s*", "", d).strip() for d in text.splitlines()]
    cac_y = list(dict.fromkeys(y for y in cac_y if y))[:so_bai]
    return cac_y + [f"Góc viết khác, số {i + 1}" for i in range(len(cac_y), so_bai)]


def loi_dan_loat(cac_y: list[str], y: str) -> str:
    """Phần thêm vào lời nhắc để các bài cùng chủ đề không giống nhau."""
    khac = "\n".join(f"- {x}" for x in cac_y if x != y)
    return (
        f"\n\nChỉ viết đúng một bài, theo góc: {y}\nCác bài khác cùng loạt đã viết về:\n{khac}\n"
        "Câu mở đầu, tình huống và cách kể phải khác các bài đó."
    )


def loi_dan_sua(noi_dung: str, loi_dan: str) -> str:
    """Phần thêm vào lời nhắc khi người dùng muốn sửa bản đang có."""
    return (
        f"\n\nBẢN HIỆN TẠI\n{noi_dung}\n\nYÊU CẦU SỬA\n{loi_dan}\n\n"
        "Viết lại bản hiện tại theo yêu cầu sửa, giữ nguyên những chỗ không bị yêu cầu đổi. "
        "Vẫn trả về đúng mẫu JSON ở trên."
    )


def _doc_anh_id(data: dict) -> int | None:
    if "anh_id" not in data:
        return None
    so = re.search(r"\d+", str(data["anh_id"]))
    return int(so[0]) if so else 0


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
                anh_id=_doc_anh_id(data),
            )
        pos = text.find("{", pos + 1)
    raise LoiAiViet("AI trả lời không đúng mẫu, không đọc được caption.")


class NguoiViet:
    """Lớp cha. Nhà cung cấp mới chỉ cần đặt `ten` và viết hàm `hoi`."""

    ten = ""

    def hoi(self, loi_nhac: str) -> str:
        """Gửi lời nhắc, trả nguyên văn câu trả lời."""
        raise NotImplementedError

    def viet(self, loi_nhac: str) -> BaiViet:
        return doc_ket_qua(self.hoi(loi_nhac))
