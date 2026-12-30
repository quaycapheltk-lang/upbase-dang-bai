"""AI viết bài bằng Codex, qua lệnh `codex` đã đăng nhập sẵn trên máy."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from harness.ai_viet.khung import LoiAiViet, NguoiViet
from harness.ai_viet.so_token import dem_luot, khai_token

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


def su_kien(chu: str) -> list[dict]:
    """Các dòng JSON mà `codex exec --json` in ra."""
    ra = []
    for dong in chu.splitlines():
        try:
            d = json.loads(dong)
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict):
            ra.append(d)
    return ra


def khai_token_codex(cac_su_kien: list[dict], model: str = "") -> None:
    dung = next((d.get("usage") for d in reversed(cac_su_kien) if d.get("type") == "turn.completed"), None)
    if isinstance(dung, dict):
        khai_token(vao=dung.get("input_tokens"), ra=dung.get("output_tokens"), model=model)


def loi_codex(cac_su_kien: list[dict]) -> str:
    return " ".join(
        str(d.get("message") or (d.get("error") or {}).get("message") or "")
        for d in cac_su_kien if d.get("type") in ("error", "turn.failed")
    ).strip()


class AiCodex(NguoiViet):
    ten = "Codex (tài khoản trên máy)"

    @dem_luot("codex")
    def hoi(self, loi_nhac: str) -> str:
        lenh = tim_codex()
        timeout = int(os.environ.get("AI_WRITER_TIMEOUT", "").strip() or 180)
        model = os.environ.get("CODEX_MODEL", "").strip()
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            ra = Path(tmp) / "tra-loi.txt"
            try:
                res = subprocess.run(
                    [lenh, *THAM_SO, "--json", *(("--model", model) if model else ()), "-o", str(ra), "-"],
                    input=loi_nhac, cwd=tmp, env=moi_truong(), capture_output=True,
                    encoding="utf-8", errors="replace", timeout=timeout, check=False,
                )
            except subprocess.TimeoutExpired:
                raise LoiAiViet(f"Codex không trả lời sau {timeout} giây.") from None
            tra_loi = ra.read_text(encoding="utf-8", errors="replace") if ra.is_file() else ""
        sk = su_kien(res.stdout)
        khai_token_codex(sk, model)
        if res.returncode != 0 or not tra_loi.strip():
            chi_tiet = (loi_codex(sk) or res.stderr or res.stdout).strip()[-300:]
            raise LoiAiViet(f"Codex báo lỗi (mã {res.returncode}). Thử chạy lại: codex login. Chi tiết: {chi_tiet}")
        return tra_loi
