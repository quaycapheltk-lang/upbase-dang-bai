"""Gắn các module lại với nhau và giữ trạng thái khi ứng dụng chạy."""

from __future__ import annotations

import os
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from harness.config import ALLOWED_IMAGE_EXTS, BASE_DIR, now_text
from harness.dang_bai.dich_vu import CauHinhMeta, DichVuDangBai
from harness.store import PostStore


def _env(value: str | None, name: str, default: str = "") -> str:
    return (value if value is not None else os.environ.get(name, default)).strip()


class AppRuntime:
    def __init__(
        self,
        *,
        data_dir: Path | None = None,
        uploads_dir: Path | None = None,
        dry_run: bool | None = None,
        page_id: str | None = None,
        access_token: str | None = None,
        graph_version: str | None = None,
        auto_scan_seconds: int | None = None,
        seed_sample: bool = True,
    ) -> None:
        self.data_dir = data_dir or (BASE_DIR / "data")
        self.uploads_dir = uploads_dir or (BASE_DIR / "uploads")
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        sample_csv = (BASE_DIR / "sample_posts.csv") if seed_sample else None
        self.store = PostStore(self.data_dir / "posts.db", sample_csv=sample_csv)

        # Chỉ đúng chữ "false" mới tắt chạy thử; gõ sai thì vẫn an toàn.
        self.dry_run = _env(None, "DRY_RUN", "true").lower() != "false" if dry_run is None else dry_run
        self.page_id = _env(page_id, "META_PAGE_ID")
        self.access_token = _env(access_token, "META_PAGE_ACCESS_TOKEN")
        self.graph_version = _env(graph_version, "META_GRAPH_VERSION", "v25.0")
        self.auto_scan_seconds = (
            auto_scan_seconds
            if auto_scan_seconds is not None
            else max(0, int(os.environ.get("AUTO_SCAN_SECONDS", "60")))
        )
        self.dang_bai = DichVuDangBai(
            self.store,
            CauHinhMeta(self.page_id, self.access_token, self.graph_version, self.uploads_dir),
        )

    def save_uploaded_image(self, filename: str, raw_bytes: bytes) -> str:
        ext = Path(filename or "").suffix.lower()
        if ext not in ALLOWED_IMAGE_EXTS:
            raise ValueError("Chỉ hỗ trợ ảnh định dạng: PNG, JPG, JPEG, WEBP, GIF.")
        if len(raw_bytes) > 10 * 1024 * 1024:
            raise ValueError("Ảnh vượt quá giới hạn 10 MB.")
        safe_stem = re.sub(r"[^a-zA-Z0-9_-]+", "-", Path(filename).stem).strip("-")[:32] or "anh"
        stored_name = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}_{safe_stem}{ext}"
        (self.uploads_dir / stored_name).write_bytes(raw_bytes)
        return stored_name

    def run_due_posts(self) -> dict[str, Any]:
        """Nút "Quét & Đăng bài đến giờ": đăng mọi bài đủ điều kiện, không qua quy trình."""
        due = self.store.find_due_posts()
        processed = []
        for post in due:
            ket_qua = self.dang_bai.dang_mot_bai(post["id"], dry_run=self.dry_run)
            updated = self.dang_bai.ghi_ket_qua(ket_qua)
            processed.append({**ket_qua, "status": updated["status"] if updated else "Lỗi"})
        return {
            "checked_at": now_text(),
            "dry_run": self.dry_run,
            "due_count": len(due),
            "processed": processed,
        }
