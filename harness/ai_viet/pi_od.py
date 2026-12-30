"""AI viết bài qua lệnh `pi-od` có sẵn trên máy."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile

from harness.ai_viet.khung import LoiAiViet, NguoiViet
from harness.ai_viet.so_token import cong, dem_luot, khai_token

# Tắt mọi công cụ: AI chỉ được trả lời chữ, không đọc file hay chạy lệnh trên máy.
THAM_SO = (
    "--no-tools", "--no-mcp", "--no-extensions", "--no-skills",
    "--no-prompt-templates", "--no-context-files", "--no-session", "--mode", "json",
)
BIEN_BI_MAT = ("META_", "NOTION_", "OLLAMA_API_KEY")


def _tin_cuoi(chu: str) -> dict | None:
    """Câu trả lời cuối của AI trong luồng JSON. None khi pi-od trả chữ thường."""
    cuoi = None
    for dong in chu.splitlines():
        if not dong.startswith('{"type":"message_end"'):
            continue
        try:
            tin = json.loads(dong).get("message")
        except json.JSONDecodeError:
            continue
        if isinstance(tin, dict) and tin.get("role") == "assistant":
            cuoi = tin
    return cuoi


class AiPiOd(NguoiViet):
    ten = "pi-od trên máy"

    @dem_luot("pi-od")
    def hoi(self, loi_nhac: str) -> str:
        lenh = shutil.which("pi-od")
        if lenh is None:
            raise LoiAiViet("Máy này chưa có lệnh pi-od. Đổi AI_WRITER_PROVIDER trong file .env.")
        env = {k: v for k, v in os.environ.items() if not k.startswith(BIEN_BI_MAT)}
        timeout = int(os.environ.get("AI_WRITER_TIMEOUT", "").strip() or 180)
        with tempfile.TemporaryDirectory() as tmp:
            try:
                res = subprocess.run(
                    [lenh, *THAM_SO, "--", loi_nhac],
                    cwd=tmp, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                    encoding="utf-8", errors="replace", timeout=timeout, check=False,
                )
            except subprocess.TimeoutExpired:
                raise LoiAiViet(f"AI không trả lời sau {timeout} giây.") from None
        tin = _tin_cuoi(res.stdout)
        if tin is not None:
            dung = tin.get("usage") if isinstance(tin.get("usage"), dict) else {}
            khai_token(vao=cong(dung.get("input"), dung.get("cacheRead"), dung.get("cacheWrite")), ra=dung.get("output"), model=tin.get("model") or "")
            if tin.get("stopReason") in ("error", "aborted"):
                raise LoiAiViet(f"pi-od báo lỗi: {str(tin.get('errorMessage') or 'không rõ lý do')[:300]}")
        if res.returncode != 0:
            chi_tiet = (res.stderr.strip() or res.stdout.strip())[-300:]
            raise LoiAiViet(f"pi-od báo lỗi (mã {res.returncode}): {chi_tiet}")
        if tin is None:
            return res.stdout
        khoi = tin.get("content")
        return "".join(str(k.get("text") or "") for k in khoi if isinstance(k, dict) and k.get("type") == "text") if isinstance(khoi, list) else str(khoi or "")
