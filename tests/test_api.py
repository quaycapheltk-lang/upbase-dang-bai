"""API qua HTTP thật trên máy (cổng tạm)."""

from __future__ import annotations

import time
import unittest

from ho_tro import TestCoMayChu, gio


class Api(TestCoMayChu):
    def cho_xong(self, run_id: int) -> dict:
        for _ in range(200):
            data = self.goi("GET", f"/api/runs/{run_id}")[1]
            if data["run"]["status"] != "running":
                return data
            time.sleep(0.02)
        self.fail("Lượt chạy không kết thúc")

    def test_sap_xep_luu_va_chay_thu(self) -> None:
        [wf] = self.goi("GET", "/api/workflows")[1]["workflows"]
        nodes = wf["graph"]["nodes"]
        nodes.append(nodes.pop(0))
        nodes[0]["label"] = "Tên mới"
        self.assertEqual(self.goi("PUT", f"/api/workflows/{wf['id']}", {"graph": {"nodes": nodes}})[0], 200)
        [sau] = self.goi("GET", "/api/workflows")[1]["workflows"]
        self.assertEqual([n["id"] for n in sau["graph"]["nodes"]], [n["id"] for n in nodes])

        self.bai()
        code, data = self.goi("POST", f"/api/workflows/{wf['id']}/run", {})
        self.assertEqual(code, 202)
        ket_qua = self.cho_xong(data["run_id"])
        self.assertEqual((ket_qua["run"]["status"], ket_qua["run"]["dry_run"]), ("success", 1))
        self.assertEqual(ket_qua["logs"][0]["output"]["ten"], "Tên mới")
        self.assertEqual(len(ket_qua["logs"]), len(nodes))
        self.assertEqual(len(self.goi("GET", f"/api/workflows/{wf['id']}/runs")[1]["runs"]), 1)

        self.assertEqual(self.goi("PUT", f"/api/workflows/{wf['id']}", {"graph": {"nodes": [{"type": "la"}]}})[0], 400)
        self.assertEqual(self.goi("POST", "/api/workflows/99/run", {})[0], 404)
        self.goi("POST", f"/api/workflows/{wf['id']}/mac-dinh")
        [lai] = self.goi("GET", "/api/workflows")[1]["workflows"]
        self.assertEqual(lai["graph"]["nodes"][0]["type"], "trigger_schedule")

    def test_ban_nhap(self) -> None:
        self.assertEqual(self.goi("POST", "/api/drafts", {"brief_title": " "})[0], 400)
        ma = self.goi("POST", "/api/drafts", {"brief_title": "Trà"})[1]["draft"]["id"]
        # Không thể lách qua API sửa để tự duyệt.
        self.assertEqual(self.goi("PATCH", f"/api/drafts/{ma}", {"status": "Chờ duyệt"})[1]["draft"]["status"], "Ý tưởng")
        self.rt.viet_ban_nhap(ma)
        self.goi("PATCH", f"/api/drafts/{ma}", {"generated_caption": "Đã sửa"})
        code, data = self.goi("POST", f"/api/drafts/{ma}/duyet", {"scheduled_at": gio(), "reviewer": "Lan"})
        self.assertEqual(code, 201)
        self.assertTrue(data["post"]["content"].startswith("Đã sửa"))
        self.assertEqual(self.goi("POST", f"/api/drafts/{ma}/viet-lai")[0], 400)
        self.assertEqual(self.goi("DELETE", f"/api/drafts/{ma}")[0], 200)
        self.assertEqual(self.goi("DELETE", f"/api/drafts/{ma}")[0], 404)

    def test_chan_trang_la_va_doc_file_ngoai(self) -> None:
        self.assertEqual(self.goi("POST", "/api/run-due", headers={"Origin": "https://la.example"})[0], 403)
        self.assertEqual(self.goi("POST", "/api/run-due", headers={"Origin": self.url})[0], 200)
        for path in ("/static/../app.py", "/static/%2e%2e/app.py", "/uploads/%2e%2e/data/posts.db"):
            self.assertEqual(self.goi("GET", path)[0], 404)


if __name__ == "__main__":
    unittest.main()
