"""AI giả lập: dùng cho test và demo, không gọi ra ngoài."""

from __future__ import annotations

from harness.ai_viet.khung import BaiViet, NguoiViet


class AiGiaLap(NguoiViet):
    ten = "Giả lập (không gọi AI)"

    def viet(self, loi_nhac: str) -> BaiViet:
        tieu_de = next(
            (d.removeprefix("Tiêu đề: ") for d in loi_nhac.splitlines() if d.startswith("Tiêu đề: ")), "đề bài"
        )
        return BaiViet(f"[GIẢ LẬP] Bài viết mẫu cho: {tieu_de}", "#GiaLap", "[GIẢ LẬP] Lời kêu gọi mẫu")
