"""API lịch tháng và kế hoạch nhiều ngày."""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta
from http import HTTPStatus
from pathlib import Path
from typing import Any

from db_migrations import ten_bo_style
from harness.ai_viet import tao_nguoi_viet
from harness.ai_viet.so_token import viec_ai
from harness.ai_viet.chon_anh import THE_ANH_AI, la_anh_ai, la_logo
from harness.ke_hoach import style as kieu
from harness.ke_hoach.doc_tep import doc_tep
from harness.ke_hoach.loi_nhac import TEN_GOC, dip_cua_ngay, gio_hop_le
from harness.store.ke_hoach import CHOT_Y, LEN_Y, LOI, VE, VIET, XONG, trang_thai_ngay
from harness.web.api_bai_dang import _parse_multipart
from harness.web.khung import Duong, LoiApi, PhanHoi, YeuCau, khong_tim_thay
from meta_client import LINK_CHAY_THU, la_video

TOI_DA_NGAY = 62
TOI_DA_CHIEN_LUOC = 40_000
TOI_DA_GHIM = 3
# Tên màu nhãn của đợt; mã màu thật nằm trong `:root` của chung.css.
MAU_NHAN = ("xanh", "cam", "la", "tim", "hong", "ngoc", "nau", "vang")
# Khoá trong form gu: (mặc định, độ dài tối đa).
GU_CHU = {"phong_cach": 200, "bo_cuc": 200, "khung_canh": 300, "kieu_chu": 200, "ghi_chu_anh": 1000, "tranh": 500, "giong_van": 500}


def _ngay(chu: Any) -> str:
    try:
        return date.fromisoformat(str(chu)).isoformat()
    except ValueError:
        raise ValueError(f"Ngày không hợp lệ: {str(chu)[:20]}") from None


def _gio(chu: Any, *, trong: bool = True) -> str:
    chu = str(chu or "").strip()
    if not chu and trong:
        return ""
    gio = gio_hop_le(chu)
    if not gio:
        raise ValueError("Giờ đăng phải dạng HH:MM, ví dụ 19:30.")
    return gio


def _kho_san_pham(rt: Any) -> dict[int, dict[str, Any]]:
    """Ảnh thật dùng được làm sản phẩm: không phải logo, video hay ảnh AI vẽ."""
    return {
        a["id"]: a for a in rt.store.list_assets()
        if a["local_path"] and not la_logo(a) and not la_anh_ai(a) and not la_video(a["local_path"])
    }


def _doc_ghim(rt: Any, vao: Any) -> list[int]:
    if not isinstance(vao, list):
        return []
    ids = list(dict.fromkeys(i for i in vao if type(i) is int))
    if not ids:
        return []
    kho = _kho_san_pham(rt)
    if any(i not in kho for i in ids):
        raise ValueError("Có sản phẩm ghim không còn trong kho ảnh. Hãy chọn lại.")
    if len(ids) > TOI_DA_GHIM:
        raise ValueError(f"Mỗi ảnh ghim tối đa {TOI_DA_GHIM} sản phẩm, nhiều hơn AI dễ vẽ sai. Hãy bỏ bớt.")
    return ids


def _doc_gu(rt: Any, vao: Any) -> dict[str, Any]:
    vao = vao if isinstance(vao, dict) else {}
    gu: dict[str, Any] = {k: str(vao.get(k) or "").strip()[:dai] for k, dai in GU_CHU.items()}
    mau = vao.get("mau") if isinstance(vao.get("mau"), list) else []
    gu["mau"] = [str(m).strip()[:40] for m in mau if str(m).strip()][:6]
    gu["cach_ve"] = "kho" if vao.get("cach_ve") == "kho" else "codex"
    gu["ti_le"] = "4:5" if vao.get("ti_le") == "4:5" else "1:1"
    gu["co_chu"] = vao.get("co_chu") is not False
    vi_tri = vao.get("vi_tri_logo")
    gu["vi_tri_logo"] = vi_tri if isinstance(vi_tri, str) and vi_tri in TEN_GOC else "tren-trai"
    co_logo_vao = vao.get("co_logo")
    co_logo_map = {"nho": 0.14, "vua": 0.2, "lon": 0.26, 0.14: 0.14, 0.2: 0.2, 0.26: 0.26}
    gu["co_logo"] = co_logo_map.get(co_logo_vao, 0.2) if isinstance(co_logo_vao, (str, int, float)) and not isinstance(co_logo_vao, bool) else 0.2
    kho = {a["id"]: a for a in rt.store.list_assets() if a["local_path"]}
    logo_id = vao.get("logo_id")
    logo = kho.get(logo_id) if type(logo_id) is int else None
    if logo is not None and not logo["local_path"].lower().endswith(".png"):
        raise ValueError("Logo cần là file PNG nền trong suốt.")
    gu["logo_id"] = logo["id"] if logo else 0
    gu["styles"] = kieu.doc_ds_style(vao.get("styles"))
    gu["ghim_ids"] = _doc_ghim(rt, vao.get("ghim_ids"))
    chon = vao.get("san_pham_ids") if isinstance(vao.get("san_pham_ids"), list) else []
    gu["san_pham_ids"] = list(dict.fromkeys(
        i for i in chon if type(i) is int and i in kho and not la_logo(kho[i]) and not la_anh_ai(kho[i]) and not la_video(kho[i]["local_path"])
    ))
    return gu


def _mot_muc(n: dict[str, Any] | None, post: dict[str, Any] | None, dang_lam: dict[int, int]) -> dict[str, Any]:
    """Một bài trên lịch. Khi đã có bài đăng thì chữ, ảnh, giờ của bài đăng mới là bản đúng."""
    muc: dict[str, Any] = {"ngay_id": None, "ke_hoach_id": None, "post_id": None, "post_url": "", "chay_thu": False}
    if n is not None:
        muc |= {k: n[k] for k in ("ke_hoach_id", "ngay", "gio", "dan_do", "chu_de", "goc", "canh", "chu_tren_anh", "noi_dung", "image_ref", "canh_bao", "loi", "hen_lai", "style_id", "mau_phu")}
        muc |= {"ngay_id": n["id"], "dac_biet": bool(n["dac_biet"]), "anh_goc_ids": json.loads(n["anh_goc_json"]), "ghim_ids": kieu.doc_ghim(n["ghim_json"]), "dang_lam": n["id"] in dang_lam, "lam_tu": dang_lam.get(n["id"], 0)}
        muc["trang_thai"] = trang_thai_ngay(n, post)
    if post is not None:
        ngay, gio = post["scheduled_at"].split(" ", 1)
        muc |= {
            "post_id": post["id"], "ngay": ngay, "gio": gio, "noi_dung": post["content"], "image_ref": post["image_ref"],
            "status": post["status"], "post_url": post["post_url"], "chay_thu": post["post_url"].startswith(LINK_CHAY_THU), "loi": post["error_note"],
        }
        if n is None:
            dong_dau = (post["title"] or next((d for d in post["content"].splitlines() if d.strip()), "")).strip()
            muc |= {"chu_de": dong_dau[:120], "canh_bao": "", "dang_lam": False, "lam_tu": 0, "trang_thai": trang_thai_ngay({}, post)}
    return muc


def _cac_muc(rt: Any) -> list[dict[str, Any]]:
    posts = {p["id"]: p for p in rt.store.list_posts()}
    dang_lam = rt.bo_dung.dang_lam()
    ngay = rt.store.ngay_trong_khoang("0000", "9999")
    cua_kh = {n["post_id"] for n in ngay}
    ds = [_mot_muc(n, posts.get(n["post_id"]), dang_lam) for n in ngay]
    ds += [_mot_muc(None, p, dang_lam) for i, p in posts.items() if i not in cua_kh]
    so_lieu = rt.store.doc_so_lieu()
    for m in ds:
        # Bài chạy thử không có trên Trang nên không có số liệu, đừng hiện số 0.
        so = so_lieu.get(m["post_id"])
        m["so_lieu"] = (
            {k: so[k] for k in ("views", "reactions", "comments", "shares", "fetched_at")}
            if so and not m["chay_thu"] and so["post_url"] == m["post_url"] else None
        )
    return sorted(ds, key=lambda m: (m["ngay"], m["gio"]))


def _tom_tat(kh: dict[str, Any], muc: list[dict[str, Any]]) -> dict[str, Any]:
    dem = {t: 0 for t in (LEN_Y, CHOT_Y, VIET, VE, "cho_duyet", "da_duyet", "da_dang", LOI)}
    for m in muc:
        dem[m["trang_thai"]] += 1
    return {
        **{k: kh[k] for k in ("id", "ten", "che_do", "gio", "trang_thai", "created_at")},
        "mau": kh["mau"] or MAU_NHAN[(kh["id"] - 1) % len(MAU_NHAN)],
        "styles": [{"id": s["id"], "ten": s["ten"]} for s in kh["gu"].get("styles", [])], "ghim_ids": kh["gu"].get("ghim_ids", []),
        "tu": muc[0]["ngay"] if muc else "", "den": muc[-1]["ngay"] if muc else "", "tong": len(muc), "dem": dem,
        "canh_bao": sum(bool(m["canh_bao"]) for m in muc),
        "loi": next((m["loi"] for m in muc if m["loi"]), ""),
    }


def lich(req: YeuCau) -> PhanHoi:
    """Toàn bộ lịch: mọi bài, mọi kế hoạch. Trình duyệt tự lọc theo tháng nên chuyển tháng không phải chờ."""
    muc = _cac_muc(req.runtime)
    ke_hoach = [_tom_tat(kh, [m for m in muc if m["ke_hoach_id"] == kh["id"]]) for kh in req.runtime.store.ds_ke_hoach()]
    hom_nay = date.today()
    dip = {d.isoformat(): t for i in range(-62, 400) if (t := dip_cua_ngay((d := hom_nay + timedelta(days=i)).isoformat()))}
    return PhanHoi({"hom_nay": hom_nay.isoformat(), "bay_gio": datetime.now().strftime("%H:%M"), "muc": muc, "ke_hoach": ke_hoach, "dip": dip, "dry_run": req.runtime.dry_run})


def doc_file(req: YeuCau) -> PhanHoi:
    _, tep = _parse_multipart(req.content_type, req.body)
    if tep is None:
        raise ValueError("Chưa chọn file, hoặc file rỗng.")
    chu = doc_tep(*tep)
    return PhanHoi({"ten": tep[0], "noi_dung": chu[:TOI_DA_CHIEN_LUOC], "bi_cat": len(chu) > TOI_DA_CHIEN_LUOC})


def _mau_nhan(vao: Any) -> str:
    return vao if isinstance(vao, str) and vao in MAU_NHAN else ""


def tao(req: YeuCau) -> PhanHoi:
    data, rt = req.json(), req.runtime
    che_do = data.get("che_do")
    if che_do not in ("chien_luoc", "tinh_chinh"):
        raise ValueError("Chọn chế độ Lên chiến lược hoặc Tinh chỉnh.")
    chien_luoc = str(data.get("chien_luoc") or "").strip()
    if len(chien_luoc) < 20:
        raise ValueError("Chiến lược còn quá ngắn. Hãy nhập hoặc tải file nêu sản phẩm và mục tiêu của đợt này.")
    if len(chien_luoc) > TOI_DA_CHIEN_LUOC:
        raise ValueError(f"Chiến lược dài quá {TOI_DA_CHIEN_LUOC:,} ký tự. Hãy rút gọn bớt.".replace(",", "."))
    gio = _gio(data.get("gio"))
    vao = data.get("cac_ngay")
    if not isinstance(vao, list) or not vao:
        raise ValueError("Chưa chọn ngày nào trên lịch.")
    if len(vao) > TOI_DA_NGAY:
        raise ValueError(f"Mỗi kế hoạch tối đa {TOI_DA_NGAY} ngày.")
    bay_gio = datetime.now().strftime("%Y-%m-%d %H:%M")
    cac_ngay: dict[str, dict[str, Any]] = {}
    for m in vao:
        m = m if isinstance(m, dict) else {"ngay": m}
        ngay, gio_rieng = _ngay(m.get("ngay")), _gio(m.get("gio"))
        if f"{ngay} {gio_rieng or gio or '23:59'}" <= bay_gio:
            raise ValueError(f"Ngày {ngay[8:]}/{ngay[5:7]} đã qua giờ đăng. Bỏ ngày đó hoặc chọn giờ muộn hơn.")
        cac_ngay[ngay] = {"ngay": ngay, "gio": gio_rieng, "dan_do": str(m.get("dan_do") or "").strip()[:2000], "dac_biet": bool(m.get("dac_biet"))}
        if m.get("ghim_ids") is not None:
            cac_ngay[ngay]["ghim_json"] = json.dumps(_doc_ghim(rt, m["ghim_ids"]))
    ds = [cac_ngay[k] for k in sorted(cac_ngay)]
    gu = _doc_gu(rt, data.get("gu"))
    ten = " ".join(str(data.get("ten") or "").split())[:120] or f"Kế hoạch {ds[0]['ngay'][8:]}/{ds[0]['ngay'][5:7]} đến {ds[-1]['ngay'][8:]}/{ds[-1]['ngay'][5:7]}"
    for s in gu["styles"]:
        s["ngay"] = [x for x in s["ngay"] if x in cac_ngay]
    chia = kieu.chia_style(gu["styles"], list(cac_ngay))
    ds = [{**n, **chia.get(n["ngay"], {})} for n in ds]
    kh_id = rt.store.tao_ke_hoach(ten, che_do, chien_luoc, gio, gu, ds, _mau_nhan(data.get("mau")))
    rt.bo_dung.danh_thuc()
    return PhanHoi({"id": kh_id, "so_ngay": len(ds)}, HTTPStatus.CREATED)


def _ke_hoach(req: YeuCau) -> dict[str, Any]:
    kh = req.runtime.store.get_ke_hoach(req.id)
    if kh is None:
        raise khong_tim_thay("kế hoạch")
    return kh


def xem(req: YeuCau) -> PhanHoi:
    kh = _ke_hoach(req)
    return PhanHoi({"ke_hoach": {k: kh[k] for k in ("id", "ten", "che_do", "chien_luoc", "gio", "gu", "trang_thai")}})


def doi_nhan(req: YeuCau) -> PhanHoi:
    """Đổi tên hoặc màu nhãn của đợt."""
    _ke_hoach(req)
    data = req.json()
    ten = " ".join(str(data["ten"] or "").split())[:120] if "ten" in data else None
    if ten == "":
        raise ValueError("Tên đợt không được để trống.")
    mau = _mau_nhan(data["mau"]) if "mau" in data else None
    if mau == "":
        raise ValueError("Màu nhãn không hợp lệ.")
    req.runtime.store.doi_nhan_ke_hoach(req.id, ten=ten, mau=mau)
    return PhanHoi({"ok": True})


def cac_style(req: YeuCau) -> PhanHoi:
    """Style đã dùng ở các đợt, mới nhất trước, để bài lẻ và đợt sau dùng lại."""
    ra: dict[str, dict[str, Any]] = {}
    for kh in req.runtime.store.ds_ke_hoach():
        for s in kh["gu"].get("styles", []):
            ra.setdefault(s["ten"].lower(), {**s, "ngay": [], "dung": "luan_phien", "dot": kh["ten"]})
    return PhanHoi({"styles": list(ra.values())[:20]})


def cac_bo_style(req: YeuCau) -> PhanHoi:
    return PhanHoi({"bo": req.runtime.store.ds_bo_style()})


def luu_bo_style(req: YeuCau) -> PhanHoi:
    """Tạo (không có mã) hoặc lưu đè một bộ. Không gửi tên thì đặt theo thẻ của sản phẩm ghim."""
    data, store = req.json(), req.runtime.store
    kho = {a["id"]: a for a in store.list_assets()}
    ids = lambda khoa: list(dict.fromkeys(i for i in data.get(khoa) or [] if type(i) is int and i in kho)) if isinstance(data.get(khoa), list) else []  # noqa: E731
    du_lieu = {
        "styles": [{**s, "dung": "luan_phien", "ngay": []} for s in kieu.doc_ds_style(data.get("styles"))],
        "ghim_ids": ids("ghim_ids")[:TOI_DA_GHIM], "sp_ids": ids("sp_ids"),
        "giong_van": str(data.get("giong_van") or "").strip()[:GU_CHU["giong_van"]],
        "logo_id": data["logo_id"] if type(data.get("logo_id")) is int else 0,
    }
    bo_id = req.id if req.params else 0
    ten = " ".join(str(data.get("ten") or "").split())[:60]
    if not ten:
        the = kho[du_lieu["ghim_ids"][0]]["product_tag"] if du_lieu["ghim_ids"] else ""
        ten = ten_bo_style(the, [b["ten"] for b in store.ds_bo_style() if b["id"] != bo_id])
    if not (ma := store.luu_bo_style(bo_id, ten, du_lieu)):
        raise khong_tim_thay("bộ style")
    return PhanHoi({"id": ma, "ten": ten, **du_lieu})


def xoa_bo_style(req: YeuCau) -> PhanHoi:
    req.runtime.store.xoa_bo_style(req.id)
    return PhanHoi({"ok": True})


def goi_y_style(req: YeuCau) -> PhanHoi:
    """Agent đọc chiến lược rồi viết sẵn vài style. Có `mo_ta` thì viết theo ý người dùng."""
    data = req.json()
    chien_luoc = str(data.get("chien_luoc") or "").strip()[:TOI_DA_CHIEN_LUOC]
    mo_ta = str(data.get("mo_ta") or "").strip()[:500]
    if len(chien_luoc) < 20 and not mo_ta:
        raise ValueError("Hãy nhập chiến lược trước để Agent biết đường viết style.")
    da_co = [str(x)[:60] for x in data.get("da_co") or []][:20] if isinstance(data.get("da_co"), list) else []
    so = 1 if mo_ta else 4
    ten, ai = tao_nguoi_viet()
    with viec_ai(req.runtime.store, "Viết style", mo_ta):
        ds = kieu.style_mau(so, mo_ta) if ten == "gia_lap" else kieu.doc_goi_y(ai.hoi(kieu.nhac_goi_y(chien_luoc, so=so, mo_ta=mo_ta, da_co=da_co)), so)
    return PhanHoi({"styles": ds})


def _tep_ghim(rt: Any, ids: list[int]) -> list[Path]:
    tep = [rt.uploads_dir / rt.store.get_asset(i)["local_path"] for i in ids]
    if any(not t.is_file() for t in tep):
        raise ValueError("File ảnh sản phẩm đã ghim không còn trong kho. Hãy chọn lại.")
    return tep


def ve_mot_anh(req: YeuCau) -> PhanHoi:
    """Vẽ một ảnh ở nền: ảnh thử của một style, hoặc ảnh cho bài lẻ (`luu_kho`)."""
    data, rt = req.json(), req.runtime
    vao = data.get("gu") if isinstance(data.get("gu"), dict) else {}
    gu = _doc_gu(rt, {**vao, "styles": [data["style"]] if isinstance(data.get("style"), dict) else [], "ghim_ids": data.get("ghim_ids")})
    chu = str(data.get("noi_dung") or "").strip()[:TOI_DA_CHIEN_LUOC]
    if not chu:
        raise ValueError("Cần có nội dung bài hoặc chiến lược để vẽ ảnh cho hợp.")
    dong_dau = next(d.strip() for d in chu.splitlines() if d.strip())
    hom_nay = date.today().isoformat()
    style = gu["styles"][0] if gu["styles"] else None
    mau = style["mau"]["luan_phien"] if style else []
    chu_tren_anh = " ".join(str(data.get("chu_tren_anh") or "").split())[:60]
    n = {
        "ngay": hom_nay, "chu_de": dong_dau[:120], "goc": chu[:1500], "canh": "", "chu_tren_anh": chu_tren_anh,
        "yeu_cau": str(data.get("loi_dan") or "").strip()[:1000], "style_id": style["id"] if style else "",
        "mau_phu": kieu.ta_mau(mau[(rt.bo_dung.so_anh_rieng()) % len(mau)]) if mau else "",
    }

    def luu_kho(ref: str) -> dict[str, Any]:
        a = rt.store.create_asset(f"AI vẽ {dong_dau[:60]}", local_path=ref, product_tag=THE_ANH_AI)
        return {"asset_id": a["id"]}

    ma = rt.bo_dung.ve_rieng(gu, n, _tep_ghim(rt, gu["ghim_ids"]), xong=luu_kho if data.get("luu_kho") is True else None)
    return PhanHoi({"ma": ma}, HTTPStatus.ACCEPTED)


def xem_anh_ve(req: YeuCau) -> PhanHoi:
    kq = req.runtime.bo_dung.xem_ve_rieng(req.id)
    if kq is None:
        raise LoiApi("Lượt vẽ này không còn, hãy vẽ lại.")
    return PhanHoi(kq)


def dung_bai(req: YeuCau) -> PhanHoi:
    """Tinh chỉnh: người dùng đã xem ý từng ngày, bắt đầu viết và vẽ."""
    kh = _ke_hoach(req)
    if kh["trang_thai"] != "cho_chot":
        raise ValueError("Kế hoạch chưa có ý để chốt, hoặc đã bắt đầu dựng rồi.")
    req.runtime.store.chuyen_buoc(req.id, CHOT_Y, VIET)
    req.runtime.store.dat_trang_thai_ke_hoach(req.id, "dang_dung")
    req.runtime.bo_dung.danh_thuc()
    return PhanHoi({"ok": True})


def tam_dung(req: YeuCau) -> PhanHoi:
    if _ke_hoach(req)["trang_thai"] != "dang_dung":
        raise ValueError("Chỉ tạm dừng được kế hoạch đang viết bài và vẽ ảnh.")
    req.runtime.store.dat_trang_thai_ke_hoach(req.id, "tam_dung")
    return PhanHoi({"ok": True})


def chay_tiep(req: YeuCau) -> PhanHoi:
    """Chạy tiếp sau khi tạm dừng, hoặc thử lại các ngày lỗi."""
    kh, store = _ke_hoach(req), req.runtime.store
    if kh["trang_thai"] == "loi":
        store.dat_trang_thai_ke_hoach(req.id, "len_y")
    elif kh["trang_thai"] in ("tam_dung", "dang_dung"):
        store.thu_lai_ngay_loi(req.id)
        store.dat_trang_thai_ke_hoach(req.id, "dang_dung")
    req.runtime.bo_dung.danh_thuc()
    return PhanHoi({"ok": True})


def duyet_ca_loat(req: YeuCau) -> PhanHoi:
    kh, store = _ke_hoach(req), req.runtime.store
    if kh["che_do"] == "tinh_chinh":
        raise ValueError("Kế hoạch tinh chỉnh được duyệt theo từng ngày. Mở từng ngày để duyệt.")
    return PhanHoi(store.duyet_ngay([n["id"] for n in store.ngay_cua_ke_hoach(req.id)], "Duyệt cả loạt"))


def huy(req: YeuCau) -> PhanHoi:
    _ke_hoach(req)
    return PhanHoi({"da_go": req.runtime.store.huy_ke_hoach(req.id)})


def _mot_ngay(req: YeuCau) -> dict[str, Any]:
    n = req.runtime.store.get_ngay(req.id)
    if n is None:
        raise khong_tim_thay("ngày trong kế hoạch")
    return n


def _tra_ngay(req: YeuCau) -> PhanHoi:
    n = _mot_ngay(req)
    post = req.runtime.store.get_post(n["post_id"]) if n["post_id"] else None
    return PhanHoi({"muc": _mot_muc(n, post, req.runtime.bo_dung.dang_lam())})


def sua_ngay(req: YeuCau) -> PhanHoi:
    n, store, data = _mot_ngay(req), req.runtime.store, req.json()
    dai = {"chu_de": 120, "goc": 600, "canh": 400, "chu_tren_anh": 60, "dan_do": 2000, "noi_dung": 8000}
    doi: dict[str, Any] = {k: str(data[k] or "").strip()[:d] for k, d in dai.items() if k in data}
    if "dac_biet" in data:
        doi["dac_biet"] = int(bool(data["dac_biet"]))
    if isinstance(data.get("anh_goc_ids"), list):
        # Người dùng tự chọn sản phẩm cho ngày này: coi như ghim riêng, đè lên phần ghim chung của đợt.
        doi["anh_goc_json"] = doi["ghim_json"] = json.dumps(_doc_ghim(req.runtime, data["anh_goc_ids"]))
    if "style_id" in data:
        gu = store.get_ke_hoach(n["ke_hoach_id"])["gu"]
        style = kieu.style_cua_ngay(gu, {"style_id": data["style_id"]})
        if style is None:
            raise ValueError("Style này không có trong đợt.")
        if style["id"] != n["style_id"]:
            mau = style["mau"]["luan_phien"]
            da_dung = sum(x["style_id"] == style["id"] for x in store.ngay_cua_ke_hoach(n["ke_hoach_id"]))
            doi |= {"style_id": style["id"], "mau_phu": kieu.ta_mau(mau[da_dung % len(mau)]) if mau else ""}
    if "image_ref" in data:
        ref = str(data["image_ref"] or "").strip()
        if ref and not re.match(r"https?://", ref):
            root = req.runtime.uploads_dir.resolve()
            dich = (root / ref).resolve()
            if Path(ref).name != ref or dich.parent != root or not dich.is_file():
                raise ValueError("Ảnh không hợp lệ.")
        doi["image_ref"] = ref
    for k, ham in (("ngay", _ngay), ("gio", lambda v: _gio(v, trong=False))):
        if k in data:
            doi[k] = ham(data[k])
    if "chu_de" in doi and not doi["chu_de"]:
        raise ValueError("Chủ đề không được để trống.")
    if "noi_dung" in doi and not doi["noi_dung"]:
        raise ValueError("Nội dung bài không được để trống.")
    if not doi:
        return _tra_ngay(req)
    store.cap_nhat_ngay_nguoi_dung(req.id, doi)
    return _tra_ngay(req)


def duyet_mot_ngay(req: YeuCau) -> PhanHoi:
    _mot_ngay(req)
    kq = req.runtime.store.duyet_ngay([req.id], "Duyệt từng ngày")
    if kq["bo_qua"]:
        raise ValueError(f"Chưa duyệt được: {kq['bo_qua'][0]['ly_do']}.")
    return _tra_ngay(req)


def bo_duyet(req: YeuCau) -> PhanHoi:
    _mot_ngay(req)
    req.runtime.store.go_bai_cua_ngay(req.id)
    return _tra_ngay(req)


def _lam_lai(req: YeuCau, doi: dict[str, Any]) -> PhanHoi:
    kh = req.runtime.store.get_ke_hoach(_mot_ngay(req)["ke_hoach_id"])
    if kh["trang_thai"] in (LEN_Y, "loi", "cho_chot"):
        raise ValueError("Kế hoạch chưa bắt đầu dựng bài.")
    if kh["trang_thai"] == "tam_dung":
        raise ValueError("Kế hoạch đang tạm dừng. Bấm Chạy tiếp trước.")
    loi_dan = str(req.json().get("loi_dan") or "").strip()[:1000]
    req.runtime.store.cap_nhat_ngay_nguoi_dung(
        req.id, {"yeu_cau": loi_dan, "loi": "", "canh_bao": "", "lan_thu": 0, "hen_lai": "", **doi}, bo_duyet=True,
    )
    req.runtime.bo_dung.danh_thuc()
    return _tra_ngay(req)


def viet_lai(req: YeuCau) -> PhanHoi:
    return _lam_lai(req, {"buoc": VIET})


def ve_lai(req: YeuCau) -> PhanHoi:
    if not _mot_ngay(req)["noi_dung"]:
        raise LoiApi("Bài chưa có chữ, chờ viết xong rồi vẽ.")
    return _lam_lai(req, {"buoc": VE, "image_ref": ""})


DUONG: list[Duong] = [
    ("GET", r"/api/lich", lich),
    ("POST", r"/api/ke-hoach/doc-tep", doc_file),
    ("POST", r"/api/ke-hoach", tao),
    ("GET", r"/api/style", cac_style),
    ("POST", r"/api/style/goi-y", goi_y_style),
    ("GET", r"/api/bo-style", cac_bo_style),
    ("POST", r"/api/bo-style", luu_bo_style),
    ("PUT", r"/api/bo-style/(\d+)", luu_bo_style),
    ("DELETE", r"/api/bo-style/(\d+)", xoa_bo_style),
    ("POST", r"/api/ve-anh", ve_mot_anh),
    ("GET", r"/api/ve-anh/(\d+)", xem_anh_ve),
    ("GET", r"/api/ke-hoach/(\d+)", xem),
    ("PATCH", r"/api/ke-hoach/(\d+)", doi_nhan),
    ("DELETE", r"/api/ke-hoach/(\d+)", huy),
    ("POST", r"/api/ke-hoach/(\d+)/dung", dung_bai),
    ("POST", r"/api/ke-hoach/(\d+)/tam-dung", tam_dung),
    ("POST", r"/api/ke-hoach/(\d+)/chay-tiep", chay_tiep),
    ("POST", r"/api/ke-hoach/(\d+)/duyet", duyet_ca_loat),
    ("PATCH", r"/api/ke-hoach/ngay/(\d+)", sua_ngay),
    ("POST", r"/api/ke-hoach/ngay/(\d+)/duyet", duyet_mot_ngay),
    ("POST", r"/api/ke-hoach/ngay/(\d+)/bo-duyet", bo_duyet),
    ("POST", r"/api/ke-hoach/ngay/(\d+)/viet-lai", viet_lai),
    ("POST", r"/api/ke-hoach/ngay/(\d+)/ve-lai", ve_lai),
]
