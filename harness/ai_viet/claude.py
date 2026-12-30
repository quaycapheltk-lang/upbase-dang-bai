"""AI viết bài bằng Claude, qua lệnh `claude` (Claude Code) đã đăng nhập sẵn trên máy."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from harness.ai_viet.khung import LoiAiViet, NguoiViet
from harness.ai_viet.so_token import cong, dem_luot, khai_token

# Không công cụ, không cài đặt riêng, không lưu phiên: Claude chỉ được trả lời chữ.
THAM_SO = (
    "-p", "--output-format", "json", "--tools", "", "--setting-sources", "", "--strict-mcp-config",
    "--disable-slash-commands", "--no-session-persistence",
    "--system-prompt", "Bạn là người viết nội dung Facebook tiếng Việt. Chỉ trả về đúng định dạng được yêu cầu.",
)
BIEN_BI_MAT = ("META_", "NOTION_", "OLLAMA_API_KEY")
# Các biến này có thể đẩy yêu cầu sang máy chủ hoặc phiên khác, nên bỏ để luôn gọi thẳng Claude.
BIEN_CHUYEN_HUONG = ("ANTHROPIC_BASE_URL", "ANTHROPIC_AUTH_TOKEN", "CLAUDECODE", "CLAUDE_CODE_", "CLAUDE_AGENT_")


def _moi_truong() -> dict[str, str]:
    return {
        k: v for k, v in os.environ.items()
        if k == "CLAUDE_CODE_OAUTH_TOKEN" or not k.startswith(BIEN_BI_MAT + BIEN_CHUYEN_HUONG)
    }


class AiClaude(NguoiViet):
    ten = "Claude (tài khoản trên máy)"

    @dem_luot("claude")
    def hoi(self, loi_nhac: str) -> str:
        lenh = shutil.which(str(Path(os.environ.get("CLAUDE_BIN", "").strip() or "claude").expanduser()))
        if lenh is None:
            raise LoiAiViet("Máy này chưa có Claude Code. Cài và đăng nhập Claude Code, hoặc chọn AI khác.")
        timeout = int(os.environ.get("AI_WRITER_TIMEOUT", "").strip() or 180)
        model = os.environ.get("CLAUDE_MODEL", "").strip() or "sonnet"
        with tempfile.TemporaryDirectory() as tmp:
            try:
                res = subprocess.run(
                    [lenh, *THAM_SO, "--model", model],
                    input=loi_nhac, cwd=tmp, env=_moi_truong(), capture_output=True,
                    encoding="utf-8", errors="replace", timeout=timeout, check=False,
                )
            except subprocess.TimeoutExpired:
                raise LoiAiViet(f"Claude không trả lời sau {timeout} giây.") from None
        try:
            data = json.loads(res.stdout)
        except json.JSONDecodeError:
            data = None
        if not isinstance(data, dict):
            raise LoiAiViet(f"Claude báo lỗi (mã {res.returncode}): {(res.stderr or res.stdout).strip()[-300:]}")
        dung = data.get("usage") if isinstance(data.get("usage"), dict) else {}
        khai_token(
            vao=cong(dung.get("input_tokens"), dung.get("cache_read_input_tokens"), dung.get("cache_creation_input_tokens")),
            ra=dung.get("output_tokens"), model=model,
        )
        tra_loi = str(data.get("result") or "")
        if data.get("is_error") or res.returncode != 0:
            raise LoiAiViet(f"Claude báo lỗi: {tra_loi[:300] or data.get('subtype') or res.returncode}")
        return tra_loi
