"""Đọc số liệu Meta cho bài đã đăng và xem ghi nhận Agent theo kỳ."""

from concurrent.futures import ThreadPoolExecutor
from http import HTTPStatus

from harness.web.khung import Duong, PhanHoi, YeuCau, khong_tim_thay
from meta_client import doc_so_lieu_bai, lay_khoa_trang, ma_bai_tu_link


def _rows(req: YeuCau) -> list[dict]:
    store = req.runtime.store
    saved = store.doc_so_lieu()
    page = req.runtime.dang_bai.cau_hinh.page_id
    data = []
    for post in reversed(store.list_posts()):
        ma = ma_bai_tu_link(post["post_url"], page)
        if post["status"] != "Đã đăng" or not ma:
            continue
        metrics = saved.get(post["id"], {})
        data.append({
            "id": post["id"], "meta_id": ma, "title": post["title"] or next(iter(post["content"].splitlines()), "")[:110],
            "url": post["post_url"], "scheduled_at": post["scheduled_at"],
            "metrics": metrics if metrics.get("post_url") == post["post_url"] else {},
        })
    return data


def danh_sach(req: YeuCau) -> PhanHoi:
    config = req.runtime.dang_bai.cau_hinh
    return PhanHoi({"posts": _rows(req), "connected": bool(config.page_id and config.khoa())})


def cap_nhat(req: YeuCau) -> PhanHoi:
    config = req.runtime.dang_bai.cau_hinh
    khoa = config.khoa()
    if not config.page_id or not khoa:
        raise ValueError("Chưa có mã Trang và khóa đọc Meta. Cần quyền read_insights và pages_read_engagement.")
    rows = _rows(req)
    post_id = req.json().get("post_id")
    if post_id is not None:
        rows = [p for p in rows if p["id"] == post_id]
        if not rows:
            raise khong_tim_thay("bài đã đăng lên Meta")
    else:
        rows = rows[:20]
    if config.token_file is not None and rows:
        khoa = lay_khoa_trang(config.page_id, khoa, config.graph_version)

    def doc(post: dict) -> dict:
        metrics, loi = doc_so_lieu_bai(post["meta_id"], khoa, config.graph_version)
        co_so = any(v is not None for v in metrics.values())
        if co_so:
            req.runtime.store.luu_so_lieu(post["id"], post["url"], metrics)
        return {"id": post["id"], "saved": co_so, "error": loi}

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(doc, rows))
    return PhanHoi({"results": results, "posts": _rows(req)})


def bao_cao(req: YeuCau) -> PhanHoi:
    if req.id not in (7, 30, 90):
        raise ValueError("Chọn khoảng thời gian 7, 30 hoặc 90 ngày.")
    return PhanHoi(req.runtime.store.bao_cao_agent(req.id))


def ghi_nhan(req: YeuCau) -> PhanHoi:
    noi_dung = str(req.json().get("note") or "").strip()
    if not 1 <= len(noi_dung) <= 2000:
        raise ValueError("Ghi nhận dài từ 1 đến 2.000 ký tự.")
    req.runtime.store.ghi_nhan_agent("review_note", noi_dung)
    return PhanHoi({"saved": True}, HTTPStatus.CREATED)


DUONG: list[Duong] = [
    ("GET", r"/api/insights", danh_sach),
    ("POST", r"/api/insights/refresh", cap_nhat),
    ("GET", r"/api/agent-report/(\d+)", bao_cao),
    ("POST", r"/api/agent-report/notes", ghi_nhan),
]
