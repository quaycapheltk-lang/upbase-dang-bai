"""API bài đăng: danh sách, thêm, sửa, xoá, quét, xuất CSV."""

from __future__ import annotations

from email.message import Message
from email.parser import BytesParser
from email.policy import default as email_default_policy
from http import HTTPStatus

from harness.web.khung import Duong, PhanHoi, YeuCau, khong_tim_thay

# Các cột người dùng được sửa. Link bài, ghi chú lỗi và khoá chống đăng trùng do ứng dụng tự ghi.
COT_DUOC_SUA = {"scheduled_at", "content", "image_ref", "status", "title", "approved_by"}
TRANG_THAI_TU_CHON = ("Nháp", "Đã duyệt")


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
            "meta_configured": bool(rt.page_id and rt.dang_bai.cau_hinh.khoa()),
            "graph_version": rt.graph_version,
        }
    )


def danh_sach(req: YeuCau) -> PhanHoi:
    return PhanHoi({"posts": req.runtime.store.list_posts()})


def tai_file(req: YeuCau) -> PhanHoi:
    """Nhận một ảnh hoặc video, trả về tên để gắn vào bài."""
    _, uploaded = _parse_multipart(req.content_type, req.body)
    if uploaded is None:
        raise ValueError("Chưa chọn file, hoặc file rỗng.")
    return PhanHoi({"image_ref": req.runtime.save_uploaded_image(*uploaded)}, HTTPStatus.CREATED)


def them(req: YeuCau) -> PhanHoi:
    if "multipart/form-data" in req.content_type:
        data, uploaded = _parse_multipart(req.content_type, req.body)
        if uploaded is not None:
            data["image_ref"] = req.runtime.save_uploaded_image(*uploaded)
    else:
        data = req.json()
    if (data.get("status") or "Nháp") not in TRANG_THAI_TU_CHON:
        raise ValueError("Bài mới chỉ có thể là Nháp hoặc Đã duyệt.")
    if not str(data.get("content") or "").strip():
        raise ValueError("Cần nhập nội dung bài.")
    post = req.runtime.store.create_post(
        scheduled_at=data.get("scheduled_at", ""),
        content=data.get("content", ""),
        image_ref=data.get("image_ref", ""),
        status=data.get("status") or "Nháp",
    )
    return PhanHoi({"post": post}, HTTPStatus.CREATED)


def sua(req: YeuCau) -> PhanHoi:
    hien_tai = req.runtime.store.get_post(req.id)
    if hien_tai is None:
        raise khong_tim_thay("bài viết")
    if hien_tai["status"] == "Đã đăng" or hien_tai["post_url"].strip():
        raise ValueError("Bài đã đăng thì không sửa được. Bài chạy thử thì bấm Đưa về Nháp trước.")
    updates = {k: v for k, v in req.json().items() if k in COT_DUOC_SUA}
    if updates.get("status", "Nháp") not in TRANG_THAI_TU_CHON:
        raise ValueError("Chỉ chuyển được bài sang Nháp hoặc Đã duyệt. Đã đăng và Lỗi do ứng dụng tự ghi.")
    if "content" in updates and not str(updates["content"] or "").strip():
        raise ValueError("Cần nhập nội dung bài.")
    # Người duyệt chỉ đồng ý với bản họ đã xem: đổi nội dung hoặc ảnh thì phải duyệt lại.
    if hien_tai["status"] == "Đã duyệt" and any(
        str(updates.get(k, hien_tai[k])).strip() != hien_tai[k] for k in ("content", "image_ref")
    ):
        updates |= {"status": "Nháp", "approved_by": ""}
    if updates.get("status") == "Đã duyệt" and hien_tai["status"] == "Lỗi":
        updates["error_note"] = ""  # duyệt lại thì bỏ lời báo lỗi cũ
    post = req.runtime.store.update_post(req.id, updates)
    if post is None:
        raise khong_tim_thay("bài viết")
    return PhanHoi({"post": post})


def ve_nhap(req: YeuCau) -> PhanHoi:
    post = req.runtime.store.dua_ve_nhap(req.id)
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
    ("POST", r"/api/uploads", tai_file),
    ("PATCH", r"/api/posts/(\d+)", sua),
    ("DELETE", r"/api/posts/(\d+)", xoa),
    ("POST", r"/api/posts/(\d+)/ve-nhap", ve_nhap),
    ("POST", r"/api/run-due", quet),
    ("GET", r"/api/export\.csv", xuat_csv),
]
