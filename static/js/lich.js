import { el, gioMacDinh } from "./chung.js";

const ngayISO = (date) => {
  const local = new Date(date);
  local.setMinutes(local.getMinutes() - local.getTimezoneOffset());
  return local.toISOString().slice(0, 10);
};
const tuISO = (iso) => {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y, m - 1, d);
};
const themNgay = (date, n) => {
  const next = new Date(date);
  next.setDate(next.getDate() + n);
  return next;
};
const dauTuan = (date) => themNgay(date, -((date.getDay() + 6) % 7));
const KHUNG_GIO = ["08:00", "09:00", "11:30", "12:00", "18:00", "19:00", "20:30"];
const dmf = new Intl.DateTimeFormat("vi-VN", { day: "numeric", month: "numeric" });
const thu = new Intl.DateTimeFormat("vi-VN", { weekday: "short" });

export function oChonGio(input, host) {
  const homNayIso = ngayISO(new Date());
  const ngay = el("input", { type: "date", required: true, "aria-label": "Ngày đăng" });
  const gio = el("input", { type: "time", required: true, "aria-label": "Giờ đăng" });
  const nhanTuan = el("span", { className: "nhan-tuan-mini" });
  const daiNgay = el("div", { className: "dai-ngay-mini" });
  const daiGio = el("div", { className: "dai-gio-chip" });
  let tuanDangXem = dauTuan(new Date());

  function dongBo(phatSuKien = true) {
    input.value = ngay.value && gio.value ? `${ngay.value}T${gio.value}` : "";
    veMini();
    if (phatSuKien) {
      host.dispatchEvent(new Event("input", { bubbles: true }));
    }
  }

  function veMini() {
    nhanTuan.textContent = `${dmf.format(tuanDangXem)} – ${dmf.format(themNgay(tuanDangXem, 6))}`;
    daiNgay.replaceChildren(...Array.from({ length: 7 }, (_, i) => {
      const d = themNgay(tuanDangXem, i);
      const iso = ngayISO(d);
      const dangChon = iso === ngay.value;
      const laHomNay = iso === homNayIso;
      return el("button", {
        type: "button",
        className: `ngay-pill${laHomNay ? " hom-nay" : ""}`,
        "aria-pressed": String(dangChon),
        "aria-label": `Chọn ngày ${dmf.format(d)}`,
        onclick: () => {
          ngay.value = iso;
          dongBo();
        },
      }, el("small", {}, thu.format(d)), el("b", {}, `${d.getDate()}/${d.getMonth() + 1}`));
    }));

    daiGio.replaceChildren(...KHUNG_GIO.map((luc) => el("button", {
      type: "button",
      className: "gio-chip",
      "aria-pressed": String(gio.value === luc),
      onclick: () => {
        gio.value = luc;
        dongBo();
      },
    }, luc)));
  }

  ngay.addEventListener("input", () => {
    if (ngay.value) tuanDangXem = dauTuan(tuISO(ngay.value));
    dongBo();
  });
  gio.addEventListener("input", () => dongBo());

  const nutTuan = (chu, nhan, buoc) => el("button", {
    type: "button", className: "btn-secondary btn-sm", "aria-label": nhan,
    onclick: () => { buoc(); veMini(); },
  }, chu);

  host.replaceChildren(
    el("div", { className: "bo-chon-lich" },
      el("div", { className: "dau-tuan-mini" },
        nhanTuan,
        el("div", { className: "actions" },
          nutTuan("‹", "Tuần trước", () => { tuanDangXem = themNgay(tuanDangXem, -7); }),
          nutTuan("Hôm nay", "Về hôm nay", () => {
            tuanDangXem = dauTuan(new Date());
            ngay.value = homNayIso;
            dongBo();
          }),
          nutTuan("›", "Tuần sau", () => { tuanDangXem = themNgay(tuanDangXem, 7); }))),
      daiNgay,
      daiGio,
      el("div", { className: "truong-gio" },
        el("label", {}, "Ngày chính xác", ngay),
        el("label", {}, "Giờ chính xác", gio))));
  input.hidden = true;
  input.required = false;
  veMini();

  return (value) => {
    const [d = gioMacDinh().slice(0, 10), t = "09:00"] = (value || "").replace(" ", "T").split("T");
    ngay.value = d;
    gio.value = t.slice(0, 5);
    if (ngay.value) tuanDangXem = dauTuan(tuISO(ngay.value));
    dongBo(false);
  };
}
