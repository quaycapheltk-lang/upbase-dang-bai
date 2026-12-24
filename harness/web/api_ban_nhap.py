"""API đề bài và bản nháp AI."""

from __future__ import annotations

from http import HTTPStatus

from harness.web.khung import Duong, PhanHoi, YeuCau, khong_tim_thay

# Trạng thái không nằm ở đây: chỉ đổi qua AI viết, Duyệt hoặc Thử lại.
COT_DUOC_SUA = {"brief_title", "brief_input", "generated_caption", "generated_hashtags", "generated_cta", "review_note"}


def _lay(req: YeuCau) -> dict:
    draft = req.runtime.store.get_draft(req.id)
    if draft is None:
        raise khong_tim_thay("bản nháp")
    if draft["status"] == "AI đang viết":
        raise ValueError("AI đang viết bản này, chờ xong rồi thử lại.")
    return draft


def danh_sach(req: YeuCau) -> PhanHoi:
    return PhanHoi({"drafts": req.runtime.store.list_drafts()})


def them(req: YeuCau) -> PhanHoi:
    data = req.json()
    tieu_de = str(data.get("brief_title") or "").strip()
    if not tieu_de:
        raise ValueError("Cần nhập tiêu đề đề bài.")
    draft = req.runtime.store.create_draft(tieu_de, brief_input=str(data.get("brief_input") or ""))
    return PhanHoi({"draft": draft}, HTTPStatus.CREATED)


def sua(req: YeuCau) -> PhanHoi:
    if _lay(req)["status"] == "Sẵn sàng":
        raise ValueError("Bản nháp đã duyệt thành bài đăng, hãy sửa ở trang Bài đăng.")
    updates = {k: str(v) for k, v in req.json().items() if k in COT_DUOC_SUA}
    if "brief_title" in updates and not updates["brief_title"].strip():
        raise ValueError("Cần nhập tiêu đề đề bài.")
    return PhanHoi({"draft": req.runtime.store.update_draft(req.id, updates)})


def xoa(req: YeuCau) -> PhanHoi:
    _lay(req)
    req.runtime.store.delete_draft(req.id)
    return PhanHoi({"deleted": True, "id": req.id})


def viet_lai(req: YeuCau) -> PhanHoi:
    """Đưa đề bài về hàng chờ AI viết."""
    if _lay(req)["status"] == "Sẵn sàng":
        raise ValueError("Bản nháp đã duyệt thành bài đăng.")
    return PhanHoi({"draft": req.runtime.store.update_draft(req.id, {"status": "Ý tưởng", "review_note": ""})})


def duyet(req: YeuCau) -> PhanHoi:
    _lay(req)
    data = req.json()
    post = req.runtime.store.approve_draft(
        req.id,
        scheduled_at=str(data.get("scheduled_at") or ""),
        reviewer=str(data.get("reviewer") or ""),
        image_ref=str(data.get("image_ref") or ""),
    )
    return PhanHoi({"post": post}, HTTPStatus.CREATED)


DUONG: list[Duong] = [
    ("GET", r"/api/drafts", danh_sach),
    ("POST", r"/api/drafts", them),
    ("PATCH", r"/api/drafts/(\d+)", sua),
    ("DELETE", r"/api/drafts/(\d+)", xoa),
    ("POST", r"/api/drafts/(\d+)/viet-lai", viet_lai),
    ("POST", r"/api/drafts/(\d+)/duyet", duyet),
]
