"""Lọc nhanh kho ảnh theo thẻ và tên, rồi để AI chọn một tệp trong danh sách ngắn đó.

Lọc bằng so chữ ngay trên máy nên không tốn lượt gọi AI riêng. AI chỉ thấy tên và thẻ, không nhìn thấy ảnh.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import PurePath
from typing import Any

from harness.store.thu_vien import THE_ANH_AI

TOI_DA_GOI_Y = 8
# Chữ hay có sẵn trong tên tệp nhưng không nói lên nội dung.
CHU_THUA = {
    "generated", "image", "images", "img", "photo", "picture", "screenshot", "video", "final", "copy", "download",
    "ảnh", "hình", "anh", "hinh", "tệp", "file", "thu", "thử", "mẫu", "mau", "và", "của", "cho", "các", "một", "là",
}


def bo_dau(chu: str) -> str:
    tach = unicodedata.normalize("NFD", chu.lower().replace("đ", "d").replace("Đ", "d"))
    return "".join(c for c in tach if not unicodedata.combining(c))


def _cac_tu(chu: str) -> list[str]:
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFC", chu).lower())


def _co_trong(tu: list[str], van: list[str], van_khong_dau: list[str]) -> bool:
    """Tìm nguyên cụm từ. Hai bên cùng có dấu thì so cả dấu, để "dâu" không khớp nhầm "đầu"."""
    cum, cum_khong_dau = " ".join(tu), " ".join(map(bo_dau, tu))
    if cum == cum_khong_dau or van == van_khong_dau:
        return f" {cum_khong_dau} " in f" {' '.join(van_khong_dau)} "
    return f" {cum} " in f" {' '.join(van)} "


def la_logo(asset: dict[str, Any]) -> bool:
    """Logo chỉ để đóng lên ảnh, không bao giờ tự làm ảnh bài."""
    return "logo" in asset["product_tag"].lower().split(", ")


def la_anh_ai(asset: dict[str, Any]) -> bool:
    """Ảnh AI vẽ cho một bài lẻ: không phải ảnh thật nên không làm ảnh sản phẩm và không tự ghép vào bài khác."""
    return THE_ANH_AI.lower() in asset["product_tag"].lower().split(", ")


def loc_anh(assets: list[dict[str, Any]], de_bai: str, luot: int = 0) -> list[dict[str, Any]]:
    """Các tệp hợp đề bài, hợp nhất đứng đầu, mỗi tệp kèm `khop` (thẻ khớp) và `chac` (đủ chắc để tự ghép).

    `luot` xoay vòng các tệp ngang điểm, để loạt nhiều bài không dùng chung một ảnh khi kho có lựa chọn khác.
    """
    van = _cac_tu(de_bai)
    van_khong_dau = [bo_dau(t) for t in van]
    hop: list[dict[str, Any]] = []
    for a in assets:
        if not a["local_path"] or la_logo(a) or la_anh_ai(a):
            continue
        the = [t for t in a["product_tag"].split(", ") if _cac_tu(t) and _co_trong(_cac_tu(t), van, van_khong_dau)]
        ten = [t for t in _cac_tu(PurePath(a["name"]).stem) if len(t) > 1 and not t.isdigit() and t not in CHU_THUA]
        trung = {t for t in ten if _co_trong([t], van, van_khong_dau)}
        diem = 3 * sum(len(_cac_tu(t)) for t in the) + len(trung)
        if diem:
            hop.append({**a, "khop": the, "diem": diem, "chac": bool(the) or len(trung) > 1 or trung == set(ten)})
    hop.sort(key=lambda a: (-a["diem"], -a["id"]))
    dau = [a for a in hop if a["diem"] == hop[0]["diem"]]
    if dau:
        k = luot % len(dau)
        hop[: len(dau)] = dau[k:] + dau[:k]
    return hop[:TOI_DA_GOI_Y]


def loi_nhac_chon_anh(goi_y: list[dict[str, Any]]) -> str:
    if not goi_y:
        return ""
    dong = "\n".join(
        f"- {a['id']}: {' '.join(a['name'].split())}; thẻ: {a['product_tag'] or '(chưa có)'}" for a in goi_y
    )
    return (
        "\n\nKHO ẢNH (tệp đã lọc theo tên và thẻ, hợp nhất đứng đầu)\n"
        f"{dong}\n"
        'Thêm khóa "anh_id" vào JSON: số của tệp hợp bài nhất, ngang nhau thì lấy tệp đứng trước. '
        "Không tệp nào hợp thì ghi null. Bạn chỉ biết tên và thẻ nên đừng tả chi tiết trong ảnh."
    )


def chot_anh(goi_y: list[dict[str, Any]], anh_id: int | None) -> dict[str, Any] | None:
    """Tệp AI chọn, chỉ nhận số có trong danh sách. AI quên trả lời thì lấy tệp đứng đầu nếu khớp đủ chắc."""
    if anh_id is None:
        return goi_y[0] if goi_y and goi_y[0]["chac"] else None
    return next((a for a in goi_y if a["id"] == anh_id), None)
