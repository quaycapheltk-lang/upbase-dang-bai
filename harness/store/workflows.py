"""Nhật ký các lượt đăng. Tên bảng giữ nguyên từ bản đầu để không mất dữ liệu cũ."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from harness.config import now_text
from harness.store.posts import KHOA_CHAY_THU

TEN_QUY_TRINH = "Quy trình đăng bài"


class WorkflowsMixin:
    def create_workflow(
        self,
        name: str,
        *,
        description: str = "",
        graph: dict[str, Any] | None = None,
        is_active: bool = True,
    ) -> dict[str, Any]:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        graph_str = json.dumps(graph or {"version": 1, "nodes": [], "edges": []}, ensure_ascii=False)
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO workflows (name, description, is_active, graph_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (name.strip(), description.strip(), int(is_active), graph_str, now, now),
            )
            conn.commit()
            return dict(conn.execute("SELECT * FROM workflows WHERE id = ?", (cur.lastrowid,)).fetchone())

    def list_workflows(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM workflows ORDER BY id ASC").fetchall()]

    def mo_luot_dang(self, nguon: str, dry_run: bool) -> int:
        """Mở một lượt đăng mới, trả về mã lượt."""
        co_san = self.list_workflows()
        wf = co_san[0] if co_san else self.create_workflow(TEN_QUY_TRINH)
        return self.create_workflow_run(wf["id"], trigger_type=nguon, dry_run=dry_run)["id"]

    def create_workflow_run(
        self,
        workflow_id: int,
        *,
        trigger_type: str = "manual",
        dry_run: bool = True,
        status: str = "running",
        summary: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO workflow_runs (workflow_id, trigger_type, dry_run, status, started_at, summary_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (workflow_id, trigger_type, int(dry_run), status, now, json.dumps(summary or {}, ensure_ascii=False)),
            )
            conn.commit()
            return dict(conn.execute("SELECT * FROM workflow_runs WHERE id = ?", (cur.lastrowid,)).fetchone())

    def append_step_log(
        self,
        run_id: int,
        node_id: str,
        node_type: str,
        *,
        status: str = "ok",
        input_data: dict[str, Any] | None = None,
        output_data: dict[str, Any] | None = None,
        error_message: str = "",
        duration_ms: int = 0,
    ) -> dict[str, Any]:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO step_logs (run_id, node_id, node_type, status, input_json, output_json, error_message, duration_ms, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    node_id,
                    node_type,
                    status,
                    json.dumps(input_data or {}, ensure_ascii=False),
                    json.dumps(output_data or {}, ensure_ascii=False),
                    error_message,
                    int(duration_ms),
                    now,
                ),
            )
            conn.commit()
            return dict(conn.execute("SELECT * FROM step_logs WHERE id = ?", (cur.lastrowid,)).fetchone())

    def list_step_logs(self, run_id: int) -> list[dict[str, Any]]:
        with self._connect() as conn:
            return [
                dict(r)
                for r in conn.execute("SELECT * FROM step_logs WHERE run_id = ? ORDER BY id ASC", (run_id,)).fetchall()
            ]

    def finish_run(self, run_id: int, status: str, summary: dict[str, Any]) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE workflow_runs SET status = ?, finished_at = ?, summary_json = ? WHERE id = ?",
                (status, now_text(), json.dumps(summary, ensure_ascii=False), run_id),
            )

    def recover_interrupted(self) -> None:
        """Gọi một lần khi mở ứng dụng: dọn lượt chạy và bản nháp bị ngắt giữa chừng."""
        with self._lock, self._connect() as conn:
            # Lượt chạy thử không có tác động trên Facebook, nên có thể chạy lại sau khi app tắt.
            conn.execute("UPDATE posts SET idempotency_key = '' WHERE idempotency_key LIKE ?", (KHOA_CHAY_THU + "%",))
            conn.execute(
                """UPDATE posts SET error_note = 'Ứng dụng bị tắt giữa lượt đăng. Kiểm tra Fanpage trước khi đưa về Nháp.'
                   WHERE status = 'Đã duyệt' AND idempotency_key != '' AND error_note = ''""",
            )
            conn.execute(
                "UPDATE workflow_runs SET status = 'failed', finished_at = ?, summary_json = ? WHERE status = 'running'",
                (now_text(), json.dumps({"loi": "Ứng dụng bị tắt giữa chừng"}, ensure_ascii=False)),
            )
            conn.execute(
                "UPDATE content_drafts SET status = 'Ý tưởng', review_note = ? WHERE status = 'AI đang viết'",
                ("[Lỗi AI] Ứng dụng bị tắt khi đang viết",),
            )
