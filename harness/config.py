"""Hằng số, đọc .env và chuẩn hoá giờ đăng."""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
VALID_STATUSES = ("Nháp", "Đã duyệt", "Đã đăng", "Lỗi")
VALID_DRAFT_STATUSES = ("Ý tưởng", "AI đang viết", "Chờ duyệt", "Sẵn sàng")
ALLOWED_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}


def load_dotenv(env_path: Path) -> None:
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


def normalize_schedule(value: str) -> str:
    raw = (value or "").strip().replace("T", " ")
    if not raw:
        return datetime.now().strftime("%Y-%m-%d %H:%M")
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(raw, fmt).strftime("%Y-%m-%d %H:%M")
        except ValueError:
            continue
    raise ValueError("Định dạng giờ đăng phải là YYYY-MM-DD HH:MM (ví dụ: 2026-12-18 09:00).")


def now_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name, "").strip().lower()
    return default if not raw else raw in {"1", "true", "yes", "on"}
