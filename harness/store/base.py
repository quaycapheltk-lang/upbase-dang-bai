"""Kết nối SQLite dùng chung cho các kho dữ liệu."""

from __future__ import annotations

import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from db_migrations import run_migrations


class BaseStore:
    def __init__(self, db_path: Path, sample_csv: Path | None = None) -> None:
        kho_moi = not db_path.exists()
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        with self._connect() as conn:
            run_migrations(conn)
        if sample_csv and sample_csv.is_file():
            self._seed_if_empty(sample_csv)
            if kho_moi and not self.list_drafts():
                self.create_draft(
                    "[Ví dụ] Giờ nghỉ giữa buổi",
                    generated_caption=(
                        "Ba giờ chiều, cả phòng cùng ngẩng lên khi nghe tiếng mở ngăn kéo. "
                        "Hóa ra có người mang thạch trái cây đi làm!\n\n"
                        "Dâu, xoài hay táo xanh? Bình chọn xem vị nào sẽ hết đầu tiên nhé."
                    ),
                    status="Chờ duyệt",
                )

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Mở kết nối, tự commit khi xong, rollback khi lỗi và luôn đóng lại."""
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _seed_if_empty(self, sample_csv: Path) -> None:
        raise NotImplementedError
