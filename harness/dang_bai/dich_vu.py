"""Đăng một bài, có chốt an toàn.

Mọi đường đăng đều đi qua `dang_mot_bai`, nên các chốt dưới đây luôn có hiệu lực:

- đọc lại bài từ DB ngay trước khi đăng: phải Đã duyệt, đến giờ, chưa có link;
- bài còn chữ [GIẢ LẬP] thì không bao giờ được đăng thật;
- khi đăng thật, "giữ chỗ" bài bằng `idempotency_key` trước khi gọi Meta. Ứng dụng
  tắt đột ngột giữa chừng thì lần sau cũng không tự đăng lại bài đó.
"""

from __future__ import annotations

import threading
import unicodedata
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from harness.ai_viet.gia_lap import DAU_GIA_LAP
from harness.store import PostStore
from meta_client import PublishResult, lay_khoa_trang, publish_to_facebook_page


def ly_do_chua_duoc_dang(post: dict[str, Any] | None, now: str | None = None) -> str:
    """Trả về lý do không được đăng, hoặc chuỗi rỗng khi đủ điều kiện."""
    if post is None:
        return "Bài không còn trong danh sách"
    if post["status"] != "Đã duyệt":
        return f"Trạng thái là {post['status']}, chưa phải Đã duyệt"
    if (post["post_url"] or "").strip():
        return "Bài đã có link, không đăng lại"
    if post["scheduled_at"] > (now or datetime.now().strftime("%Y-%m-%d %H:%M")):
        return f"Chưa đến giờ đăng ({post['scheduled_at']})"
    if (post["idempotency_key"] or "").strip():
        return (
            "Lần đăng trước bị ngắt giữa chừng. Hãy kiểm tra Fanpage; nếu chưa có bài "
            "thì bấm Về Nháp rồi Duyệt lại"
        )
    return ""


def con_sua_duoc(post: dict[str, Any]) -> bool:
    """Bài chưa lên Trang và không có lượt đăng nào đang giữ."""
    if (post["post_url"] or "").strip():
        return False
    return post["status"] in ("Lỗi", "Nháp") or post["status"] == "Đã duyệt" and not (post["idempotency_key"] or "").strip()


@dataclass
class CauHinhMeta:
    page_id: str = ""
    access_token: str = ""
    graph_version: str = "v25.0"
    uploads_dir: Path | None = None
    token_file: Path | None = None

    def khoa(self) -> str:
        """Khóa đang dùng. Đọc lại file mỗi lần, nên thay khóa mới không cần mở lại ứng dụng."""
        if self.token_file is None:
            return self.access_token
        try:
            return self.token_file.read_text(encoding="utf-8").strip()
        except OSError:
            return ""


class DichVuDangBai:
    def __init__(
        self,
        store: PostStore,
        cau_hinh: CauHinhMeta,
        publisher: Callable[..., PublishResult] = publish_to_facebook_page,
    ) -> None:
        self.store = store
        self.cau_hinh = cau_hinh
        self.publisher = publisher
        self._lock = threading.Lock()

    def dang_mot_bai(self, post_id: int, *, dry_run: bool) -> dict[str, Any]:
        with self._lock:
            post = self.store.get_post(post_id)
            ly_do = ly_do_chua_duoc_dang(post)
            if ly_do:
                return self._ket_qua(post_id, dry_run, skipped=True, error=ly_do)
            assert post is not None

            if not dry_run and DAU_GIA_LAP in unicodedata.normalize("NFC", post["content"]).upper():
                ket_qua = self._ket_qua(
                    post_id, dry_run, error=f"Bài còn chữ {DAU_GIA_LAP} do AI giả lập viết. Sửa lại nội dung rồi duyệt lại."
                )
                self.ghi_ket_qua(ket_qua)
                return ket_qua
            if not dry_run and not self.store.claim_post(post_id, uuid.uuid4().hex):
                return self._ket_qua(post_id, dry_run, skipped=True, error="Bài đang được xử lý ở lượt khác")

            khoa = self.cau_hinh.khoa()
            if not dry_run and self.cau_hinh.token_file is not None:
                # File có thể chứa khóa người dùng: đổi sang khóa của đúng Trang trước khi đăng.
                khoa = lay_khoa_trang(self.cau_hinh.page_id, khoa, self.cau_hinh.graph_version)
            res = self.publisher(
                post_id=post_id,
                content=post["content"],
                image_ref=post["image_ref"],
                dry_run=dry_run,
                page_id=self.cau_hinh.page_id,
                access_token=khoa,
                graph_version=self.cau_hinh.graph_version,
                uploads_dir=self.cau_hinh.uploads_dir,
            )
            ket_qua = self._ket_qua(
                post_id, dry_run, ok=res.ok, post_url=res.post_url, error=res.error, chua_ro=res.chua_ro,
            )
            if not dry_run:
                # Đăng thật: ghi ngay khi còn giữ khoá.
                self.ghi_ket_qua(ket_qua)
            return ket_qua

    def ghi_ket_qua(self, ket_qua: dict[str, Any]) -> dict[str, Any] | None:
        if ket_qua["skipped"]:
            return self.store.get_post(ket_qua["id"])
        if ket_qua["ok"]:
            note = "[Chạy thử] Không đăng thật lên Facebook" if ket_qua["dry_run"] else ""
            updates = {"status": "Đã đăng", "post_url": ket_qua["post_url"], "error_note": note}
        elif ket_qua["chua_ro"]:
            # Giữ trạng thái và khóa chống đăng trùng cho tới khi người dùng đối chiếu Fanpage.
            updates = {"error_note": ket_qua["error"]}
        else:
            updates = {"status": "Lỗi", "error_note": ket_qua["error"]}
        return self.store.update_post(ket_qua["id"], updates)

    @staticmethod
    def _ket_qua(
        post_id: int, dry_run: bool, *, ok: bool = False, skipped: bool = False, post_url: str = "",
        error: str = "", chua_ro: bool = False,
    ) -> dict[str, Any]:
        return {
            "id": post_id,
            "ok": ok,
            "skipped": skipped,
            "post_url": post_url,
            "error": error,
            "dry_run": dry_run,
            "chua_ro": chua_ro,
        }
