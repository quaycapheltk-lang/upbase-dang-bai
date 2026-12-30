"""Số liệu Meta đã đọc và ghi nhận thực tế của Agent."""

from datetime import datetime, timedelta

from harness.config import now_text


class TheoDoiMixin:
    def doc_so_lieu(self) -> dict:
        with self._connect() as conn:
            return {r["post_id"]: dict(r) for r in conn.execute("SELECT * FROM post_metrics")}

    def luu_so_lieu(self, post_id: int, post_url: str, so_lieu: dict) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO post_metrics (post_id, post_url, views, reactions, comments, shares, fetched_at)
                SELECT ?, ?, ?, ?, ?, ?, ?
                WHERE EXISTS (SELECT 1 FROM posts WHERE id = ? AND post_url = ? AND status = 'Đã đăng')
                ON CONFLICT(post_id) DO UPDATE SET post_url = excluded.post_url, views = excluded.views,
                    reactions = excluded.reactions, comments = excluded.comments, shares = excluded.shares,
                    fetched_at = excluded.fetched_at
                """,
                (post_id, post_url, so_lieu["views"], so_lieu["reactions"], so_lieu["comments"],
                 so_lieu["shares"], now_text(), post_id, post_url),
            )

    def ghi_nhan_agent(self, nguon: str, noi_dung: str, draft_id: int | None = None) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO agent_notes (source, note, draft_id, created_at) VALUES (?, ?, ?, ?)",
                (nguon, noi_dung, draft_id, now_text()),
            )

    def ghi_luot_ai(self, *, viec: str, cho: str, may: str, model: str, vao: int | None, ra: int | None, giay: float, loi: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO luot_ai (viec, cho, may, model, token_vao, token_ra, giay, loi, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (viec, cho[:120], may, model, vao, ra, giay, loi, now_text()),
            )

    def bao_cao_agent(self, so_ngay: int) -> dict:
        moc = (datetime.now() - timedelta(days=so_ngay)).strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            runs = [dict(r) for r in conn.execute(
                "SELECT status, dry_run, count(*) AS total FROM workflow_runs WHERE started_at >= ? GROUP BY status, dry_run",
                (moc,),
            )]
            errors = [dict(r) for r in conn.execute(
                """SELECT step_logs.error_message AS loi, workflow_runs.dry_run, count(*) AS total,
                          max(step_logs.created_at) AS gan_nhat
                   FROM step_logs JOIN workflow_runs ON workflow_runs.id = step_logs.run_id
                   WHERE step_logs.created_at >= ? AND step_logs.status = 'error'
                   GROUP BY loi, dry_run ORDER BY total DESC LIMIT 12""",
                (moc,),
            )]
            notes = [dict(r) for r in conn.execute(
                "SELECT * FROM agent_notes WHERE created_at >= ? ORDER BY id DESC LIMIT 80", (moc,),
            )]
            edits = [dict(r) for r in conn.execute(
                """SELECT note, count(*) AS total FROM agent_notes WHERE created_at >= ? AND source = 'ai_edit'
                   GROUP BY note ORDER BY total DESC, max(id) DESC LIMIT 5""",
                (moc,),
            )]
            draft_rows = conn.execute(
                """SELECT count(*) AS total,
                          sum(CASE WHEN writer_provider = 'manual' THEN 1 ELSE 0 END) AS manual,
                          sum(CASE WHEN writer_provider IS NOT NULL AND writer_provider != 'manual' THEN 1 ELSE 0 END) AS ai
                   FROM content_drafts WHERE created_at >= ?""",
                (moc,),
            ).fetchone()
            drafts = {
                "total": draft_rows["total"] or 0,
                "manual": draft_rows["manual"] or 0,
                "ai": draft_rows["ai"] or 0,
            }
            posts = {
                r["status"]: r["total"]
                for r in conn.execute(
                    "SELECT status, count(*) AS total FROM posts WHERE created_at >= ? GROUP BY status",
                    (moc,),
                )
            }
            token = {
                "theo_viec": [dict(r) for r in conn.execute(
                    """SELECT viec, count(*) AS luot, coalesce(sum(token_vao), 0) AS vao, coalesce(sum(token_ra), 0) AS ra,
                              sum(token_vao IS NULL AND token_ra IS NULL) AS khong_bao
                       FROM luot_ai WHERE created_at >= ? GROUP BY viec
                       ORDER BY coalesce(sum(token_vao), 0) + coalesce(sum(token_ra), 0) DESC, luot DESC""",
                    (moc,),
                )],
                "luot": [dict(r) for r in conn.execute("SELECT * FROM luot_ai WHERE created_at >= ? ORDER BY id DESC LIMIT 100", (moc,))],
                "tu": conn.execute("SELECT min(created_at) FROM luot_ai").fetchone()[0],
            }
        return {"token": token, "runs": runs, "errors": errors, "notes": notes, "edits": edits, "drafts": drafts, "posts": posts, "since": moc}
