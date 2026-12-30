// Bảng style ảnh: Agent viết sẵn, người dùng sửa màu, vibe, prompt hoặc tự thêm. Dùng ở Lên kế hoạch và Viết bài.
import { api, el, icon, khungCho, thongBao } from "./chung.js";
import { anhUrl } from "./ghim.js";
import { taoLichNho } from "./lich-nho.js";

const TOI_DA = 8;
const LA_MA = /^#[0-9a-f]{6}$/i;
const maBien = (ten) => getComputedStyle(document.documentElement).getPropertyValue(ten).trim();
const nghi = (ms) => new Promise((r) => { setTimeout(r, ms); });

export const styleMoi = (ds, them = {}) => {
  const so = Math.max(0, ...ds.map((s) => Number(/^s(\d+)$/.exec(s.id)?.[1] || 0))) + 1;
  return {
    ten: `Style ${so}`, vibe: "", phong_cach: "", mau: { giu_co_dinh: [], luan_phien: [] }, tranh: "", prompt: "",
    dung: "luan_phien", ngay: [], note: "", note_dung: "tu_custom", ...them, id: `s${so}`,
  };
};
export const styleCoNoiDung = (s) => Boolean(s.prompt || s.phong_cach || s.vibe || s.note);

/** Vẽ một ảnh ở máy chủ rồi chờ kết quả. */
export async function veMotAnh(body) {
  return choAnhVe((await api("POST", "/api/ve-anh", body)).ma);
}

/** Hỏi tới khi ảnh xong. Mất kết nối thoáng qua thì hỏi lại, khoảng một phút mới báo lỗi. */
export async function choAnhVe(ma) {
  let truot = 0;
  for (;;) {
    await nghi(1500);
    let kq;
    try { kq = await api("GET", `/api/ve-anh/${ma}`); truot = 0; } catch (err) {
      if (err.status || ++truot > 40) throw err;
      continue;
    }
    if (kq.trang_thai === "loi") throw Object.assign(new Error(kq.loi || "Không vẽ được ảnh."), { veHong: true });
    if (kq.trang_thai === "xong") return kq;
  }
}

/**
 * state: {styles: [...], styleChon}. don = true: bài lẻ, chỉ chọn một style, không có luân phiên hay ngày.
 * layChienLuoc(): chữ để Agent đọc; layNgay(): ngày của đợt; khiDoi(): báo để lưu nháp; veThu(style): vẽ thử (có thể bỏ).
 */
export function taoBangStyle(host, { state, don = false, layChienLuoc, layNgay = () => [], khiDoi, veThu = null }) {
  let moId = "";
  let dangViet = false;
  const doi = () => { khiDoi(); };
  const doiVaVe = () => { ve(); khiDoi(); };

  async function nhoAgent(moTa = "") {
    if (dangViet) return;
    dangViet = true;
    ve();
    const dich = state.styles;
    try {
      const { styles } = await api("POST", "/api/style/goi-y", {
        chien_luoc: layChienLuoc(), mo_ta: moTa, da_co: state.styles.map((s) => s.ten),
      });
      if (state.styles !== dich) { thongBao("Bạn đã đổi bộ khi Agent đang viết nên style mới không được thêm. Bấm viết lại cho bộ này nhé."); return; }
      for (const s of styles) if (state.styles.length < TOI_DA) state.styles.push(styleMoi(state.styles, s));
      if (moTa) moId = state.styles.at(-1).id;
      if (don && !state.styleChon) state.styleChon = state.styles[0]?.id || "";
      khiDoi();
    } catch (err) { thongBao(err.message); } finally { dangViet = false; ve(); }
  }

  function hoiStyleMoi() {
    const o = el("textarea", { rows: 6, maxLength: 3000, id: "chuStyleMoi", placeholder: "Gõ vài chữ, ví dụ: ảnh phim Hà Nội xưa, tông trầm\nHoặc dán nguyên prompt của bạn" });
    const xong = (viec) => {
      const chu = o.value.trim();
      if (!chu) { o.focus(); return; }
      hop.close();
      if (viec === "agent") { nhoAgent(chu.slice(0, 500)); return; }
      const s = styleMoi(state.styles, { prompt: chu });
      state.styles.push(s);
      moId = s.id;
      if (don) state.styleChon = s.id;
      doiVaVe();
    };
    const hop = el("dialog", { className: "hop-hoi hop-style", "aria-label": "Style mới" },
      el("h2", {}, "Style mới"),
      el("label", { className: "an-chu", htmlFor: "chuStyleMoi" }, "Ý tưởng hoặc prompt"), o,
      el("div", { className: "actions" },
        el("button", { type: "button", className: "btn-nhat", onclick: () => hop.close() }, "Huỷ"),
        el("button", { type: "button", className: "btn-secondary", onclick: () => xong("nguyen") }, "Dùng nguyên prompt này"),
        el("button", { type: "button", className: "btn-primary", onclick: () => xong("agent") }, "Để Agent viết")));
    hop.addEventListener("close", () => hop.remove());
    document.body.append(hop);
    hop.showModal();
    o.focus();
  }

  const cham = (m) => el("span", { className: "cham-mau", style: LA_MA.test(m.ma) ? `background:${m.ma}` : "", title: m.ten });

  function nhomMau(s, khoa, ten, toiDa) {
    const ds = s.mau[khoa];
    return el("div", { className: "nhom-mau" }, el("span", { className: "nhan-nho" }, ten),
      ...ds.map((m, i) => el("span", { className: "mau-chip" },
        el("input", {
          type: "color", value: LA_MA.test(m.ma) ? m.ma : maBien("--gu-xam"), "aria-label": `Đổi màu ${m.ten}`,
          oninput: (e) => { if (m.ten === m.ma) m.ten = e.target.value; m.ma = e.target.value; doi(); },
          onchange: () => doiVaVe(),
        }),
        el("input", { type: "text", className: "ten-mau-o", value: m.ten, size: Math.max(4, m.ten.length), maxLength: 40, "aria-label": "Tên màu", oninput: (e) => { m.ten = e.target.value; doi(); } }),
        el("button", { type: "button", className: "bo-mau", "aria-label": `Bỏ màu ${m.ten}`, onclick: () => { ds.splice(i, 1); doiVaVe(); } }, icon("dong")))),
      ds.length < toiDa ? el("button", {
        type: "button", className: "btn-nhat btn-sm", "aria-label": `Thêm màu ${ten.toLowerCase()}`, title: "Thêm màu",
        onclick: () => { ds.push({ ten: "màu mới", ma: maBien("--gu-cam") }); doiVaVe(); },
      }, icon("them")) : null);
  }

  const oChu = (s, khoa, ten, goiY, dai) => el("label", { className: "o-style" }, el("span", { className: "nhan-nho" }, ten),
    el("input", { type: "text", value: s[khoa], placeholder: goiY, maxLength: dai, oninput: (e) => { s[khoa] = e.target.value; doi(); } }));

  const haiNut = (nhan, gia, cac, chon) => el("div", { className: "doi-hai", role: "group", "aria-label": nhan },
    ...cac.map(([v, chu]) => el("button", { type: "button", "aria-pressed": String(gia === v), onclick: () => chon(v) }, chu)));

  function ruot(s) {
    const lich = el("div", {});
    const phan = el("div", { className: "ruot-style" },
      el("div", { className: "hai-cot-style" },
        oChu(s, "ten", "Tên", "Tên style", 60), oChu(s, "vibe", "Vibe", "ấm cúng, gần gũi", 240),
        oChu(s, "phong_cach", "Phong cách", "ảnh chụp ánh sáng tự nhiên", 240), oChu(s, "tranh", "Tránh", "ảnh rối, chữ dày", 300)),
      nhomMau(s, "giu_co_dinh", "Màu giữ cố định", 3),
      nhomMau(s, "luan_phien", "Màu đổi theo ngày", 8),
      don ? null : el("div", { className: "hang-dung" }, el("span", { className: "nhan-nho" }, "Dùng cho"),
        haiNut("Dùng cho", s.dung, [["luan_phien", "Luân phiên"], ["ngay", "Ngày cụ thể"]], (v) => { s.dung = v; doiVaVe(); })),
      !don && s.dung === "ngay" ? lich : null,
      el("div", { className: "hang-note" },
        el("div", { className: "hang-dung" }, el("span", { className: "nhan-nho" }, "Ghi chú"),
          haiNut("Cách dùng ghi chú", s.note_dung, [["tu_custom", "Agent tự custom"], ["chinh_xac", "Viết chính xác"]], (v) => { s.note_dung = v; doiVaVe(); })),
        el("textarea", { rows: 2, value: s.note, maxLength: 1500, "aria-label": "Ghi chú cho style",
          placeholder: s.note_dung === "chinh_xac" ? "Chữ ở đây đi thẳng vào prompt vẽ, không sửa một từ" : "Nói ý của bạn, Agent tự chỉnh cho hợp từng ngày",
          oninput: (e) => { s.note = e.target.value; doi(); } })),
      el("details", { className: "mo-prompt", open: Boolean(s.prompt && !s.vibe && !s.phong_cach) }, el("summary", {}, "Mở prompt"),
        el("textarea", { rows: 6, value: s.prompt, maxLength: 3000, "aria-label": "Prompt của style", oninput: (e) => { s.prompt = e.target.value; doi(); } })),
      el("div", { className: "actions" },
        veThu ? el("button", { type: "button", className: "btn-secondary btn-sm", onclick: () => veThu(s) }, icon("anh"), "Vẽ thử style này") : null,
        el("button", {
          type: "button", className: "btn-nhat btn-sm nut-xoa",
          onclick: () => {
            const i = state.styles.indexOf(s);
            state.styles.splice(i, 1);
            if (state.styleChon === s.id) state.styleChon = state.styles[0]?.id || "";
            doiVaVe();
          },
        }, icon("thung-rac"), "Bỏ style")));
    if (!don && s.dung === "ngay") {
      if (layNgay().length) {
        taoLichNho(lich, {
          layNgay: () => s.ngay, khoangNgay: layNgay, choPhep: (iso) => layNgay().includes(iso),
          dauNgay: (iso) => {
            const khac = state.styles.find((k) => k !== s && k.dung === "ngay" && k.ngay.includes(iso));
            return khac ? { lop: "ln-khac", chu: `đang dùng ${khac.ten}` } : {};
          },
          doi: (iso) => {
            const co = s.ngay.includes(iso);
            // Mỗi ngày chỉ một style: gán ở đây thì gỡ khỏi style khác.
            for (const k of state.styles) k.ngay = k.ngay.filter((x) => x !== iso);
            if (!co) s.ngay = [...s.ngay, iso].sort();
            [...host.querySelectorAll(".nhan-dung")].forEach((n, i) => { n.textContent = moTaDung(state.styles[i]); });
            doi();
          },
        });
      } else lich.append(el("p", { className: "note" }, "Chọn ngày của đợt trước."));
    }
    return phan;
  }

  function moTaDung(s) {
    if (don) return "";
    if (s.dung !== "ngay") return "Luân phiên";
    const n = s.ngay.filter((x) => layNgay().includes(x)).length;
    return n ? `${n} ngày riêng` : "Chưa gán ngày";
  }

  function the(s) {
    const mo = s.id === moId;
    const mau = [...s.mau.giu_co_dinh, ...s.mau.luan_phien];
    return el("div", { className: `the-style${mo ? " dang-mo" : ""}` },
      el("div", { className: "dau-style" },
        don ? el("input", { type: "radio", name: "styleBaiLe", checked: state.styleChon === s.id, "aria-label": `Dùng ${s.ten}`, onchange: () => { state.styleChon = s.id; doi(); } }) : null,
        el("button", { type: "button", className: "nut-style", "aria-expanded": String(mo), onclick: () => { moId = mo ? "" : s.id; if (don) state.styleChon = s.id; doiVaVe(); } },
          el("span", { className: "chu-style" }, el("b", {}, s.ten), el("small", {}, s.vibe || s.phong_cach || s.prompt.slice(0, 80) || "Chưa có mô tả")),
          el("span", { className: "day-mau" }, ...mau.slice(0, 6).map(cham)),
          don ? null : el("span", { className: "nhan-dung" }, moTaDung(s)), icon(mo ? "len" : "xuong"))),
      mo ? ruot(s) : null);
  }

  function ve() {
    const day = state.styles.length >= TOI_DA;
    host.replaceChildren(
      state.styles.length ? el("div", { className: "ds-style" },
        don ? el("label", { className: "the-style tu-chon-style" },
          el("input", { type: "radio", name: "styleBaiLe", checked: !state.styleChon, onchange: () => { state.styleChon = ""; doi(); } }), "Để Agent tự chọn theo bài") : null,
        ...state.styles.map(the))
        : el("p", { className: "note" }, don ? "Chưa có style nào. Để trống thì Agent tự chọn theo nội dung bài." : "Agent đọc chiến lược rồi viết sẵn vài style để bạn sửa. Để trống thì Agent tự chọn từng ngày."),
      el("div", { className: "actions" },
        el("button", { type: "button", className: "btn-secondary btn-sm", disabled: dangViet || day, onclick: () => nhoAgent() },
          icon(dangViet ? "dang-chay" : "bong-den"), dangViet ? "Agent đang viết, có thể mất khoảng một phút..." : state.styles.length ? "Viết thêm mẫu" : "Để Agent viết style"),
        el("button", { type: "button", className: "btn-nhat btn-sm", disabled: dangViet || day, onclick: hoiStyleMoi }, icon("them"), "Style mới")));
  }
  ve();
  return { ve, coNgay: () => state.styles.some((s) => s.dung === "ngay") };
}

/** Khung ảnh vẽ thử: ảnh, trạng thái, cảnh báo. */
export function veKhungThu(host, { dang = false, kq = null, loi = "", chuTrong = "" }) {
  host.replaceChildren(
    dang ? khungCho("Đang vẽ thử", "Thường mất một đến hai phút, đợi chút nhé.", Date.now())
      : kq ? el("img", { src: anhUrl(kq.image_ref), alt: "Ảnh vẽ thử" })
        : el("p", { className: loi ? "err-text" : "note" }, loi || chuTrong));
}
