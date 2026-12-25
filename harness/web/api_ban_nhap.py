"""API đề bài, bản nháp AI và mẫu lời nhắc."""

from __future__ import annotations

from http import HTTPStatus
from typing import Any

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


def _ma_mau(req: YeuCau, value: Any) -> int | None:
    """Mẫu được chọn cho đề bài. Để trống là dùng lời dặn mặc định."""
    if value in (None, ""):
        return None
    try:
        mau = req.runtime.store.get_prompt_template(int(value))
    except (TypeError, ValueError):
        mau = None
    if mau is None:
        raise ValueError("Không tìm thấy mẫu lời nhắc đã chọn.")
    if not mau["is_active"]:
        raise ValueError(f"Mẫu “{mau['name']}” đang tắt, hãy bật lại hoặc chọn mẫu khác.")
    return mau["id"]


def danh_sach(req: YeuCau) -> PhanHoi:
    return PhanHoi({"drafts": req.runtime.store.list_drafts()})


def them(req: YeuCau) -> PhanHoi:
    data = req.json()
    tieu_de = str(data.get("brief_title") or "").strip()
    if not tieu_de:
        raise ValueError("Cần nhập tiêu đề đề bài.")
    draft = req.runtime.store.create_draft(
        tieu_de,
        brief_input=str(data.get("brief_input") or ""),
        prompt_template_id=_ma_mau(req, data.get("prompt_template_id")),
    )
    return PhanHoi({"draft": draft}, HTTPStatus.CREATED)


def sua(req: YeuCau) -> PhanHoi:
    draft = _lay(req)
    if draft["status"] == "Sẵn sàng":
        raise ValueError("Bản nháp đã duyệt thành bài đăng, hãy sửa ở trang Bài đăng.")
    data = req.json()
    updates: dict[str, Any] = {k: str(v) for k, v in data.items() if k in COT_DUOC_SUA}
    # Giữ nguyên mẫu đang dùng thì được, kể cả khi mẫu đó vừa bị tắt.
    if "prompt_template_id" in data and str(data["prompt_template_id"] or "") != str(draft["prompt_template_id"] or ""):
        updates["prompt_template_id"] = _ma_mau(req, data["prompt_template_id"])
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


def _doc_mau(data: dict[str, Any], cu: dict[str, Any] | None = None) -> dict[str, Any]:
    """Kiểm tra một mẫu trước khi lưu. `cu` là bản đang có khi sửa."""
    moi: dict[str, Any] = {}
    for cot, nhan, toi_da in (
        ("name", "Tên mẫu", 120), ("purpose", "Ghi chú", 500),
        ("system_prompt", "Lời dặn", 8000), ("user_template", "Khung đề bài", 8000),
    ):
        if cot in data:
            moi[cot] = str(data[cot] or "").strip()
            if len(moi[cot]) > toi_da:
                raise ValueError(f"“{nhan}” dài quá {toi_da} ký tự.")
    if "is_active" in data:
        if not isinstance(data["is_active"], bool):
            raise ValueError("Bật/tắt mẫu không hợp lệ.")
        moi["is_active"] = data["is_active"]
    sau = {"name": "", "system_prompt": "", "user_template": "", **(cu or {}), **moi}
    if not sau["name"]:
        raise ValueError("Cần đặt tên mẫu.")
    if not sau["system_prompt"] and not sau["user_template"]:
        raise ValueError("Cần nhập Lời dặn hoặc Khung đề bài.")
    return moi


def ds_mau(req: YeuCau) -> PhanHoi:
    return PhanHoi({"templates": req.runtime.store.list_prompt_templates()})


def them_mau(req: YeuCau) -> PhanHoi:
    return PhanHoi({"template": req.runtime.store.create_prompt_template(**_doc_mau(req.json()))}, HTTPStatus.CREATED)


def sua_mau(req: YeuCau) -> PhanHoi:
    cu = req.runtime.store.get_prompt_template(req.id)
    if cu is None:
        raise khong_tim_thay("mẫu lời nhắc")
    return PhanHoi({"template": req.runtime.store.update_prompt_template(req.id, _doc_mau(req.json(), cu))})


DUONG: list[Duong] = [
    ("GET", r"/api/drafts", danh_sach),
    ("POST", r"/api/drafts", them),
    ("PATCH", r"/api/drafts/(\d+)", sua),
    ("DELETE", r"/api/drafts/(\d+)", xoa),
    ("POST", r"/api/drafts/(\d+)/viet-lai", viet_lai),
    ("POST", r"/api/drafts/(\d+)/duyet", duyet),
    ("GET", r"/api/templates", ds_mau),
    ("POST", r"/api/templates", them_mau),
    ("PATCH", r"/api/templates/(\d+)", sua_mau),
]
