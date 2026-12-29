// Hộp "Vẽ ảnh" cho một bài lẻ: dùng chung style và ghim sản phẩm với Lên chiến lược.
import { api, el, icon } from "./chung.js";
import { locLogo, locSanPham, logoMacDinh, TOI_DA_GHIM, veLuoiGhim } from "./ghim.js";
import { styleCoNoiDung, styleMoi, taoBangStyle } from "./style-anh.js";

const KHOA = "upbase.ve-bai-le.v1";
const docNho = () => { try { return JSON.parse(localStorage.getItem(KHOA) || "null"); } catch { return null; } };

/** Trả về body cho /api/ve-anh, hoặc null nếu người dùng đóng hộp. */
export async function hoiVeAnh({ chu, veLai = false }) {
  const nho = docNho();
  const [{ assets }, { styles }] = await Promise.all([api("GET", "/api/assets"), nho ? { styles: [] } : api("GET", "/api/style")]);
  const sanPhams = locSanPham(assets);
  const logo = logoMacDinh(locLogo(assets));
  const state = { styles: [], styleChon: "", ghim_ids: [], dongLogo: true, ...nho };
  for (const s of styles.slice(0, 4)) state.styles.push(styleMoi(state.styles, s));
  state.ghim_ids = state.ghim_ids.filter((i) => sanPhams.some((a) => a.id === i));
  const luu = () => { try { localStorage.setItem(KHOA, JSON.stringify(state)); } catch { /* bộ nhớ đầy */ } };

  return new Promise((xong) => {
    let ra = null;
    const khungStyle = el("div", {});
    const luoi = el("div", { className: "luoi-san-pham" });
    const veGhim = () => veLuoiGhim(luoi, sanPhams, state.ghim_ids, (ids) => { state.ghim_ids = ids; veGhim(); luu(); });
    const chuAnh = el("input", { type: "text", id: "chuTrenAnhLe", maxLength: 60, placeholder: "Để trống thì ảnh không có chữ" });
    const loiDan = el("input", { type: "text", id: "loiDanVeLe", maxLength: 1000, placeholder: "Ví dụ: chụp gần, có bàn tay cầm sản phẩm" });
    const oLogo = el("input", { type: "checkbox", checked: Boolean(logo) && state.dongLogo, disabled: !logo, onchange: () => { state.dongLogo = oLogo.checked; luu(); } });
    const hop = el("dialog", { className: "hop-hoi hop-ve", "aria-labelledby": "tenHopVe" },
      el("h2", { id: "tenHopVe" }, veLai ? "Vẽ lại ảnh" : "Vẽ ảnh cho bài này"),
      el("div", { className: "ruot-hop-ve" },
        el("section", {}, el("h3", {}, "Style"), khungStyle),
        el("section", {}, el("h3", {}, "Ghim sản phẩm"), el("p", { className: "note" }, `Tối đa ${TOI_DA_GHIM} ảnh. Ảnh thật được gửi kèm để vẽ đúng sản phẩm.`), luoi),
        el("section", { className: "o-hop-ve" },
          el("label", { htmlFor: "chuTrenAnhLe" }, "Chữ trên ảnh"), chuAnh,
          el("label", { htmlFor: "loiDanVeLe" }, "Dặn thêm"), loiDan,
          el("label", { className: "hang-logo" }, oLogo, logo ? "Đóng logo lên ảnh" : "Đóng logo (kho chưa có logo PNG)"))),
      el("div", { className: "actions" },
        el("button", { type: "button", className: "btn-nhat", onclick: () => hop.close() }, "Huỷ"),
        el("button", {
          type: "button", className: "btn-primary",
          onclick: () => {
            const style = state.styles.find((s) => s.id === state.styleChon && styleCoNoiDung(s)) || null;
            const chuTren = chuAnh.value.trim();
            ra = {
              style, ghim_ids: state.ghim_ids, noi_dung: chu, chu_tren_anh: chuTren, loi_dan: loiDan.value.trim(), luu_kho: true,
              gu: { co_chu: Boolean(chuTren), ti_le: "1:1", co_logo: "vua", vi_tri_logo: "tren-trai", logo_id: oLogo.checked ? logo.id : 0 },
            };
            hop.close();
          },
        }, icon("anh"), veLai ? "Vẽ lại" : "Vẽ ảnh")));
    taoBangStyle(khungStyle, { state, don: true, layChienLuoc: () => chu, khiDoi: luu });
    veGhim();
    hop.addEventListener("close", () => { hop.remove(); xong(ra); });
    document.body.append(hop);
    hop.showModal();
  });
}
