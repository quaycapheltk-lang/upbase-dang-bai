"""Gọi Notion API bằng thư viện chuẩn (phiên bản 2025-09-03, có khái niệm data source)."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Iterator
from typing import Any

API = "https://api.notion.com/v1"
PHIEN_BAN = "2025-09-03"


class LoiNotion(Exception):
    pass


class NotionClient:
    def __init__(self, token: str) -> None:
        self._token = token

    def goi(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        req = urllib.request.Request(
            f"{API}{path}",
            data=json.dumps(body).encode("utf-8") if body is not None else None,
            headers={
                "Authorization": f"Bearer {self._token}",
                "Notion-Version": PHIEN_BAN,
                "Content-Type": "application/json",
            },
            method=method,
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise LoiNotion(f"Notion báo lỗi HTTP {exc.code}: {exc.read().decode('utf-8', 'replace')[:300]}") from None
        except (OSError, ValueError) as exc:
            raise LoiNotion(f"Không kết nối được Notion: {exc}") from None

    def doc_database(self, database_id: str) -> Iterator[dict[str, Any]]:
        """Trả về mọi trang trong nguồn dữ liệu đầu tiên của database."""
        sources = self.goi("GET", f"/databases/{database_id}").get("data_sources") or []
        if not sources:
            raise LoiNotion("Database Notion không có nguồn dữ liệu nào.")
        body: dict[str, Any] = {"page_size": 100}
        while True:
            data = self.goi("POST", f"/data_sources/{sources[0]['id']}/query", body)
            yield from data.get("results", [])
            if not data.get("has_more"):
                return
            body["start_cursor"] = data["next_cursor"]

    def sua_trang(self, page_id: str, properties: dict[str, Any]) -> dict[str, Any]:
        return self.goi("PATCH", f"/pages/{page_id}", {"properties": properties})
