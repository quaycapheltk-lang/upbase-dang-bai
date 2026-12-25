"""Khuôn chung cho một bước: mô tả, ô cấu hình, ngữ cảnh và kết quả."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Truong:
    """Một ô cấu hình của bước. `kieu`: text | number | bool | select."""

    ten: str
    nhan: str
    kieu: str = "text"
    mac_dinh: Any = ""
    lua_chon: tuple[tuple[str, str], ...] = ()
    nho_nhat: int = 0
    lon_nhat: int = 1_000_000

    def chuan_hoa(self, value: Any) -> Any:
        if value is None:
            return self.mac_dinh
        if self.kieu == "bool":
            if not isinstance(value, bool):
                raise ValueError(f"“{self.nhan}” phải là bật hoặc tắt.")
            return value
        if self.kieu == "number":
            try:
                number = int(value)
            except (TypeError, ValueError):
                raise ValueError(f"“{self.nhan}” phải là số nguyên.") from None
            if not self.nho_nhat <= number <= self.lon_nhat:
                raise ValueError(f"“{self.nhan}” phải từ {self.nho_nhat} đến {self.lon_nhat}.")
            return number
        text = str(value).strip()
        if self.kieu == "select" and text not in {k for k, _ in self.lua_chon}:
            raise ValueError(f"“{self.nhan}” có lựa chọn không hợp lệ: {text}")
        if len(text) > 2000:
            raise ValueError(f"“{self.nhan}” dài quá 2000 ký tự.")
        return text

    def mo_ta_json(self) -> dict[str, Any]:
        return {
            "ten": self.ten,
            "nhan": self.nhan,
            "kieu": self.kieu,
            "mac_dinh": self.mac_dinh,
            "lua_chon": [{"gia_tri": k, "nhan": v} for k, v in self.lua_chon],
            "nho_nhat": self.nho_nhat,
            "lon_nhat": self.lon_nhat,
        }


@dataclass
class NguCanh:
    """Dữ liệu chuyền từ bước này sang bước sau trong một lượt chạy."""

    runtime: Any
    dry_run: bool
    trigger: str = "manual"
    posts: list[dict[str, Any]] = field(default_factory=list)
    ket_qua_dang: list[dict[str, Any]] = field(default_factory=list)
    drafts: list[dict[str, Any]] = field(default_factory=list)

    def tom_tat(self) -> dict[str, Any]:
        return {
            "bai_dang_xet": [p["id"] for p in self.posts],
            "ket_qua_dang": len(self.ket_qua_dang),
            "ban_nhap_moi": [d["id"] for d in self.drafts],
        }


@dataclass
class KetQuaBuoc:
    """`thong_bao` hiện cho người dùng. Có `loi` thì bước bị báo lỗi nhưng quy trình vẫn đi tiếp.

    Muốn dừng cả quy trình thì để hàm chạy ném ngoại lệ.
    """

    thong_bao: str
    du_lieu: dict[str, Any] = field(default_factory=dict)
    loi: list[str] = field(default_factory=list)
    bo_qua: bool = False


@dataclass
class LoaiBuoc:
    loai: str
    ten: str
    mo_ta: str
    chay: Callable[[NguCanh, dict[str, Any]], KetQuaBuoc]
    truong: tuple[Truong, ...] = ()
    thu_tu: int = 100

    def chuan_hoa_cau_hinh(self, config: Any) -> dict[str, Any]:
        if config is not None and not isinstance(config, dict):
            raise ValueError("Cấu hình của bước phải là một đối tượng JSON.")
        return {t.ten: t.chuan_hoa((config or {}).get(t.ten)) for t in self.truong}

    def mo_ta_json(self) -> dict[str, Any]:
        return {
            "loai": self.loai,
            "ten": self.ten,
            "mo_ta": self.mo_ta,
            "truong": [t.mo_ta_json() for t in self.truong],
        }
