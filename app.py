"""Điểm mở ứng dụng Upbase Đăng Bài: `python3 app.py`.

Chỉ dùng thư viện chuẩn Python 3. Mặc định DRY_RUN=true (chạy thử, không đăng thật).
Mã xử lý nằm trong thư mục `harness/`.
"""

from __future__ import annotations

import errno
import os
import sys

if sys.version_info < (3, 11):
    sys.exit("Cần Python 3.11 trở lên. Máy đang dùng Python %d.%d." % sys.version_info[:2])

from harness.config import BASE_DIR, load_dotenv
from harness.hen_gio import BoHenGio
from harness.runtime import AppRuntime
from harness.web.may_chu import create_server

__all__ = ["AppRuntime", "create_server", "main"]


def main() -> None:
    load_dotenv(BASE_DIR / ".env")
    host = os.environ.get("APP_HOST", "127.0.0.1")
    try:
        port = int(os.environ.get("APP_PORT", "").strip() or 8787)
    except ValueError:
        sys.exit("APP_PORT phải là một số, ví dụ 8787.")
    runtime = AppRuntime()
    try:
        server = create_server(host, port, runtime)
    except (OSError, OverflowError) as exc:
        if getattr(exc, "errno", None) == errno.EADDRINUSE:
            sys.exit(
                f"Cổng {port} đang có chương trình khác dùng. Có thể ứng dụng đã mở sẵn: thử vào http://{host}:{port}\n"
                f"Muốn mở thêm bản nữa thì đổi cổng: đặt APP_PORT={port + 1} trong file .env, "
                f"hoặc chạy APP_PORT={port + 1} ./chay-app.sh"
            )
        sys.exit(f"Không mở được địa chỉ {host}:{port}: {exc}")
    runtime.khoi_dong()
    hen_gio = BoHenGio(runtime)
    mode_text = "CHẠY THỬ (DRY_RUN=true, không đăng thật)" if runtime.dry_run else "ĐĂNG THẬT (Meta Graph API)"
    print(f"Upbase Đăng Bài đang chạy tại: http://{host}:{port}")
    print(f"Chế độ hiện tại: {mode_text}")
    print("Hẹn giờ: tự đăng bài Đã duyệt khi đến giờ (kiểm tra mỗi 20 giây).")
    print("Nhấn Ctrl+C để dừng.", flush=True)
    hen_gio.bat_dau()
    runtime.bo_dung.bat_dau()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nĐã dừng ứng dụng.")
    finally:
        hen_gio.dung()
        runtime.bo_dung.dung()
        server.server_close()


if __name__ == "__main__":
    main()
