"""API quy trình: tạo, đổi tên, loại bước, lưu thứ tự, chạy thử, nhật ký."""

from __future__ import annotations

import json
import unicodedata
from http import HTTPStatus
from typing import Any

from harness.buoc import CAC_BUOC
from harness.quy_trinh import DangChay, chuan_hoa_graph, graph_mac_dinh
from harness.web.khung import Duong, LoiApi, PhanHoi, YeuCau, khong_tim_thay


def _quy_trinh(row: dict[str, Any]) -> dict[str, Any]:
    return {**{k: row[k] for k in ("id", "name", "description", "updated_at")}, "graph": json.loads(row["graph_json"])}


def _luot(row: dict[str, Any]) -> dict[str, Any]:
    return {**{k: v for k, v in row.items() if k != "summary_json"}, "tom_tat": json.loads(row["summary_json"])}


def loai_buoc(req: YeuCau) -> PhanHoi:
    return PhanHoi({"loai_buoc": [b.mo_ta_json() for b in CAC_BUOC.values()]})


def danh_sach(req: YeuCau) -> PhanHoi:
    req.runtime.dam_bao_co_quy_trinh()
    return PhanHoi({"workflows": [_quy_trinh(w) for w in req.runtime.store.list_workflows()]})


def _ten(req: YeuCau, tru_id: int | None = None) -> str:
    """Tên quy trình đã kiểm tra. Không cho trùng, để ô chọn không bị nhầm."""
    ten = unicodedata.normalize("NFC", " ".join(str(req.json().get("name") or "").split()))
    if not ten:
        raise ValueError("Cần đặt tên quy trình.")
    if len(ten) > 120:
        raise ValueError("Tên quy trình dài quá 120 ký tự.")
    if any(w["id"] != tru_id and w["name"].casefold() == ten.casefold() for w in req.runtime.store.list_workflows()):
        raise ValueError(f"Đã có quy trình tên “{ten}”, hãy đặt tên khác.")
    return ten


def tao(req: YeuCau) -> PhanHoi:
    """Quy trình mới lấy các bước mặc định, bước Hẹn giờ tắt nên không tự chạy."""
    row = req.runtime.store.create_workflow(_ten(req), graph=graph_mac_dinh())
    return PhanHoi({"workflow": _quy_trinh(row)}, HTTPStatus.CREATED)


def doi_ten(req: YeuCau) -> PhanHoi:
    if req.runtime.store.get_workflow(req.id) is None:
        raise khong_tim_thay("quy trình")
    return PhanHoi({"workflow": _quy_trinh(req.runtime.store.rename_workflow(req.id, _ten(req, req.id)))})


def _luu(req: YeuCau, graph: dict[str, Any]) -> PhanHoi:
    row = req.runtime.store.save_graph(req.id, graph)
    if row is None:
        raise khong_tim_thay("quy trình")
    return PhanHoi({"workflow": _quy_trinh(row)})


def luu(req: YeuCau) -> PhanHoi:
    return _luu(req, chuan_hoa_graph(req.json().get("graph")))


def mac_dinh(req: YeuCau) -> PhanHoi:
    return _luu(req, graph_mac_dinh())


def chay(req: YeuCau) -> PhanHoi:
    # Phải ghi rõ {"dry_run": false} mới xin đăng thật; mọi giá trị khác đều là chạy thử.
    dry_run = req.json().get("dry_run") is not False
    try:
        run_id, _ = req.runtime.bo_chay.bat_dau(req.id, dry_run=dry_run)
    except LookupError:
        raise khong_tim_thay("quy trình") from None
    except DangChay as exc:
        raise LoiApi(str(exc), HTTPStatus.CONFLICT) from None
    return PhanHoi({"run_id": run_id}, HTTPStatus.ACCEPTED)


def cac_luot(req: YeuCau) -> PhanHoi:
    return PhanHoi({"runs": [_luot(r) for r in req.runtime.store.list_runs(req.id)]})


def mot_luot(req: YeuCau) -> PhanHoi:
    run = req.runtime.store.get_run(req.id)
    if run is None:
        raise khong_tim_thay("lượt chạy")
    logs = [
        {
            **{k: r[k] for k in ("id", "node_id", "node_type", "status", "error_message", "duration_ms", "created_at")},
            "input": json.loads(r["input_json"]),
            "output": json.loads(r["output_json"]),
        }
        for r in req.runtime.store.list_step_logs(req.id)
    ]
    return PhanHoi({"run": _luot(run), "logs": logs})


DUONG: list[Duong] = [
    ("GET", r"/api/loai-buoc", loai_buoc),
    ("GET", r"/api/workflows", danh_sach),
    ("POST", r"/api/workflows", tao),
    ("PATCH", r"/api/workflows/(\d+)", doi_ten),
    ("PUT", r"/api/workflows/(\d+)", luu),
    ("POST", r"/api/workflows/(\d+)/mac-dinh", mac_dinh),
    ("POST", r"/api/workflows/(\d+)/run", chay),
    ("GET", r"/api/workflows/(\d+)/runs", cac_luot),
    ("GET", r"/api/runs/(\d+)", mot_luot),
]
