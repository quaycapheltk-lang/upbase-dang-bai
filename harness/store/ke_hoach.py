"""Kế hoạch nhiều ngày: `ke_hoach` và từng ngày của nó `ke_hoach_ngay`."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from harness.config import now_text
from harness.dang_bai.dieu_kien import con_sua_duoc

# Việc kế tiếp của một ngày.
LEN_Y, CHOT_Y, VIET, VE, XONG, LOI = "len_y", "chot_y", "viet", "ve", "xong", "loi"
COT_NGAY = {
    "ngay", "gio", "dan_do", "dac_biet", "chu_de", "goc", "canh", "chu_tren_anh", "anh_goc_json", "noi_dung", "image_ref",
    "buoc", "yeu_cau", "canh_bao", "loi", "lan_thu", "hen_lai", "post_id",
}


def trang_thai_ngay(n: dict[str, Any], post: dict[str, Any] | None) -> str:
    """Một chữ cho lịch: len_y, chot_y, viet, ve, cho_duyet, da_duyet, da_dang, loi."""
    if post is not None:
        return {"Đã đăng": "da_dang", "Đã duyệt": "da_duyet", "Lỗi": "loi"}.get(post["status"], "cho_duyet")
    return "cho_duyet" if n["buoc"] == XONG else n["buoc"]


class KeHoachMixin:
    def tao_ke_hoach(self, ten: str, che_do: str, chien_luoc: str, gio: str, gu: dict[str, Any], cac_ngay: list[dict[str, Any]]) -> int:
        now = now_text()
        with self._lock, self._connect() as conn:
            dau = ", ".join("?" * len(cac_ngay))
            trung = conn.execute(
                f"SELECT ngay FROM ke_hoach_ngay WHERE ngay IN ({dau}) ORDER BY ngay", [n["ngay"] for n in cac_ngay]
            ).fetchall()
            if trung:
                ds = ", ".join(f"{r['ngay'][8:]}/{r['ngay'][5:7]}" for r in trung[:5])
                raise ValueError(f"Ngày {ds}{' và nhiều ngày khác' if len(trung) > 5 else ''} đã nằm trong một kế hoạch. Bỏ chọn hoặc huỷ kế hoạch cũ trước.")
            kh = conn.execute(
                "INSERT INTO ke_hoach (ten, che_do, chien_luoc, gio, gu_json, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (ten, che_do, chien_luoc, gio, json.dumps(gu, ensure_ascii=False), now, now),
            ).lastrowid
            conn.executemany(
                "INSERT INTO ke_hoach_ngay (ke_hoach_id, ngay, gio, dan_do, dac_biet, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                [(kh, n["ngay"], n["gio"] or gio, n["dan_do"], int(n["dac_biet"]), now) for n in cac_ngay],
            )
            return int(kh)

    def ds_ke_hoach(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            return [self._mo_ke_hoach(r) for r in conn.execute("SELECT * FROM ke_hoach ORDER BY id DESC")]

    def get_ke_hoach(self, kh_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM ke_hoach WHERE id = ?", (kh_id,)).fetchone()
            return self._mo_ke_hoach(row) if row else None

    @staticmethod
    def _mo_ke_hoach(row: Any) -> dict[str, Any]:
        d = dict(row)
        d["gu"] = json.loads(d.pop("gu_json"))
        return d

    def dat_trang_thai_ke_hoach(self, kh_id: int, trang_thai: str, *, gio: str | None = None) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE ke_hoach SET trang_thai = ?, gio = COALESCE(?, gio), updated_at = ? WHERE id = ?",
                (trang_thai, gio, now_text(), kh_id),
            )

    def ngay_cua_ke_hoach(self, kh_id: int) -> list[dict[str, Any]]:
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM ke_hoach_ngay WHERE ke_hoach_id = ? ORDER BY ngay", (kh_id,))]

    def ngay_trong_khoang(self, tu: str, den: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM ke_hoach_ngay WHERE ngay BETWEEN ? AND ? ORDER BY ngay", (tu, den))]

    def get_ngay(self, ngay_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM ke_hoach_ngay WHERE id = ?", (ngay_id,)).fetchone()
            return dict(row) if row else None

    def sua_ngay(self, ngay_id: int, doi: dict[str, Any], *, phien: int | None = None) -> bool:
        """`phien` có giá trị: AI ghi kết quả, chỉ nhận khi người dùng chưa sửa gì từ lúc AI bắt đầu.
        Không có: người dùng sửa, phiên tăng lên để kết quả AI đang chạy bị bỏ."""
        cot = {k: v for k, v in doi.items() if k in COT_NGAY}
        dat = ", ".join(f"{k} = ?" for k in cot)
        with self._lock, self._connect() as conn:
            if phien is None:
                try:
                    cur = conn.execute(
                        f"UPDATE ke_hoach_ngay SET {dat}, phien = phien + 1, updated_at = ? WHERE id = ?",
                        (*cot.values(), now_text(), ngay_id),
                    )
                except sqlite3.IntegrityError:
                    raise ValueError("Ngày đó đã có bài khác trong kế hoạch.") from None
            else:
                cur = conn.execute(
                    f"UPDATE ke_hoach_ngay SET {dat}, updated_at = ? WHERE id = ? AND phien = ?",
                    (*cot.values(), now_text(), ngay_id, phien),
                )
            return cur.rowcount == 1

    def viec_dang_cho(self) -> list[dict[str, Any]]:
        """Các ngày còn việc cho AI, của kế hoạch không bị tạm dừng, theo thứ tự ngày."""
        with self._connect() as conn:
            return [dict(r) for r in conn.execute(
                """SELECT n.* FROM ke_hoach_ngay n JOIN ke_hoach k ON k.id = n.ke_hoach_id
                   WHERE k.trang_thai = 'dang_dung' AND n.buoc IN ('viet', 've') AND n.hen_lai <= ?
                   ORDER BY n.ngay""", (now_text(),),
            )]

    def chuyen_buoc(self, kh_id: int, tu: str, den: str) -> int:
        with self._lock, self._connect() as conn:
            return conn.execute(
                "UPDATE ke_hoach_ngay SET buoc = ?, loi = '', lan_thu = 0, hen_lai = '', updated_at = ? WHERE ke_hoach_id = ? AND buoc = ?",
                (den, now_text(), kh_id, tu),
            ).rowcount

    def thu_lai_ngay_loi(self, kh_id: int) -> int:
        with self._lock, self._connect() as conn:
            return conn.execute(
                """UPDATE ke_hoach_ngay SET buoc = CASE WHEN noi_dung = '' THEN 'viet' ELSE 've' END,
                   loi = '', lan_thu = 0, hen_lai = '', updated_at = ? WHERE ke_hoach_id = ? AND (buoc = 'loi' OR hen_lai != '')""",
                (now_text(), kh_id),
            ).rowcount

    def duyet_ngay(self, ngay_ids: list[int], nguoi_duyet: str) -> dict[str, Any]:
        """Người duyệt đồng ý: tạo (hoặc cập nhật) bài Đã duyệt đúng ngày giờ. Trả số bài và lý do ngày bị bỏ qua."""
        now, bay_gio = now_text(), now_text()[:16]
        xong, bo_qua = [], []
        with self._lock, self._connect() as conn:
            for nid in ngay_ids:
                n = conn.execute("SELECT * FROM ke_hoach_ngay WHERE id = ?", (nid,)).fetchone()
                if n is None:
                    continue
                post = conn.execute("SELECT * FROM posts WHERE id = ?", (n["post_id"],)).fetchone() if n["post_id"] else None
                luc = f"{n['ngay']} {n['gio']}"
                if post is not None and post["status"] in ("Đã duyệt", "Đã đăng"):
                    continue
                ly_do = (
                    "bài chưa dựng xong" if n["buoc"] != XONG or not n["noi_dung"].strip()
                    else "đã qua giờ đăng, hãy chọn giờ khác" if luc <= bay_gio
                    else "bài đang giữ chỗ đăng, hãy kiểm tra Fanpage" if post is not None and not con_sua_duoc(dict(post))
                    else ""
                )
                if ly_do:
                    bo_qua.append({"id": nid, "ngay": n["ngay"], "ly_do": ly_do})
                    continue
                if post is not None:
                    pid = post["id"]
                    conn.execute(
                        """UPDATE posts SET scheduled_at = ?, content = ?, image_ref = ?, title = ?, status = 'Đã duyệt',
                           approved_by = ?, error_note = '', idempotency_key = '', updated_at = ? WHERE id = ?""",
                        (luc, n["noi_dung"], n["image_ref"], n["chu_de"], nguoi_duyet, now, pid),
                    )
                else:
                    pid = conn.execute(
                        """INSERT INTO posts (scheduled_at, content, image_ref, status, title, approved_by, created_at, updated_at)
                           VALUES (?, ?, ?, 'Đã duyệt', ?, ?, ?, ?)""",
                        (luc, n["noi_dung"], n["image_ref"], n["chu_de"], nguoi_duyet, now, now),
                    ).lastrowid
                conn.execute("UPDATE ke_hoach_ngay SET post_id = ?, updated_at = ? WHERE id = ?", (pid, now, nid))
                xong.append(nid)
        return {"da_duyet": len(xong), "bo_qua": bo_qua}

    def go_bai_cua_ngay(self, ngay_id: int) -> None:
        """Ngày vừa bị sửa: gỡ bài đã duyệt để không đăng bản cũ. Bài đã lên Trang thì báo lỗi."""
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT p.* FROM posts p JOIN ke_hoach_ngay n ON n.post_id = p.id WHERE n.id = ?", (ngay_id,)
            ).fetchone()
            if row is not None and not con_sua_duoc(dict(row)):
                raise ValueError("Bài này đã lên Trang hoặc đang đăng nên không sửa được nữa.")
            if row is not None:
                # Chữ, ảnh có thể đã được sửa ở trang Bài đăng: mang bản mới nhất về ngày rồi mới gỡ bài.
                conn.execute(
                    "UPDATE ke_hoach_ngay SET noi_dung = ?, image_ref = ? WHERE id = ?", (row["content"], row["image_ref"], ngay_id)
                )
                conn.execute("DELETE FROM posts WHERE id = ?", (row["id"],))
            conn.execute("UPDATE ke_hoach_ngay SET post_id = NULL WHERE id = ?", (ngay_id,))

    def huy_ke_hoach(self, kh_id: int) -> int:
        """Gỡ mọi ngày chưa đăng cùng bài đang chờ của chúng. Bài đã lên Trang giữ nguyên trong lịch."""
        go = 0
        with self._lock, self._connect() as conn:
            for n in conn.execute("SELECT * FROM ke_hoach_ngay WHERE ke_hoach_id = ?", (kh_id,)).fetchall():
                post = conn.execute("SELECT * FROM posts WHERE id = ?", (n["post_id"],)).fetchone() if n["post_id"] else None
                if post is not None and con_sua_duoc(dict(post)):
                    conn.execute("DELETE FROM posts WHERE id = ?", (post["id"],))
                go += post is None or con_sua_duoc(dict(post))
            conn.execute("DELETE FROM ke_hoach_ngay WHERE ke_hoach_id = ?", (kh_id,))
            conn.execute("DELETE FROM ke_hoach WHERE id = ?", (kh_id,))
        return go

    def danh_dau_lo_ngay(self, hom_nay: str) -> int:
        """Bài của kế hoạch lỡ sang ngày khác (máy tắt): không đăng dồn, chờ người dùng chọn ngày giờ mới."""
        with self._lock, self._connect() as conn:
            return conn.execute(
                """UPDATE posts SET status = 'Lỗi', updated_at = ?,
                       error_note = 'Lỡ ngày đăng vì ứng dụng không mở. Chọn ngày giờ mới rồi duyệt lại.'
                   WHERE status = 'Đã duyệt' AND post_url = '' AND idempotency_key = '' AND scheduled_at < ?
                     AND id IN (SELECT post_id FROM ke_hoach_ngay WHERE post_id IS NOT NULL)""",
                (now_text(), hom_nay),
            ).rowcount
