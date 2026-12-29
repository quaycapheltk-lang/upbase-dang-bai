"""AI viết bài bằng Codex, qua lệnh `codex` đã đăng nhập sẵn trên máy."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from harness.ai_viet.khung import LoiAiViet, NguoiViet

# Chỉ cần câu trả lời: không chạy lệnh, không tra web, không lưu phiên, không lấy cài đặt riêng của máy.
THAM_SO = (
    "exec", "--skip-git-repo-check", "--ephemeral", "--ignore-user-config", "--ignore-rules",
    "--sandbox", "read-only", "--disable", "shell_tool", "--web-search", "disabled", "--color", "never",
)
BIEN_BI_MAT = ("META_", "NOTION_", "OLLAMA_API_KEY")


def tim_codex() -> str:
    """Lệnh codex theo CODEX_BIN, theo PATH, rồi tới bản đi kèm OpenBot trên máy này."""
    lenh = shutil.which(os.environ.get("CODEX_BIN", "").strip() or "codex")
    if lenh is None:
        kem = Path.home().glob(".config/OpenBot/provider-runtimes/codex/*/*/bin/codex")
        lenh = max((str(p) for p in kem), key=lambda p: [int(x) for x in re.findall(r"\d+", p)], default=None)
    if lenh is None:
        raise LoiAiViet("Máy này chưa có Codex. Cài bằng lệnh: npm install -g @openai/codex, rồi chạy: codex login")
    return lenh


def moi_truong() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if not k.startswith(BIEN_BI_MAT)}


class AiCodex(NguoiViet):
    ten = "Codex (tài khoản trên máy)"

    def hoi(self, loi_nhac: str) -> str:
        lenh = tim_codex()
        timeout = int(os.environ.get("AI_WRITER_TIMEOUT", "").strip() or 180)
        model = os.environ.get("CODEX_MODEL", "").strip()
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            ra = Path(tmp) / "tra-loi.txt"
            try:
                res = subprocess.run(
                    [lenh, *THAM_SO, *(("--model", model) if model else ()), "-o", str(ra), "-"],
                    input=loi_nhac, cwd=tmp, env=moi_truong(), capture_output=True,
                    encoding="utf-8", errors="replace", timeout=timeout, check=False,
                )
            except subprocess.TimeoutExpired:
                raise LoiAiViet(f"Codex không trả lời sau {timeout} giây.") from None
            tra_loi = ra.read_text(encoding="utf-8", errors="replace") if ra.is_file() else ""
        if res.returncode != 0 or not tra_loi.strip():
            chi_tiet = (res.stderr or res.stdout).strip()[-300:]
            raise LoiAiViet(f"Codex báo lỗi (mã {res.returncode}). Thử chạy lại: codex login. Chi tiết: {chi_tiet}")
        return tra_loi
