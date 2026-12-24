"""Các bước kéo thả của quy trình.

Muốn thêm bước mới: tạo một file trong thư mục này, khai báo `BUOC = LoaiBuoc(...)`.
Ứng dụng tự tìm file, tự vẽ ô cấu hình trên giao diện; không phải sửa file nào khác.
"""

from __future__ import annotations

import importlib
import pkgutil

from harness.buoc.khung import LoaiBuoc


def _nap() -> dict[str, LoaiBuoc]:
    found: dict[str, LoaiBuoc] = {}
    for info in pkgutil.iter_modules(__path__):
        buoc = getattr(importlib.import_module(f"{__name__}.{info.name}"), "BUOC", None)
        if buoc is None:
            continue
        if buoc.loai in found:
            raise RuntimeError(f"Hai bước trùng mã loại: {buoc.loai}")
        found[buoc.loai] = buoc
    return dict(sorted(found.items(), key=lambda item: item[1].thu_tu))


CAC_BUOC = _nap()
