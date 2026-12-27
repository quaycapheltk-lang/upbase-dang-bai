import { api, capNhatStatusBar, el, ganNutFb, guiFile, hienCheDo, hoiLai, icon, nhanTrangThai, taiTrangThaiFb, thongBao } from "./chung.js";

const $ = (id) => document.getElementById(id);
const GOI_Y = {
  "Ngắn hơn": "Rút ngắn còn khoảng một nửa, giữ ý chính.",
  "Vui hơn": "Giọng vui và hóm hơn, vẫn tự nhiên.",
  "Bớt quảng cáo": "Bớt giọng bán hàng, viết như đang kể chuyện.",
  "Câu đầu hút hơn": "Chỉ viết lại câu mở đầu cho cuốn hút hơn, giữ nguyên phần còn lại.",
  "Thêm lời mời": "Thêm một câu cuối mời người đọc bình luận hoặc nhắn tin.",
};
const DANG_CHAY = ["Đang chờ", "AI đang viết"];

let ds = []; // các bài máy chủ đang có, mới nhất trước
let chon = Number(new URLSearchParams(location.search).get("bai")) || null;
let chayThu = true;
const ban = new Map(); // mã bài -> việc đang làm; bài khác vẫn thao tác được
// Chữ và ảnh vừa sửa nhưng chưa đăng, giữ theo từng bài để đổi qua lại hay tải lại trang không mất.
const tam = JSON.parse(localStorage.getItem("baiDangSua") || "{}");
const luuTam = (id, them) => {
  if (them) tam[id] = { ...tam[id], ...them }; else delete tam[id];
  localStorage.setItem("baiDangSua", JSON.stringify(tam));
};

const chay = (viec) => viec().catch((err) => thongBao(err.message));
const bai = () => ds.find((b) => b.id === chon);
const suaDuoc = (b) => Boolean(b?.sua_duoc);
const chuCua = (b) => (suaDuoc(b) ? tam[b.id]?.chu : undefined) ?? b.chu;
const anhCua = (b) => (suaDuoc(b) ? tam[b.id]?.anh : undefined) ?? b.anh;

function veDs() {
  const dangChay = ds.filter((b) => DANG_CHAY.includes(b.trang_thai)).length;
  $("tienDo").textContent = dangChay ? `Đang viết ${dangChay} bài` : ds.length ? `${ds.length} bài` : "";
  capNhatStatusBar(`Viết bài: ${ds.length} bài${dangChay ? ` · Đang viết ${dangChay} bài` : ""}`);
  const tieuDiem = document.activeElement?.dataset?.ma;
  $("ds").replaceChildren(...(ds.length ? ds.map((b) => el("li", {}, el("button", {
    type: "button", "data-ma": b.id, "aria-current": String(b.id === chon), onclick: () => mo(b.id, true),
  }, el("b", {}, b.tieu_de), nhanTrangThai(b.trang_thai)))) : [el("li", { className: "trong" }, "Chưa có bài nào.")]));
  if (tieuDiem) $("ds").querySelector(`[data-ma="${tieuDiem}"]`)?.focus();
}

function veAnh(b) {
  const anh = b ? anhCua(b) : "";
  $("anhFb").hidden = !anh;
  $("chuAnh").textContent = anh ? "Đổi ảnh" : "Thêm ảnh";
  if ($("anhFb").dataset.anh === `${chon}${anh}${suaDuoc(b)}`) return; // giữ nguyên để ảnh không nháy
  $("anhFb").dataset.anh = `${chon}${anh}${suaDuoc(b)}`;
  if (!anh) { $("anhFb").replaceChildren(); return; }
  const src = /^https?:\/\//i.test(anh) ? anh : `/uploads/${encodeURIComponent(anh)}`;
  $("anhFb").replaceChildren(
    /\.(mp4|mov)$/i.test(anh) ? el("video", { src, controls: true }) : el("img", { src, alt: "Ảnh của bài" }),
    suaDuoc(b) ? el("button", { type: "button", className: "nut-hinh", title: "Bỏ ảnh", "aria-label": "Bỏ ảnh", onclick: () => { luuTam(b.id, { anh: "" }); veBai(); chay(() => luu(b)); } }, icon("dong")) : "");
}

function veKetQua(b) {
  const o = $("ketQua");
  const loi = b?.loi && ["Lỗi", "Viết lỗi"].includes(b.trang_thai);
  o.className = loi ? "loi" : "";
  o.title = loi ? b.loi : "";
  const thu = b?.link.includes("/dry-run/");
  o.replaceChildren(loi ? b.loi
    : b?.trang_thai !== "Đã đăng" ? "" : thu ? "Đã chạy thử, không có gì lên Facebook."
      : b.link ? el("a", { href: b.link, target: "_blank", rel: "noreferrer" }, "Mở bài trên Facebook") : "Đã đăng.");
}

function veBai() {
  const b = bai();
  const viec = ban.get(chon);
  const dangViet = Boolean(b) && (DANG_CHAY.includes(b.trang_thai) || viec === "Đang sửa");
  const chuaCoChu = !b || ["Chưa viết", "Viết lỗi"].includes(b.trang_thai);
  const dung = suaDuoc(b) && !viec;

  $("trangThai").textContent = !b ? "Xem trước" : viec ? `${viec}...` : dung ? "Xem trước, bấm vào chữ để sửa" : b.trang_thai;
  $("dangViet").hidden = !dangViet;
  $("choTrong").hidden = dangViet || !chuaCoChu;
  $("choTrong").textContent = b ? b.tieu_de : "Nhập chủ đề rồi bấm Viết. Bài sẽ hiện ở đây.";
  $("noiDung").hidden = dangViet || chuaCoChu;
  $("noiDung").readOnly = !dung;
  const chu = b ? chuCua(b) : "";
  if ($("noiDung").value !== chu) $("noiDung").value = chu;
  veAnh(b);
  veKetQua(b);

  for (const nut of [...$("goiY").children, $("nutSua"), $("loiDan"), $("fileAnh")]) nut.disabled = !dung;
  $("chonAnh").classList.toggle("tat", !dung);
  $("nutChep").disabled = !b || dangViet || chuaCoChu;
  $("nutXoa").disabled = Boolean(viec) || Boolean(b?.post_id) || !["Nháp", "Chưa viết", "Viết lỗi"].includes(b?.trang_thai);
  const vietDuoc = Boolean(b) && chuaCoChu;
  $("nutDang").disabled = Boolean(viec) || !(dung || vietDuoc);
  $("nutDang").textContent = viec === "Đang gửi" ? "Đang gửi..." : vietDuoc ? (b.trang_thai === "Viết lỗi" ? "Viết lại" : "Viết bài này")
    : b?.trang_thai === "Đã đăng" ? "Đã đăng" : b?.trang_thai === "Lỗi" ? "Đăng lại" : chayThu ? "Đăng thử" : "Đăng lên Facebook";
}

function mo(id, nguoiBam = false) {
  chon = id;
  history.replaceState(null, "", id ? `?bai=${id}` : "/");
  veDs();
  veBai();
  document.querySelector(".vung-cuon").scrollTop = 0;
  if (nguoiBam && matchMedia("(max-width: 799px)").matches) $("cotBai").scrollIntoView({ behavior: "smooth" });
}

let hen;
async function tai() {
  clearTimeout(hen);
  try {
    ds = (await api("GET", "/api/viet")).bai;
    if (!bai()) {
      const coChu = ds.find((b) => chuCua(b).trim() && ![...DANG_CHAY, "Chưa viết", "Viết lỗi"].includes(b.trang_thai));
      chon = coChu?.id ?? ds[0]?.id ?? null;
    }
    veDs();
    veBai();
  } finally {
    clearTimeout(hen);
    if (ds.some((b) => DANG_CHAY.includes(b.trang_thai))) hen = setTimeout(() => chay(tai), 1200);
  }
}

// Làm một việc trên một bài: chỉ khoá bài đó, xong thì lấy lại dữ liệu thật từ máy chủ.
async function lam(id, ten, viec) {
  if (ban.has(id)) return;
  ban.set(id, ten);
  veBai();
  try { await viec(); } finally { ban.delete(id); await tai(); }
}

const soBai = () => Number(document.querySelector("[name=soBai]:checked").value);
const tenNutViet = () => { $("nutViet").textContent = `Viết ${soBai()} bài`; };
document.querySelector(".so-bai").addEventListener("change", tenNutViet);
$("formViet").addEventListener("submit", (e) => {
  e.preventDefault();
  if ($("nutViet").disabled) return;
  $("nutViet").disabled = true;
  $("nutViet").textContent = soBai() > 1 ? "Đang chia ý..." : "Đang gửi...";
  chay(async () => {
    const { ids } = await api("POST", "/api/viet", { yeu_cau: $("yeuCau").value, so_bai: soBai() });
    chon = ids.at(-1); // bài nằm trên cùng danh sách
    await tai();
    mo(chon);
    $("ds").scrollTop = 0;
  }).finally(() => { $("nutViet").disabled = false; tenNutViet(); });
});
$("yeuCau").addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) $("formViet").requestSubmit(); });

const sua = (loiDan) => chay(() => {
  const b = bai();
  return lam(b.id, "Đang sửa", async () => {
    await api("POST", `/api/viet/${b.id}/sua`, { noi_dung: chuCua(b), loi_dan: loiDan });
    if (tam[b.id]) { delete tam[b.id].chu; luuTam(b.id, {}); }
    $("loiDan").value = "";
  });
});
$("goiY").append(...Object.entries(GOI_Y).map(([ten, loiDan]) => el("button", { type: "button", onclick: () => sua(loiDan) }, ten)));
$("formSua").addEventListener("submit", (e) => { e.preventDefault(); sua($("loiDan").value); });

$("noiDung").addEventListener("input", () => luuTam(chon, { chu: $("noiDung").value }));
// Lưu luôn lên máy chủ để trang Bản nháp và Bài đăng thấy cùng một bản. Ô trống thì chưa lưu.
async function luu(b) {
  if (!suaDuoc(b) || !chuCua(b).trim()) return;
  if (b.post_id) await api("PATCH", `/api/posts/${b.post_id}`, { content: chuCua(b), image_ref: anhCua(b) });
  else await api("PATCH", `/api/drafts/${b.id}`, { generated_caption: chuCua(b), generated_cta: "", generated_hashtags: "" });
}
$("noiDung").addEventListener("change", () => chay(async () => {
  const b = bai();
  if (!b || ban.has(b.id)) return;
  await luu(b);
  if (!ban.has(b.id)) await tai();
}));

$("fileAnh").addEventListener("change", () => chay(async () => {
  const b = bai();
  await lam(b.id, "Đang tải ảnh", async () => { luuTam(b.id, { anh: await guiFile($("fileAnh")) }); await luu(b); });
}).finally(() => { $("fileAnh").value = ""; }));

$("nutChep").addEventListener("click", () => chay(async () => { await navigator.clipboard.writeText($("noiDung").value); thongBao("Đã chép chữ của bài."); }));

$("nutXoa").addEventListener("click", () => chay(async () => {
  const b = bai();
  if (!(await hoiLai({ tieuDe: "Xoá bài này?", noiDung: b.tieu_de, nut: "Xoá", hinh: "thung-rac" }))) return;
  await lam(b.id, "Đang xoá", async () => { await api("DELETE", `/api/drafts/${b.id}`); luuTam(b.id, null); });
  mo(chon);
}));

$("nutDang").addEventListener("click", () => chay(async () => {
  const b = bai();
  if (!suaDuoc(b)) { await lam(b.id, "Đang gửi", () => api("POST", `/api/viet/${b.id}/viet`)); return; }
  chayThu = (await api("GET", "/api/config")).dry_run; // ứng dụng có thể vừa mở lại ở chế độ khác
  if (!chayThu && !(await hoiLai({
    tieuDe: `Đăng công khai lên ${$("tenTrang").textContent}?`, noiDung: "Mọi người xem Trang sẽ thấy bài này ngay.", nut: "Đăng ngay", lop: "btn-that", hinh: "gui",
  }))) return;
  await lam(b.id, "Đang gửi", async () => {
    await api("POST", `/api/viet/${b.id}/dang`, { noi_dung: chuCua(b), image_ref: anhCua(b) });
    luuTam(b.id, null); // chữ và ảnh giờ nằm trong bài đăng
  });
}));

async function hoiFacebook() {
  await taiTrangThaiFb((fb) => {
    chayThu = fb.dry_run;
    if (fb.ten) { $("tenTrang").textContent = fb.ten; $("chuCai").textContent = fb.ten[0].toUpperCase(); }
    veBai();
  });
}
ganNutFb(() => chay(hoiFacebook));

tenNutViet();
veBai();
chay(tai);
chay(() => hienCheDo("Bấm Đăng sẽ xuất bản lên Fanpage"));
chay(hoiFacebook);
