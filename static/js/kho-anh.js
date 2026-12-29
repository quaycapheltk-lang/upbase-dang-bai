import { api, el, guiFile, icon, thongBao } from "./chung.js";

export function media(ref, ten = "", dieuKhien = true) {
  if (!ref) return "";
  const url = /^https?:\/\//i.test(ref) ? ref : `/uploads/${encodeURIComponent(ref)}`;
  return /\.(mp4|mov)(?:[?#]|$)/i.test(ref)
    ? el("video", { src: url, controls: dieuKhien, preload: "metadata", "aria-label": ten || "Video bài đăng" })
    : el("img", { src: url, alt: ten, loading: "lazy" });
}

const boDau = (chu) => chu.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[đĐ]/g, "d").toLowerCase();
export const cacThe = (asset) => asset.product_tag.split(", ").filter(Boolean);

// Gõ có dấu hay không dấu đều được. Chỉ gõ số hoặc #ảnh-12 là tìm đúng mã.
export function locKho(assets, chu) {
  const q = boDau(chu).trim();
  const ma = q.match(/^(?:#?anh-|#)?(\d+)$/)?.[1];
  const tu = q.replace(/[#,]/g, " ").split(/\s+/).filter(Boolean);
  return assets.filter((a) => {
    if (String(a.id) === ma) return true;
    const noi = boDau(`${a.name} ${a.product_tag}`);
    return tu.every((t) => noi.includes(t));
  });
}

// Các nút nằm ngay trên ảnh của bài, dùng chung cho Viết bài và Bài đăng.
export const nutTrenAnh = (viec) => el("div", { className: "nut-tren-anh" },
  ...Object.entries(viec).map(([ten, onclick]) => el("button", { type: "button", className: "btn-secondary btn-sm", onclick }, ten)));

export async function chonTuKho(khiChon) {
  const { assets } = await api("GET", "/api/assets");
  const coTep = assets.filter((a) => a.local_path);
  const tim = el("input", { type: "text", autofocus: true, placeholder: "Tìm theo tên, thẻ hoặc mã ảnh", "aria-label": "Tìm trong kho" });
  const the = el("input", { type: "text", placeholder: "Thẻ cho tệp mới, ví dụ: thạch, Tết", "aria-label": "Thẻ cho tệp mới" });
  const upload = el("input", { type: "file", accept: "image/png,image/jpeg,image/webp,image/gif,.mp4,.mov", className: "an-chu" });
  const nutTai = el("label", { className: "btn-link btn-secondary nut-tai" }, icon("them"), "Tải tệp mới", upload);
  const loi = el("p", { className: "err-text", role: "alert" });
  const luoi = el("div", { className: "luoi-kho" });
  const hop = el("dialog", { className: "hop-kho", "aria-labelledby": "tenKho" },
    el("header", { className: "hop-dau" },
      el("h2", { id: "tenKho" }, "Chọn ảnh từ kho"),
      el("button", { type: "button", className: "btn-nhat", onclick: () => hop.close() }, "Đóng")),
    tim, luoi, loi,
    el("div", { className: "tai-trong-hop" }, the, nutTai));
  const ve = () => {
    const hien = locKho(coTep, tim.value);
    luoi.replaceChildren(...(hien.length ? hien.map((a) => el("button", {
      type: "button", className: "the-kho the-chon", "aria-label": `Dùng ${a.name}`, onclick: () => chon(a),
    },
    el("span", { className: "khung-media-kho" }, media(a.local_path, "", false), el("span", { className: "nhan-id-anh" }, `ID #${a.id}`)),
    el("b", { title: a.name }, a.name),
    el("small", {}, a.product_tag || "Chưa có thẻ")))
      : [el("p", { className: "note trong-kho" }, coTep.length ? "Không có tệp nào khớp." : "Kho đang trống. Tải tệp đầu tiên ở bên dưới.")]));
  };
  async function chon(asset) {
    try { await khiChon(asset); hop.close(); }
    catch (err) { loi.textContent = err.message; }
  }
  const taiLen = async (nguon) => {
    if (!nguon.files.length) return;
    try {
      const a = await guiFile(nguon, true, the.value);
      await chon({ id: a.asset_id, local_path: a.image_ref, name: nguon.files[0].name });
    } catch (err) { loi.textContent = err.message; }
    finally { if (nguon === upload) upload.value = ""; }
  };
  tim.addEventListener("input", ve);
  upload.addEventListener("change", () => taiLen(upload));
  ganThaFile(hop, taiLen);
  hop.addEventListener("close", () => hop.remove(), { once: true });
  ve();
  document.body.append(hop);
  hop.showModal();
}

export function ganThaFile(khung, xuLy, nhieu = false) {
  const coFile = (e) => [...e.dataTransfer.types].includes("Files");
  khung.addEventListener("dragover", (e) => {
    if (!coFile(e)) return;
    e.preventDefault();
    khung.classList.add("dang-tha");
  });
  khung.addEventListener("dragleave", (e) => {
    if (!khung.contains(e.relatedTarget)) khung.classList.remove("dang-tha");
  });
  khung.addEventListener("drop", (e) => {
    if (!coFile(e)) return;
    e.preventDefault();
    khung.classList.remove("dang-tha");
    if (!nhieu && e.dataTransfer.files.length !== 1) {
      thongBao("Mỗi bài dùng một ảnh hoặc video. Hãy thả một tệp.");
      return;
    }
    xuLy(e.dataTransfer);
  });
}
