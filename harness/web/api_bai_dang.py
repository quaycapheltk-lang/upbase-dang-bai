"""API bài đăng: danh sách, thêm, sửa, xoá, quét, xuất CSV."""

from __future__ import annotations

from pathlib import Path
from email.message import Message
from email.parser import BytesParser
from email.policy import default as email_default_policy
from http import HTTPStatus

from harness.config import normalize_schedule, now_text
from harness.store.thu_vien import chuan_the
from harness.web.khung import Duong, PhanHoi, YeuCau, khong_tim_thay
from meta_client import la_video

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
            "meta_configured": bool(rt.page_id and rt.dang_bai.cau_hinh.khoa()),
            "graph_version": rt.graph_version,
        }
    )


def danh_sach(req: YeuCau) -> PhanHoi:
    return PhanHoi({"posts": req.runtime.store.list_posts()})


def tai_file(req: YeuCau) -> PhanHoi:
    """Nhận một ảnh hoặc video, trả về tên để gắn vào bài."""
    fields, uploaded = _parse_multipart(req.content_type, req.body)
    if uploaded is None:
        raise ValueError("Chưa chọn file, hoặc file rỗng.")
    filename, payload = uploaded
    the = chuan_the(fields.get("the", ""))  # thẻ sai thì báo trước khi lưu tệp
    ref = req.runtime.save_uploaded_image(filename, payload)
    asset = req.runtime.store.create_asset(
        Path(filename).name[:200], local_path=ref, asset_type="video" if la_video(filename) else "image", product_tag=the,
    )
    return PhanHoi({"image_ref": ref, "asset_id": asset["id"]}, HTTPStatus.CREATED)


def ds_anh(req: YeuCau) -> PhanHoi:
    return PhanHoi({"assets": list(reversed(req.runtime.store.list_assets()))})


def anh_theo_id(req: YeuCau) -> PhanHoi:
    asset = req.runtime.store.get_asset(req.id)
    if asset is None:
        raise khong_tim_thay("ảnh trong kho")
    return PhanHoi({"asset": asset})


def sua_anh(req: YeuCau) -> PhanHoi:
    """Đổi tên hoặc thẻ để tìm lại nhanh. Tệp trên đĩa và bài đã gắn không đổi."""
    data = req.json()
    asset = req.runtime.store.update_asset(
        req.id, **{cot: str(data[k] or "") for k, cot in (("ten", "name"), ("the", "product_tag")) if k in data}
    )
    if asset is None:
        raise khong_tim_thay("ảnh trong kho")
    return PhanHoi({"asset": asset})


def xoa_anh(req: YeuCau) -> PhanHoi:
    if not req.runtime.store.delete_asset(req.id):
        raise khong_tim_thay("ảnh trong kho")
    return PhanHoi({"deleted": True, "id": req.id})


def them(req: YeuCau) -> PhanHoi:
    if "multipart/form-data" in req.content_type:
        data, uploaded = _parse_multipart(req.content_type, req.body)
        if uploaded is not None:
            filename, payload = uploaded
            ref = req.runtime.save_uploaded_image(filename, payload)
            data["image_ref"] = ref
            req.runtime.store.create_asset(
                Path(filename).name[:200], local_path=ref, asset_type="video" if la_video(filename) else "image",
            )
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
        raise ValueError("Bài đã đăng thì không sửa được. Bài chạy thử thì bấm Về Nháp trước.")
    updates = {k: v for k, v in req.json().items() if k in COT_DUOC_SUA}
    if updates.get("status", "Nháp") not in TRANG_THAI_TU_CHON:
        raise ValueError("Chỉ chuyển được bài sang Nháp hoặc Đã duyệt. Đã đăng và Lỗi do ứng dụng tự ghi.")
    if "content" in updates and not str(updates["content"] or "").strip():
        raise ValueError("Cần nhập nội dung bài.")
    if hien_tai["status"] == "Đã duyệt" and hien_tai["idempotency_key"]:
        if not hien_tai["error_note"] or updates != {"status": "Nháp"}:
            raise ValueError("Bài đang giữ chỗ đăng. Nếu lượt đăng báo lỗi chưa rõ, kiểm tra Fanpage rồi bấm Về Nháp.")
    # Bài đã duyệt mà dời về giờ đã qua thì lượt quét kế tiếp đăng ngay. Muốn vậy phải bấm Duyệt lại, có hỏi trước.
    if hien_tai["status"] == "Đã duyệt" and "scheduled_at" in updates and updates.get("status") != "Nháp":
        moi = normalize_schedule(str(updates["scheduled_at"]))
        if moi != hien_tai["scheduled_at"] and moi <= now_text()[:16]:
            raise ValueError("Đã qua giờ đăng, hãy chọn giờ muộn hơn.")
    # Người duyệt chỉ đồng ý với bản họ đã xem: đổi nội dung hoặc ảnh thì phải duyệt lại.
    if hien_tai["status"] == "Đã duyệt" and any(
        str(updates.get(k, hien_tai[k])).strip() != hien_tai[k] for k in ("content", "image_ref")
    ):
        updates |= {"status": "Nháp", "approved_by": ""}
    if updates.get("status") == "Đã duyệt" and hien_tai["status"] == "Lỗi":
        updates["error_note"] = ""  # duyệt lại thì bỏ lời báo lỗi cũ
    if updates.get("status") == "Nháp" and hien_tai["idempotency_key"]:
        updates["error_note"] = ""  # đã chọn kiểm tra và đưa bài về soạn lại
    post = req.runtime.store.update_post(req.id, updates, ban_da_doc=hien_tai)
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
    ("GET", r"/api/assets", ds_anh),
    ("GET", r"/api/assets/(\d+)", anh_theo_id),
    ("PATCH", r"/api/assets/(\d+)", sua_anh),
    ("DELETE", r"/api/assets/(\d+)", xoa_anh),
    ("PATCH", r"/api/posts/(\d+)", sua),
    ("DELETE", r"/api/posts/(\d+)", xoa),
    ("POST", r"/api/posts/(\d+)/ve-nhap", ve_nhap),
    ("POST", r"/api/run-due", quet),
    ("GET", r"/api/export\.csv", xuat_csv),
]
