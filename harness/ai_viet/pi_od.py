"""AI viết bài qua lệnh `pi-od` có sẵn trên máy."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile

from harness.ai_viet.khung import LoiAiViet, NguoiViet

# Tắt mọi công cụ: AI chỉ được trả lời chữ, không đọc file hay chạy lệnh trên máy.
THAM_SO = (
    "--no-tools", "--no-mcp", "--no-extensions", "--no-skills",
    "--no-prompt-templates", "--no-context-files", "--no-session",
)
BIEN_BI_MAT = ("META_", "NOTION_", "OLLAMA_API_KEY")


class AiPiOd(NguoiViet):
    ten = "pi-od trên máy"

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
        if res.returncode != 0:
            chi_tiet = (res.stderr.strip() or res.stdout.strip())[-300:]
            raise LoiAiViet(f"pi-od báo lỗi (mã {res.returncode}): {chi_tiet}")
        return res.stdout
