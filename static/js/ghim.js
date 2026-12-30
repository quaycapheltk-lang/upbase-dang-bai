// Ghim sản phẩm: ảnh thật luôn gửi kèm khi vẽ, tối đa 3 ảnh mỗi lần.
import { el, icon, thongBao } from "./chung.js";

export const TOI_DA_GHIM = 3;
export const anhUrl = (ref) => `/uploads/${encodeURIComponent(ref)}`;
const the = (a) => String(a.product_tag || "").toLowerCase().split(", ");
export const laLogo = (a) => the(a).includes("logo");
const laVideo = (a) => /\.(mp4|mov)$/i.test(a.local_path || "");

export const locLogo = (ds) => ds.filter((a) => a.local_path && laLogo(a) && a.local_path.toLowerCase().endsWith(".png"));
export const logoMacDinh = (ds) => ds.find((l) => l.name.toLowerCase().includes("asset 5")) || ds[0] || null;
export const locSanPham = (ds) => ds.filter((a) => a.local_path && !laLogo(a) && !laVideo(a) && !the(a).includes("ảnh ai vẽ"));

/** Lưới ảnh bấm để ghim. doi(ids) nhận danh sách mới; toiDa = 0 là không giới hạn. */
export function veLuoiGhim(host, sanPhams, ids, doi, toiDa = TOI_DA_GHIM, chuTrong = null) {
  if (!sanPhams.length) {
    host.replaceChildren(chuTrong || el("p", { className: "note" }, "Kho chưa có ảnh sản phẩm. ", el("a", { href: "/kho-anh" }, "Tải ảnh lên ở Kho ảnh"), "."));
    return;
  }
  const viTri = [...host.querySelectorAll("button")].indexOf(document.activeElement);
  host.replaceChildren(...sanPhams.map((a) => {
    const chon = ids.includes(a.id);
    return el("button", {
      type: "button", className: "o-san-pham", "aria-pressed": String(chon), title: a.name,
      "aria-label": `${chon ? "Bỏ ghim" : "Ghim"} ${a.name}`,
      onclick: () => {
        if (chon) doi(ids.filter((i) => i !== a.id));
        else if (toiDa && ids.length >= toiDa) thongBao(`Mỗi ảnh ghim tối đa ${toiDa} sản phẩm, nhiều hơn AI dễ vẽ sai. Bỏ bớt một ảnh trước.`);
        else doi([...ids, a.id]);
      },
    }, el("img", { src: anhUrl(a.local_path), alt: "", loading: "lazy" }), chon ? el("span", { className: "dau-ghim" }, icon("tich")) : null);
  }));
  if (viTri >= 0) host.children[viTri]?.focus();
}

/** Hộp chọn sản phẩm cho riêng một ngày. Trả về mảng id, null (theo cả đợt) hoặc undefined (đóng, không đổi). */
export function hoiGhimNgay({ tieuDe, sanPhams, ids, chung }) {
  return new Promise((xong) => {
    let chon = [...(ids ?? chung)];
    let ra;
    const luoi = el("div", { className: "luoi-san-pham" });
    const ve = () => veLuoiGhim(luoi, sanPhams, chon, (moi) => { chon = moi; ve(); });
    const dong = (gia) => { ra = gia; hop.close(); };
    const hop = el("dialog", { className: "hop-hoi hop-ghim", "aria-label": tieuDe },
      el("h2", {}, tieuDe),
      el("p", { className: "note" }, "Ảnh ghim ở đây thay cho sản phẩm ghim chung của đợt, chỉ trong ngày này."),
      luoi,
      el("div", { className: "actions" },
        el("button", { type: "button", className: "btn-nhat", onclick: () => dong(null) }, "Theo cả đợt"),
        el("button", { type: "button", className: "btn-nhat", onclick: () => dong([]) }, "Không ghim"),
        el("button", { type: "button", className: "btn-primary", onclick: () => dong(chon) }, "Dùng cho ngày này")));
    hop.addEventListener("close", () => { hop.remove(); xong(ra); });
    document.body.append(hop);
    ve();
    hop.showModal();
  });
}
