"""API trang Viết bài: một chủ đề ra nhiều bài, Claude viết, sửa theo lời dặn, lên lịch hoặc đăng ngay."""

from __future__ import annotations

import json
import re
from http import HTTPStatus
from typing import Any

from harness.config import normalize_schedule, now_text
from harness.dang_bai.dich_vu import con_sua_duoc
from harness.runtime import AI_GHEP_ANH
from harness.store.drafts import LOI_AI
from harness.web.khung import Duong, PhanHoi, YeuCau, khong_tim_thay
from meta_client import kiem_tra_trang

NGUOI_DANG = "Người bấm Đăng ở trang Viết bài"
NGUOI_LEN_LICH = "Người bấm Lên lịch ở trang Viết bài"
TOI_DA = 8000
TOI_DA_SO_BAI = 10
TOI_DA_DANH_SACH = 60


def _chu(data: dict, ten: str, nhan: str) -> str:
    chu = str(data.get(ten) or "").strip()
    if not chu:
        raise ValueError(f"Cần nhập {nhan}.")
    if len(chu) > TOI_DA:
        raise ValueError(f"Phần {nhan} dài quá {TOI_DA} ký tự.")
    return chu


def _bai_cua(store: Any, draft_id: int) -> dict[str, Any] | None:
    return next((p for p in store.list_posts() if p["draft_id"] == draft_id), None)


def _gop(d: dict[str, Any]) -> str:
    return "\n\n".join(x for x in (d["generated_caption"], d["generated_cta"], d["generated_hashtags"]) if x.strip())


def danh_sach(req: YeuCau) -> PhanHoi:
    """Các bài mới nhất, gộp bản nháp với bài đăng của nó thành một trạng thái dễ hiểu."""
    rt = req.runtime
    cho = set(rt.cho_viet)  # lấy trước khi đọc kho, để bài vừa xong không bị coi là chưa viết
    anh_theo_ma = {a["id"]: a["local_path"] for a in rt.store.list_assets()}
    posts = {p["draft_id"]: p for p in rt.store.list_posts() if p["draft_id"]}
    bai = []
    for d in reversed(rt.store.list_drafts()[-TOI_DA_DANH_SACH:]):
        post, loi = posts.get(d["id"]), ""
        if post:
            trang_thai, loi = post["status"], post["error_note"]
        elif d["status"] == "Ý tưởng":
            loi = d["review_note"].removeprefix(LOI_AI) if d["review_note"].startswith(LOI_AI) else ""
            trang_thai = "Đang chờ" if d["id"] in cho else "Viết lỗi" if loi else "Chưa viết"
        else:
            trang_thai = d["status"] if d["status"] == "AI đang viết" else "Nháp"
        asset_ids = json.loads(d["asset_ids_json"])
        bai.append({
            "id": d["id"], "post_id": post["id"] if post else None,
            "sua_duoc": con_sua_duoc(post) if post else trang_thai == "Nháp", "tieu_de": d["brief_title"], "trang_thai": trang_thai, "loi": loi or "",
            "chu": post["content"] if post else _gop(d),
            "anh": post["image_ref"] if post else anh_theo_ma.get(next(iter(asset_ids), None), ""),
            "link": post["post_url"] if post else "",
            "gio": post["scheduled_at"] if post else "",
            "ghi_chu_anh": d["review_note"] if not post and asset_ids and d["review_note"].startswith(AI_GHEP_ANH) else "",
        })
    return PhanHoi({"bai": bai})


def viet(req: YeuCau) -> PhanHoi:
    """Một chủ đề ra một hoặc nhiều bài. Trả lời ngay, bài được viết ở nền."""
    data = req.json()
    so_bai = data.get("so_bai", 1)
    if type(so_bai) is not int or not 1 <= so_bai <= TOI_DA_SO_BAI:
        raise ValueError(f"Mỗi lần viết từ 1 đến {TOI_DA_SO_BAI} bài.")
    chu_de = _chu(data, "yeu_cau", "chủ đề")
    ma = re.findall(r"#ảnh-(\d+)(?![\w-])", chu_de, flags=re.IGNORECASE)
    if len(set(ma)) > 1:
        raise ValueError("Mỗi bài hỗ trợ một ảnh hoặc video. Chỉ dùng một mã ảnh cho đợt viết.")
    asset_ids = []
    if ma:
        asset = req.runtime.store.get_asset(int(ma[0]))
        if not asset or not asset["local_path"]:
            raise ValueError(f"Không tìm thấy tệp cho mã ảnh {ma[0]}.")
        asset_ids = [asset["id"]]
        chu_de = _chu({"yeu_cau": re.sub(r"#ảnh-\d+(?![\w-])", "", chu_de, flags=re.IGNORECASE)}, "yeu_cau", "chủ đề")
    drafts = req.runtime.viet_tu_chu_de(chu_de, so_bai, asset_ids=asset_ids)
    return PhanHoi({"ids": [d["id"] for d in drafts]}, HTTPStatus.CREATED)


def viet_tay(req: YeuCau) -> PhanHoi:
    tieu_de = str(req.json().get("tieu_de") or "").strip()[:200] or "Bài viết mới"
    draft = req.runtime.store.create_draft(tieu_de, status="Chờ duyệt", writer_provider="manual")
    return PhanHoi({"id": draft["id"]}, HTTPStatus.CREATED)


def luu_nhap(req: YeuCau) -> PhanHoi:
    store = req.runtime.store
    draft = store.get_draft(req.id)
    if draft is None:
        raise khong_tim_thay("bản nháp")
    if draft["status"] != "Chờ duyệt" or _bai_cua(store, req.id):
        raise ValueError("Bản này cần được sửa ở trang Bài đăng.")
    data = req.json()
    chu = str(data.get("noi_dung") or "")
    if len(chu) > TOI_DA:
        raise ValueError(f"Nội dung dài quá {TOI_DA} ký tự.")
    ref = str(data.get("image_ref") or "")
    asset = next((a for a in store.list_assets() if ref and a["local_path"] == ref), None)
    if ref and not asset:
        raise ValueError("Ảnh này chưa có trong kho ảnh.")
    updates = {
        "generated_caption": chu, "generated_cta": "", "generated_hashtags": "",
        "asset_ids_json": json.dumps([asset["id"]] if asset else []),
    }
    if updates["asset_ids_json"] != draft["asset_ids_json"]:
        updates["review_note"] = ""  # người dùng đã tự đổi ảnh, ghi chú AI ghép không còn đúng
    if draft["writer_provider"] == "manual" and draft["brief_title"] == "Bài viết mới" and chu.strip():
        dong_dau = next((d.strip() for d in chu.splitlines() if d.strip()), "")
        if dong_dau:
            updates["brief_title"] = dong_dau[:80]
    return PhanHoi({"draft": store.update_draft(req.id, updates)})


def viet_ban_co_san(req: YeuCau) -> PhanHoi:
    """Viết đề bài chưa có chữ, hoặc thử lại bài AI viết lỗi."""
    rt = req.runtime
    draft = rt.store.get_draft(req.id)
    if draft is None:
        raise khong_tim_thay("bản nháp")
    if draft["status"] != "Ý tưởng" or req.id in rt.cho_viet:
        raise ValueError("Bài này đã viết hoặc đang được viết.")
    rt.store.update_draft(req.id, {"review_note": ""})
    rt.viet_nen(req.id)
    return PhanHoi({"ids": [req.id]}, HTTPStatus.ACCEPTED)


def sua_theo_loi_dan(req: YeuCau) -> PhanHoi:
    """AI viết lại bản đang có theo lời dặn. AI lỗi thì bản đang có vẫn còn nguyên."""
    data = req.json()
    store = req.runtime.store
    loi_dan = _chu(data, "loi_dan", "lời dặn")
    draft = req.runtime.viet_lai_theo_loi_dan(
        req.id, _chu(data, "noi_dung", "nội dung bài"), loi_dan,
    )
    post = _bai_cua(store, req.id)
    if post:  # bài đăng có chữ riêng, phải đổi theo bản vừa sửa
        # Bài đã duyệt mà đổi chữ thì phải duyệt lại, giống sửa tay ở trang Bài đăng.
        ve_nhap = {"status": "Nháp", "approved_by": ""} if post["status"] == "Đã duyệt" else {}
        store.update_post(post["id"], {"content": _gop(draft), **ve_nhap})
    store.ghi_nhan_agent("ai_edit", loi_dan, req.id)
    return PhanHoi({"draft": draft})


def _duyet(req: YeuCau, data: dict[str, Any], gio: str, nguoi: str) -> dict[str, Any]:
    """Người dùng đồng ý với đúng nội dung đang thấy: bản nháp thành bài Đã duyệt trong lịch."""
    store = req.runtime.store
    noi_dung, anh = _chu(data, "noi_dung", "nội dung bài"), str(data.get("image_ref") or "")
    if store.get_draft(req.id) is None:
        raise khong_tim_thay("bản nháp")
    post = _bai_cua(store, req.id)
    if post is None:
        gio = normalize_schedule(gio)  # giờ sai thì dừng trước khi đụng vào bản nháp
        store.update_draft(req.id, {"generated_caption": noi_dung, "generated_cta": "", "generated_hashtags": ""})
        return store.approve_draft(req.id, scheduled_at=gio, reviewer=nguoi, image_ref=anh)
    if not con_sua_duoc(post):
        raise ValueError(f"Bài này đang ở trạng thái {post['status']}, không đăng lại để tránh trùng bài.")
    return store.update_post(post["id"], {
        "content": noi_dung, "image_ref": anh, "status": "Đã duyệt", "error_note": "",
        "scheduled_at": gio, "approved_by": nguoi,
    })


def len_lich(req: YeuCau) -> PhanHoi:
    """Duyệt và xếp giờ. Tới giờ, bộ hẹn giờ của ứng dụng sẽ tự đăng (hoặc chạy thử)."""
    data = req.json()
    gio = str(data.get("scheduled_at") or "").strip()
    if not gio:
        raise ValueError("Cần chọn ngày giờ đăng.")
    return PhanHoi({"post": _duyet(req, data, gio, NGUOI_LEN_LICH)})


def dang(req: YeuCau) -> PhanHoi:
    """Người dùng bấm Đăng: duyệt rồi đăng luôn. Đăng lỗi thì gọi lại được."""
    post = _duyet(req, req.json(), now_text(), NGUOI_DANG)
    ket_qua, = req.runtime.dang_cac_bai([post["id"]], "viet_bai")
    return PhanHoi({"post": req.runtime.store.get_post(post["id"]), "ket_qua": ket_qua})


def xoa(req: YeuCau) -> PhanHoi:
    """Xoá bản nháp. Bài đã vào lịch thì xoá ở trang Bài đăng."""
    store = req.runtime.store
    draft = store.get_draft(req.id)
    if draft is None:
        raise khong_tim_thay("bản nháp")
    if draft["status"] == "AI đang viết":
        raise ValueError("AI đang viết bản này, chờ xong rồi thử lại.")
    if _bai_cua(store, req.id):
        raise ValueError("Bài này đã có trong lịch, hãy xoá ở trang Bài đăng.")
    store.delete_draft(req.id)
    return PhanHoi({"deleted": True, "id": req.id})


def facebook(req: YeuCau) -> PhanHoi:
    """Hỏi Meta xem khóa còn dùng được không. Chỉ đọc, không đăng gì."""
    rt = req.runtime
    ch = rt.dang_bai.cau_hinh
    ten, loi = kiem_tra_trang(ch.page_id, ch.khoa(), ch.graph_version)
    return PhanHoi({"ok": not loi, "ten": ten or rt.page_name, "loi": loi, "dry_run": rt.dry_run})


DUONG: list[Duong] = [
    ("GET", r"/api/viet", danh_sach),
    ("POST", r"/api/viet", viet),
    ("POST", r"/api/viet/tu-viet", viet_tay),
    ("PATCH", r"/api/viet/(\d+)/nhap", luu_nhap),
    ("POST", r"/api/viet/(\d+)/viet", viet_ban_co_san),
    ("POST", r"/api/viet/(\d+)/sua", sua_theo_loi_dan),
    ("POST", r"/api/viet/(\d+)/len-lich", len_lich),
    ("POST", r"/api/viet/(\d+)/dang", dang),
    ("DELETE", r"/api/viet/(\d+)", xoa),
    ("GET", r"/api/facebook", facebook),
]
