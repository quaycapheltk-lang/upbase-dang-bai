"""Gắn các module lại với nhau và giữ trạng thái khi ứng dụng chạy."""

from __future__ import annotations

import os
import re
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from harness.ai_viet import tao_nguoi_viet
from harness.ai_viet.khung import LoiAiViet, doc_cac_y, ghep_loi_nhac, loi_dan_loat, loi_dan_sua, loi_nhac_chia_y
from harness.config import ALLOWED_IMAGE_EXTS, BASE_DIR, now_text
from harness.dang_bai.dich_vu import CauHinhMeta, DichVuDangBai, con_sua_duoc
from harness.notion.ban_nhap import DongBoBanNhap
from harness.notion.dong_bo import DongBoNotion
from harness.quy_trinh import TEN_MAC_DINH, BoChay, HenGio, graph_mac_dinh
from harness.store import PostStore
from harness.store.drafts import LOI_AI
from meta_client import la_video, loi_video


VIET_CUNG_LUC = 3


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
        token_file = _env(None, "META_PAGE_ACCESS_TOKEN_FILE") if access_token is None else ""
        self.token_file = Path(token_file).expanduser() if token_file else None
        self.page_name = _env(None, "META_PAGE_NAME")
        self.graph_version = _env(graph_version, "META_GRAPH_VERSION", "v25.0")
        self.auto_scan_seconds = (
            auto_scan_seconds
            if auto_scan_seconds is not None
            else max(0, int(os.environ.get("AUTO_SCAN_SECONDS", "60")))
        )
        self.dang_bai = DichVuDangBai(
            self.store,
            CauHinhMeta(self.page_id, self.access_token, self.graph_version, self.uploads_dir, self.token_file),
        )
        self.notion = DongBoNotion.tu_moi_truong(self.store)
        self.notion_ban_nhap = DongBoBanNhap.tu_moi_truong(self.store)
        self.cho_viet: set[int] = set()  # bản nháp đang xếp hàng hoặc đang được viết ở nền
        self._luot_viet = threading.Semaphore(VIET_CUNG_LUC)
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

    def viet_ban_nhap(self, draft_id: int, provider: str = "mac_dinh", *, them: str = "") -> dict[str, Any]:
        """AI viết một đề bài. Kết quả luôn là Chờ duyệt, không bao giờ tự duyệt."""
        if not self.store.claim_draft(draft_id):
            raise ValueError("Đề bài không còn ở trạng thái Ý tưởng.")
        try:
            draft = self.store.get_draft(draft_id)
            mau = self.store.get_prompt_template(draft["prompt_template_id"] or 0) or {}
            ten, nguoi_viet = tao_nguoi_viet(provider)
            bai = nguoi_viet.viet(
                ghep_loi_nhac(
                    draft["brief_title"], draft["brief_input"], mau.get("system_prompt", ""), mau.get("user_template", "")
                )
                + them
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

    def viet_tu_chu_de(self, chu_de: str, so_bai: int = 1) -> list[dict[str, Any]]:
        """Từ một chủ đề tạo `so_bai` bản nháp, mỗi bản một góc, rồi viết ở nền. Trả về ngay khi chia góc xong."""
        if so_bai == 1:
            dong_dau = chu_de.splitlines()[0]
            cac_y = [dong_dau if len(dong_dau) <= 80 else dong_dau[:79].rstrip() + "…"]
        else:
            _, nguoi_viet = tao_nguoi_viet("mac_dinh")
            cac_y = doc_cac_y(nguoi_viet.viet(loi_nhac_chia_y(chu_de, so_bai)).caption, so_bai)
        drafts = [self.store.create_draft(y, brief_input=chu_de) for y in cac_y]
        # Bài tạo sau nằm trên cùng danh sách nên được viết trước.
        for d, y in reversed(list(zip(drafts, cac_y))):
            self.viet_nen(d["id"], them=loi_dan_loat(cac_y, y) if so_bai > 1 else "")
        return drafts

    def viet_nen(self, draft_id: int, *, them: str = "") -> None:
        """Viết ở nền, tối đa vài bài cùng lúc. Lỗi được ghi vào chính bản nháp đó."""
        self.cho_viet.add(draft_id)

        def chay() -> None:
            try:
                with self._luot_viet:
                    self.viet_ban_nhap(draft_id, them=them)
            except (LoiAiViet, ValueError):
                pass  # lỗi AI đã nằm trong review_note; ValueError là bài đã bị xoá hoặc có lượt khác viết
            finally:
                self.cho_viet.discard(draft_id)

        threading.Thread(target=chay, daemon=True).start()

    def viet_lai_theo_loi_dan(self, draft_id: int, noi_dung: str, loi_dan: str) -> dict[str, Any]:
        """Sửa bản Chờ duyệt theo lời dặn. AI lỗi thì bản đang có vẫn giữ nguyên."""
        draft = self.store.get_draft(draft_id)
        # Bài đăng lỗi vẫn sửa tiếp được; bài đã lên Trang hoặc đang chờ đăng thì không.
        khoa_sua = any(p["draft_id"] == draft_id and not con_sua_duoc(p) for p in self.store.list_posts())
        if draft is None or draft["status"] not in ("Chờ duyệt", "Sẵn sàng") or khoa_sua:
            raise ValueError("Chỉ nhờ AI sửa được bài chưa đăng.")
        ban_cu = {"generated_caption": noi_dung, "generated_cta": "", "generated_hashtags": ""}
        self.store.update_draft(draft_id, {**ban_cu, "status": "Ý tưởng"})
        try:
            self.viet_ban_nhap(draft_id, them=loi_dan_sua(noi_dung, loi_dan))
        except Exception:
            self.store.update_draft(draft_id, {"status": draft["status"], "review_note": ""})
            raise
        return self.store.update_draft(draft_id, {"status": draft["status"]})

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
        """Nút "Chạy thử / Đăng thật bài đến giờ": đăng mọi bài đủ điều kiện, không qua quy trình."""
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
