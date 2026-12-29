"""Bộ hẹn giờ cố định: tới giờ thì tự đăng các bài đã duyệt.

Không có màn hình cấu hình. Chỉ một luật, viết cứng trong mã: bài ở trạng thái
`Đã duyệt`, đã đến giờ, chưa có link và chưa bị giữ chỗ thì được đăng (hoặc chạy
thử khi ứng dụng đang ở chế độ chạy thử). Bộ đếm chạy trong tiến trình ứng dụng,
kiểm tra ngay khi mở và lặp lại mỗi `CHU_KY_GIAY` giây.

Tắt ứng dụng thì không có gì được đăng; mở lại ứng dụng sẽ đăng bù các bài đã quá giờ.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import threading
from typing import Any, Callable

CHU_KY_GIAY = 20.0


def bao_man_hinh(noi_dung: str) -> None:
    """Hiện thông báo của máy khi có bài lỗi, để không phải mở ứng dụng mới biết. Máy không có `notify-send` thì bỏ qua."""
    if lenh := shutil.which("notify-send"):
        try:
            subprocess.run([lenh, "-u", "critical", "-a", "Upbase Đăng Bài", "Bài hẹn giờ gặp lỗi", noi_dung[:300]], timeout=5, check=False)
        except (OSError, subprocess.SubprocessError):
            pass


class BoHenGio:
    def __init__(
        self,
        runtime: Any,
        *,
        chu_ky: float = CHU_KY_GIAY,
        ghi: Callable[[str], None] | None = None,
    ) -> None:
        self.runtime = runtime
        self.chu_ky = chu_ky
        self.ghi = ghi or (lambda dong: print(dong, file=sys.stderr, flush=True))
        self.bao = bao_man_hinh if ghi is None else self.ghi
        self._dung = threading.Event()
        self._luong: threading.Thread | None = None
        self._khoa = threading.Lock()  # mỗi lúc chỉ một lượt kiểm tra

    def chay_mot_luot(self) -> dict[str, Any] | None:
        """Kiểm tra một lần. Đang có lượt khác thì bỏ qua, lỗi thì ghi lại và để lượt sau chạy tiếp."""
        if not self._khoa.acquire(blocking=False):
            return None
        try:
            ket_qua = self.runtime.run_due_posts()
            if ket_qua["due_count"]:
                xong = sum(1 for x in ket_qua["processed"] if x["ok"])
                che_do = " (chạy thử)" if ket_qua["dry_run"] else ""
                self.ghi(f"[hẹn giờ] {ket_qua['checked_at']}: {xong}/{ket_qua['due_count']} bài được xử lý{che_do}")
                if hong := [x["error"] for x in ket_qua["processed"] if not x["ok"] and not x["skipped"]]:
                    self.bao(f"{len(hong)} bài chưa đăng được: {hong[0]}")
            return ket_qua
        except Exception as exc:  # không để một lỗi làm chết cả bộ hẹn giờ
            self.ghi(f"[hẹn giờ] lỗi lượt kiểm tra: {exc}")
            return None
        finally:
            self._khoa.release()

    def bat_dau(self) -> None:
        if self._luong is not None and self._luong.is_alive():
            return
        self._dung.clear()
        self._luong = threading.Thread(target=self._vong, name="hen-gio-dang-bai", daemon=True)
        self._luong.start()

    def _vong(self) -> None:
        while not self._dung.is_set():
            self.chay_mot_luot()
            self._dung.wait(self.chu_ky)

    def dung(self, cho_giay: float = 3.0) -> None:
        self._dung.set()
        if self._luong is not None:
            self._luong.join(timeout=cho_giay)
