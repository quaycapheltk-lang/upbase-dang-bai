"""Migration SQLite cho Harness Đăng bài Tự động (Bước 1).

Nguyên tắc:
- Chỉ thêm mới (additive-only): giữ nguyên bảng `posts` cũ và toàn bộ dữ liệu sẵn có.
- Chỉ thêm cột mới có giá trị mặc định vào `posts` nếu cột chưa tồn tại.
- Chạy lặp lại nhiều lần (idempotent) không lỗi và không mất dữ liệu.
- Không kết nối Notion, không gọi mạng ngoài.
"""

from __future__ import annotations

import sqlite3
import sys
from datetime import datetime
from pathlib import Path

MIGRATION_VERSION = "001_harness_core_tables"

POSTS_EXTRA_COLUMNS: tuple[tuple[str, str], ...] = (
    ("title", "TEXT NOT NULL DEFAULT ''"),
    ("channel", "TEXT NOT NULL DEFAULT 'facebook_page'"),
    ("draft_id", "INTEGER DEFAULT NULL"),
    ("approved_by", "TEXT NOT NULL DEFAULT ''"),
    ("idempotency_key", "TEXT NOT NULL DEFAULT ''"),
    ("notion_page_id", "TEXT NOT NULL DEFAULT ''"),
    ("notion_synced_at", "TEXT NOT NULL DEFAULT ''"),
)

# Lần gần nhất hai bên khớp nhau, để biết sau đó bên nào đã sửa.
DRAFTS_EXTRA_COLUMNS: tuple[tuple[str, str], ...] = (("notion_snapshot", "TEXT NOT NULL DEFAULT ''"),)

NEW_TABLES_SQL: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS schema_migrations (
        version TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        applied_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS posts (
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
    """,
    """
    CREATE TABLE IF NOT EXISTS assets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        asset_type TEXT NOT NULL DEFAULT 'image',
        local_path TEXT NOT NULL DEFAULT '',
        external_url TEXT NOT NULL DEFAULT '',
        product_tag TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS prompt_templates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        purpose TEXT NOT NULL DEFAULT '',
        system_prompt TEXT NOT NULL DEFAULT '',
        user_template TEXT NOT NULL DEFAULT '',
        version TEXT NOT NULL DEFAULT 'v1',
        is_active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS content_drafts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        brief_title TEXT NOT NULL,
        brief_input TEXT NOT NULL DEFAULT '',
        asset_ids_json TEXT NOT NULL DEFAULT '[]',
        prompt_template_id INTEGER DEFAULT NULL,
        writer_provider TEXT DEFAULT NULL,
        generated_caption TEXT NOT NULL DEFAULT '',
        generated_hashtags TEXT NOT NULL DEFAULT '',
        generated_cta TEXT NOT NULL DEFAULT '',
        review_note TEXT NOT NULL DEFAULT '',
        reviewer TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'Ý tưởng',
        notion_page_id TEXT NOT NULL DEFAULT '',
        notion_synced_at TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (prompt_template_id) REFERENCES prompt_templates(id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS workflows (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT NOT NULL DEFAULT '',
        is_active INTEGER NOT NULL DEFAULT 1,
        graph_json TEXT NOT NULL DEFAULT '{"version":1,"nodes":[],"edges":[]}',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS workflow_runs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        workflow_id INTEGER NOT NULL,
        trigger_type TEXT NOT NULL DEFAULT 'manual',
        dry_run INTEGER NOT NULL DEFAULT 1,
        status TEXT NOT NULL DEFAULT 'running',
        started_at TEXT NOT NULL,
        finished_at TEXT NOT NULL DEFAULT '',
        summary_json TEXT NOT NULL DEFAULT '{}',
        FOREIGN KEY (workflow_id) REFERENCES workflows(id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS step_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        run_id INTEGER NOT NULL,
        node_id TEXT NOT NULL,
        node_type TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'ok',
        input_json TEXT NOT NULL DEFAULT '{}',
        output_json TEXT NOT NULL DEFAULT '{}',
        error_message TEXT NOT NULL DEFAULT '',
        duration_ms INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL,
        FOREIGN KEY (run_id) REFERENCES workflow_runs(id)
    )
    """,
)


THEO_DOI_SQL = (
    """CREATE TABLE IF NOT EXISTS post_metrics (
        post_id INTEGER PRIMARY KEY,
        post_url TEXT NOT NULL,
        views INTEGER, reactions INTEGER, comments INTEGER, shares INTEGER,
        fetched_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS agent_notes (
        id INTEGER PRIMARY KEY,
        source TEXT NOT NULL,
        note TEXT NOT NULL,
        draft_id INTEGER,
        created_at TEXT NOT NULL
    )""",
)


KE_HOACH_SQL = (
    """CREATE TABLE IF NOT EXISTS ke_hoach (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ten TEXT NOT NULL,
        che_do TEXT NOT NULL,
        chien_luoc TEXT NOT NULL,
        gio TEXT NOT NULL DEFAULT '',
        gu_json TEXT NOT NULL DEFAULT '{}',
        trang_thai TEXT NOT NULL DEFAULT 'len_y',
        mau TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )""",
    # `buoc` là việc kế tiếp của ngày đó, nên tắt máy giữa chừng thì mở lại làm tiếp đúng chỗ.
    # `phien` tăng mỗi lần người dùng sửa: kết quả AI của phiên cũ bị bỏ, không đè lên bản sửa.
    """CREATE TABLE IF NOT EXISTS ke_hoach_ngay (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ke_hoach_id INTEGER NOT NULL REFERENCES ke_hoach(id),
        ngay TEXT NOT NULL,
        gio TEXT NOT NULL DEFAULT '',
        dan_do TEXT NOT NULL DEFAULT '',
        dac_biet INTEGER NOT NULL DEFAULT 0,
        chu_de TEXT NOT NULL DEFAULT '',
        goc TEXT NOT NULL DEFAULT '',
        canh TEXT NOT NULL DEFAULT '',
        chu_tren_anh TEXT NOT NULL DEFAULT '',
        anh_goc_json TEXT NOT NULL DEFAULT '[]',
        noi_dung TEXT NOT NULL DEFAULT '',
        image_ref TEXT NOT NULL DEFAULT '',
        buoc TEXT NOT NULL DEFAULT 'len_y',
        yeu_cau TEXT NOT NULL DEFAULT '',
        canh_bao TEXT NOT NULL DEFAULT '',
        loi TEXT NOT NULL DEFAULT '',
        lan_thu INTEGER NOT NULL DEFAULT 0,
        hen_lai TEXT NOT NULL DEFAULT '',
        phien INTEGER NOT NULL DEFAULT 0,
        post_id INTEGER,
        style_id TEXT NOT NULL DEFAULT '',
        mau_phu TEXT NOT NULL DEFAULT '',
        ghim_json TEXT NOT NULL DEFAULT '',
        updated_at TEXT NOT NULL,
        UNIQUE (ke_hoach_id, ngay)
    )""",
)

# Nhãn màu của đợt; style, màu phụ và sản phẩm ghim của từng ngày.
# `ghim_json` rỗng nghĩa là theo sản phẩm ghim chung của đợt, "[]" là ngày này không ghim gì.
KE_HOACH_EXTRA_COLUMNS = (("mau", "TEXT NOT NULL DEFAULT ''"),)
KE_HOACH_NGAY_EXTRA_COLUMNS = (
    ("style_id", "TEXT NOT NULL DEFAULT ''"),
    ("mau_phu", "TEXT NOT NULL DEFAULT ''"),
    ("ghim_json", "TEXT NOT NULL DEFAULT ''"),
)


def _them_cot(conn: sqlite3.Connection, bang: str, cac_cot: tuple[tuple[str, str], ...]) -> None:
    co = {row[1] for row in conn.execute(f"PRAGMA table_info({bang})")}
    for ten, kieu in cac_cot:
        if ten not in co:
            conn.execute(f"ALTER TABLE {bang} ADD COLUMN {ten} {kieu}")


def _bo_khoa_moi_ngay_mot_bai(conn: sqlite3.Connection) -> None:
    """Bản cũ chỉ cho mỗi ngày một bài trên toàn bộ lịch. Dựng lại bảng để nhiều đợt chung một ngày."""
    khoa_ngay = any(
        idx[2] and [c[2] for c in conn.execute(f"PRAGMA index_info({idx[1]})")] == ["ngay"]
        for idx in conn.execute("PRAGMA index_list(ke_hoach_ngay)").fetchall()
    )
    if not khoa_ngay:
        return
    conn.commit()
    conn.execute("BEGIN IMMEDIATE")
    try:
        conn.execute("ALTER TABLE ke_hoach_ngay RENAME TO ke_hoach_ngay_cu")
        conn.execute(KE_HOACH_SQL[1])
        cot = ", ".join(row[1] for row in conn.execute("PRAGMA table_info(ke_hoach_ngay_cu)"))
        conn.execute(f"INSERT INTO ke_hoach_ngay ({cot}) SELECT {cot} FROM ke_hoach_ngay_cu")
        conn.execute("DROP TABLE ke_hoach_ngay_cu")
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def run_migrations(conn: sqlite3.Connection) -> dict[str, list[str]]:
    """Chạy migration an toàn, trả về danh sách bảng và cột đã thêm."""
    existing_tables_before = {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }

    for ddl in (*NEW_TABLES_SQL, *THEO_DOI_SQL, *KE_HOACH_SQL):
        conn.execute(ddl)
    _them_cot(conn, "ke_hoach", KE_HOACH_EXTRA_COLUMNS)
    _them_cot(conn, "ke_hoach_ngay", KE_HOACH_NGAY_EXTRA_COLUMNS)
    _bo_khoa_moi_ngay_mot_bai(conn)

    existing_post_cols = {
        row[1] for row in conn.execute("PRAGMA table_info(posts)").fetchall()
    }
    added_post_cols: list[str] = []
    for col_name, col_def in POSTS_EXTRA_COLUMNS:
        if col_name not in existing_post_cols:
            conn.execute(f"ALTER TABLE posts ADD COLUMN {col_name} {col_def}")
            added_post_cols.append(col_name)

    draft_cols = {row[1] for row in conn.execute("PRAGMA table_info(content_drafts)").fetchall()}
    for col_name, col_def in DRAFTS_EXTRA_COLUMNS:
        if col_name not in draft_cols:
            conn.execute(f"ALTER TABLE content_drafts ADD COLUMN {col_name} {col_def}")

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        """
        INSERT OR IGNORE INTO schema_migrations (version, name, applied_at)
        VALUES (?, ?, ?)
        """,
        (MIGRATION_VERSION, "Tạo 3 lớp DB Harness + mở rộng bảng posts", now),
    )
    conn.commit()

    existing_tables_after = {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }
    created_tables = sorted(existing_tables_after - existing_tables_before)
    all_tables = sorted(
        t for t in existing_tables_after if not t.startswith("sqlite_")
    )
    return {
        "created_tables": created_tables,
        "added_post_columns": added_post_cols,
        "all_tables": all_tables,
    }


def migrate_db_file(db_path: Path) -> dict[str, list[str]]:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        return run_migrations(conn)


if __name__ == "__main__":
    default_db = Path(__file__).resolve().parent / "data" / "posts.db"
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else default_db
    result = migrate_db_file(target)
    print(f"DB: {target}")
    print(f"All tables: {', '.join(result['all_tables'])}")
    print(f"Created tables: {', '.join(result['created_tables']) or '(none)'}")
    print(f"Added posts columns: {', '.join(result['added_post_columns']) or '(none)'}")
