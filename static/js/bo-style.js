// Bộ style theo sản phẩm: đổi bộ là đổi cả style, sản phẩm ghim, giọng văn và logo. Tự lưu khi sửa.
import { api, el, hoiLai, icon, thongBao } from "./chung.js";
import { styleCoNoiDung } from "./style-anh.js";

const theCua = (a) => String(a?.product_tag || "").toLowerCase().split(",").map((t) => t.trim()).filter(Boolean).sort().join(",");

/**
 * state: {bo_id, styles, ghim_ids, giong_van, logo_id}. bo_id = 0 là bộ mới, tự lưu khi đã có style và sản phẩm.
 * apDung(): vẽ lại form sau khi state đổi theo bộ khác.
 * don = true: hộp vẽ ảnh của bài lẻ. Chỉ style ghi vào bộ; ảnh ghim cho một bài không đổi sản phẩm, giọng văn, logo của cả bộ.
 */
export function taoBoStyle(host, { state, laySanPham, apDung, don = false }) {
  let ds = [];
  let sanSang = false;
  let hang = Promise.resolve();
  const boDangDung = () => ds.find((b) => b.id === state.bo_id);

  // Hai ảnh cùng thẻ là cùng một loại sản phẩm, không cần hỏi lại.
  const quen = (bo, id) => {
    if (bo.sp_ids.includes(id)) return true;
    const kho = laySanPham();
    const the = theCua(kho.find((a) => a.id === id));
    return Boolean(the) && bo.sp_ids.some((i) => theCua(kho.find((a) => a.id === i)) === the);
  };
  const cuaBo = (ids) => ds.find((b) => ids.some((i) => b.sp_ids.includes(i))) || ds.find((b) => ids.some((i) => quen(b, i)));
  /** Đang ghim toàn sản phẩm lạ với bộ này: ngừng tự lưu để không ghi lẫn hai sản phẩm. */
  const laLa = () => {
    const bo = boDangDung();
    return Boolean(bo && bo.sp_ids.length && state.ghim_ids.length && !state.ghim_ids.some((i) => quen(bo, i)));
  };

  function goi() {
    const bo = boDangDung();
    const ghim = bo?.sp_ids.length ? state.ghim_ids.filter((i) => quen(bo, i)) : [...state.ghim_ids];
    const giuBo = don && bo;
    return {
      ten: bo?.ten || "", styles: structuredClone(state.styles.filter(styleCoNoiDung)),
      ghim_ids: ghim.length && !(giuBo && bo.ghim_ids.length) ? ghim : bo?.ghim_ids || [],
      sp_ids: [...new Set([...(bo?.sp_ids || []), ...ghim])],
      giong_van: giuBo ? bo.giong_van : state.giong_van, logo_id: giuBo ? bo.logo_id : state.logo_id,
    };
  }

  /** Lưu lần lượt, lần sau chờ lần trước, để bộ mới không bị tạo hai lần. roiBo: sắp sang bộ khác, lưu cả khi chưa ghim sản phẩm. */
  function luu({ roiBo = false } = {}) {
    if (!sanSang || laLa()) return hang;
    const ma = state.bo_id;
    const du = goi();
    if (!ma && !(du.styles.length && (du.ghim_ids.length || roiBo))) return hang;
    const bo = boDangDung();
    // Xoá hết style trên form không làm mất bộ đã lưu; muốn bỏ hẳn thì có nút Xoá bộ.
    if (bo && !du.styles.length) return hang;
    if (bo && Object.keys(du).every((k) => JSON.stringify(du[k]) === JSON.stringify(bo[k]))) return hang;
    if (bo) Object.assign(bo, du);
    else {
      // Giữ chỗ bằng mã tạm; các lần lưu kế tiếp dùng mã thật khi máy chủ trả về.
      state.bo_id = -Date.now();
      ds.push({ id: state.bo_id, ...du });
    }
    const dich = boDangDung();
    hang = hang.then(async () => {
      if (!ds.includes(dich)) return;
      const cu = dich.id;
      const { id, ten } = await api(cu > 0 ? "PUT" : "POST", cu > 0 ? `/api/bo-style/${cu}` : "/api/bo-style", { ...du, ten: dich.ten });
      dich.id = id;
      dich.ten = ten;
      if (state.bo_id === cu) state.bo_id = id;
      if (cu !== id) { ve(); apDung({ chiLuuNhap: true }); }
    }).catch((err) => {
      if (dich.id < 0) { ds = ds.filter((b) => b !== dich); if (state.bo_id === dich.id) state.bo_id = 0; ve(); }
      thongBao(`Chưa lưu được bộ style. ${err.message}`);
    });
    return hang;
  }

  function nap(bo, ghim = null) {
    state.bo_id = bo.id;
    state.styles = structuredClone(bo.styles);
    state.ghim_ids = ghim || bo.ghim_ids.filter((i) => laySanPham().some((a) => a.id === i));
    state.giong_van = bo.giong_van;
    if (bo.logo_id) state.logo_id = bo.logo_id;
    ve();
    apDung({});
  }
  function boMoi(giuGhim) {
    luu();
    Object.assign(state, { bo_id: 0, styles: [], giong_van: "", ghim_ids: giuGhim ? state.ghim_ids : [] });
    ve();
    apDung({});
  }

  /** Gọi sau khi người dùng đổi sản phẩm ghim. */
  function doiGhim() {
    // Hộp bài lẻ mở ra còn trống: ghim sản phẩm quen là lấy luôn bộ của nó.
    if (laLa() || (don && !state.bo_id && !state.styles.length)) {
      const khac = cuaBo(state.ghim_ids);
      if (khac) {
        nap(khac, state.ghim_ids);
        thongBao(`Đã chuyển sang bộ style ${khac.ten}.`);
        return;
      }
    }
    ve();
  }

  function doiTen(bo) {
    const o = el("input", { type: "text", value: bo.ten, maxLength: 60, "aria-label": "Tên bộ style" });
    const hop = el("dialog", { className: "hop-hoi", "aria-label": "Đổi tên bộ style" },
      el("form", { method: "dialog", onsubmit: () => {
        const ten = o.value.trim();
        if (!ten || ten === bo.ten) return;
        bo.ten = ten;
        ve();
        const { id, ...du } = bo;
        hang = hang.then(() => api("PUT", `/api/bo-style/${id}`, du)).catch((err) => thongBao(err.message));
      } },
      el("h2", {}, "Đổi tên bộ style"), o,
      el("div", { className: "actions" },
        el("button", { type: "button", className: "btn-nhat", onclick: () => hop.close() }, "Huỷ"),
        el("button", { type: "submit", className: "btn-primary" }, "Lưu tên"))));
    hop.addEventListener("close", () => hop.remove());
    document.body.append(hop);
    hop.showModal();
    o.select();
  }

  async function xoa(bo) {
    if (!(await hoiLai({ tieuDe: `Xoá bộ style ${bo.ten}?`, noiDung: "Các đợt đã tạo không bị ảnh hưởng.", nut: "Xoá bộ" }))) return;
    try {
      await hang;
      await api("DELETE", `/api/bo-style/${bo.id}`);
    } catch (err) { thongBao(err.message); return; }
    ds = ds.filter((b) => b !== bo);
    Object.assign(state, { bo_id: 0, styles: [], ghim_ids: [], giong_van: "" });
    ve();
    apDung({});
  }

  function ve() {
    const bo = boDangDung();
    if (!ds.length) { host.replaceChildren(); return; }
    host.replaceChildren(
      el("div", { className: "cum-chip", role: "group", "aria-label": "Bộ style theo sản phẩm" },
        ...ds.map((b) => el("button", { type: "button", className: "chip", "aria-pressed": String(b === bo), onclick: () => { if (b === bo && !laLa()) return; luu({ roiBo: true }); nap(b); } }, b.ten)),
        bo ? el("button", { type: "button", className: "btn-nhat btn-sm", onclick: () => boMoi(false) }, icon("them"), "Bộ mới")
          : el("span", { className: "chip chip-moi" }, "Bộ mới"),
        bo?.id > 0 && !don ? el("button", { type: "button", className: "btn-nhat btn-sm nut-cuoi", onclick: () => doiTen(bo) }, "Đổi tên") : null,
        bo?.id > 0 && !don ? el("button", { type: "button", className: "btn-nhat btn-sm nut-xoa", onclick: () => xoa(bo) }, "Xoá bộ") : null),
      laLa() ? el("div", { className: "nhac-bo", role: "status" },
        el("span", {}, `Sản phẩm đang ghim chưa có trong bộ ${bo.ten}.`),
        el("button", { type: "button", className: "btn-secondary btn-sm", onclick: () => boMoi(true) }, "Tạo bộ mới"),
        el("button", { type: "button", className: "btn-nhat btn-sm", onclick: () => { bo.sp_ids = [...bo.sp_ids, ...state.ghim_ids]; bo.ghim_ids = []; ve(); luu(); } }, "Dùng chung bộ này")) : "");
  }

  /** Bộ có thể vừa được sửa ở trang khác: lấy style mới nhất, giữ ngày riêng đang gán trong nháp. */
  function layMoi(bo) {
    if (!don && (!state.styles.length || laLa())) return;
    state.styles = structuredClone(bo.styles).map((s) => {
      const cu = state.styles.find((k) => k.id === s.id);
      return cu ? { ...s, dung: cu.dung, ngay: cu.ngay } : s;
    });
    if (don && bo.logo_id) state.logo_id = bo.logo_id;
  }

  /** Gọi một lần sau khi có kho ảnh và state đã khôi phục. coNhap: giữ nguyên những gì đang soạn. */
  async function khoiDong({ coNhap, dangSua = false }) {
    try { ds = (await api("GET", "/api/bo-style")).bo; } catch (err) { thongBao(err.message); return; }
    sanSang = true;
    if (!boDangDung()) {
      state.bo_id = 0;
      const bo = state.ghim_ids.length ? cuaBo(state.ghim_ids) : null;
      const cungStyle = !state.styles.length || state.styles.some((s) => bo?.styles.some((k) => k.ten === s.ten));
      if (bo && coNhap && state.styles.length && !cungStyle) { ve(); luu(); return; }
      if (bo && coNhap && state.styles.length) state.bo_id = bo.id;
      else if (bo) { nap(bo, don ? state.ghim_ids : null); return; }
    } else if (!dangSua) layMoi(boDangDung());
    ve();
    if (!don) luu(); // mở hộp bài lẻ chỉ để xem thì chưa ghi gì
  }
  return { ve, luu, doiGhim, khoiDong };
}
