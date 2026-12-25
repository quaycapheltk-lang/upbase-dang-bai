"""Đồ dùng chung cho test: DB tạm, AI giả lập, máy chủ tạm. Không gọi mạng ngoài."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from harness.quy_trinh import chuan_hoa_graph
from harness.runtime import AppRuntime
from harness.web.may_chu import create_server


def gio(phut: int = -5) -> str:
    return (datetime.now() + timedelta(minutes=phut)).strftime("%Y-%m-%d %H:%M")


class TestCoRuntime(unittest.TestCase):
    dry_run = True

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = mock.patch.dict(
            os.environ, {"AI_WRITER_PROVIDER": "gia_lap", "NOTION_SYNC_ENABLED": "false", "APP_QUIET_LOG": "1"}
        )
        env.start()
        self.addCleanup(env.stop)
        self.tmp = Path(tmp.name)
        self.rt = AppRuntime(
            data_dir=self.tmp / "data", uploads_dir=self.tmp / "uploads",
            dry_run=self.dry_run, auto_scan_seconds=0, seed_sample=False,
        )
        self.store = self.rt.store

    def bai(self, content: str = "Bài thử", *, phut: int = -5, status: str = "Đã duyệt", **kw) -> int:
        return self.store.create_post(gio(phut), content, status=status, **kw)["id"]

    def quy_trinh(self, *buoc) -> int:
        """Mỗi bước là "loại" hoặc ("loại", {cấu hình}) hoặc ("loại", {cấu hình}, False) để tắt."""
        nodes = []
        for i, b in enumerate(buoc):
            loai, cfg, on = (b, {}, True) if isinstance(b, str) else (*b, True)[:3]
            nodes.append({"id": f"n{i}", "type": loai, "config": cfg, "enabled": on})
        return self.store.create_workflow("Test", graph=chuan_hoa_graph({"nodes": nodes}))["id"]

    def chay(self, wf_id: int, **kw):
        run = self.rt.bo_chay.chay(wf_id, **kw)
        return run, self.store.list_step_logs(run["id"])


class TestCoMayChu(TestCoRuntime):
    def setUp(self) -> None:
        super().setUp()
        self.server = create_server("127.0.0.1", 0, self.rt)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, args=(0.02,), daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def goi(self, method: str, path: str, body=None, headers=None) -> tuple[int, dict]:
        req = urllib.request.Request(
            self.url + path, method=method, headers=headers or {},
            data=json.dumps(body).encode() if body is not None else None,
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            with exc:
                return exc.code, json.loads(exc.read())
