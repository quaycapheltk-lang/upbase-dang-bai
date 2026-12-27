"""Cổng đăng bài lên Facebook Fanpage qua Meta Graph API chính thức.

Mặc định chạy ở chế độ DRY_RUN=True (chạy thử cục bộ, không gọi mạng,
không chạm Fanpage thật).
"""

from __future__ import annotations

import json
import mimetypes
import os
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


LINK_CHAY_THU = "https://facebook.com/dry-run/"  # đầu link giả, để phân biệt với bài đã đăng thật

# Video: chỉ nhận loại phổ biến, gửi trong một lần gọi. Tài liệu Meta không ghi rõ mức tối đa
# cho cách gửi này, nên 100 MB là giới hạn riêng của ứng dụng (cả file nằm trong bộ nhớ khi gửi).
# https://developers.facebook.com/docs/graph-api/reference/page/videos/
# https://developers.facebook.com/docs/video-api/guides/publishing/
VIDEO_EXTS = {".mp4", ".mov"}
VIDEO_CHUA_HO_TRO = {".avi", ".mkv", ".webm", ".m4v", ".wmv", ".flv", ".mpg", ".mpeg", ".3gp"}
MAX_VIDEO_BYTES = 100 * 1024 * 1024
CHO_ANH_CHU, CHO_VIDEO = 20, 300  # giây chờ Meta trả lời


def la_video(media_ref: str) -> bool:
    duoi = Path(urllib.parse.urlparse(media_ref or "").path).suffix.lower()
    return duoi in VIDEO_EXTS or duoi in VIDEO_CHUA_HO_TRO


def loi_video(ten: str, dung_luong: int | None = None, dau_file: bytes | None = None) -> str:
    """Trả về lý do video không dùng được, hoặc chuỗi rỗng khi hợp lệ."""
    duoi = Path(urllib.parse.urlparse(ten or "").path).suffix.lower()
    if duoi not in VIDEO_EXTS:
        return f"Chưa hỗ trợ video {duoi or 'không rõ loại'}. Hãy đổi sang MP4 hoặc MOV."
    if dung_luong is not None and dung_luong > MAX_VIDEO_BYTES:
        return f"Video vượt quá {MAX_VIDEO_BYTES // (1024 * 1024)} MB. Hãy nén nhỏ lại hoặc cắt ngắn."
    # File MP4/MOV thật có tên khối ở byte 4 đến 8. Bắt được file hỏng hoặc chỉ đổi đuôi.
    if dau_file is not None and dau_file[4:8] not in (b"ftyp", b"moov", b"mdat", b"wide", b"free", b"skip"):
        return "File không phải video MP4 hoặc MOV hợp lệ (có thể bị hỏng hoặc chỉ đổi đuôi)."
    return ""


@dataclass
class PublishResult:
    ok: bool
    post_url: str = ""
    error: str = ""
    dry_run: bool = True
    endpoint: str = ""


LOI_KHOA_HET_HAN = "Khóa Facebook đã hết hạn hoặc không còn dùng được. Bài vẫn được giữ lại: thay khóa mới rồi bấm đăng lại."


def _doc_loi_meta(ma_http: int, than: str) -> str:
    """Đổi lỗi hay gặp của Meta sang câu dễ hiểu, lỗi khác giữ nguyên để còn tra cứu."""
    try:
        ma = json.loads(than)["error"]["code"]
    except (ValueError, KeyError, TypeError):
        ma = None
    if ma == 190:
        return f"{LOI_KHOA_HET_HAN} (Meta mã 190)"
    return f"Meta API lỗi HTTP {ma_http}: {than[:300]}"


def _doc_trang(page_id: str, khoa: str, graph_version: str, cot: str) -> dict:
    req = urllib.request.Request(
        f"https://graph.facebook.com/{graph_version}/{urllib.parse.quote(page_id.strip())}?fields={cot}",
        headers={"Authorization": f"Bearer {khoa}"},
    )
    with urllib.request.urlopen(req, timeout=CHO_ANH_CHU) as resp:
        return json.loads(resp.read().decode("utf-8"))


def kiem_tra_trang(page_id: str, khoa: str, graph_version: str = "v25.0") -> tuple[str, str]:
    """Trả về (tên Trang, lỗi). Chỉ đọc."""
    if not page_id.strip() or not khoa.strip():
        return "", "Chưa có mã Trang hoặc khóa Facebook."
    try:
        return str(_doc_trang(page_id, khoa.strip(), graph_version, "name").get("name") or ""), ""
    except urllib.error.HTTPError as exc:
        with exc:
            loi = _doc_loi_meta(exc.code, exc.read().decode("utf-8", errors="replace"))
    except Exception as exc:  # noqa: BLE001
        loi = f"Không hỏi được Facebook: {exc}"
    return "", loi.replace(khoa.strip(), "[đã che]")


def lay_khoa_trang(page_id: str, khoa: str, graph_version: str = "v25.0") -> str:
    """Đổi khóa người dùng sang khóa của Trang. Không đổi được thì trả lại khóa cũ, bước đăng sẽ báo lỗi rõ."""
    if not page_id.strip() or not khoa.strip():
        return khoa
    try:
        return str(_doc_trang(page_id, khoa, graph_version, "access_token").get("access_token") or khoa)
    except Exception:  # noqa: BLE001
        return khoa


def _build_multipart(fields: dict[str, str], file_field: str, file_path: Path) -> tuple[bytes, str]:
    boundary = f"----UpbaseForm{uuid.uuid4().hex}"
    parts: list[bytes] = []

    for key, value in fields.items():
        parts.append(f"--{boundary}\r\n".encode("utf-8"))
        parts.append(f'Content-Disposition: form-data; name="{key}"\r\n\r\n'.encode("utf-8"))
        parts.append(value.encode("utf-8"))
        parts.append(b"\r\n")

    mime_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    parts.append(f"--{boundary}\r\n".encode("utf-8"))
    parts.append(
        f'Content-Disposition: form-data; name="{file_field}"; filename="{file_path.name}"\r\n'.encode("utf-8")
    )
    parts.append(f"Content-Type: {mime_type}\r\n\r\n".encode("utf-8"))
    parts.append(file_path.read_bytes())
    parts.append(b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))

    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def publish_to_facebook_page(
    post_id: int,
    content: str,
    image_ref: str = "",
    *,
    dry_run: bool = True,
    page_id: str = "",
    access_token: str = "",
    graph_version: str = "v25.0",
    uploads_dir: Optional[Path] = None,
) -> PublishResult:
    """Đăng 1 bài chữ, ảnh hoặc video lên Fanpage (hoặc giả lập khi dry_run=True)."""
    clean_content = (content or "").strip()
    clean_image = (image_ref or "").strip()

    if not clean_content:
        return PublishResult(
            ok=False,
            error="Thiếu nội dung bài đăng (caption trống).",
            dry_run=dry_run,
        )

    local_image_path: Optional[Path] = None
    is_remote_image = clean_image.startswith(("http://", "https://"))
    if clean_image and not is_remote_image:
        if uploads_dir is None:
            return PublishResult(
                ok=False,
                error=f"Không tìm thấy thư mục ảnh/video để đọc file: {clean_image}",
                dry_run=dry_run,
            )
        candidate = (uploads_dir / Path(clean_image).name).resolve()
        if not candidate.is_file() or candidate.parent != uploads_dir.resolve():
            return PublishResult(
                ok=False,
                error=f"Không tìm thấy file ảnh/video trên máy: {clean_image}",
                dry_run=dry_run,
            )
        local_image_path = candidate

    video = la_video(clean_image)
    if video:
        if local_image_path is not None:
            with local_image_path.open("rb") as f:
                loi = loi_video(clean_image, local_image_path.stat().st_size, f.read(12))
        else:
            loi = loi_video(clean_image)
        if loi:
            return PublishResult(ok=False, error=loi, dry_run=dry_run)

    target_page = page_id.strip() or "<META_PAGE_ID>"
    may_chu = "graph-video" if video else "graph"
    endpoint_suffix = "videos" if video else "photos" if clean_image else "feed"
    endpoint = f"https://{may_chu}.facebook.com/{graph_version}/{target_page}/{endpoint_suffix}"
    # Cùng là lời của bài nhưng Meta đặt tên khác nhau: video dùng description, ảnh dùng caption.
    ten_o_chu = "description" if video else "caption"

    if dry_run:
        fake_post_url = f"{LINK_CHAY_THU}page/posts/{post_id}"
        return PublishResult(
            ok=True,
            post_url=fake_post_url,
            dry_run=True,
            endpoint=endpoint,
        )

    if not page_id.strip() or not access_token.strip():
        return PublishResult(
            ok=False,
            error="Chưa cấu hình META_PAGE_ID hoặc META_PAGE_ACCESS_TOKEN trong file .env.",
            dry_run=False,
            endpoint=endpoint,
        )

    try:
        if local_image_path is not None:
            body, content_type = _build_multipart(
                {ten_o_chu: clean_content, "access_token": access_token.strip()},
                "source",
                local_image_path,
            )
            req = urllib.request.Request(
                endpoint,
                data=body,
                headers={"Content-Type": content_type},
                method="POST",
            )
        elif is_remote_image:
            encoded = urllib.parse.urlencode(
                {
                    ten_o_chu: clean_content,
                    "file_url" if video else "url": clean_image,
                    "access_token": access_token.strip(),
                }
            ).encode("utf-8")
            req = urllib.request.Request(endpoint, data=encoded, method="POST")
        else:
            encoded = urllib.parse.urlencode(
                {
                    "message": clean_content,
                    "access_token": access_token.strip(),
                }
            ).encode("utf-8")
            req = urllib.request.Request(endpoint, data=encoded, method="POST")

        with urllib.request.urlopen(req, timeout=CHO_VIDEO if video else CHO_ANH_CHU) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            fb_post_id = payload.get("post_id") or payload.get("id") or ""
            if video and not payload.get("post_id"):
                fb_post_id = f"{page_id.strip()}/videos/{fb_post_id}" if fb_post_id else ""
            post_url = f"https://www.facebook.com/{fb_post_id}" if fb_post_id else ""
            return PublishResult(ok=True, post_url=post_url, dry_run=False, endpoint=endpoint)
    except urllib.error.HTTPError as exc:
        with exc:
            detail = exc.read().decode("utf-8", errors="replace")
        loi = _doc_loi_meta(exc.code, detail)
    except TimeoutError:
        loi = "Meta không trả lời kịp. Chưa rõ bài đã lên hay chưa: hãy xem Fanpage trước khi duyệt lại."
    except Exception as exc:  # noqa: BLE001
        loi = f"Lỗi kết nối Meta API: {exc}. Hãy xem Fanpage trước khi duyệt lại."
    # Meta đôi khi nhắc lại token trong câu báo lỗi: che đi trước khi lưu và hiện ra.
    return PublishResult(
        ok=False, error=loi.replace(access_token.strip(), "[đã che]"), dry_run=False, endpoint=endpoint
    )
