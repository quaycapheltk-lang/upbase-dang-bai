"""Kiểm tra soạn tay, dùng lại ảnh, đọc số liệu và báo cáo Agent."""

import json
import urllib.request
from unittest import mock

import meta_client
from ho_tro import TestCoMayChu


class BienTapTheoDoi(TestCoMayChu):
    def test_viet_tay_luu_anh_va_tai_lai(self):
        status, draft = self.goi("POST", "/api/viet/tu-viet", {"tieu_de": "Viết tay"})
        self.assertEqual(status, 201)
        draft_id = draft["id"]
        request = urllib.request.Request(
            self.url + "/api/uploads",
            data=b'--A\r\nContent-Disposition: form-data; name="file"; filename="anh.png"\r\n\r\nimage\r\n--A--\r\n',
            headers={"Content-Type": "multipart/form-data; boundary=A"},
        )
        with urllib.request.urlopen(request, timeout=2) as resp:
            anh = json.load(resp)
        self.assertEqual(self.goi("GET", f"/api/assets/{anh['asset_id']}")[1]["asset"]["name"], "anh.png")
        status, _ = self.goi("PATCH", f"/api/viet/{draft_id}/nhap", {"noi_dung": "Chữ tự gõ", "image_ref": anh["image_ref"]})
        self.assertEqual(status, 200)
        bai, = self.goi("GET", "/api/viet")[1]["bai"]
        self.assertEqual((bai["chu"], bai["anh"]), ("Chữ tự gõ", anh["image_ref"]))
        result, = self.store.list_drafts()
        self.assertEqual(result["writer_provider"], "manual")
        status, data = self.goi("POST", f"/api/viet/{draft_id}/len-lich", {
            "noi_dung": "Chữ tự gõ", "image_ref": anh["image_ref"], "scheduled_at": "2027-01-02T09:00",
        })
        self.assertEqual(status, 200)
        self.assertEqual(data["post"]["image_ref"], anh["image_ref"])

    def test_ma_anh_duoc_gan_vao_bai_ai(self):
        asset = self.store.create_asset("Ảnh mẫu", local_path="mau.png")
        with mock.patch.object(self.rt, "viet_nen"):
            status, _ = self.goi("POST", "/api/viet", {"yeu_cau": f"Okinawa #ảnh-{asset['id']}"})
        self.assertEqual(status, 201)
        draft, = self.store.list_drafts()
        self.assertEqual(draft["brief_input"], "Okinawa")
        self.assertEqual(json.loads(draft["asset_ids_json"]), [asset["id"]])

    def test_so_lieu_doc_va_luu_gia_tri_0(self):
        self.rt.dang_bai.cau_hinh.page_id = "123"
        self.rt.dang_bai.cau_hinh.access_token = "test"
        self.rt.dang_bai.cau_hinh.token_file = None
        post_id = self.bai(status="Đã đăng")
        self.store.update_post(post_id, {"post_url": "https://www.facebook.com/123_456"})
        dry_id = self.bai(status="Đã đăng")
        self.store.update_post(dry_id, {"post_url": "https://facebook.com/dry-run/page/posts/2"})
        so = {"views": 0, "reactions": 4, "comments": 1, "shares": None}
        with mock.patch("harness.web.api_theo_doi.doc_so_lieu_bai", return_value=(so, "")) as doc:
            status, result = self.goi("POST", "/api/insights/refresh", {})
        self.assertEqual(status, 200)
        doc.assert_called_once_with("123_456", "test", self.rt.graph_version)
        self.assertEqual([x["id"] for x in result["posts"]], [post_id])
        metrics = self.goi("GET", "/api/insights")[1]["posts"][0]["metrics"]
        self.assertEqual({k: metrics[k] for k in so}, so)

    def test_doc_dung_metric_cua_meta(self):
        responses = []
        for data in (
            {"comments": {"summary": {"total_count": 0}}, "shares": {"count": 3}},
            {"data": [{"name": "post_media_view", "values": [{"value": 17}]}]},
        ):
            response = mock.MagicMock()
            response.__enter__.return_value.read.return_value = json.dumps(data).encode()
            responses.append(response)
        with mock.patch.object(urllib.request, "urlopen", side_effect=responses) as call:
            metrics, error = meta_client.doc_so_lieu_bai("123_456", "test", "v25.0")
        self.assertEqual(error, "")
        self.assertEqual(metrics, {"views": 17, "reactions": None, "comments": 0, "shares": 3})
        self.assertIn("/insights?metric=post_media_view", call.call_args.args[0].full_url)
        self.assertEqual(call.call_args.args[0].get_header("Authorization"), "Bearer test")

    def test_bao_cao_agent_co_nguon_du_lieu(self):
        self.bai("")
        self.rt.run_due_posts()
        self.assertEqual(self.goi("POST", "/api/agent-report/notes", {"note": "Đã rà bài thử"})[0], 201)
        self.store.ghi_nhan_agent("ai_edit", "Rút gọn", 13)
        status, result = self.goi("GET", "/api/agent-report/7")
        self.assertEqual(status, 200)
        self.assertEqual(result["runs"][0]["total"], 1)
        self.assertEqual((result["errors"][0]["total"], result["errors"][0]["dry_run"]), (1, 1))
        self.assertIn("Thiếu nội dung", result["errors"][0]["loi"])
        self.assertEqual(result["edits"], [{"note": "Rút gọn", "total": 1}])
        self.assertEqual(result["notes"][1]["note"], "Đã rà bài thử")
        self.assertIn("drafts", result)
        self.assertIn("posts", result)

    def test_tu_viet_cap_nhat_tieu_de_va_xoa_anh_kho(self):
        status, draft = self.goi("POST", "/api/viet/tu-viet", {})
        self.assertEqual(status, 201)
        self.goi("PATCH", f"/api/viet/{draft['id']}/nhap", {"noi_dung": "Dòng mở đầu tự viết\nĐoạn thứ hai"})
        bai = next(b for b in self.goi("GET", "/api/viet")[1]["bai"] if b["id"] == draft["id"])
        self.assertEqual(bai["tieu_de"], "Dòng mở đầu tự viết")

        asset = self.store.create_asset("Tệp thử", local_path="thu.png")
        with urllib.request.urlopen(self.url + "/kho-anh", timeout=2) as resp:
            self.assertEqual(resp.status, 200)
        self.assertEqual(self.goi("DELETE", f"/api/assets/{asset['id']}")[0], 200)
        self.assertEqual(self.goi("DELETE", f"/api/assets/{asset['id']}")[0], 404)
