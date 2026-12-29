"""Vẽ ảnh bài đăng bằng Codex, qua lệnh `codex` đã đăng nhập trên máy."""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from harness.ai_viet.codex import THAM_SO, moi_truong, tim_codex
from harness.ai_viet.khung import LoiAiViet

HAN_VE = 420


class HetLuot(LoiAiViet):
    """Tài khoản tạm hết lượt: chờ rồi thử lại, không tính là lần lỗi."""


def goi_codex(loi_nhac: str, anh: list[Path], timeout: int = HAN_VE) -> tuple[str, str]:
    """Gửi lời nhắc kèm ảnh. Trả (mã phiên, câu trả lời)."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        ra = Path(tmp) / "tra-loi.txt"
        lenh = [tim_codex(), *THAM_SO, "--json", *(x for a in anh for x in ("-i", str(a.resolve()))), "-o", str(ra), "-"]
        try:
            res = subprocess.run(
                lenh, input=loi_nhac, cwd=tmp, env=moi_truong(), capture_output=True,
                encoding="utf-8", errors="replace", timeout=timeout, check=False,
            )
        except subprocess.TimeoutExpired:
            raise LoiAiViet(f"Codex không vẽ xong sau {timeout} giây.") from None
        tra_loi = ra.read_text(encoding="utf-8", errors="replace") if ra.is_file() else ""
    if res.returncode != 0:
        loi = " ".join(
            str(d.get("message") or (d.get("error") or {}).get("message") or "")
            for d in _su_kien(res.stdout) if d.get("type") in ("error", "turn.failed")
        ) or res.stderr[-300:]
        if re.search(r"usage limit|rate limit|quota|429", loi, re.I):
            raise HetLuot("Codex tạm hết lượt dùng")
        raise LoiAiViet(f"Codex báo lỗi: {loi.strip()[:300]}")
    phien = next((str(d.get("thread_id")) for d in _su_kien(res.stdout) if d.get("type") == "thread.started"), "")
    return phien, tra_loi


def _su_kien(chu: str) -> list[dict]:
    ra = []
    for dong in chu.splitlines():
        try:
            d = json.loads(dong)
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict):
            ra.append(d)
    return ra


class ThoCodex:
    def ve(self, loi_nhac: str, anh_goc: list[Path]) -> bytes:
        phien, tra_loi = goi_codex(loi_nhac, anh_goc)
        nha = Path(os.environ.get("CODEX_HOME", "").strip() or "~/.codex").expanduser()
        tep = sorted((nha / "generated_images" / phien).glob("*.png"), key=lambda p: p.stat().st_mtime) if re.fullmatch(r"[\w-]+", phien) else []
        if not tep:
            raise LoiAiViet(f"Codex không trả ảnh: {tra_loi.strip()[:200] or 'không rõ lý do'}")
        return tep[-1].read_bytes()

    def soat(self, loi_nhac: str, anh: list[Path]) -> str:
        return goi_codex(loi_nhac, anh, timeout=180)[1]


class ThoGiaLap:
    """Ảnh một màu, dùng cho test và xem thử. Không gọi ra ngoài."""

    def ve(self, loi_nhac: str, anh_goc: list[Path]) -> bytes:
        from harness.ke_hoach.dong_logo import ghi_png

        r, g, b = (60 + sum(loi_nhac.encode()[i::3]) % 150 for i in range(3))
        return ghi_png(320, 320, bytearray(bytes((r, g, b, 255)) * (320 * 320)))

    def soat(self, loi_nhac: str, anh: list[Path]) -> str:
        return '{"dat": true, "ly_do": ""}'


def tao_tho_ve() -> ThoCodex | ThoGiaLap:
    chon = os.environ.get("IMAGE_PROVIDER", "").strip() or ("gia_lap" if os.environ.get("AI_WRITER_PROVIDER") == "gia_lap" else "codex")
    if chon not in ("codex", "gia_lap"):
        raise LoiAiViet(f"Chưa hỗ trợ vẽ ảnh bằng “{chon}”. Hiện có: codex, gia_lap.")
    return ThoCodex() if chon == "codex" else ThoGiaLap()
