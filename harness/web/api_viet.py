"""API trang Viết bài: một chủ đề ra nhiều bài, Claude viết, sửa theo lời dặn, đăng ngay."""

from __future__ import annotations

from http import HTTPStatus
from typing import Any

from harness.config import now_text
from harness.dang_bai.dich_vu import con_sua_duoc
from harness.store.drafts import LOI_AI
from harness.web.khung import Duong, PhanHoi, YeuCau, khong_tim_thay
from meta_client import kiem_tra_trang

NGUOI_DUYET = "Người bấm Đăng ở trang Viết bài"
TOI_DA = 8000
TOI_DA_SO_BAI = 10
TOI_DA_DANH_SACH = 60


def _chu(data: dict, ten: str, nhan: str) -> str:
    chu = str(data.get(ten) or "").strip()
    if not chu:
        raise ValueError(f"Cần nhập {nhan}.")
    if len(chu) > TOI_DA:
        raise ValueError(f"Phần {nhan} dài quá {TOI_DA} ký tự.")
    return chu


def _bai_cua(store: Any, draft_id: int) -> dict[str, Any] | None:
    return next((p for p in store.list_posts() if p["draft_id"] == draft_id), None)


def _gop(d: dict[str, Any]) -> str:
    return "\n\n".join(x for x in (d["generated_caption"], d["generated_cta"], d["generated_hashtags"]) if x.strip())


def danh_sach(req: YeuCau) -> PhanHoi:
    """Các bài mới nhất, gộp bản nháp với bài đăng của nó thành một trạng thái dễ hiểu."""
    rt = req.runtime
    cho = set(rt.cho_viet)  # lấy trước khi đọc kho, để bài vừa xong không bị coi là chưa viết
    posts = {p["draft_id"]: p for p in rt.store.list_posts() if p["draft_id"]}
    bai = []
    for d in reversed(rt.store.list_drafts()[-TOI_DA_DANH_SACH:]):
        post, loi = posts.get(d["id"]), ""
        if post:
            trang_thai, loi = post["status"], post["error_note"]
        elif d["status"] == "Ý tưởng":
            loi = d["review_note"].removeprefix(LOI_AI) if d["review_note"].startswith(LOI_AI) else ""
            trang_thai = "Đang chờ" if d["id"] in cho else "Viết lỗi" if loi else "Chưa viết"
        else:
            trang_thai = d["status"] if d["status"] == "AI đang viết" else "Nháp"
        bai.append({
            "id": d["id"], "post_id": post["id"] if post else None,
            "sua_duoc": con_sua_duoc(post) if post else trang_thai == "Nháp", "tieu_de": d["brief_title"], "trang_thai": trang_thai, "loi": loi or "",
            "chu": post["content"] if post else _gop(d),
            "anh": post["image_ref"] if post else "", "link": post["post_url"] if post else "",
        })
    return PhanHoi({"bai": bai})


def viet(req: YeuCau) -> PhanHoi:
    """Một chủ đề ra một hoặc nhiều bài. Trả lời ngay, bài được viết ở nền."""
    data = req.json()
    so_bai = data.get("so_bai", 1)
    if type(so_bai) is not int or not 1 <= so_bai <= TOI_DA_SO_BAI:
        raise ValueError(f"Mỗi lần viết từ 1 đến {TOI_DA_SO_BAI} bài.")
    drafts = req.runtime.viet_tu_chu_de(_chu(data, "yeu_cau", "chủ đề"), so_bai)
    return PhanHoi({"ids": [d["id"] for d in drafts]}, HTTPStatus.CREATED)


def viet_ban_co_san(req: YeuCau) -> PhanHoi:
    """Viết đề bài chưa có chữ, hoặc thử lại bài AI viết lỗi."""
    rt = req.runtime
    draft = rt.store.get_draft(req.id)
    if draft is None:
        raise khong_tim_thay("bản nháp")
    if draft["status"] != "Ý tưởng" or req.id in rt.cho_viet:
        raise ValueError("Bài này đã viết hoặc đang được viết.")
    rt.store.update_draft(req.id, {"review_note": ""})
    rt.viet_nen(req.id)
    return PhanHoi({"ids": [req.id]}, HTTPStatus.ACCEPTED)


def sua_theo_loi_dan(req: YeuCau) -> PhanHoi:
    """AI viết lại bản đang có theo lời dặn. AI lỗi thì bản đang có vẫn còn nguyên."""
    data = req.json()
    store = req.runtime.store
    draft = req.runtime.viet_lai_theo_loi_dan(
        req.id, _chu(data, "noi_dung", "nội dung bài"), _chu(data, "loi_dan", "lời dặn"),
    )
    post = _bai_cua(store, req.id)
    if post:  # bài đăng có chữ riêng, phải đổi theo bản vừa sửa
        # Bài đã duyệt mà đổi chữ thì phải duyệt lại, giống sửa tay ở trang Bài đăng.
        ve_nhap = {"status": "Nháp", "approved_by": ""} if post["status"] == "Đã duyệt" else {}
        store.update_post(post["id"], {"content": _gop(draft), **ve_nhap})
    return PhanHoi({"draft": draft})


def dang(req: YeuCau) -> PhanHoi:
    """Người dùng bấm Đăng: duyệt đúng nội dung đang thấy rồi đăng luôn. Đăng lỗi thì gọi lại được."""
    data, store = req.json(), req.runtime.store
    noi_dung, anh = _chu(data, "noi_dung", "nội dung bài"), str(data.get("image_ref") or "")
    draft = store.get_draft(req.id)
    if draft is None:
        raise khong_tim_thay("bản nháp")
    post = _bai_cua(store, req.id)
    if post is None:
        store.update_draft(req.id, {"generated_caption": noi_dung, "generated_cta": "", "generated_hashtags": ""})
        post = store.approve_draft(req.id, scheduled_at=now_text(), reviewer=NGUOI_DUYET, image_ref=anh)
    elif not con_sua_duoc(post):
        raise ValueError(f"Bài này đang ở trạng thái {post['status']}, không đăng lại để tránh trùng bài.")
    else:
        post = store.update_post(post["id"], {
            "content": noi_dung, "image_ref": anh, "status": "Đã duyệt", "error_note": "",
            "scheduled_at": now_text(), "approved_by": NGUOI_DUYET,
        })
    dich_vu = req.runtime.dang_bai
    ket_qua = dich_vu.dang_mot_bai(post["id"], dry_run=req.runtime.dry_run)
    return PhanHoi({"post": dich_vu.ghi_ket_qua(ket_qua), "ket_qua": ket_qua})


def facebook(req: YeuCau) -> PhanHoi:
    """Hỏi Meta xem khóa còn dùng được không. Chỉ đọc, không đăng gì."""
    rt = req.runtime
    ch = rt.dang_bai.cau_hinh
    ten, loi = kiem_tra_trang(ch.page_id, ch.khoa(), ch.graph_version)
    return PhanHoi({"ok": not loi, "ten": ten or rt.page_name, "loi": loi, "dry_run": rt.dry_run})


DUONG: list[Duong] = [
    ("GET", r"/api/viet", danh_sach),
    ("POST", r"/api/viet", viet),
    ("POST", r"/api/viet/(\d+)/viet", viet_ban_co_san),
    ("POST", r"/api/viet/(\d+)/sua", sua_theo_loi_dan),
    ("POST", r"/api/viet/(\d+)/dang", dang),
    ("GET", r"/api/facebook", facebook),
]
