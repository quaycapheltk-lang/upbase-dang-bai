"""Quy trình, lượt chạy và nhật ký từng bước."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from harness.config import now_text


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

    def get_workflow(self, workflow_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM workflows WHERE id = ?", (workflow_id,)).fetchone()
            return dict(row) if row else None

    def save_graph(self, workflow_id: int, graph: dict[str, Any]) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE workflows SET graph_json = ?, updated_at = ? WHERE id = ?",
                (json.dumps(graph, ensure_ascii=False), now_text(), workflow_id),
            )
        return self.get_workflow(workflow_id)

    def rename_workflow(self, workflow_id: int, name: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            conn.execute("UPDATE workflows SET name = ?, updated_at = ? WHERE id = ?", (name, now_text(), workflow_id))
        return self.get_workflow(workflow_id)

    def finish_run(self, run_id: int, status: str, summary: dict[str, Any]) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE workflow_runs SET status = ?, finished_at = ?, summary_json = ? WHERE id = ?",
                (status, now_text(), json.dumps(summary, ensure_ascii=False), run_id),
            )

    def get_run(self, run_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM workflow_runs WHERE id = ?", (run_id,)).fetchone()
            return dict(row) if row else None

    def list_runs(self, workflow_id: int, limit: int = 20) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM workflow_runs WHERE workflow_id = ? ORDER BY id DESC LIMIT ?", (workflow_id, limit)
            ).fetchall()
            return [dict(r) for r in rows]

    def recover_interrupted(self) -> None:
        """Gọi một lần khi mở ứng dụng: dọn lượt chạy và bản nháp bị ngắt giữa chừng."""
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE workflow_runs SET status = 'failed', finished_at = ?, summary_json = ? WHERE status = 'running'",
                (now_text(), json.dumps({"loi": "Ứng dụng bị tắt giữa chừng"}, ensure_ascii=False)),
            )
            conn.execute(
                "UPDATE content_drafts SET status = 'Ý tưởng', review_note = ? WHERE status = 'AI đang viết'",
                ("[Lỗi AI] Ứng dụng bị tắt khi đang viết",),
            )
