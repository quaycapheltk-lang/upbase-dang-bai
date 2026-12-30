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
    "style_id", "mau_phu", "ghim_json",
}
LUU_TRU = "luu_tru"  # đợt đã huỷ nhưng có bài đã lên Trang: giữ tên và màu nhãn cho các bài đó


def trang_thai_ngay(n: dict[str, Any], post: dict[str, Any] | None) -> str:
    """Một chữ cho lịch: len_y, chot_y, viet, ve, cho_duyet, da_duyet, da_dang, loi."""
    if post is not None:
        return {"Đã đăng": "da_dang", "Đã duyệt": "da_duyet", "Lỗi": "loi"}.get(post["status"], "cho_duyet")
    return "cho_duyet" if n["buoc"] == XONG else n["buoc"]


class KeHoachMixin:
    def tao_ke_hoach(self, ten: str, che_do: str, chien_luoc: str, gio: str, gu: dict[str, Any], cac_ngay: list[dict[str, Any]], mau: str = "") -> int:
        now = now_text()
        with self._lock, self._connect() as conn:
            kh = conn.execute(
                "INSERT INTO ke_hoach (ten, che_do, chien_luoc, gio, gu_json, mau, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (ten, che_do, chien_luoc, gio, json.dumps(gu, ensure_ascii=False), mau, now, now),
            ).lastrowid
            conn.executemany(
                """INSERT INTO ke_hoach_ngay (ke_hoach_id, ngay, gio, dan_do, dac_biet, style_id, mau_phu, ghim_json, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                [(kh, n["ngay"], n["gio"] or gio, n["dan_do"], int(n["dac_biet"]), n.get("style_id", ""), n.get("mau_phu", ""), n.get("ghim_json", ""), now)
                 for n in cac_ngay],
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

    def doi_nhan_ke_hoach(self, kh_id: int, *, ten: str | None = None, mau: str | None = None) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE ke_hoach SET ten = COALESCE(?, ten), mau = COALESCE(?, mau), updated_at = ? WHERE id = ?",
                (ten, mau, now_text(), kh_id),
            )

    def ds_bo_style(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            return [{"id": r["id"], "ten": r["ten"], **json.loads(r["du_lieu_json"])} for r in conn.execute("SELECT * FROM bo_style ORDER BY id")]

    def luu_bo_style(self, bo_id: int, ten: str, du_lieu: dict[str, Any]) -> int:
        """`bo_id` = 0 là tạo mới. Trả 0 khi bộ đã bị xoá."""
        chu = json.dumps(du_lieu, ensure_ascii=False)
        with self._lock, self._connect() as conn:
            if not bo_id:
                return int(conn.execute("INSERT INTO bo_style (ten, du_lieu_json, updated_at) VALUES (?, ?, ?)", (ten, chu, now_text())).lastrowid)
            sua = conn.execute("UPDATE bo_style SET ten = ?, du_lieu_json = ?, updated_at = ? WHERE id = ?", (ten, chu, now_text(), bo_id))
            return bo_id if sua.rowcount else 0

    def xoa_bo_style(self, bo_id: int) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM bo_style WHERE id = ?", (bo_id,))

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
                    raise ValueError("Ngày đó đã có bài khác của cùng đợt này.") from None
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

    def cap_nhat_ngay_nguoi_dung(self, ngay_id: int, doi: dict[str, Any], *, bo_duyet: bool = False, doi_cho: bool = False) -> None:
        """Người dùng sửa ngày trên lịch: cập nhật ngày và bài đăng liên kết trong cùng một giao dịch.

        `doi_cho`: ngày mới đã có bài khác của cùng đợt thì bài đó lùi về ngày cũ, giữ giờ của nó.
        """
        cot = {k: v for k, v in doi.items() if k in COT_NGAY}
        if not cot and not bo_duyet:
            return
        now = now_text()
        with self._lock, self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row_n = conn.execute("SELECT * FROM ke_hoach_ngay WHERE id = ?", (ngay_id,)).fetchone()
            if row_n is None:
                return
            n = dict(row_n)
            row_p = conn.execute("SELECT * FROM posts WHERE id = ?", (n["post_id"],)).fetchone() if n["post_id"] else None
            post = dict(row_p) if row_p is not None else None
            if bo_duyet and post is None and n["post_id"] is not None:
                cot["post_id"] = None
            xoa_post_id: int | None = None
            doi_gio_post: tuple[str, int] | None = None
            if post is not None:
                if not bo_duyet and cot.keys() <= {"ngay", "gio"} and post["status"] == "Đã duyệt" and con_sua_duoc(post):
                    ngay_cu, gio_cu = post["scheduled_at"].split(" ", 1)
                    cot.setdefault("ngay", ngay_cu)
                    cot.setdefault("gio", gio_cu)
                    luc_moi = f"{cot['ngay']} {cot['gio']}"
                    if luc_moi <= now[:16]:
                        raise ValueError("Đã qua giờ đăng, hãy chọn giờ muộn hơn.")
                    doi_gio_post = (luc_moi, post["id"])
                elif bo_duyet or cot.keys() & {"noi_dung", "image_ref", "ngay", "gio"}:
                    if not con_sua_duoc(post):
                        raise ValueError("Bài này đã lên Trang hoặc đang đăng nên không sửa được nữa.")
                    ngay_cu, _, gio_cu = post["scheduled_at"].partition(" ")
                    if gio_cu:
                        cot.setdefault("ngay", ngay_cu)
                        cot.setdefault("gio", gio_cu)
                    cot.setdefault("noi_dung", post["content"])
                    cot.setdefault("image_ref", post["image_ref"])
                    cot["post_id"] = None
                    xoa_post_id = post["id"]
            if doi.keys() & {"noi_dung", "image_ref"}:
                cot["canh_bao"] = ""
                co_chu = cot.get("noi_dung", n["noi_dung"])
                co_anh = cot.get("image_ref", n["image_ref"])
                if co_chu and co_anh and n["buoc"] in (VIET, VE, LOI):
                    cot |= {"buoc": XONG, "loi": "", "hen_lai": ""}
            if not cot:
                return
            dat = ", ".join(f"{k} = ?" for k in cot)
            bai_kia = self._nhuong_ngay(conn, n, cot["ngay"], now) if doi_cho and cot.get("ngay", n["ngay"]) != n["ngay"] else None
            try:
                conn.execute(
                    f"UPDATE ke_hoach_ngay SET {dat}, phien = phien + 1, updated_at = ? WHERE id = ?",
                    (*cot.values(), now, ngay_id),
                )
            except sqlite3.IntegrityError:
                raise ValueError("Ngày đó đã có bài khác của cùng đợt này.") from None
            if bai_kia is not None:
                conn.execute("UPDATE ke_hoach_ngay SET ngay = ? WHERE id = ?", (n["ngay"], bai_kia))
            if doi_gio_post is not None:
                conn.execute(
                    "UPDATE posts SET scheduled_at = ?, updated_at = ? WHERE id = ?",
                    (doi_gio_post[0], now, doi_gio_post[1]),
                )
            elif xoa_post_id is not None:
                conn.execute("DELETE FROM posts WHERE id = ?", (xoa_post_id,))

    @staticmethod
    def _nhuong_ngay(conn: sqlite3.Connection, n: dict[str, Any], ngay_moi: str, now: str) -> int | None:
        """Bài đang giữ `ngay_moi` trong cùng đợt nhường chỗ và nhận ngày cũ của `n`. Trả id để ghi ngày sau khi `n` đã dời."""
        row = conn.execute("SELECT * FROM ke_hoach_ngay WHERE ke_hoach_id = ? AND ngay = ?", (n["ke_hoach_id"], ngay_moi)).fetchone()
        if row is None:
            return None
        if row["buoc"] not in (XONG, LOI):
            raise ValueError("Bài kia đang được viết hoặc vẽ, hãy chờ xong rồi đổi chỗ.")
        post = conn.execute("SELECT * FROM posts WHERE id = ?", (row["post_id"],)).fetchone() if row["post_id"] else None
        if post is not None and not con_sua_duoc(dict(post)):
            raise ValueError("Bài kia đã lên Trang hoặc đang đăng nên không đổi chỗ được.")
        gio = post["scheduled_at"].partition(" ")[2] if post is not None else row["gio"]
        if f"{n['ngay']} {gio}" <= now[:16]:
            raise ValueError("Đổi chỗ thì bài kia rơi vào giờ đã qua, hãy chọn ngày khác.")
        if post is not None:
            conn.execute("UPDATE posts SET scheduled_at = ?, updated_at = ? WHERE id = ?", (f"{n['ngay']} {gio}", now, post["id"]))
        # Mỗi đợt một bài một ngày, nên để trống chỗ trước rồi mới ghi ngày cũ của `n`.
        conn.execute("UPDATE ke_hoach_ngay SET ngay = ?, phien = phien + 1, updated_at = ? WHERE id = ?", (f"~{row['id']}", now, row["id"]))
        return row["id"]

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
                if post is not None and (
                    post["status"] == "Đã đăng"
                    or (post["status"] == "Đã duyệt" and not (post["idempotency_key"] or "").strip())
                ):
                    continue
                # Khi đã có bài trong posts (như vừa sửa ở trang Bài đăng), bản trong posts mới là bản người dùng đang thấy.
                noi_dung = post["content"] if post is not None else n["noi_dung"]
                image_ref = post["image_ref"] if post is not None else n["image_ref"]
                luc = post["scheduled_at"] if post is not None else f"{n['ngay']} {n['gio']}".strip()
                co_gio = post is not None or bool((n["gio"] or "").strip())
                ly_do = (
                    "bài đang giữ chỗ đăng, hãy kiểm tra Fanpage" if post is not None and not con_sua_duoc(dict(post))
                    else "bài chưa dựng xong" if n["buoc"] != XONG or not noi_dung.strip() or not co_gio
                    else "đã qua giờ đăng, hãy chọn giờ khác" if luc <= bay_gio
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
                        (luc, noi_dung, image_ref, post["title"] or n["chu_de"], nguoi_duyet, now, pid),
                    )
                    conn.execute(
                        "UPDATE ke_hoach_ngay SET noi_dung = ?, image_ref = ?, post_id = ?, updated_at = ? WHERE id = ?",
                        (noi_dung, image_ref, pid, now, nid),
                    )
                else:
                    pid = conn.execute(
                        """INSERT INTO posts (scheduled_at, content, image_ref, status, title, approved_by, created_at, updated_at)
                           VALUES (?, ?, ?, 'Đã duyệt', ?, ?, ?, ?)""",
                        (luc, noi_dung, image_ref, n["chu_de"], nguoi_duyet, now, now),
                    ).lastrowid
                    conn.execute("UPDATE ke_hoach_ngay SET post_id = ?, updated_at = ? WHERE id = ?", (pid, now, nid))
                xong.append(nid)
        return {"da_duyet": len(xong), "bo_qua": bo_qua}

    def go_bai_cua_ngay(self, ngay_id: int) -> None:
        """Ngày vừa bị sửa: gỡ bài đã duyệt để không đăng bản cũ. Bài đã lên Trang thì báo lỗi."""
        self.cap_nhat_ngay_nguoi_dung(ngay_id, {}, bo_duyet=True)

    def huy_ke_hoach(self, kh_id: int) -> int:
        """Gỡ mọi ngày chưa đăng cùng bài đang chờ của chúng. Bài đã lên Trang giữ nguyên trong lịch,
        đợt chuyển sang lưu trữ để các bài đó còn tên và màu nhãn; không có bài nào thì xoá hẳn."""
        go = giu = 0
        with self._lock, self._connect() as conn:
            for n in conn.execute("SELECT * FROM ke_hoach_ngay WHERE ke_hoach_id = ?", (kh_id,)).fetchall():
                post = conn.execute("SELECT * FROM posts WHERE id = ?", (n["post_id"],)).fetchone() if n["post_id"] else None
                if post is not None and not con_sua_duoc(dict(post)):
                    giu += 1
                    continue
                if post is not None:
                    conn.execute("DELETE FROM posts WHERE id = ?", (post["id"],))
                conn.execute("DELETE FROM ke_hoach_ngay WHERE id = ?", (n["id"],))
                go += 1
            if giu:
                conn.execute("UPDATE ke_hoach SET trang_thai = ?, updated_at = ? WHERE id = ?", (LUU_TRU, now_text(), kh_id))
            else:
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
