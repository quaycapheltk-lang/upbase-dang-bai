// Hộp "Vẽ ảnh" cho một bài lẻ: dùng chung bộ style theo sản phẩm với Lên chiến lược.
import { api, el, icon } from "./chung.js";
import { taoBoStyle } from "./bo-style.js";
import { locLogo, locSanPham, logoMacDinh, TOI_DA_GHIM, veLuoiGhim } from "./ghim.js";
import { styleCoNoiDung, taoBangStyle } from "./style-anh.js";

const KHOA = "upbase.ve-bai-le.v2";
const KHOA_CU = "upbase.ve-bai-le.v1"; // trước khi có bộ style: chỉ lấy lại sản phẩm ghim và lựa chọn logo
const docNho = (khoa) => { try { return JSON.parse(localStorage.getItem(khoa) || "null"); } catch { return null; } };

/** Trả về body cho /api/ve-anh, hoặc null nếu người dùng đóng hộp. */
export async function hoiVeAnh({ chu, veLai = false }) {
  const nho = docNho(KHOA);
  const cu = nho ? null : docNho(KHOA_CU);
  const { assets } = await api("GET", "/api/assets");
  const sanPhams = locSanPham(assets);
  const logos = locLogo(assets);
  const logo = logoMacDinh(logos);
  const state = { styles: [], styleChon: "", ghim_ids: cu?.ghim_ids || [], dongLogo: cu?.dongLogo ?? true, ...nho, bo_id: nho?.bo_id > 0 ? nho.bo_id : 0, giong_van: "", logo_id: logo?.id || 0 };
  state.ghim_ids = state.ghim_ids.filter((i) => sanPhams.some((a) => a.id === i));
  const luu = () => { try { localStorage.setItem(KHOA, JSON.stringify(state)); } catch { /* bộ nhớ đầy */ } };
  let hen = null;
  const khiDoi = () => { luu(); clearTimeout(hen); hen = setTimeout(() => boStyle.luu(), 400); };

  const khungBo = el("div", { className: "khung-bo" });
  const khungStyle = el("div", {});
  const luoi = el("div", { className: "luoi-san-pham" });
  const veGhim = () => veLuoiGhim(luoi, sanPhams, state.ghim_ids, (ids) => {
    boStyle.luu(); // ghi nốt phần đang sửa vào bộ hiện tại trước khi có thể đổi bộ
    state.ghim_ids = ids;
    boStyle.doiGhim();
    veGhim();
    khiDoi();
  });
  const bang = taoBangStyle(khungStyle, { state, don: true, layChienLuoc: () => chu, khiDoi });
  const boStyle = taoBoStyle(khungBo, {
    state, don: true, laySanPham: () => sanPhams,
    apDung: ({ chiLuuNhap }) => {
      if (!chiLuuNhap) {
        // Mã style của hai bộ có thể trùng nhau: đang chọn style thì sang style đầu của bộ mới, đang để Agent chọn thì giữ nguyên.
        state.styleChon = state.styleChon ? state.styles[0]?.id || "" : "";
        bang.ve();
        veGhim();
      }
      luu();
    },
  });
  await boStyle.khoiDong({ coNhap: false });
  if (!state.styles.some((s) => s.id === state.styleChon)) state.styleChon = "";
  bang.ve();
  veGhim();

  return new Promise((xong) => {
    let ra = null;
    const chuAnh = el("input", { type: "text", id: "chuTrenAnhLe", maxLength: 60, placeholder: "Để trống thì ảnh không có chữ" });
    const loiDan = el("input", { type: "text", id: "loiDanVeLe", maxLength: 1000, placeholder: "Ví dụ: chụp gần, có bàn tay cầm sản phẩm" });
    const oLogo = el("input", { type: "checkbox", checked: Boolean(logo) && state.dongLogo, disabled: !logo, onchange: () => { state.dongLogo = oLogo.checked; luu(); } });
    const hop = el("dialog", { className: "hop-hoi hop-ve", "aria-labelledby": "tenHopVe" },
      el("h2", { id: "tenHopVe" }, veLai ? "Vẽ lại ảnh" : "Vẽ ảnh cho bài này"),
      el("div", { className: "ruot-hop-ve" },
        el("section", {}, el("h3", {}, "Style"), khungBo, khungStyle),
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
              gu: { co_chu: Boolean(chuTren), ti_le: "1:1", co_logo: "vua", vi_tri_logo: "tren-trai", logo_id: oLogo.checked ? (logos.find((l) => l.id === state.logo_id) || logo).id : 0 },
            };
            hop.close();
          },
        }, icon("anh"), veLai ? "Vẽ lại" : "Vẽ ảnh")));
    hop.addEventListener("close", () => { clearTimeout(hen); boStyle.luu(); hop.remove(); xong(ra); });
    document.body.append(hop);
    hop.showModal();
  });
}
