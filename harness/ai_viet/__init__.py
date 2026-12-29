"""AI viết bài. Mỗi nhà cung cấp là một file; đăng ký thêm vào `NHA_CUNG_CAP`."""

from __future__ import annotations

import os

from harness.ai_viet.claude import AiClaude
from harness.ai_viet.codex import AiCodex
from harness.ai_viet.gia_lap import AiGiaLap
from harness.ai_viet.khung import BaiViet, LoiAiViet, NguoiViet
from harness.ai_viet.ollama import AiOllama
from harness.ai_viet.pi_od import AiPiOd

NHA_CUNG_CAP: dict[str, type[NguoiViet]] = {
    "claude": AiClaude,
    "codex": AiCodex,
    "pi_od": AiPiOd,
    "ollama": AiOllama,
    "gia_lap": AiGiaLap,
}


def tao_nguoi_viet(provider: str = "mac_dinh") -> tuple[str, NguoiViet]:
    if provider in ("", "mac_dinh"):
        provider = os.environ.get("AI_WRITER_PROVIDER", "").strip() or "pi_od"
    if provider not in NHA_CUNG_CAP:
        raise LoiAiViet(f"Chưa hỗ trợ AI “{provider}”. Hiện có: {', '.join(NHA_CUNG_CAP)}.")
    return provider, NHA_CUNG_CAP[provider]()


__all__ = ["NHA_CUNG_CAP", "BaiViet", "LoiAiViet", "NguoiViet", "tao_nguoi_viet"]
