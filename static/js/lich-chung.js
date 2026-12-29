import { el, icon } from "./chung.js";
import { media } from "./kho-anh.js";

export const THU_TU = ["Chủ Nhật", "Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy"];
export const THU_NGAN = ["CN", "T2", "T3", "T4", "T5", "T6", "T7"];

export const pad2 = (n) => String(n).padStart(2, "0");
export function sangISO(d) {
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
}
export function tuISO(iso) {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y, m - 1, d);
}
export function themNgayISO(iso, n) {
  const d = tuISO(iso);
  d.setDate(d.getDate() + n);
  return sangISO(d);
}
export const dauTuanISO = (iso) => themNgayISO(iso, -((tuISO(iso).getDay() + 6) % 7));
export function khoangNgay(a, b) {
  const [tu, den] = a <= b ? [a, b] : [b, a];
  const ds = [];
  for (let x = tu; x <= den && ds.length < 400; x = themNgayISO(x, 1)) ds.push(x);
  return ds;
}
export const dm = (iso) => `${Number(iso.slice(8, 10))}/${Number(iso.slice(5, 7))}`;
export const dmy = (iso) => `${dm(iso)}/${iso.slice(0, 4)}`;
export function tieuDeNgay(iso) {
  const d = tuISO(iso);
  return `${THU_TU[d.getDay()]}, ${d.getDate()}/${d.getMonth() + 1}`;
}
export const dauThang = (d) => new Date(d.getFullYear(), d.getMonth(), 1);
export const tenThang = (d) => `Tháng ${d.getMonth() + 1}, ${d.getFullYear()}`;

export function dichChuotNgay(homNay, iso) {
  if (iso < homNay) return -1;
  if (iso === homNay) return 0;
  return 1;
}

export const TT = {
  len_y: { nhan: "Đang lên ý", hinh: "bong-den", lop: "tt-lam" },
  chot_y: { nhan: "Chờ chốt ý", hinh: "but", lop: "tt-cho" },
  viet: { nhan: "Đang viết", hinh: "but", lop: "tt-lam" },
  ve: { nhan: "Đang vẽ ảnh", hinh: "anh", lop: "tt-lam" },
  cho_duyet: { nhan: "Chờ duyệt", hinh: "mat", lop: "tt-cho" },
  da_duyet: { nhan: "Sẽ đăng", hinh: "dong-ho", lop: "tt-sang" },
  da_dang: { nhan: "Đã đăng", hinh: "tich", lop: "tt-xong" },
  loi: { nhan: "Lỗi", hinh: "canh-bao", lop: "tt-loi" },
};
export const nhanTT = (m) => (m.trang_thai === "da_dang" && m.chay_thu ? "Đăng thử" : (TT[m.trang_thai] || TT.len_y).nhan);

export function iconTT(m) {
  const tt = TT[m.trang_thai] || TT.len_y;
  return icon(m.trang_thai === "da_dang" && m.chay_thu ? "gui" : tt.hinh);
}

export function dauTrangThaiMuc(m, ngan = false) {
  const lop = (TT[m.trang_thai] || TT.len_y).lop;
  const chu = ngan ? nhanTT(m).replace("Đang ", "") : nhanTT(m);
  return el("span", { className: `muc-tt ${lop}` }, iconTT(m), el("span", {}, chu));
}

export function anhCua(ref, ten = "") {
  if (!ref) return "";
  const u = /^https?:\/\//i.test(ref) ? ref : `/uploads/${encodeURIComponent(ref)}`;
  return /\.(mp4|mov)(?:[?#]|$)/i.test(ref) ? el("video", { src: u, muted: true }) : el("img", { src: u, alt: ten, loading: "lazy" });
}

export { icon, el, media };
