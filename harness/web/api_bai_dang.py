"""API bài đăng: danh sách, thêm, sửa, xoá, quét, xuất CSV."""

from __future__ import annotations

from email.message import Message
from email.parser import BytesParser
from email.policy import default as email_default_policy
from http import HTTPStatus

from harness.web.khung import Duong, PhanHoi, YeuCau, khong_tim_thay

# Các cột người dùng được sửa. Khoá chống đăng trùng không nằm trong danh sách này.
COT_DUOC_SUA = {
    "scheduled_at", "content", "image_ref", "status", "post_url", "error_note",
    "title", "channel", "draft_id", "approved_by",
}


def _parse_multipart(content_type: str, body: bytes) -> tuple[dict[str, str], tuple[str, bytes] | None]:
    """Tách form có kèm file. Cắt thẳng trên bytes để video không bị nhân bản nhiều lần trong bộ nhớ."""
    boundary = Message()
    boundary["Content-Type"] = content_type
    ranh = (boundary.get_param("boundary") or "").encode("utf-8")
    if not ranh:
        raise ValueError("Form gửi lên bị thiếu thông tin, hãy tải lại trang rồi thử lại.")
    fields: dict[str, str] = {}
    uploaded: tuple[str, bytes] | None = None
    for part in (b"\r\n" + body).split(b"\r\n--" + ranh)[1:]:
        dau, co, payload = part.partition(b"\r\n\r\n")
        if not co:
            continue  # dòng kết thúc "--"
        header = BytesParser(policy=email_default_policy).parsebytes(dau.lstrip(b"\r\n") + b"\r\n\r\n")
        name = header.get_param("name", header="content-disposition")
        filename = header.get_filename()
        if not name:
            continue
        if filename:
            if payload:
                uploaded = (filename, payload)
        elif filename is None:
            fields[name] = payload.decode("utf-8", errors="replace")
    return fields, uploaded


def cau_hinh(req: YeuCau) -> PhanHoi:
    rt = req.runtime
    return PhanHoi(
        {
            "dry_run": rt.dry_run,
            "auto_scan_seconds": rt.auto_scan_seconds,
            "meta_configured": bool(rt.page_id and rt.access_token),
            "graph_version": rt.graph_version,
        }
    )


def danh_sach(req: YeuCau) -> PhanHoi:
    return PhanHoi({"posts": req.runtime.store.list_posts()})


def them(req: YeuCau) -> PhanHoi:
    if "multipart/form-data" in req.content_type:
        data, uploaded = _parse_multipart(req.content_type, req.body)
        if uploaded is not None:
            data["image_ref"] = req.runtime.save_uploaded_image(*uploaded)
    else:
        data = req.json()
    post = req.runtime.store.create_post(
        scheduled_at=data.get("scheduled_at", ""),
        content=data.get("content", ""),
        image_ref=data.get("image_ref", ""),
        status=data.get("status") or "Nháp",
    )
    return PhanHoi({"post": post}, HTTPStatus.CREATED)


def sua(req: YeuCau) -> PhanHoi:
    updates = {k: v for k, v in req.json().items() if k in COT_DUOC_SUA}
    post = req.runtime.store.update_post(req.id, updates)
    if post is None:
        raise khong_tim_thay("bài viết")
    return PhanHoi({"post": post})


def xoa(req: YeuCau) -> PhanHoi:
    if not req.runtime.store.delete_post(req.id):
        raise khong_tim_thay("bài viết")
    return PhanHoi({"deleted": True, "id": req.id})


def quet(req: YeuCau) -> PhanHoi:
    return PhanHoi(req.runtime.run_due_posts())


def xuat_csv(req: YeuCau) -> PhanHoi:
    return PhanHoi(
        raw=req.runtime.store.export_csv().encode("utf-8-sig"),
        content_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="upbase-bang-noi-dung.csv"'},
    )


DUONG: list[Duong] = [
    ("GET", r"/api/config", cau_hinh),
    ("GET", r"/api/posts", danh_sach),
    ("POST", r"/api/posts", them),
    ("PATCH", r"/api/posts/(\d+)", sua),
    ("DELETE", r"/api/posts/(\d+)", xoa),
    ("POST", r"/api/run-due", quet),
    ("GET", r"/api/export\.csv", xuat_csv),
]
