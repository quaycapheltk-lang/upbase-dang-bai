"""Đồng bộ DB Đăng bài: kéo bài đã duyệt từ Notion về, đẩy kết quả đăng lên lại.

Tên cột trên Notion phải đúng như `COT`. Cột Trạng thái dùng kiểu Select hoặc Status.
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any

from harness.config import VALID_STATUSES, env_bool
from harness.notion.client import LoiNotion, NotionClient
from harness.store import PostStore

COT = {
    "content": "Nội dung",
    "image_ref": "Link ảnh/video",
    "scheduled_at": "Ngày giờ đăng",
    "status": "Trạng thái",
    "post_url": "Link bài",
    "error_note": "Ghi chú lỗi",
}


def doc_gia_tri(prop: dict[str, Any] | None) -> str:
    """Đọc giá trị một cột Notion thành chữ."""
    if not prop:
        return ""
    value = prop.get(prop.get("type", ""))
    if not value:
        return ""
    if prop["type"] in ("title", "rich_text"):
        return "".join(part.get("plain_text", "") for part in value).strip()
    if prop["type"] in ("select", "status"):
        return value.get("name", "")
    if prop["type"] == "date":
        return value.get("start") or ""
    return str(value).strip()


def _gio_dang(raw: str) -> str:
    if "T" not in raw:
        raise ValueError("thiếu giờ đăng (cần cả ngày và giờ)")
    moc = datetime.fromisoformat(raw)
    if moc.tzinfo is not None:
        moc = moc.astimezone().replace(tzinfo=None)
    return moc.strftime("%Y-%m-%d %H:%M")


class DongBoNotion:
    def __init__(self, store: PostStore, client: Any = None, db_dang_bai: str = "", *, bat: bool = False) -> None:
        self.store = store
        self.client = client
        self.db_dang_bai = db_dang_bai
        self.bat = bat

    @classmethod
    def tu_moi_truong(cls, store: PostStore) -> DongBoNotion:
        token = os.environ.get("NOTION_TOKEN", "").strip()
        return cls(
            store,
            NotionClient(token) if token else None,
            os.environ.get("NOTION_DB_PUBLISH_ID", "").strip(),
            bat=env_bool("NOTION_SYNC_ENABLED"),
        )

    @property
    def ly_do_chua_san_sang(self) -> str:
        if not self.bat:
            return "Đồng bộ Notion đang tắt."
        if self.client is None:
            return "Chưa có token Notion."
        if not self.db_dang_bai:
            return "Chưa khai báo mã database Đăng bài trên Notion."
        return ""

    @property
    def san_sang(self) -> bool:
        return not self.ly_do_chua_san_sang

    def _kiem_tra(self) -> None:
        if not self.san_sang:
            raise LoiNotion(self.ly_do_chua_san_sang)

    def pull_publish_queue(self) -> dict[str, Any]:
        """Kéo bài về máy. Một dòng sai không chặn các dòng khác."""
        self._kiem_tra()
        kq: dict[str, Any] = {"them": 0, "cap_nhat": 0, "giu_nguyen": 0, "loi": []}
        for page in self.client.doc_database(self.db_dang_bai):
            try:
                kq[self._nhan_trang(page)] += 1
            except ValueError as exc:
                kq["loi"].append(f"Dòng Notion {page.get('id', '?')}: {exc}")
        return kq

    def _nhan_trang(self, page: dict[str, Any]) -> str:
        props = page.get("properties", {})
        if COT["status"] not in props or COT["content"] not in props:
            raise ValueError(f"thiếu cột “{COT['content']}” hoặc “{COT['status']}”")
        status = doc_gia_tri(props[COT["status"]]) or "Nháp"
        if status not in VALID_STATUSES:
            raise ValueError(f"trạng thái lạ: {status}")
        sua_luc = page.get("last_edited_time", "")
        bai = self.store.get_post_by_notion_id(page["id"])

        if status in ("Đã đăng", "Lỗi"):
            return "giu_nguyen"  # Kết quả đăng do máy này quyết định, không lấy ngược từ Notion.
        if bai is not None:
            if bai["status"] == "Đã đăng" or bai["idempotency_key"] and bai["status"] == "Đã duyệt":
                return "giu_nguyen"
            if bai["status"] == "Lỗi" and sua_luc <= bai["notion_synced_at"]:
                return "giu_nguyen"  # Chưa ai sửa lại trên Notion: không tự đăng lại bài lỗi.

        moi = {
            "content": doc_gia_tri(props[COT["content"]]),
            "image_ref": doc_gia_tri(props.get(COT["image_ref"])),
            "scheduled_at": _gio_dang(doc_gia_tri(props.get(COT["scheduled_at"]))),
            "status": status,
        }
        if bai is not None and all(bai[k] == v for k, v in moi.items()):
            return "giu_nguyen"
        danh_dau = {"notion_page_id": page["id"], "notion_synced_at": sua_luc}
        if bai is not None:
            self.store.update_post(bai["id"], {**moi, **danh_dau, "error_note": ""})
            return "cap_nhat"
        self.store.create_post(**moi, **danh_dau)
        return "them"

    def push_publish_result(self, post_id: int) -> bool:
        """Đẩy trạng thái, link và lỗi lên Notion. Trả về False nếu bài không đến từ Notion."""
        self._kiem_tra()
        bai = self.store.get_post(post_id)
        if bai is None or not bai["notion_page_id"]:
            return False
        kieu = self._kieu_cot_trang_thai(bai["notion_page_id"])
        page = self.client.sua_trang(
            bai["notion_page_id"],
            {
                COT["status"]: {kieu: {"name": bai["status"]}},
                COT["post_url"]: {"url": bai["post_url"] or None},
                COT["error_note"]: {"rich_text": [{"text": {"content": bai["error_note"][:1900]}}] if bai["error_note"] else []},
            },
        )
        self.store.update_post(post_id, {"notion_synced_at": page.get("last_edited_time", "")})
        return True

    def _kieu_cot_trang_thai(self, page_id: str) -> str:
        page = self.client.goi("GET", f"/pages/{page_id}")
        kieu = page.get("properties", {}).get(COT["status"], {}).get("type")
        if kieu not in ("select", "status"):
            raise LoiNotion(f"Cột “{COT['status']}” phải là kiểu Select hoặc Status.")
        return kieu
