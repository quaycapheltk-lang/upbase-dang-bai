"""Đăng video với Meta giả: thay `urlopen`, không gọi mạng."""

from __future__ import annotations

import io
import json
import unittest
import urllib.error
import urllib.parse
import urllib.request
from unittest import mock

from ho_tro import TestCoMayChu

import meta_client
from meta_client import publish_to_facebook_page

MP4 = b"\x00\x00\x00\x18ftypmp42" + bytes(range(256)) + b"\r\n\r\n--x\r\n"


class DangVideo(TestCoMayChu):
    def dang(self, ref: str = "", tra=None, loi=None):
        """Gọi đường đăng thật với Meta giả, trả về (kết quả, yêu cầu đã gửi)."""
        resp = mock.MagicMock()
        resp.__enter__.return_value.read.return_value = json.dumps(tra or {"id": "99"}).encode()
        with mock.patch.object(meta_client.urllib.request, "urlopen", return_value=resp, side_effect=loi) as goi:
            res = publish_to_facebook_page(
                1, "Lời bài", ref, dry_run=False, page_id="123", access_token="bi-mat", uploads_dir=self.rt.uploads_dir
            )
        self.goi_meta = goi
        return res, goi.call_args.args[0] if goi.called else None

    def test_chay_thu_ra_link_gia(self) -> None:
        ten = self.rt.save_uploaded_image("clip.mp4", MP4)
        bai = [self.bai(image_ref=r) for r in (ten, "https://example.com/a.MP4?x=1")]
        with mock.patch.object(urllib.request, "urlopen", side_effect=AssertionError("không được gọi mạng")):
            self.rt.run_due_posts()
        for b in bai:
            post = self.store.get_post(b)
            self.assertEqual(post["status"], "Đã đăng")
            self.assertIn("dry-run", post["post_url"])

    def test_video_qua_link_goi_dung_dia_chi(self) -> None:
        res, req = self.dang("https://example.com/clip.mp4")
        self.assertEqual(req.full_url, "https://graph-video.facebook.com/v25.0/123/videos")
        o = dict(urllib.parse.parse_qsl(req.data.decode()))
        self.assertEqual(
            o, {"description": "Lời bài", "file_url": "https://example.com/clip.mp4", "access_token": "bi-mat"}
        )
        self.assertEqual(res.post_url, "https://www.facebook.com/123/videos/99")
        self.assertEqual(self.goi_meta.call_args.kwargs["timeout"], meta_client.CHO_VIDEO)

    def test_video_tu_may_gui_kem_file(self) -> None:
        res, req = self.dang(self.rt.save_uploaded_image("clip.mov", MP4))
        self.assertTrue(res.ok)
        self.assertTrue(req.full_url.endswith("/123/videos"))
        self.assertIn(b'name="source"; filename=', req.data)
        self.assertIn(b'name="description"', req.data)
        self.assertIn(MP4, req.data)

    def test_anh_va_chu_van_nhu_cu(self) -> None:
        _, req = self.dang("https://example.com/a.jpg", {"id": "1", "post_id": "123_1"})
        self.assertEqual(req.full_url, "https://graph.facebook.com/v25.0/123/photos")
        self.assertEqual(set(dict(urllib.parse.parse_qsl(req.data.decode()))), {"caption", "url", "access_token"})
        res, req = self.dang("", {"id": "123_2"})
        self.assertEqual(req.full_url, "https://graph.facebook.com/v25.0/123/feed")
        self.assertEqual(set(dict(urllib.parse.parse_qsl(req.data.decode()))), {"message", "access_token"})
        self.assertEqual(res.post_url, "https://www.facebook.com/123_2")

    def test_sai_dinh_dang_hoac_qua_nang(self) -> None:
        res, req = self.dang("https://example.com/clip.avi")
        self.assertIsNone(req)
        self.assertIn("đổi sang MP4", res.error)
        with self.assertRaisesRegex(ValueError, "đổi sang MP4"):
            self.rt.save_uploaded_image("a.mkv", MP4)
        with self.assertRaisesRegex(ValueError, "không phải video"):
            self.rt.save_uploaded_image("a.mp4", b"day la file chu")
        ten = self.rt.save_uploaded_image("a.mp4", MP4)
        with mock.patch.object(meta_client, "MAX_VIDEO_BYTES", 10):
            with self.assertRaisesRegex(ValueError, "vượt quá"):
                self.rt.save_uploaded_image("a.mp4", MP4)
            self.assertIn("vượt quá", self.dang(ten)[0].error)

    def test_loi_meta_khong_lo_token(self) -> None:
        loi = urllib.error.HTTPError("u", 400, "x", {}, io.BytesIO(b"Malformed access token bi-mat"))
        res, _ = self.dang("https://example.com/a.mp4", loi=loi)
        self.assertIn("HTTP 400", res.error)
        self.assertNotIn("bi-mat", res.error)
        res, _ = self.dang("https://example.com/a.mp4", loi=TimeoutError())
        self.assertIn("xem Fanpage", res.error)

    def test_tai_video_len_qua_form(self) -> None:
        than = b"".join(
            f'--RANH\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
            for k, v in {"content": "Chào\r\nbạn", "scheduled_at": "2026-12-01T09:00", "image_ref": ""}.items()
        )
        than += 'Content-Disposition: form-data; name="image_file"; filename="video của tôi.mp4"\r\n'.encode().join(
            [b"--RANH\r\n", b"Content-Type: video/mp4\r\n\r\n"]
        ) + MP4 + b"\r\n--RANH--\r\n"
        req = urllib.request.Request(
            self.url + "/api/posts", data=than, headers={"Content-Type": "multipart/form-data; boundary=RANH"}
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            post = json.loads(resp.read())["post"]
        self.assertEqual(post["content"], "Chào\r\nbạn")
        self.assertEqual((self.rt.uploads_dir / post["image_ref"]).read_bytes(), MP4)


if __name__ == "__main__":
    unittest.main()
