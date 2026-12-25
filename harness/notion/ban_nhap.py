"""Đồng bộ DB Bản nháp: kéo đề bài mới về, đẩy bài AI viết lên lại.

Mỗi bản nháp nhớ nội dung lúc hai bên khớp nhau lần cuối (`notion_snapshot`). Chỗ nào
trên Notion khác với bản nhớ nghĩa là có người đã sửa ở đó, và ứng dụng không ghi đè.
"""

from __future__ import annotations

import json
import os
from typing import Any

from harness.config import env_bool
from harness.notion.client import LoiNotion, NotionClient
from harness.notion.dong_bo import doc_gia_tri
from harness.store import PostStore

COT_DE_BAI = {"brief_title": "Tiêu đề", "brief_input": "Thông tin"}
COT_BAI_VIET = {"generated_caption": "Caption", "generated_hashtags": "Hashtag", "generated_cta": "Lời kêu gọi"}
COT_TRANG_THAI = "Trạng thái"
_DOAN = 2000  # Notion chỉ nhận tối đa 2000 ký tự mỗi đoạn chữ


def _doan_chu(text: str) -> list[dict[str, Any]]:
    return [{"text": {"content": text[i : i + _DOAN]}} for i in range(0, len(text), _DOAN)]


class DongBoBanNhap:
    def __init__(self, store: PostStore, client: Any = None, db_ban_nhap: str = "", *, bat: bool = False) -> None:
        self.store = store
        self.client = client
        self.db_ban_nhap = db_ban_nhap
        self.bat = bat

    @classmethod
    def tu_moi_truong(cls, store: PostStore) -> DongBoBanNhap:
        token = os.environ.get("NOTION_TOKEN", "").strip()
        return cls(
            store,
            NotionClient(token) if token else None,
            os.environ.get("NOTION_DB_DRAFTS_ID", "").strip(),
            bat=env_bool("NOTION_SYNC_ENABLED"),
        )

    @property
    def ly_do_chua_san_sang(self) -> str:
        if not self.bat:
            return "Đồng bộ Notion đang tắt."
        if self.client is None:
            return "Chưa có token Notion."
        if not self.db_ban_nhap:
            return "Chưa khai báo mã database Bản nháp trên Notion."
        return ""

    @property
    def san_sang(self) -> bool:
        return not self.ly_do_chua_san_sang

    def sync_drafts(self) -> dict[str, Any]:
        """Đồng bộ hai chiều. Một dòng sai không chặn các dòng khác."""
        if not self.san_sang:
            raise LoiNotion(self.ly_do_chua_san_sang)
        kq: dict[str, Any] = {"them": 0, "cap_nhat": 0, "day_len": 0, "giu_nguyen": 0, "nguoi_sua": [], "loi": []}
        # Đọc hết danh sách rồi mới ghi, để việc ghi không làm xáo trộn thứ tự khi đang đọc từng trang.
        for page in list(self.client.doc_database(self.db_ban_nhap)):
            try:
                kq[self._xu_ly(page, kq["nguoi_sua"])] += 1
            except (ValueError, LoiNotion) as exc:
                kq["loi"].append(f"Dòng Notion {page.get('id', '?')}: {exc}")
        return kq

    def _xu_ly(self, page: dict[str, Any], nguoi_sua: list[int]) -> str:
        props = page.get("properties", {})
        cac_cot = [*COT_DE_BAI.values(), *COT_BAI_VIET.values(), COT_TRANG_THAI]
        thieu = [c for c in cac_cot if c not in props]
        if thieu:
            raise ValueError(f"thiếu cột “{'”, “'.join(thieu)}”")
        de_bai = {k: doc_gia_tri(props[c]) for k, c in COT_DE_BAI.items()}
        bai_viet = {k: doc_gia_tri(props[c]) for k, c in COT_BAI_VIET.items()}
        status = doc_gia_tri(props[COT_TRANG_THAI]) or "Ý tưởng"

        nhap = self.store.get_draft_by_notion_id(page["id"])
        if nhap is None:
            if status != "Ý tưởng" or any(bai_viet.values()):
                return "giu_nguyen"  # Không phải đề bài mới.
            if not de_bai["brief_title"]:
                raise ValueError("chưa có tiêu đề")
            self.store.create_draft(
                de_bai["brief_title"],
                brief_input=de_bai["brief_input"],
                notion_page_id=page["id"],
                notion_synced_at=page.get("last_edited_time", ""),
                notion_snapshot=json.dumps({**de_bai, **bai_viet}, ensure_ascii=False),
            )
            return "them"

        nho = json.loads(nhap["notion_snapshot"] or "{}")
        if nhap["status"] == "Ý tưởng":
            return self._nhan_de_bai(page, nhap, nho, de_bai)
        if nhap["status"] in ("Chờ duyệt", "Sẵn sàng"):
            return self._day_bai_viet(page, nhap, nho, bai_viet, status, nguoi_sua)
        return "giu_nguyen"

    def _nhan_de_bai(self, page: dict[str, Any], nhap: dict[str, Any], nho: dict[str, str], de_bai: dict[str, str]) -> str:
        """Đề bài chưa viết: nhận phần sửa trên Notion, trừ khi người dùng đã sửa đề bài đó trên máy."""
        moi = {
            k: v for k, v in de_bai.items() if v != nho.get(k, "") and v != nhap[k] and nhap[k] == nho.get(k, "")
        }
        if "brief_title" in moi and not moi["brief_title"]:
            raise ValueError("chưa có tiêu đề")
        if not moi:
            return "giu_nguyen"
        self._nho(nhap["id"], page, {**nho, **moi}, moi)
        return "cap_nhat"

    def _day_bai_viet(
        self, page: dict[str, Any], nhap: dict[str, Any], nho: dict[str, str],
        tren_notion: dict[str, str], status: str, nguoi_sua: list[int],
    ) -> str:
        tren_may = {k: nhap[k] for k in COT_BAI_VIET}
        if status not in ("Ý tưởng", "Chờ duyệt") and status != nhap["status"]:
            return "giu_nguyen"  # Người trong nhóm đã duyệt hoặc xếp trạng thái khác trên Notion.
        khac = {k: v for k, v in tren_may.items() if v != tren_notion[k]}
        if any(tren_notion[k] != nho.get(k, "") for k in khac):
            nguoi_sua.append(nhap["id"])
            return "giu_nguyen"
        if not khac and status == nhap["status"]:
            return "giu_nguyen"
        kieu = page["properties"][COT_TRANG_THAI].get("type")
        if kieu not in ("select", "status"):
            raise ValueError(f"cột “{COT_TRANG_THAI}” phải là kiểu Select hoặc Status")
        thuoc_tinh: dict[str, Any] = {COT_BAI_VIET[k]: {"rich_text": _doan_chu(v)} for k, v in khac.items()}
        thuoc_tinh[COT_TRANG_THAI] = {kieu: {"name": nhap["status"]}}
        sau = self.client.sua_trang(page["id"], thuoc_tinh)
        self._nho(nhap["id"], {**page, **sau}, {**nho, **tren_may})
        return "day_len"

    def _nho(self, draft_id: int, page: dict[str, Any], nho: dict[str, str], sua: dict[str, str] | None = None) -> None:
        self.store.update_draft(
            draft_id,
            {
                **(sua or {}),
                "notion_synced_at": page.get("last_edited_time", ""),
                "notion_snapshot": json.dumps(nho, ensure_ascii=False),
            },
        )
