"""Khung nhỏ cho API: khai báo đường dẫn, yêu cầu và phản hồi."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from http import HTTPStatus
from typing import Any


class LoiApi(Exception):
    def __init__(self, message: str, status: int = HTTPStatus.BAD_REQUEST) -> None:
        super().__init__(message)
        self.status = status


def khong_tim_thay(ten: str) -> LoiApi:
    return LoiApi(f"Không tìm thấy {ten}.", HTTPStatus.NOT_FOUND)


@dataclass
class YeuCau:
    runtime: Any
    params: tuple[str, ...]
    content_type: str
    body: bytes

    @property
    def id(self) -> int:
        return int(self.params[0])

    def json(self) -> dict[str, Any]:
        data = json.loads(self.body.decode("utf-8") or "{}")
        if not isinstance(data, dict):
            raise ValueError("Dữ liệu gửi lên phải là một đối tượng JSON.")
        return data


@dataclass
class PhanHoi:
    data: Any = None
    status: int = HTTPStatus.OK
    raw: bytes | None = None
    content_type: str = "application/json; charset=utf-8"
    headers: dict[str, str] = field(default_factory=dict)

    def to_bytes(self) -> bytes:
        return self.raw if self.raw is not None else json.dumps(self.data, ensure_ascii=False).encode("utf-8")


# (phương thức, mẫu đường dẫn regex, hàm xử lý)
Duong = tuple[str, str, Callable[[YeuCau], PhanHoi]]
