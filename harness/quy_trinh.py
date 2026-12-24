"""Quy trình: kiểm tra cấu hình, chạy từng bước, hẹn giờ."""

from __future__ import annotations

import json
import logging
import threading
import time
from typing import Any

from harness.buoc import CAC_BUOC
from harness.buoc.khung import NguCanh

log = logging.getLogger(__name__)
MAX_BUOC = 50
TEN_MAC_DINH = "Quy trình đăng bài"
_MAC_DINH = (
    ("trigger_schedule", False),
    ("source_notion", False),
    ("ai_writer", True),
    ("source_db", True),
    ("gate_approval", True),
    ("action_publish", True),
    ("action_writeback", True),
    ("action_notify_log", True),
)


def chuan_hoa_graph(graph: Any) -> dict[str, Any]:
    """Kiểm tra và làm sạch quy trình trước khi lưu. Thứ tự chạy là thứ tự của `nodes`."""
    nodes = graph.get("nodes") if isinstance(graph, dict) else None
    if not isinstance(nodes, list):
        raise ValueError("Quy trình phải có danh sách bước (nodes).")
    if len(nodes) > MAX_BUOC:
        raise ValueError(f"Quy trình tối đa {MAX_BUOC} bước.")
    sach: list[dict[str, Any]] = []
    da_co: set[str] = set()
    for i, node in enumerate(nodes):
        if not isinstance(node, dict):
            raise ValueError(f"Bước thứ {i + 1} không hợp lệ.")
        node_id = str(node.get("id") or "").strip()
        if not node_id or node_id in da_co:
            raise ValueError(f"Bước thứ {i + 1} thiếu mã hoặc trùng mã.")
        da_co.add(node_id)
        loai = CAC_BUOC.get(str(node.get("type")))
        if loai is None:
            raise ValueError(f"Bước thứ {i + 1} có loại không hỗ trợ: {node.get('type')}")
        enabled = node.get("enabled", True)
        if not isinstance(enabled, bool):
            raise ValueError(f"Bước thứ {i + 1}: bật/tắt không hợp lệ.")
        sach.append(
            {
                "id": node_id,
                "type": loai.loai,
                "label": str(node.get("label") or loai.ten).strip()[:120] or loai.ten,
                "enabled": enabled,
                "position": {"x": 80 + 260 * i, "y": 180},
                "config": loai.chuan_hoa_cau_hinh(node.get("config")),
            }
        )
    edges = [
        {"id": f"e{i}", "source": a["id"], "sourcePort": "out", "target": b["id"], "targetPort": "in", "condition": "always"}
        for i, (a, b) in enumerate(zip(sach, sach[1:]), start=1)
    ]
    return {"version": 1, "viewport": {"x": 0, "y": 0, "zoom": 1}, "nodes": sach, "edges": edges}


def graph_mac_dinh() -> dict[str, Any]:
    return chuan_hoa_graph(
        {"nodes": [{"id": f"node_{i}", "type": t, "enabled": on} for i, (t, on) in enumerate(_MAC_DINH, start=1)]}
    )


class DangChay(Exception):
    """Đã có một lượt khác đang chạy."""


class BoChay:
    """Chạy từng quy trình một. Mỗi bước ghi một dòng nhật ký ngay khi xong."""

    def __init__(self, runtime: Any) -> None:
        self.runtime = runtime
        self._lock = threading.Lock()

    def bat_dau(self, workflow_id: int, *, dry_run: bool = True, trigger: str = "manual") -> tuple[int, threading.Thread]:
        """Chạy nền, trả về (mã lượt chạy, luồng). Nhật ký đọc dần từ DB."""
        store = self.runtime.store
        workflow = store.get_workflow(workflow_id)
        if workflow is None:
            raise LookupError("Không tìm thấy quy trình.")
        if not self._lock.acquire(blocking=False):
            raise DangChay("Đang có một lượt chạy khác, chờ xong rồi thử lại.")
        try:
            # Ứng dụng ở chế độ chạy thử thì không lượt nào được đăng thật.
            dry_run = dry_run or self.runtime.dry_run
            graph = chuan_hoa_graph(json.loads(workflow["graph_json"]))
            run = store.create_workflow_run(workflow_id, trigger_type=trigger, dry_run=dry_run)
            thread = threading.Thread(target=self._chay, args=(run["id"], graph, dry_run, trigger), daemon=True)
            thread.start()
        except BaseException:
            self._lock.release()
            raise
        return run["id"], thread

    def chay(self, workflow_id: int, *, dry_run: bool = True, trigger: str = "manual") -> dict[str, Any]:
        """Chạy và chờ xong."""
        run_id, thread = self.bat_dau(workflow_id, dry_run=dry_run, trigger=trigger)
        thread.join()
        return self.runtime.store.get_run(run_id)

    def _chay(self, run_id: int, graph: dict[str, Any], dry_run: bool, trigger: str) -> None:
        store = self.runtime.store
        ctx = NguCanh(self.runtime, dry_run, trigger)
        dem = {"ok": 0, "skipped": 0, "error": 0}
        try:
            dung_vi = ""
            for node in graph["nodes"]:
                trang_thai, dung = self._chay_buoc(run_id, node, ctx, dung_vi)
                dem[trang_thai] += 1
                dung_vi = dung_vi or dung
            store.finish_run(run_id, "failed" if dem["error"] else "success", dem)
        except Exception as exc:  # noqa: BLE001
            log.exception("Lượt chạy #%s hỏng", run_id)
            store.finish_run(run_id, "failed", {**dem, "loi": str(exc)})
        finally:
            self._lock.release()

    def _chay_buoc(self, run_id: int, node: dict[str, Any], ctx: NguCanh, dung_vi: str) -> tuple[str, str]:
        def ghi(status: str, thong_bao: str, du_lieu: dict[str, Any] | None = None, error: str = "") -> str:
            self.runtime.store.append_step_log(
                run_id,
                node["id"],
                node["type"],
                status=status,
                input_data=dau_vao,
                output_data={"ten": node["label"], "thong_bao": thong_bao, "du_lieu": du_lieu or {}},
                error_message=error,
                duration_ms=int((time.monotonic() - bat_dau) * 1000),
            )
            return status

        dau_vao = {"cau_hinh": node["config"], **ctx.tom_tat()}
        bat_dau = time.monotonic()
        if dung_vi:
            return ghi("skipped", f"Không chạy vì bước “{dung_vi}” bị lỗi."), ""
        if not node["enabled"]:
            return ghi("skipped", "Bước đang tắt."), ""
        try:
            kq = CAC_BUOC[node["type"]].chay(ctx, node["config"])
        except Exception as exc:  # noqa: BLE001
            log.exception("Bước %s lỗi", node["type"])
            return ghi("error", "Bước bị lỗi, dừng quy trình.", error=str(exc) or type(exc).__name__), node["label"]
        status = "error" if kq.loi else "skipped" if kq.bo_qua else "ok"
        return ghi(status, kq.thong_bao, kq.du_lieu, "\n".join(kq.loi)), ""


class HenGio:
    """Cứ `nhip` giây xem quy trình nào có bước Hẹn giờ đang bật và đã đến lượt."""

    def __init__(self, runtime: Any, nhip: int) -> None:
        self.runtime = runtime
        self.nhip = nhip
        self._dung = threading.Event()
        self._lan_cuoi: dict[int, float] = {}

    def bat_dau(self) -> None:
        if self.nhip > 0:
            threading.Thread(target=self._vong_lap, daemon=True).start()

    def dung(self) -> None:
        self._dung.set()

    def _vong_lap(self) -> None:
        while not self._dung.wait(self.nhip):
            try:
                self.kiem_tra(time.monotonic())
            except Exception:  # noqa: BLE001
                log.exception("Lỗi khi kiểm tra hẹn giờ")

    def kiem_tra(self, bay_gio: float) -> list[int]:
        """Khởi động các quy trình đến lượt, trả về mã các lượt chạy."""
        runs: list[int] = []
        for wf in self.runtime.store.list_workflows():
            chu_ky = [
                n["config"].get("interval_seconds", 300)
                for n in json.loads(wf["graph_json"])["nodes"]
                if n["type"] == "trigger_schedule" and n.get("enabled", True)
            ]
            if not wf["is_active"] or not chu_ky:
                self._lan_cuoi.pop(wf["id"], None)
                continue
            if bay_gio - self._lan_cuoi.get(wf["id"], float("-inf")) < min(chu_ky):
                continue
            try:
                run_id, _ = self.runtime.bo_chay.bat_dau(wf["id"], dry_run=self.runtime.dry_run, trigger="schedule")
            except DangChay:
                continue
            self._lan_cuoi[wf["id"]] = bay_gio
            runs.append(run_id)
        return runs
