"""Kiểm thử Bước 1: migration SQLite an toàn + đọc/ghi 3 bài mẫu với DRY_RUN=true."""

from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import AppRuntime
from db_migrations import MIGRATION_VERSION, POSTS_EXTRA_COLUMNS, migrate_db_file

EXPECTED_TABLES = {
    "agent_notes",
    "post_metrics",
    "assets",
    "bo_style",
    "content_drafts",
    "ke_hoach",
    "ke_hoach_ngay",
    "luot_ai",
    "posts",
    "prompt_templates",
    "schema_migrations",
    "step_logs",
    "workflow_runs",
    "workflows",
}


class Step1MigrationAndCrudTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_migrate_legacy_posts_db_preserves_data_and_is_idempotent(self) -> None:
        db_path = self.tmp_path / "legacy.db"
        with sqlite3.connect(db_path) as conn:
            conn.execute(
                """
                CREATE TABLE posts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    scheduled_at TEXT NOT NULL,
                    content TEXT NOT NULL,
                    image_ref TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'Nháp',
                    post_url TEXT NOT NULL DEFAULT '',
                    error_note TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                INSERT INTO posts (scheduled_at, content, image_ref, status, post_url, error_note, created_at, updated_at)
                VALUES ('2026-12-18 09:00', 'Bài cũ giữ nguyên', '', 'Đã duyệt', '', '', '2026-12-16 10:00:00', '2026-12-16 10:00:00')
                """
            )
            conn.commit()

        res1 = migrate_db_file(db_path)
        self.assertEqual(set(res1["all_tables"]), EXPECTED_TABLES)
        self.assertEqual(set(res1["added_post_columns"]), {c[0] for c in POSTS_EXTRA_COLUMNS})

        # Chạy lần 2 phải idempotent, không lỗi và không thêm lại cột
        res2 = migrate_db_file(db_path)
        self.assertEqual(res2["created_tables"], [])
        self.assertEqual(res2["added_post_columns"], [])

        with sqlite3.connect(db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM posts").fetchall()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["content"], "Bài cũ giữ nguyên")
            self.assertEqual(rows[0]["channel"], "facebook_page")
            self.assertEqual(rows[0]["notion_page_id"], "")
            mig = conn.execute("SELECT version FROM schema_migrations").fetchall()
            self.assertEqual([r["version"] for r in mig], [MIGRATION_VERSION])

    def test_read_write_three_sample_posts_dry_run_and_all_layers(self) -> None:
        runtime = AppRuntime(
            data_dir=self.tmp_path / "data",
            uploads_dir=self.tmp_path / "uploads",
            dry_run=True,
            seed_sample=True,
        )
        self.assertTrue(runtime.dry_run)

        # 1. Đọc 3 bài mẫu nạp từ sample_posts.csv
        posts = runtime.store.list_posts()
        self.assertEqual(len(posts), 3)
        self.assertEqual([p["status"] for p in posts], ["Đã duyệt", "Đã duyệt", "Nháp"])

        # 2. Ghi đọc đủ 3 lớp DB mới (Lưu trữ, Chuẩn bị, Workflow/Log)
        asset = runtime.store.create_asset(
            "Hộp quà DTNEST",
            asset_type="image",
            local_path="assets/mau-2/hop-qua-dtnest.jpg",
            product_tag="DTNEST",
        )
        tmpl = runtime.store.create_prompt_template(
            "Caption giới thiệu sản phẩm",
            purpose="facebook_post",
            system_prompt="Viết ngắn gọn, tự nhiên.",
            user_template="Sản phẩm: {product}",
        )
        mau, = runtime.store.list_drafts()
        draft = runtime.store.create_draft(
            "Bài Tết DTNEST",
            brief_input="Quà Tết cho cha mẹ",
            asset_ids=[asset["id"]],
            prompt_template_id=tmpl["id"],
            writer_provider=None,  # Chưa chốt model viết
            generated_caption="Bản nháp chờ duyệt",
            status="Chờ duyệt",
        )
        wf = runtime.store.create_workflow(
            "Luồng đăng thử 3 bài mẫu",
            graph={"version": 1, "nodes": [{"id": "n1", "type": "action_publish"}], "edges": []},
        )
        run = runtime.store.create_workflow_run(wf["id"], trigger_type="manual", dry_run=True)
        log = runtime.store.append_step_log(
            run["id"],
            "n1",
            "action_publish",
            status="ok",
            output_data={"dry_run": True},
        )

        self.assertEqual(len(runtime.store.list_assets()), 1)
        self.assertEqual(len(runtime.store.list_prompt_templates()), 1)
        self.assertEqual([d["id"] for d in runtime.store.list_drafts()], [mau["id"], draft["id"]])
        self.assertIsNone(draft["writer_provider"])
        self.assertEqual(len(runtime.store.list_workflows()), 1)
        self.assertEqual(len(runtime.store.list_step_logs(run["id"])), 1)
        self.assertEqual(log["status"], "ok")

        # Gắn draft_id và title cho bài mẫu 1 qua update_post
        updated_p1 = runtime.store.update_post(
            posts[0]["id"],
            {"title": "Bài mẫu 1", "draft_id": draft["id"], "approved_by": "anh_kiet"},
        )
        self.assertIsNotNone(updated_p1)
        self.assertEqual(updated_p1["draft_id"], draft["id"])
        self.assertEqual(updated_p1["approved_by"], "anh_kiet")

        # 3. Chạy thử 3 bài mẫu với DRY_RUN=true: 2 bài Đã duyệt -> Đã đăng (link dry-run), 1 bài Nháp giữ nguyên
        run1 = runtime.run_due_posts()
        self.assertTrue(run1["dry_run"])
        self.assertEqual(run1["due_count"], 2)

        after = {p["id"]: p for p in runtime.store.list_posts()}
        self.assertEqual(after[posts[0]["id"]]["status"], "Đã đăng")
        self.assertIn("facebook.com/dry-run/", after[posts[0]["id"]]["post_url"])
        self.assertEqual(after[posts[1]["id"]]["status"], "Đã đăng")
        self.assertIn("facebook.com/dry-run/", after[posts[1]["id"]]["post_url"])
        self.assertEqual(after[posts[2]["id"]]["status"], "Nháp")
        self.assertEqual(after[posts[2]["id"]]["post_url"], "")

        # Chạy lần 2 không đăng trùng
        run2 = runtime.run_due_posts()
        self.assertEqual(run2["due_count"], 0)


if __name__ == "__main__":
    unittest.main()
