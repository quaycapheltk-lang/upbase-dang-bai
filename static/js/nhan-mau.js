// Màu nhãn của đợt. Mã màu thật nằm trong :root của chung.css.
import { el } from "./chung.js";

export const MAU_NHAN = [
  ["xanh", "Xanh đậm"], ["cam", "Cam"], ["la", "Xanh lá"], ["tim", "Tím"],
  ["hong", "Hồng"], ["ngoc", "Xanh ngọc"], ["nau", "Nâu"], ["vang", "Vàng"],
];
export const bienNhan = (mau) => `var(--gu-${MAU_NHAN.some(([m]) => m === mau) ? mau : "xam"})`;

export function veChonNhan(host, dang, chon) {
  host.replaceChildren(...MAU_NHAN.map(([ma, ten]) => el("button", {
    type: "button", className: "cham-nhan", role: "radio", "aria-checked": String(ma === dang),
    "aria-label": ten, title: ten, style: `background:${bienNhan(ma)}`,
    onclick: () => { chon(ma); [...host.children].forEach((n, i) => n.setAttribute("aria-checked", String(MAU_NHAN[i][0] === ma))); },
  })));
}
