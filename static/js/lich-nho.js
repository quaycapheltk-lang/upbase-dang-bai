// Lịch nhỏ chọn ngày: bấm để thêm hoặc bỏ một ngày. Dùng cho cả đợt và cho ngày riêng của một style.
import { el, icon } from "./chung.js";

const THU = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"];
const hai = (n) => String(n).padStart(2, "0");
export const isoCua = (d) => `${d.getFullYear()}-${hai(d.getMonth() + 1)}-${hai(d.getDate())}`;
export const ngayNgan = (iso) => `${Number(iso.slice(8))}/${Number(iso.slice(5, 7))}`;

function cacThang(tu, den) {
  const ra = [];
  let [y, m] = tu.split("-").map(Number);
  const [y2, m2] = den.split("-").map(Number);
  while (y < y2 || (y === y2 && m <= m2)) {
    ra.push([y, m]);
    if (++m > 12) { m = 1; y += 1; }
  }
  return ra;
}

/**
 * layNgay(): mảng ngày đang chọn; doi(iso): đổi một ngày; choPhep(iso): ngày bấm được;
 * dauNgay(iso): {lop, chu} ghi chú thêm; chiThangCoNgay: chỉ vẽ các tháng có ngày trong khoangNgay().
 */
export function taoLichNho(host, { layNgay, doi, choPhep, dauNgay = () => ({}), khoangNgay = null }) {
  let them = 0; // số tháng xem thêm về sau
  function ve() {
    const chon = new Set(layNgay());
    const nguon = (khoangNgay ? khoangNgay() : [...chon]).slice().sort();
    const homNay = isoCua(new Date());
    const tu = nguon[0] || homNay;
    let den = nguon.at(-1) || homNay;
    if (them) {
      const [y, m] = den.split("-").map(Number);
      den = isoCua(new Date(y, m - 1 + them, 1));
    }
    const dangO = document.activeElement?.closest?.("[data-lich-nho]");
    const giu = dangO && host.contains(dangO) ? dangO.dataset.lichNho : "";
    host.replaceChildren(el("div", { className: "lich-nho" }, ...cacThang(tu, den).map(([y, m]) => {
      const dau = (new Date(y, m - 1, 1).getDay() + 6) % 7;
      const so = new Date(y, m, 0).getDate();
      const o = Array.from({ length: so }, (_, i) => {
        const iso = `${y}-${hai(m)}-${hai(i + 1)}`;
        const { lop = "", chu = "" } = dauNgay(iso);
        const nut = el("button", {
          type: "button", className: `ln-ngay ${lop}`, disabled: !chon.has(iso) && !choPhep(iso),
          "aria-pressed": String(chon.has(iso)), title: chu,
          "aria-label": `${chon.has(iso) ? "Bỏ" : "Thêm"} ngày ${ngayNgan(iso)}${chu ? `, ${chu}` : ""}`,
          onclick: () => { doi(iso); ve(); },
        }, String(i + 1));
        nut.dataset.lichNho = iso;
        if (!i) nut.style.gridColumnStart = dau + 1;
        return nut;
      });
      return el("div", { className: "ln-thang" },
        el("b", { className: "ln-ten" }, `Tháng ${m}/${y}`),
        el("div", { className: "ln-luoi" }, ...THU.map((t) => el("span", { className: "ln-thu", "aria-hidden": "true" }, t)), ...o));
    }), khoangNgay ? null : el("button", {
      type: "button", className: "btn-nhat btn-sm ln-them", onclick: () => { them += 1; ve(); },
    }, icon("them"), "Tháng sau")));
    if (giu) host.querySelector(`[data-lich-nho="${giu}"]`)?.focus();
  }
  ve();
  return ve;
}
