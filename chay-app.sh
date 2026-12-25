#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
if ! command -v python3 >/dev/null; then
  echo "Chưa có Python. Cài Python 3.11 trở lên tại https://www.python.org/downloads/ rồi chạy lại." >&2
  exit 1
fi
echo "Đang mở Upbase Đăng Bài..."
exec python3 app.py
