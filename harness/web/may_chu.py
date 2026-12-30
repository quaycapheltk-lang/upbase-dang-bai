"""Máy chủ HTTP: tìm đường dẫn, trả file tĩnh, đổi lỗi thành câu dễ hiểu."""

from __future__ import annotations

import mimetypes
import os
import re
import urllib.parse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from harness.config import BASE_DIR
from harness.runtime import AppRuntime
from harness.ai_viet import LoiAiViet
from harness.web import api_bai_dang, api_ke_hoach, api_theo_doi, api_viet
from harness.web.khung import LoiApi, PhanHoi, YeuCau, khong_tim_thay
from meta_client import MAX_VIDEO_BYTES

# Một số máy Windows khai sai loại của file .js, khiến trình duyệt không chịu chạy giao diện.
for _duoi, _loai in ((".js", "text/javascript"), (".css", "text/css"), (".svg", "image/svg+xml")):
    mimetypes.add_type(_loai, _duoi)

STATIC_DIR = BASE_DIR / "static"
MAX_BODY = 12 * 1024 * 1024
MAX_BODY_UPLOAD = MAX_VIDEO_BYTES + 1024 * 1024  # chỉ dành cho form có kèm file
KHUC_VIDEO = 4 * 1024 * 1024
TRANG = {
    "/": "lich.html",
    "/ke-hoach": "ke-hoach.html",
    "/viet": "viet.html",
    "/bai-dang": "index.html",
    "/kho-anh": "kho-anh.html",
    "/so-lieu": "so-lieu.html",
    "/nhat-ky-agent": "nhat-ky-agent.html",
}
DUONG = [*api_bai_dang.DUONG, *api_viet.DUONG, *api_theo_doi.DUONG, *api_ke_hoach.DUONG]


def _doc_file(root: Path, relative: str, khoang: str = "") -> PhanHoi:
    root = root.resolve()
    target = (root / urllib.parse.unquote(relative)).resolve()
    if not target.is_file() or not target.is_relative_to(root):
        raise khong_tim_thay("file")
    mime = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
    if mime.startswith("text/"):
        mime += "; charset=utf-8"
    # Trình duyệt xin từng khúc video để tua, khỏi đọc cả trăm MB mỗi lần xem.
    if khoang and mime.startswith("video/"):
        co = target.stat().st_size
        k = re.fullmatch(r"bytes=(\d*)-(\d*)", khoang.strip())
        if k and (k[1] or k[2]):
            dau = int(k[1]) if k[1] else max(0, co - int(k[2]))
            cuoi = min(int(k[2]), co - 1) if k[1] and k[2] else co - 1
            if dau > cuoi:
                return PhanHoi(raw=b"", status=HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE, content_type=mime, headers={"Content-Range": f"bytes */{co}"})
            cuoi = min(cuoi, dau + KHUC_VIDEO - 1)
            with target.open("rb") as f:
                f.seek(dau)
                return PhanHoi(raw=f.read(cuoi - dau + 1), status=HTTPStatus.PARTIAL_CONTENT, content_type=mime, headers={"Content-Range": f"bytes {dau}-{cuoi}/{co}", "Accept-Ranges": "bytes"})
    return PhanHoi(raw=target.read_bytes(), content_type=mime)


def make_handler(runtime: AppRuntime) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            if os.environ.get("APP_QUIET_LOG") != "1":
                super().log_message(format, *args)

        def _xu_ly(self) -> PhanHoi:
            path = urllib.parse.urlparse(self.path).path
            if self.command == "GET":
                if path in TRANG:
                    return _doc_file(STATIC_DIR, TRANG[path])
                if path.startswith("/static/"):
                    return _doc_file(STATIC_DIR, path.removeprefix("/static/"))
                if path.startswith("/uploads/"):
                    return _doc_file(runtime.uploads_dir, path.removeprefix("/uploads/"), self.headers.get("Range", ""))
            else:
                # Chặn trang web lạ trong trình duyệt ra lệnh cho ứng dụng trên máy.
                origin = self.headers.get("Origin")
                if origin and urllib.parse.urlparse(origin).netloc != self.headers.get("Host"):
                    raise LoiApi("Yêu cầu đến từ trang web khác nên bị chặn.", HTTPStatus.FORBIDDEN)

            for method, pattern, func in DUONG:
                match = re.fullmatch(pattern, path)
                if match and method == self.command:
                    length = int(self.headers.get("Content-Length") or 0)
                    co_file = self.headers.get("Content-Type", "").startswith("multipart/form-data")
                    toi_da = MAX_BODY_UPLOAD if co_file else MAX_BODY
                    if length > toi_da:
                        self.close_connection = True
                        raise ValueError(f"Dữ liệu gửi lên quá lớn (tối đa {toi_da // (1024 * 1024)} MB).")
                    body = self.rfile.read(length) if length > 0 else b""
                    return func(YeuCau(runtime, match.groups(), self.headers.get("Content-Type", ""), body))
            raise khong_tim_thay("đường dẫn")

        def _tra_loi(self) -> None:
            try:
                res = self._xu_ly()
            except LoiApi as exc:
                res = PhanHoi({"error": str(exc)}, exc.status)
            except LoiAiViet as exc:
                res = PhanHoi({"error": str(exc)}, HTTPStatus.BAD_GATEWAY)
            except ValueError as exc:
                res = PhanHoi({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
            except Exception as exc:  # noqa: BLE001
                self.log_error("Lỗi không mong đợi: %r", exc)
                res = PhanHoi({"error": f"Lỗi máy chủ: {exc}"}, HTTPStatus.INTERNAL_SERVER_ERROR)
            raw = res.to_bytes()
            self.send_response(res.status)
            self.send_header("Content-Type", res.content_type)
            self.send_header("Content-Length", str(len(raw)))
            path = urllib.parse.urlparse(self.path).path
            # Tệp trong uploads có tên riêng cho từng lần lưu nên giữ lại được, mở album khỏi tải lại từ đầu.
            giu = path.startswith("/static/font/") or (path.startswith("/uploads/") and res.status < 400)
            cache = "private, max-age=86400" if giu else "no-store"
            self.send_header("Cache-Control", cache)
            self.send_header("X-Content-Type-Options", "nosniff")
            for name, value in res.headers.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(raw)

        do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = _tra_loi  # noqa: N815

    return Handler


class MayChu(ThreadingHTTPServer):
    # Trên Windows, dùng lại địa chỉ nghĩa là hai bản ứng dụng chiếm chung một cổng mà không báo lỗi.
    allow_reuse_address = os.name != "nt"


def create_server(host: str, port: int, runtime: AppRuntime) -> ThreadingHTTPServer:
    return MayChu((host, port), make_handler(runtime))
