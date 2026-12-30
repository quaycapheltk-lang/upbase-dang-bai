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

export const TEP_NHAN = "image/png,image/jpeg,image/webp,image/gif,.mp4,.mov";
export const laVideo = (ref) => /\.(mp4|mov)(?:[?#]|$)/i.test(ref || "");
const laAi = (a) => cacThe(a).some((t) => t.toLowerCase() === "ảnh ai vẽ");
const LOAI = {
  "Tất cả": () => true,
  "Ảnh tải lên": (a) => !laVideo(a.local_path) && !laAi(a),
  "AI vẽ": laAi,
  "Video": (a) => laVideo(a.local_path),
};

/** Hàng nút lọc theo loại tệp. doi() được gọi khi đổi loại; lọc bằng .loc(ds), cập nhật số bằng .ve(ds). */
export function taoLocLoai(doi) {
  let dang = "Tất cả";
  const khung = el("div", { className: "loc-loai", role: "group", "aria-label": "Lọc theo loại tệp" });
  const nut = Object.keys(LOAI).map((ten) => el("button", { type: "button", onclick: () => { dang = ten; doi(); } }, ten));
  khung.append(...nut);
  return {
    khung,
    loc: (ds) => ds.filter(LOAI[dang]),
    ve: (ds) => Object.entries(LOAI).forEach(([ten, hop], i) => {
      nut[i].textContent = `${ten} (${ds.filter(hop).length})`;
      nut[i].setAttribute("aria-pressed", String(ten === dang));
    }),
    trong: () => (dang === "Video" ? "Kho chưa có video nào." : "Không có tệp nào khớp."),
  };
}

const isoNgay = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
function tenNgay(iso) {
  const nay = new Date(), qua = new Date(nay.getFullYear(), nay.getMonth(), nay.getDate() - 1);
  const [nam, thang, ngay] = iso.split("-").map(Number);
  const dm = `${ngay}/${thang}${nam === nay.getFullYear() ? "" : `/${nam}`}`;
  if (iso === isoNgay(nay)) return `Hôm nay, ${dm}`;
  if (iso === isoNgay(qua)) return `Hôm qua, ${dm}`;
  const thu = new Date(nam, thang - 1, ngay).getDay();
  return `${thu ? `Thứ ${["hai", "ba", "tư", "năm", "sáu", "bảy"][thu - 1]}` : "Chủ nhật"}, ${dm}`;
}

/** Xếp như album điện thoại: mới nhất trước, mỗi ngày một tiêu đề. */
export function theoNgay(ds, taoThe) {
  const nhom = new Map();
  for (const a of [...ds].sort((x, y) => y.created_at.localeCompare(x.created_at) || y.id - x.id)) {
    const iso = a.created_at.slice(0, 10);
    if (!nhom.has(iso)) nhom.set(iso, []);
    nhom.get(iso).push(a);
  }
  return [...nhom].flatMap(([iso, tep]) => [
    el("h3", { className: "ngay-kho" }, tenNgay(iso), el("small", {}, `${tep.length} tệp`)), ...tep.map(taoThe)]);
}

export const nhanTep = (a) => [
  el("span", { className: "nhan-id-anh" }, `ID #${a.id}`),
  laVideo(a.local_path) ? el("span", { className: "nhan-video" }, "Video") : "",
  cacThe(a).includes("chưa đạt") ? el("span", { className: "nhan-chua-dat", title: a.notes || "AI tự soát thấy ảnh có lỗi" }, "Chưa đạt") : "",
];

// Các nút nằm ngay trên ảnh của bài, dùng chung cho Lịch, Viết bài và Bài đăng.
export const nutTrenAnh = (viec) => el("div", { className: "nut-tren-anh" },
  ...Object.entries(viec).map(([ten, onclick]) => el("button", { type: "button", className: "btn-secondary btn-sm", onclick }, ten)));

export async function chonTuKho(khiChon) {
  const { assets } = await api("GET", "/api/assets");
  const coTep = assets.filter((a) => a.local_path);
  const tim = el("input", { type: "text", autofocus: true, placeholder: "Tìm theo tên, thẻ hoặc mã ảnh", "aria-label": "Tìm trong kho" });
  const the = el("input", { type: "text", placeholder: "Thẻ cho tệp mới, ví dụ: thạch, Tết", "aria-label": "Thẻ cho tệp mới" });
  const upload = el("input", { type: "file", accept: TEP_NHAN, className: "an-chu" });
  const nutTai = el("label", { className: "btn-link btn-secondary nut-tai" }, icon("them"), "Tải từ máy", upload);
  const loi = el("p", { className: "err-text", role: "alert" });
  const luoi = el("div", { className: "luoi-kho" });
  const loai = taoLocLoai(() => { ve(); luoi.scrollTop = 0; });
  const hop = el("dialog", { className: "hop-kho", "aria-labelledby": "tenKho" },
    el("header", { className: "hop-dau" },
      el("h2", { id: "tenKho" }, "Chọn ảnh hoặc video từ kho"),
      el("button", { type: "button", className: "btn-nhat", onclick: () => hop.close() }, "Đóng")),
    tim, loai.khung, luoi, loi,
    el("div", { className: "tai-trong-hop" }, the, nutTai));
  const ve = () => {
    const khop = locKho(coTep, tim.value);
    loai.ve(khop);
    const hien = loai.loc(khop);
    luoi.replaceChildren(...(hien.length ? theoNgay(hien, (a) => el("button", {
      type: "button", className: "the-kho the-chon", "aria-label": `Dùng ${a.name}`, onclick: () => chon(a),
    },
    el("span", { className: "khung-media-kho" }, media(a.local_path, "", false), ...nhanTep(a)),
    el("b", { title: a.name }, a.name),
    el("small", {}, a.product_tag || "Chưa có thẻ")))
      : [el("p", { className: "note trong-kho" }, coTep.length ? loai.trong() : "Kho đang trống. Tải tệp đầu tiên ở bên dưới.")]));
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
