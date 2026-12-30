"""Gắn các module lại với nhau và giữ trạng thái khi ứng dụng chạy."""

from __future__ import annotations

import json
import os
import re
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from harness.ai_viet import tao_nguoi_viet
from harness.ai_viet.chon_anh import chot_anh, loc_anh, loi_nhac_chon_anh
from harness.ai_viet.khung import LoiAiViet, doc_cac_y, ghep_loi_nhac, loi_dan_loat, loi_dan_sua, loi_nhac_chia_y
from harness.ai_viet.so_token import viec_ai
from harness.config import ALLOWED_IMAGE_EXTS, BASE_DIR, now_text
from harness.dang_bai.dich_vu import CauHinhMeta, DichVuDangBai, con_sua_duoc
from harness.ke_hoach.dung import BoDung
from harness.store import PostStore
from harness.store.drafts import LOI_AI
from meta_client import co_mang, la_video, loi_video


VIET_CUNG_LUC = 3
AI_GHEP_ANH = "AI ghép "  # mở đầu ghi chú của bài được AI chọn ảnh từ kho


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
        self.dang_bai = DichVuDangBai(
            self.store,
            CauHinhMeta(self.page_id, self.access_token, self.graph_version, self.uploads_dir, self.token_file),
        )
        self.bo_dung = BoDung(self)
        self.cho_viet: set[int] = set()  # bản nháp đang xếp hàng hoặc đang được viết ở nền
        self._luot_viet = threading.Semaphore(VIET_CUNG_LUC)

    def khoi_dong(self) -> None:
        """Gọi sau khi đã chiếm được cổng mạng, để không đụng bản đang chạy khác."""
        self.store.recover_interrupted()
        self.store.dua_anh_ai_cu_vao_kho(self.uploads_dir)

    def viet_ban_nhap(self, draft_id: int, provider: str = "mac_dinh", *, them: str = "", tim_anh: bool = False, luot: int = 0, viec: str = "Viết bài") -> dict[str, Any]:
        """AI viết một đề bài. Kết quả luôn là Chờ duyệt, không bao giờ tự duyệt.

        `tim_anh`: bài chưa có ảnh thì lọc kho theo thẻ và tên, đưa danh sách ngắn cho AI chọn.
        """
        if not self.store.claim_draft(draft_id):
            raise ValueError("Đề bài không còn ở trạng thái Ý tưởng.")
        try:
            draft = self.store.get_draft(draft_id)
            mau = self.store.get_prompt_template(draft["prompt_template_id"] or 0) or {}
            ten, nguoi_viet = tao_nguoi_viet(provider)
            can_anh = tim_anh and draft["asset_ids_json"] == "[]"
            goi_y = loc_anh(self.store.list_assets(), f"{draft['brief_title']}\n{draft['brief_input']}", luot) if can_anh else []
            nhac = ghep_loi_nhac(draft["brief_title"], draft["brief_input"], mau.get("system_prompt", ""), mau.get("user_template", ""))
            with viec_ai(self.store, viec, draft["brief_title"]):
                bai = nguoi_viet.viet(nhac + them + loi_nhac_chon_anh(goi_y))
            anh = chot_anh(goi_y, bai.anh_id)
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
                **({
                    "asset_ids_json": json.dumps([anh["id"]]),
                    "review_note": f"{AI_GHEP_ANH}#ảnh-{anh['id']} theo {'thẻ ' + ', '.join(anh['khop']) if anh['khop'] else 'tên tệp'}",
                } if anh else {}),
            },
        )

    def viet_tu_chu_de(self, chu_de: str, so_bai: int = 1, *, asset_ids: list[int] | None = None) -> list[dict[str, Any]]:
        """Từ một chủ đề tạo `so_bai` bản nháp, mỗi bản một góc, rồi viết ở nền. Trả về ngay khi chia góc xong."""
        if so_bai == 1:
            dong_dau = chu_de.splitlines()[0]
            cac_y = [dong_dau if len(dong_dau) <= 80 else dong_dau[:79].rstrip() + "…"]
        else:
            _, nguoi_viet = tao_nguoi_viet("mac_dinh")
            with viec_ai(self.store, "Lên ý", chu_de.splitlines()[0]):
                cac_y = doc_cac_y(nguoi_viet.viet(loi_nhac_chia_y(chu_de, so_bai)).caption, so_bai)
        drafts = [self.store.create_draft(y, brief_input=chu_de, asset_ids=asset_ids) for y in cac_y]
        # Bài tạo sau nằm trên cùng danh sách nên được viết trước.
        for i, (d, y) in reversed(list(enumerate(zip(drafts, cac_y)))):
            self.viet_nen(d["id"], luot=i, them=loi_dan_loat(cac_y, y) if so_bai > 1 else "")
        return drafts

    def viet_nen(self, draft_id: int, *, them: str = "", luot: int = 0) -> None:
        """Viết ở nền, tối đa vài bài cùng lúc. Lỗi được ghi vào chính bản nháp đó."""
        self.cho_viet.add(draft_id)

        def chay() -> None:
            try:
                with self._luot_viet:
                    self.viet_ban_nhap(draft_id, them=them, tim_anh=True, luot=luot)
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
            self.viet_ban_nhap(draft_id, them=loi_dan_sua(noi_dung, loi_dan), viec="Sửa bài")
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

    def dang_cac_bai(self, post_ids: list[int], nguon: str) -> list[dict[str, Any]]:
        """Quy trình đăng cố định, dùng chung cho bộ hẹn giờ và nút Đăng ngay.

        Từng bài lần lượt: kiểm tra điều kiện, đăng (hoặc chạy thử), ghi kết quả, ghi nhật ký.
        """
        if not post_ids:
            return []
        run_id = self.store.mo_luot_dang(nguon, self.dry_run)
        xong, trang_thai = [], "failed"
        try:
            for post_id in post_ids:
                ket_qua = self.dang_bai.dang_mot_bai(post_id, dry_run=self.dry_run)
                bai = self.store.get_post(post_id)
                xong.append({**ket_qua, "status": bai["status"] if bai else "Lỗi"})
                self.store.append_step_log(
                    run_id, f"bai-{post_id}", "dang_bai",
                    status="ok" if ket_qua["ok"] else "skipped" if ket_qua["skipped"] else "error",
                    output_data={"post_url": ket_qua["post_url"]}, error_message=ket_qua["error"],
                )
            if all(x["ok"] or x["skipped"] for x in xong):
                trang_thai = "success"
        finally:
            self.store.finish_run(run_id, trang_thai, {"so_bai": len(post_ids), "thanh_cong": sum(x["ok"] for x in xong)})
        return xong

    def run_due_posts(self) -> dict[str, Any]:
        """Đăng các bài Đã duyệt đã đến giờ. Bộ hẹn giờ gọi mỗi 20 giây khi ứng dụng đang mở."""
        self.store.danh_dau_lo_ngay(now_text()[:10])
        due = [p["id"] for p in self.store.find_due_posts()]
        # Mất mạng thì để nguyên bài, lượt sau 20 giây thử lại: gọi Meta lúc này chỉ làm bài thành Lỗi.
        if due and not self.dry_run and not co_mang():
            due = []
        return {
            "checked_at": now_text(),
            "dry_run": self.dry_run,
            "due_count": len(due),
            "processed": self.dang_cac_bai(due, "bai_den_gio"),
        }
