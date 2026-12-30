"""Bộ dựng kế hoạch: chạy nền, làm từng ngày tới khi đủ bài và ảnh.

Việc còn lại nằm hết trong DB (`ke_hoach.trang_thai`, `ke_hoach_ngay.buoc`), bộ nhớ chỉ giữ những ngày đang làm dở.
Tắt máy giữa chừng thì mở lại làm tiếp, không vẽ lại ảnh đã có.
"""

from __future__ import annotations

import json
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from harness.ai_viet import tao_nguoi_viet
from harness.ai_viet.chon_anh import la_anh_ai, la_logo
from harness.ai_viet.gia_lap import DAU_GIA_LAP
from harness.ai_viet.khung import LoiAiViet
from harness.ai_viet.so_token import viec_ai
from harness.ke_hoach import loi_nhac
from harness.ke_hoach.kiem_tra import ghep_bai, soat_chu, sua_cau, sua_chinh_ta
from harness.ke_hoach.style import doc_ghim
from harness.ke_hoach.ve_anh import HetLuot, tao_tho_ve
from harness.store.thu_vien import THE_ANH_AI, THE_CHUA_DAT
from meta_client import la_video

VIET_CUNG_LUC, VE_CUNG_LUC = 3, 2
MOI_LUOT_LEN_Y = 10
TOI_DA_THU = 4
GIO_MAC_DINH = "09:00"
NHIP_GIAY = 15.0
CHO_HET_LUOT_PHUT = 30
MAU_HET_LUOT = re.compile(
    r"\b(?:429|usage limit|rate.limit(?:ed)?|too many requests|quota(?: exceeded)?|limit reached|hit your (?:[\w-]+ ){0,2}limit|hết lượt)\b", re.IGNORECASE,
)


def _sau(phut: float) -> str:
    return (datetime.now() + timedelta(minutes=phut)).strftime("%Y-%m-%d %H:%M:%S")


def _cho(kh: dict[str, Any], n: dict[str, Any]) -> str:
    """Bài của đợt gọi theo ngày; ảnh thử hay ảnh bài lẻ thì gọi theo nội dung."""
    return f"Bài ngày {n['ngay'][8:10]}/{n['ngay'][5:7]}" if "id" in kh else f"Ảnh riêng: {n['chu_de']}"


def _het_luot(exc: Exception) -> bool:
    return isinstance(exc, HetLuot) or (isinstance(exc, LoiAiViet) and bool(MAU_HET_LUOT.search(str(exc))))


class BoDung:
    def __init__(self, runtime: Any, *, tho_ve: Any = None) -> None:
        self.rt, self.store, self.tho_ve = runtime, runtime.store, tho_ve
        self._viet = ThreadPoolExecutor(VIET_CUNG_LUC, "viet")
        self._ve = ThreadPoolExecutor(VE_CUNG_LUC, "ve")
        self._dang_lam: dict[tuple[str, int], int] = {}  # việc đã giao -> lúc bắt đầu làm (giây), 0 là còn xếp hàng
        self._khoa = threading.Lock()
        self._goi = threading.Event()
        self._dung = False
        self._luong: threading.Thread | None = None
        self._ve_rieng: dict[int, dict[str, Any]] = {}
        self._so_ve_rieng = 0

    # Vòng chạy -----------------------------------------------------------------

    def bat_dau(self) -> None:
        if self._luong is None:
            self._luong = threading.Thread(target=self._vong, name="dung-ke-hoach", daemon=True)
            self._luong.start()

    def danh_thuc(self) -> None:
        self._goi.set()

    def dung(self) -> None:
        self._dung = True
        self._goi.set()
        for be in (self._viet, self._ve):
            be.shutdown(wait=False, cancel_futures=True)

    def _vong(self) -> None:
        while not self._dung:
            self._goi.clear()
            try:
                self.quet()
            except Exception as exc:  # noqa: BLE001  một lỗi không được làm chết bộ dựng
                print(f"[dựng kế hoạch] lỗi: {exc}", file=sys.stderr, flush=True)
            self._goi.wait(NHIP_GIAY)

    def quet(self) -> None:
        for kh in self.store.ds_ke_hoach():
            if kh["trang_thai"] == "len_y":
                self._giao(self._viet, ("ke_hoach", kh["id"]), self.len_y, kh["id"])
        for n in self.store.viec_dang_cho():
            be, viec = (self._viet, self.viet) if n["buoc"] == "viet" else (self._ve, self.ve)
            self._giao(be, ("ngay", n["id"]), viec, n["id"])

    def _giao(self, be: ThreadPoolExecutor, khoa: tuple[str, int], viec: Any, ma: int) -> None:
        with self._khoa:
            if khoa in self._dang_lam or self._dung:
                return
            self._dang_lam[khoa] = 0

        def chay() -> None:
            with self._khoa:
                self._dang_lam[khoa] = int(time.time())
            try:
                viec(ma)
            except Exception as exc:  # noqa: BLE001
                print(f"[dựng kế hoạch] {khoa}: {exc}", file=sys.stderr, flush=True)
            finally:
                with self._khoa:
                    self._dang_lam.pop(khoa, None)
                self.danh_thuc()

        try:
            be.submit(chay)
        except RuntimeError:
            with self._khoa:
                self._dang_lam.pop(khoa, None)

    def dang_lam(self) -> dict[int, int]:
        """Mã các ngày AI đang làm thật sự, kèm lúc bắt đầu."""
        with self._khoa:
            return {ma: luc for (loai, ma), luc in self._dang_lam.items() if loai == "ngay" and luc}

    # Vẽ một ảnh riêng: ảnh thử style trước khi chạy cả đợt, hoặc ảnh cho bài lẻ ------

    def ve_rieng(self, gu: dict[str, Any], n: dict[str, Any], goc: list[Path], *, ten: str) -> int:
        """Vẽ nền, trả mã để hỏi lại. Ảnh nằm trong kho với tên `ten`; còn mã thì chỉ trong bộ nhớ, tắt ứng dụng là mất."""
        with self._khoa:
            if self._dung:
                raise ValueError("Ứng dụng đang tắt.")
            if sum(v["trang_thai"] == "dang_ve" for v in self._ve_rieng.values()) >= 3:
                raise ValueError("Đang vẽ 3 ảnh rồi, chờ một ảnh xong đã.")
            # Mã theo đồng hồ để mở lại ứng dụng không trùng mã cũ mà trang còn đang hỏi.
            ma = max(max(self._ve_rieng, default=0) + 1, int(time.time() * 1000))
            self._so_ve_rieng += 1
            self._ve_rieng[ma] = {"trang_thai": "dang_ve", "image_ref": "", "canh_bao": "", "loi": ""}
            for cu in sorted(self._ve_rieng)[:-20]:
                self._ve_rieng.pop(cu)

        def chay() -> None:
            try:
                ref, them = self._ve_va_soat({"gu": gu, "ten_anh": ten}, n, goc, so_ghim=len(goc))
                if not ref:
                    kq = {"trang_thai": "loi", "loi": them}
                else:
                    kq = {"trang_thai": "xong", "image_ref": ref, "canh_bao": them}
            except Exception as exc:  # noqa: BLE001
                kq = {"trang_thai": "loi", "loi": "AI tạm hết lượt vẽ, thử lại sau." if _het_luot(exc) else str(exc)[:400]}
            with self._khoa:
                self._ve_rieng[ma] = {**self._ve_rieng.get(ma, {}), **kq}

        self._ve.submit(chay)
        return ma

    def so_anh_rieng(self) -> int:
        """Số lượt đã vẽ riêng, để xoay màu phụ giữa các lần."""
        with self._khoa:
            return self._so_ve_rieng

    def xem_ve_rieng(self, ma: int) -> dict[str, Any] | None:
        with self._khoa:
            kq = self._ve_rieng.get(ma)
            return dict(kq) if kq else None

    # Bước 1: chia chiến lược thành ý từng ngày ----------------------------------

    def len_y(self, kh_id: int) -> None:
        kho = [a for a in self.store.list_assets() if a["local_path"] and not la_logo(a) and not la_anh_ai(a) and not la_video(a["local_path"])]
        truot = 0
        while not self._dung:
            kh = self.store.get_ke_hoach(kh_id)
            if kh is None or kh["trang_thai"] != "len_y":
                return
            tat_ca = self.store.ngay_cua_ke_hoach(kh_id)
            con = [n for n in tat_ca if not n["chu_de"]][:MOI_LUOT_LEN_Y]
            if not con:
                break
            if con[0]["hen_lai"] > _sau(0):
                return
            chon = set(kh["gu"]["san_pham_ids"])
            san_pham = [a for a in kho if not chon or a["id"] in chon]
            try:
                y, gio = self._hoi_len_y(kh, con, [n["chu_de"] for n in tat_ca if n["chu_de"]], san_pham)
                if not y:
                    raise ValueError("AI không trả ngày nào.")
            except Exception as exc:  # noqa: BLE001
                if _het_luot(exc):
                    self._cho_het_luot(con)
                    return
                truot += 1
                if truot >= TOI_DA_THU:
                    for n in con:
                        self.store.sua_ngay(n["id"], {"loi": f"Chưa lên được ý: {exc}"}, phien=n["phien"])
                    self.store.dat_trang_thai_ke_hoach(kh_id, "loi")
                    return
                continue
            truot = 0
            for n in con:
                ghim = self._ghim(kh, n)
                if ghim is not None and n["ngay"] in y:
                    y[n["ngay"]]["anh_goc_json"] = json.dumps(ghim)
            if not kh["gio"]:
                kh["gio"] = gio or GIO_MAC_DINH
                self.store.dat_trang_thai_ke_hoach(kh_id, "len_y", gio=kh["gio"])
            for n in con:
                if n["ngay"] in y:
                    self.store.sua_ngay(n["id"], {**y[n["ngay"]], "loi": ""}, phien=n["phien"])
        if self._dung:
            return
        gio_chung = kh["gio"] or GIO_MAC_DINH
        for n in self.store.ngay_cua_ke_hoach(kh_id):
            if not n["gio"]:
                self.store.sua_ngay(n["id"], {"gio": gio_chung}, phien=n["phien"])
        # Tinh chỉnh: dừng cho người dùng chỉnh ý từng ngày rồi mới tốn lượt viết và vẽ.
        tinh_chinh = kh["che_do"] == "tinh_chinh"
        self.store.chuyen_buoc(kh_id, "len_y", "chot_y" if tinh_chinh else "viet")
        self.store.dat_trang_thai_ke_hoach(kh_id, "cho_chot" if tinh_chinh else "dang_dung")

    @staticmethod
    def _ghim(kh: dict[str, Any], n: dict[str, Any]) -> list[int] | None:
        """Sản phẩm người dùng ghim cho ngày này. None là để AI tự chọn ảnh trong kho."""
        rieng = doc_ghim(n["ghim_json"])
        return rieng if rieng is not None else kh["gu"].get("ghim_ids") or None

    def _hoi_len_y(self, kh: dict, con: list[dict], da_co: list[str], san_pham: list[dict]) -> tuple[dict, str]:
        ten, ai = tao_nguoi_viet()
        if ten == "gia_lap":
            anh = [a["id"] for a in san_pham] or [0]
            return {
                n["ngay"]: {
                    "chu_de": f"{DAU_GIA_LAP} Ý mẫu {len(da_co) + i + 1}", "goc": n["dan_do"] or "Góc viết mẫu", "canh": "Cảnh mẫu",
                    "chu_tren_anh": "Chữ mẫu", "anh_goc_json": json.dumps([a for a in [anh[i % len(anh)]] if a]),
                } for i, n in enumerate(con)
            }, ""
        with viec_ai(self.store, "Lên ý", kh["ten"]):
            return loi_nhac.doc_len_y(ai.hoi(loi_nhac.len_y(kh, con, da_co, san_pham)), con, {a["id"] for a in san_pham})

    # Bước 2: viết chữ -----------------------------------------------------------

    def viet(self, ngay_id: int) -> None:
        n = self.store.get_ngay(ngay_id)
        kh = self.store.get_ke_hoach(n["ke_hoach_id"]) if n else None
        if kh is None or n["buoc"] != "viet":
            return
        bai_khac = tuple(x["noi_dung"] for x in self.store.ngay_cua_ke_hoach(kh["id"]) if x["noi_dung"].strip() and x["id"] != ngay_id)
        khac = [x.strip().splitlines()[0][:120] for x in bai_khac]
        nguon = "\n".join((kh["chien_luoc"], n["dan_do"], n["yeu_cau"], n["goc"] if kh["che_do"] == "tinh_chinh" else ""))
        try:
            ten, ai = tao_nguoi_viet()
            nhac, sua = loi_nhac.viet_bai(kh, n, khac[-8:]), ""
            for lan in range(3):
                with viec_ai(self.store, "Viết bài", f"{_cho(kh, n)}{f', viết lại lần {lan}' if lan else ''}"):
                    bai = ai.viet(nhac + (f"\n\nBản vừa rồi chưa đạt, viết lại và {sua}." if sua else ""))
                chu = ghep_bai(bai.caption, bai.cta, bai.hashtags)
                sua = soat_chu(chu, nguon, () if ten == "gia_lap" else bai_khac)
                if not sua:
                    break
            if ten != "gia_lap" and not sua:
                with viec_ai(self.store, "Soát chữ", _cho(kh, n)):
                    chu = self._bien_tap(ai, chu, nguon)
        except Exception as exc:  # noqa: BLE001
            self._hong(n, exc)
            return
        # Đã có ảnh và chỉ nhờ viết lại chữ thì giữ ảnh, đỡ tốn lượt vẽ.
        self.store.sua_ngay(
            ngay_id,
            {"noi_dung": chu, "yeu_cau": "", "buoc": "xong" if n["image_ref"] else "ve", "loi": "", "lan_thu": 0, "hen_lai": "",
             "canh_bao": f"Cần đọc lại chữ: {sua}" if sua else ""},
            phien=n["phien"],
        )

    @staticmethod
    def _bien_tap(ai: Any, chu: str, nguon: str) -> str:
        """Sửa chữ gõ sai và câu tối nghĩa. Lượt này hỏng thì giữ nguyên bài, không bắt viết lại."""
        try:
            tu, cau = loi_nhac.doc_bien_tap(ai.hoi(loi_nhac.bien_tap(chu)))
        except Exception as exc:  # noqa: BLE001
            print(f"[dựng kế hoạch] chưa biên tập được: {exc}", file=sys.stderr, flush=True)
            return chu
        moi = sua_cau(chu, cau)
        return sua_chinh_ta(chu if soat_chu(moi, nguon) else moi, tu)

    # Bước 3: vẽ ảnh, soát, đóng logo --------------------------------------------

    def ve(self, ngay_id: int) -> None:
        n = self.store.get_ngay(ngay_id)
        kh = self.store.get_ke_hoach(n["ke_hoach_id"]) if n else None
        if kh is None or n["buoc"] != "ve":
            return
        gu = kh["gu"]
        ghim = self._ghim(kh, n) or []
        goc = [
            a for i in (ghim or json.loads(n["anh_goc_json"]))
            if (a := self.store.get_asset(i)) and a["local_path"] and (self.rt.uploads_dir / a["local_path"]).is_file()
        ]
        if len(goc) < len(ghim):
            self.store.sua_ngay(ngay_id, {"buoc": "loi", "loi": "Ảnh sản phẩm đã ghim không còn trong kho. Chọn lại sản phẩm rồi vẽ."}, phien=n["phien"])
            return
        canh_bao = n["canh_bao"] if n["canh_bao"].startswith("Cần đọc lại chữ") else ""
        try:
            if gu["cach_ve"] == "kho":
                ref = goc[0]["local_path"] if goc else ""
                them = "" if ref else "Kho chưa có ảnh hợp ngày này, hãy chọn ảnh."
            else:
                ref, them = self._ve_va_soat(kh, n, [self.rt.uploads_dir / a["local_path"] for a in goc], so_ghim=len(ghim))
                if not ref and goc:
                    ref, them = goc[0]["local_path"], f"{them} Đang dùng ảnh gốc trong kho."
        except Exception as exc:  # noqa: BLE001
            self._hong(n, exc)
            return
        self.store.sua_ngay(
            ngay_id,
            {"image_ref": ref, "buoc": "xong", "yeu_cau": "", "loi": "", "lan_thu": 0, "hen_lai": "", "canh_bao": " ".join(x for x in (canh_bao, them) if x)},
            phien=n["phien"],
        )

    def _ve_va_soat(self, kh: dict, n: dict, goc: list[Path], *, so_ghim: int = 0) -> tuple[str, str]:
        """Vẽ tối đa 2 lần. Không lần nào đạt thì trả tên rỗng kèm lý do."""
        from harness.ke_hoach.dong_logo import dong_logo

        gu, tho = kh["gu"], self.tho_ve or tao_tho_ve()
        sua = n["yeu_cau"]
        for _ in range(2):
            with viec_ai(self.store, "Vẽ ảnh", _cho(kh, n)):
                anh = tho.ve(loi_nhac.ve_anh(kh, n, co_anh_goc=bool(goc), sua=sua, so_ghim=so_ghim), goc)
            ref = self.rt.save_uploaded_image(f"ke-hoach-{n['ngay']}.png", anh)
            tep = self.rt.uploads_dir / ref
            nhac = ""
            try:
                with viec_ai(self.store, "Soát ảnh", _cho(kh, n)):
                    tra_loi = tho.soat(loi_nhac.soat_anh(n, so_anh_goc=len(goc), co_chu=gu["co_chu"], so_ghim=so_ghim), [tep, *goc])
                dat, ly_do = loi_nhac.doc_soat_anh(tra_loi)
            except LoiAiViet as exc:  # ảnh đã vẽ xong thì giữ, chỉ nhắc người dùng xem
                dat, nhac = True, f"Chưa tự soát được ảnh ({exc}), hãy xem lại."
            if dat:
                logo = self.store.get_asset(gu["logo_id"]) if gu["logo_id"] else None
                if logo is not None:
                    try:
                        tep.write_bytes(dong_logo(anh, (self.rt.uploads_dir / logo["local_path"]).read_bytes(), gu["vi_tri_logo"], gu["co_logo"]))
                    except Exception as exc:  # noqa: BLE001  lỗi logo không được làm mất ảnh vừa vẽ
                        nhac = f"Chưa đóng được logo: {exc}"
            # Ảnh nào vẽ ra cũng vào kho để xem lại và dùng lại, kể cả ảnh chưa đạt.
            ten = kh.get("ten_anh") or f"{n['ngay'][8:10]}/{n['ngay'][5:7]} {n['chu_de']}"
            self.store.create_asset(ten[:200], local_path=ref, product_tag=THE_ANH_AI if dat else f"{THE_ANH_AI}, {THE_CHUA_DAT}", notes="" if dat else ly_do[:400])
            if dat:
                return ref, nhac
            sua = ly_do
        return "", f"Ảnh vẽ chưa đạt: {sua}"

    def _hong(self, n: dict[str, Any], exc: Exception) -> None:
        if _het_luot(exc):
            self._cho_het_luot([n])
            return
        lan = n["lan_thu"] + 1
        het = lan >= TOI_DA_THU
        self.store.sua_ngay(
            n["id"],
            {"lan_thu": lan, "loi": str(exc)[:400], "buoc": "loi" if het else n["buoc"], "hen_lai": "" if het else _sau(2 ** lan / 2)},
            phien=n["phien"],
        )

    def _cho_het_luot(self, ngay: list[dict[str, Any]]) -> None:
        hen_lai = _sau(CHO_HET_LUOT_PHUT)
        loi = f"AI tạm hết lượt dùng, tự thử lại sau {CHO_HET_LUOT_PHUT} phút"
        for n in ngay:
            self.store.sua_ngay(n["id"], {"loi": loi, "hen_lai": hen_lai}, phien=n["phien"])
