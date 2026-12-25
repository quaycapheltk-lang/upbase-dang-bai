"""AI giả lập: dùng cho test và demo, không gọi ra ngoài."""

from __future__ import annotations

from harness.ai_viet.khung import BaiViet, NguoiViet

DAU_GIA_LAP = "[GIẢ LẬP]"


class AiGiaLap(NguoiViet):
    ten = "Giả lập (không gọi AI)"

    def viet(self, loi_nhac: str) -> BaiViet:
        tieu_de = next(
            (d.removeprefix("Tiêu đề: ") for d in loi_nhac.splitlines() if d.startswith("Tiêu đề: ")), "đề bài"
        )
        return BaiViet(f"{DAU_GIA_LAP} Bài viết mẫu cho: {tieu_de}", "#GiaLap", f"{DAU_GIA_LAP} Lời kêu gọi mẫu")
