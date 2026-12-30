"""AI viết bài qua Ollama: chương trình miễn phí, chạy model ngay trên máy.

Tài liệu: https://docs.ollama.com/api/chat
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

from harness.ai_viet.khung import LoiAiViet, NguoiViet
from harness.ai_viet.so_token import dem_luot, khai_token

TREN_MAY = {"localhost", "127.0.0.1", "::1"}


class _KhongChuyenHuong(urllib.request.HTTPRedirectHandler):
    """Không đi theo chuyển hướng, để khoá không bị gửi sang máy chủ khác."""

    def redirect_request(self, *args, **kwargs):  # noqa: ANN002, ANN003, ANN201
        return None


def _mo(req: urllib.request.Request, timeout: int):  # noqa: ANN202
    return urllib.request.build_opener(_KhongChuyenHuong).open(req, timeout=timeout)


class AiOllama(NguoiViet):
    ten = "Ollama (miễn phí, chạy trên máy)"

    @dem_luot("ollama")
    def hoi(self, loi_nhac: str) -> str:
        dia_chi = (os.environ.get("OLLAMA_URL", "").strip() or "http://127.0.0.1:11434").rstrip("/")
        model = os.environ.get("OLLAMA_MODEL", "").strip()
        khoa = os.environ.get("OLLAMA_API_KEY", "").strip()
        timeout = int(os.environ.get("AI_WRITER_TIMEOUT", "").strip() or 180)
        if not model:
            raise LoiAiViet("Chưa chọn model cho Ollama. Điền OLLAMA_MODEL trong file .env rồi mở lại ứng dụng.")

        noi = urllib.parse.urlparse(dia_chi)
        if noi.scheme not in ("http", "https") or not noi.hostname:
            raise LoiAiViet("OLLAMA_URL không hợp lệ. Ví dụ đúng: http://127.0.0.1:11434")
        headers = {"Content-Type": "application/json"}
        if noi.hostname not in TREN_MAY:
            # Ra khỏi máy này thì phải có khoá và đường truyền mã hoá.
            if not khoa:
                raise LoiAiViet("Thiếu khoá OLLAMA_API_KEY để dùng máy chủ Ollama ở xa. Điền khoá trong file .env.")
            if noi.scheme != "https":
                raise LoiAiViet("Máy chủ Ollama ở xa phải dùng địa chỉ https để không lộ khoá.")
            headers["Authorization"] = f"Bearer {khoa}"

        body = {"model": model, "messages": [{"role": "user", "content": loi_nhac}], "stream": False, "format": "json"}
        req = urllib.request.Request(
            f"{dia_chi}/api/chat", data=json.dumps(body).encode("utf-8"), headers=headers, method="POST"
        )
        try:
            with _mo(req, timeout) as resp:
                raw = resp.read()
        except urllib.error.HTTPError as exc:
            with exc:
                chi_tiet = exc.read().decode("utf-8", "replace")
            raise LoiAiViet(self._loi_http(exc.code, model, chi_tiet, khoa)) from None
        except OSError as exc:
            ly_do = getattr(exc, "reason", exc)
            if isinstance(ly_do, TimeoutError):
                raise LoiAiViet(f"AI không trả lời sau {timeout} giây.") from None
            raise LoiAiViet("Không kết nối được Ollama. Kiểm tra Ollama đã mở chưa và OLLAMA_URL có đúng không.") from None
        try:
            data = json.loads(raw)
            chu = data["message"]["content"]
        except (ValueError, KeyError, TypeError):
            raise LoiAiViet("Ollama trả lời sai mẫu, không đọc được nội dung.") from None
        khai_token(vao=data.get("prompt_eval_count"), ra=data.get("eval_count"), model=model)
        return str(chu)

    @staticmethod
    def _loi_http(ma: int, model: str, chi_tiet: str, khoa: str) -> str:
        if ma in (401, 403):
            return "Ollama từ chối khoá. Kiểm tra lại OLLAMA_API_KEY."
        if ma == 404:
            return f"Ollama chưa có model “{model}”. Tải về bằng lệnh: ollama pull {model}"
        if ma == 429:
            return "Ollama báo đã hết lượt dùng, hãy thử lại sau."
        chi_tiet = chi_tiet.replace(khoa, "[đã che]") if khoa else chi_tiet
        return f"Ollama báo lỗi HTTP {ma}: {chi_tiet[:200]}"
