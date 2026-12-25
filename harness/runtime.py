"""Gắn các module lại với nhau và giữ trạng thái khi ứng dụng chạy."""

from __future__ import annotations

import os
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from harness.ai_viet import tao_nguoi_viet
from harness.ai_viet.khung import ghep_loi_nhac
from harness.config import ALLOWED_IMAGE_EXTS, BASE_DIR, now_text
from harness.dang_bai.dich_vu import CauHinhMeta, DichVuDangBai
from harness.notion.ban_nhap import DongBoBanNhap
from harness.notion.dong_bo import DongBoNotion
from harness.quy_trinh import TEN_MAC_DINH, BoChay, HenGio, graph_mac_dinh
from harness.store import PostStore
from harness.store.drafts import LOI_AI
from meta_client import la_video, loi_video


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
        self.notion = DongBoNotion.tu_moi_truong(self.store)
        self.notion_ban_nhap = DongBoBanNhap.tu_moi_truong(self.store)
        self.bo_chay = BoChay(self)
        self.hen_gio = HenGio(self, self.auto_scan_seconds)

    def khoi_dong(self) -> None:
        """Gọi sau khi đã chiếm được cổng mạng, để không đụng bản đang chạy khác."""
        self.store.recover_interrupted()
        self.dam_bao_co_quy_trinh()
        self.hen_gio.bat_dau()

    def dam_bao_co_quy_trinh(self) -> None:
        if not self.store.list_workflows():
            self.store.create_workflow(TEN_MAC_DINH, graph=graph_mac_dinh())

    def viet_ban_nhap(self, draft_id: int, provider: str = "mac_dinh") -> dict[str, Any]:
        """AI viết một đề bài. Kết quả luôn là Chờ duyệt, không bao giờ tự duyệt."""
        if not self.store.claim_draft(draft_id):
            raise ValueError("Đề bài không còn ở trạng thái Ý tưởng.")
        try:
            draft = self.store.get_draft(draft_id)
            mau = next(
                (t for t in self.store.list_prompt_templates() if t["id"] == draft["prompt_template_id"]), {}
            )
            ten, nguoi_viet = tao_nguoi_viet(provider)
            bai = nguoi_viet.viet(
                ghep_loi_nhac(
                    draft["brief_title"], draft["brief_input"], mau.get("system_prompt", ""), mau.get("user_template", "")
                )
            )
        except Exception as exc:
            self.store.update_draft(draft_id, {"status": "Ý tưởng", "review_note": f"{LOI_AI}{exc}"})
            raise
        return self.store.update_draft(
            draft_id,
            {
                "generated_caption": bai.caption,
                "generated_hashtags": bai.hashtags,
                "generated_cta": bai.cta,
                "writer_provider": ten,
                "review_note": "",
                "status": "Chờ duyệt",
            },
        )

    def save_uploaded_image(self, filename: str, raw_bytes: bytes) -> str:
        """Lưu ảnh hoặc video người dùng chọn từ máy, trả về tên file trong `uploads/`."""
        ext = Path(filename or "").suffix.lower()
        if la_video(filename):
            loi = loi_video(filename, len(raw_bytes), raw_bytes[:12])
            if loi:
                raise ValueError(loi)
        elif ext not in ALLOWED_IMAGE_EXTS:
            raise ValueError("Chỉ hỗ trợ ảnh PNG, JPG, JPEG, WEBP, GIF và video MP4, MOV.")
        elif len(raw_bytes) > 10 * 1024 * 1024:
            raise ValueError("Ảnh vượt quá giới hạn 10 MB.")
        safe_stem = re.sub(r"[^a-zA-Z0-9_-]+", "-", Path(filename).stem).strip("-")[:32] or "file"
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
