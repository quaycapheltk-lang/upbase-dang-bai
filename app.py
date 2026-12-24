"""Điểm mở ứng dụng Upbase Đăng Bài: `python3 app.py`.

Chỉ dùng thư viện chuẩn Python 3. Mặc định DRY_RUN=true (chạy thử, không đăng thật).
Mã xử lý nằm trong thư mục `harness/`.
"""

from __future__ import annotations

import os

from harness.config import BASE_DIR, load_dotenv
from harness.runtime import AppRuntime
from harness.web.may_chu import create_server

__all__ = ["AppRuntime", "create_server", "main"]


def main() -> None:
    load_dotenv(BASE_DIR / ".env")
    host = os.environ.get("APP_HOST", "127.0.0.1")
    port = int(os.environ.get("APP_PORT", "8787"))
    runtime = AppRuntime()
    server = create_server(host, port, runtime)
    runtime.khoi_dong()
    mode_text = "CHẠY THỬ (DRY_RUN=true, không đăng thật)" if runtime.dry_run else "ĐĂNG THẬT (Meta Graph API)"
    print(f"Upbase Đăng Bài đang chạy tại: http://{host}:{port}")
    print(f"Chế độ hiện tại: {mode_text}")
    print("Nhấn Ctrl+C để dừng.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nĐã dừng ứng dụng.")
    finally:
        runtime.hen_gio.dung()
        server.server_close()


if __name__ == "__main__":
    main()
