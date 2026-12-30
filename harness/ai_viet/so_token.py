"""Sổ token: mỗi lượt gọi AI ghi một dòng, để biết Agent đã làm gì và tốn bao nhiêu.

Nơi giao việc mở `viec_ai(store, "Viết bài", "30/12")`. Hàm gọi AI gắn `@dem_luot("codex")` và khai số bằng `khai_token`.
Con số lấy từ chính công cụ AI trả về, không ước lượng. Không báo thì để trống.
"""

from __future__ import annotations

import functools
import sys
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

_viec: ContextVar[tuple[Any, str, str] | None] = ContextVar("viec_ai", default=None)
_so: ContextVar[dict[str, Any] | None] = ContextVar("so_token", default=None)


@contextmanager
def viec_ai(store: Any, viec: str, cho: str = "") -> Iterator[None]:
    the = _viec.set((store, viec, cho))
    try:
        yield
    finally:
        _viec.reset(the)


def khai_token(*, vao: Any = None, ra: Any = None, model: str = "") -> None:
    """`vao` gồm cả phần đọc lại từ bộ nhớ đệm. Giá trị lạ thì bỏ qua."""
    so = _so.get()
    if so is not None:
        so |= {"vao": _so_nguyen(vao), "ra": _so_nguyen(ra), "model": str(model or "")[:80]}


def _so_nguyen(x: Any) -> int | None:
    return x if isinstance(x, int) and not isinstance(x, bool) and x >= 0 else None


def cong(*cac_so: Any) -> int | None:
    """Cộng các số có mặt. Không có số nào thì trả None, để không ghi nhầm thành 0."""
    co = [n for x in cac_so if (n := _so_nguyen(x)) is not None]
    return sum(co) if co else None


def dem_luot(may: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    def boc(ham: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(ham)
        def chay(*args: Any, **kwargs: Any) -> Any:
            viec = _viec.get()
            if viec is None:
                return ham(*args, **kwargs)
            so: dict[str, Any] = {"vao": None, "ra": None, "model": ""}
            the, dau, loi = _so.set(so), time.monotonic(), ""
            try:
                return ham(*args, **kwargs)
            except Exception as exc:
                loi = str(exc)[:300] or type(exc).__name__
                raise
            finally:
                _so.reset(the)
                store, ten, cho = viec
                try:
                    store.ghi_luot_ai(viec=ten, cho=cho, may=may, giay=round(time.monotonic() - dau, 1), loi=loi, **so)
                except Exception as exc:  # noqa: BLE001  ghi sổ hỏng không được làm hỏng bài
                    print(f"[sổ token] chưa ghi được: {exc}", file=sys.stderr, flush=True)
        return chay
    return boc
