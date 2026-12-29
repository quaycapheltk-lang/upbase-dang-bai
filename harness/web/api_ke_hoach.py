"""API lịch tháng và kế hoạch nhiều ngày."""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta
from http import HTTPStatus
from typing import Any

from harness.ai_viet.chon_anh import la_logo
from harness.ke_hoach.doc_tep import doc_tep
from harness.ke_hoach.loi_nhac import TEN_GOC, dip_cua_ngay, gio_hop_le
from harness.store.ke_hoach import CHOT_Y, LEN_Y, LOI, VE, VIET, XONG, trang_thai_ngay
from harness.web.api_bai_dang import _parse_multipart
from harness.web.khung import Duong, LoiApi, PhanHoi, YeuCau, khong_tim_thay
from meta_client import LINK_CHAY_THU, la_video

TOI_DA_NGAY = 62
TOI_DA_CHIEN_LUOC = 40_000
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


def _doc_gu(rt: Any, vao: Any) -> dict[str, Any]:
    vao = vao if isinstance(vao, dict) else {}
    gu: dict[str, Any] = {k: str(vao.get(k) or "").strip()[:dai] for k, dai in GU_CHU.items()}
    mau = vao.get("mau") if isinstance(vao.get("mau"), list) else []
    gu["mau"] = [str(m).strip()[:40] for m in mau if str(m).strip()][:6]
    gu["cach_ve"] = "kho" if vao.get("cach_ve") == "kho" else "codex"
    gu["ti_le"] = "4:5" if vao.get("ti_le") == "4:5" else "1:1"
    gu["co_chu"] = vao.get("co_chu") is not False
    gu["vi_tri_logo"] = vao.get("vi_tri_logo") if vao.get("vi_tri_logo") in TEN_GOC else "tren-trai"
    gu["co_logo"] = {"nho": 0.14, "vua": 0.2, "lon": 0.26}.get(vao.get("co_logo"), 0.2)
    kho = {a["id"]: a for a in rt.store.list_assets() if a["local_path"]}
    logo = kho.get(vao.get("logo_id") or 0)
    if logo is not None and not logo["local_path"].lower().endswith(".png"):
        raise ValueError("Logo cần là file PNG nền trong suốt.")
    gu["logo_id"] = logo["id"] if logo else 0
    chon = vao.get("san_pham_ids") if isinstance(vao.get("san_pham_ids"), list) else []
    gu["san_pham_ids"] = [i for i in chon if i in kho and not la_logo(kho[i]) and not la_video(kho[i]["local_path"])]
    return gu


def _mot_muc(n: dict[str, Any] | None, post: dict[str, Any] | None, dang_lam: set[int]) -> dict[str, Any]:
    """Một bài trên lịch. Khi đã có bài đăng thì chữ, ảnh, giờ của bài đăng mới là bản đúng."""
    muc: dict[str, Any] = {"ngay_id": None, "ke_hoach_id": None, "post_id": None, "post_url": "", "chay_thu": False}
    if n is not None:
        muc |= {k: n[k] for k in ("ke_hoach_id", "ngay", "gio", "dan_do", "chu_de", "goc", "canh", "chu_tren_anh", "noi_dung", "image_ref", "canh_bao", "loi", "hen_lai")}
        muc |= {"ngay_id": n["id"], "dac_biet": bool(n["dac_biet"]), "anh_goc_ids": json.loads(n["anh_goc_json"]), "dang_lam": n["id"] in dang_lam}
        muc["trang_thai"] = trang_thai_ngay(n, post)
    if post is not None:
        ngay, gio = post["scheduled_at"].split(" ", 1)
        muc |= {
            "post_id": post["id"], "ngay": ngay, "gio": gio, "noi_dung": post["content"], "image_ref": post["image_ref"],
            "post_url": post["post_url"], "chay_thu": post["post_url"].startswith(LINK_CHAY_THU), "loi": post["error_note"],
        }
        if n is None:
            dong_dau = (post["title"] or next((d for d in post["content"].splitlines() if d.strip()), "")).strip()
            muc |= {"chu_de": dong_dau[:120], "canh_bao": "", "dang_lam": False, "trang_thai": trang_thai_ngay({}, post)}
    return muc


def _cac_muc(rt: Any) -> list[dict[str, Any]]:
    posts = {p["id"]: p for p in rt.store.list_posts()}
    dang_lam = rt.bo_dung.dang_lam()
    ngay = rt.store.ngay_trong_khoang("0000", "9999")
    cua_kh = {n["post_id"] for n in ngay}
    ds = [_mot_muc(n, posts.get(n["post_id"]), dang_lam) for n in ngay]
    ds += [_mot_muc(None, p, dang_lam) for i, p in posts.items() if i not in cua_kh]
    return sorted(ds, key=lambda m: (m["ngay"], m["gio"]))


def _tom_tat(kh: dict[str, Any], muc: list[dict[str, Any]]) -> dict[str, Any]:
    dem = {t: 0 for t in (LEN_Y, CHOT_Y, VIET, VE, "cho_duyet", "da_duyet", "da_dang", LOI)}
    for m in muc:
        dem[m["trang_thai"]] += 1
    return {
        **{k: kh[k] for k in ("id", "ten", "che_do", "gio", "trang_thai", "created_at")},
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
    ds = [cac_ngay[k] for k in sorted(cac_ngay)]
    gu = _doc_gu(rt, data.get("gu"))
    ten = " ".join(str(data.get("ten") or "").split())[:120] or f"Kế hoạch {ds[0]['ngay'][8:]}/{ds[0]['ngay'][5:7]} đến {ds[-1]['ngay'][8:]}/{ds[-1]['ngay'][5:7]}"
    kh_id = rt.store.tao_ke_hoach(ten, che_do, chien_luoc, gio, gu, ds)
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
        doi["anh_goc_json"] = json.dumps([i for i in data["anh_goc_ids"] if isinstance(i, int) and store.get_asset(i)][:3])
    if "image_ref" in data:
        ref = str(data["image_ref"] or "").strip()
        if ref and not re.match(r"https?://", ref) and not (req.runtime.uploads_dir / ref).resolve().is_relative_to(req.runtime.uploads_dir.resolve()):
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
    post = store.get_post(n["post_id"]) if n["post_id"] else None
    if post is not None:
        if {"ngay", "gio"} >= set(doi) and post["status"] == "Đã duyệt" and not post["idempotency_key"]:
            # Chỉ dời giờ thì bài vẫn được duyệt; chữ và ảnh không đổi.
            ngay_cu, gio_cu = post["scheduled_at"].split(" ", 1)
            store.update_post(post["id"], {"scheduled_at": f"{doi.get('ngay', ngay_cu)} {doi.get('gio', gio_cu)}"})
        elif set(doi) & {"noi_dung", "image_ref", "ngay", "gio"}:
            store.go_bai_cua_ngay(req.id)
    if doi.keys() & {"noi_dung", "image_ref"}:
        doi["canh_bao"] = ""  # người dùng đã tự xem và sửa
        co_chu, co_anh = doi.get("noi_dung", n["noi_dung"]), doi.get("image_ref", n["image_ref"])
        if co_chu and co_anh and n["buoc"] in (VIET, VE, LOI):
            doi |= {"buoc": XONG, "loi": "", "hen_lai": ""}
    store.sua_ngay(req.id, doi)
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
    req.runtime.store.go_bai_cua_ngay(req.id)
    loi_dan = str(req.json().get("loi_dan") or "").strip()[:1000]
    req.runtime.store.sua_ngay(req.id, {"yeu_cau": loi_dan, "loi": "", "canh_bao": "", "lan_thu": 0, "hen_lai": "", **doi})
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
    ("GET", r"/api/ke-hoach/(\d+)", xem),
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
