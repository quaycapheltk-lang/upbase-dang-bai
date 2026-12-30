import { chonTuKho, ganThaFile, media, nutTrenAnh } from "./kho-anh.js";
import { oChonGio } from "./lich.js";
import { an, api, boLoc, capNhatStatusBar, el, ganNutFb, gioMacDinh, guiFile, hienCheDo, hoiLai, icon, nhanTrangThai, nutHinh, taiTrangThaiFb, thongBao, tuTaiLai } from "./chung.js";

const $ = (id) => document.getElementById(id);
const LINK_CHAY_THU = "https://facebook.com/dry-run/";

let cacBai = [];
let cheDo = { dry_run: true };
const MOI_TRANG = 20;
let trang = 1;
let dangSua = null; // bài đang mở trong hộp sửa

const ganGioThem = oChonGio($("gioDang"), $("chonGioThem"));
const ganGioSua = oChonGio($("suaGio"), $("chonGioSua"));
const veTab = boLoc($("boLoc"), ["Nháp", "Đã duyệt", "Đã đăng", "Lỗi"], () => { trang = 1; veBang(); });

function oAnh(ref) {
  if (!ref) return "";
  const src = /^https?:\/\//i.test(ref) ? ref : `/uploads/${encodeURIComponent(ref)}`;
  const link = el("a", { href: src, target: "_blank", rel: "noreferrer" });
  if (/\.(mp4|mov)$/i.test(src.split(/[?#]/)[0])) link.append("Xem video");
  else link.append(el("img", { className: "thumb", src, alt: "Ảnh của bài", onerror: () => link.replaceChildren("Mở ảnh") }));
  return link;
}

function cacNut(bai) {
  const nut = (chu, lop, lam) => el("button", { className: `${lop} btn-sm`, "aria-label": `${chu} bài #${bai.id}`, onclick: an(lam) }, chu);
  const duyet = async () => {
    const bayGio = gioMacDinh().replace("T", " ");
    const denGio = bai.scheduled_at <= bayGio;
    if (denGio) {
      const thu = cheDo.dry_run;
      const dongY = await hoiLai({
        tieuDe: `${thu ? "Chạy thử" : "Đăng"} ngay bài #${bai.id}?`,
        noiDung: `Giờ đăng ${bai.scheduled_at.split(" ").reverse().join(" ")} đã qua. Duyệt xong, ứng dụng sẽ ${thu ? "chạy thử" : "đăng lên Fanpage"} bài này ngay.`,
        nut: thu ? "Chạy thử ngay" : "Đăng ngay", lop: thu ? "btn-primary" : "btn-that", hinh: "gui",
      });
      if (!dongY) return;
    }
    await api("PATCH", `/api/posts/${bai.id}`, { status: "Đã duyệt" });
    thongBao(denGio ? `Đã duyệt bài #${bai.id}. Ứng dụng sẽ xử lý ngay.` : `Đã duyệt bài #${bai.id}. Tới giờ ứng dụng sẽ tự đăng.`);
    await tai();
  };
  const nuts = [];
  if (bai.status === "Nháp" || bai.status === "Lỗi") nuts.push(nut("Duyệt", "btn-secondary", duyet));
  if (bai.status === "Đã duyệt") nuts.push(nut("Về Nháp", "btn-secondary", () => veNhap(bai)));
  if (suaDuoc(bai)) nuts.push(nut("Sửa", "btn-nhat", async () => moBai(bai)));
  if (laChayThu(bai)) nuts.push(nut("Về Nháp", "btn-secondary", () => veNhap(bai)));
  // Bài đã duyệt không có nút xoá: đưa về Nháp trước, rồi muốn xoá hẳn thì xoá.
  if (bai.status !== "Đã duyệt") nuts.push(nutHinh("thung-rac", "Xoá", `bài #${bai.id}`, an(async () => {
    if (!(await hoiLai({ tieuDe: `Xoá bài #${bai.id}?`, noiDung: "Bài bị xoá khỏi danh sách và không lấy lại được.", nut: "Xoá bài" }))) return;
    await api("DELETE", `/api/posts/${bai.id}`);
    thongBao(`Đã xoá bài #${bai.id}.`);
    await tai();
  })));
  return el("div", { className: "actions" }, ...nuts);
}

function oKetQua(bai) {
  const biNgat = bai.status === "Đã duyệt" && bai.idempotency_key;
  return el("div", {},
    bai.post_url
      ? el("a", { href: bai.post_url, title: bai.post_url, target: "_blank", rel: "noreferrer" }, "Xem bài", icon("mo-ngoai"))
      : bai.error_note || biNgat ? "" : el("span", { className: "note", title: "Chưa đăng" }, el("span", { "aria-hidden": "true" }, "–"), el("span", { className: "an-chu" }, "Chưa đăng")),
    biNgat ? el("div", { className: "err-text" }, "Lần đăng trước bị ngắt giữa chừng. Kiểm tra Fanpage; nếu chưa có bài thì bấm Về Nháp rồi Duyệt lại.") : "",
    bai.error_note ? el("div", { className: bai.status === "Lỗi" ? "err-text" : "note" }, bai.error_note) : "");
}

// Không lặp lại dòng đầu giữa tiêu đề và đoạn xem trước.
function oNoiDung(bai) {
  const cacDong = (bai.content || "").split(/\r?\n/).map((d) => d.trim()).filter(Boolean);
  const dongDau = cacDong[0] || "";
  const tieuDe = (bai.title || "").trim() || dongDau || "Bài viết";
  const phanPhu = (bai.title || "").trim()
    ? (bai.content.trim() === tieuDe ? "" : cacDong.join(" "))
    : cacDong.slice(1).join(" ");
  return el("div", { className: "noi-dung-hang" }, oAnh(bai.image_ref),
    el("button", { type: "button", className: "mo-bai-hang", onclick: () => moBai(bai), "aria-label": `Xem bài #${bai.id}` },
      el("strong", {}, tieuDe),
      phanPhu ? el("span", {}, phanPhu) : ""));
}

function oGio(gio) {
  const [ngay, luc = ""] = gio.split(" ");
  return [ngay.split("-").reverse().join("/"), " ", el("span", {}, luc)];
}

function veHenGio() {
  const o = $("henGio");
  if (!o) return;
  const chu = o.querySelector("span");
  const bayGio = gioMacDinh().replace("T", " ");
  const sanSang = cacBai.filter((b) => b.status === "Đã duyệt" && !b.post_url && !b.idempotency_key);
  const sapToi = sanSang.filter((b) => b.scheduled_at > bayGio).sort((a, b) => a.scheduled_at.localeCompare(b.scheduled_at))[0];
  if (sanSang.length > (sapToi ? 1 : 0)) chu.textContent = `Sắp tự đăng ${sanSang.length - (sapToi ? 1 : 0)} bài`;
  else if (sapToi) {
    const [ngay, , luc] = oGio(sapToi.scheduled_at);
    chu.textContent = `Tự đăng ${ngay} ${luc.textContent}`;
  } else chu.textContent = "Tự đăng khi đến giờ";
}

/** Trang đầu, trang cuối và hai trang sát trang đang xem; chỗ bị bỏ qua là 0. */
function cacSoTrang(soTrang) {
  const ra = [];
  for (let n = 1; n <= soTrang; n++) {
    if (n === 1 || n === soTrang || Math.abs(n - trang) <= 1) ra.push(n);
    else if (ra.at(-1) !== 0) ra.push(0);
  }
  return ra;
}

function vePhanTrang(tong, soTrang, dau, so) {
  const khung = $("phanTrang");
  khung.hidden = !tong;
  if (!tong) return;
  const giuFocus = khung.contains(document.activeElement) ? document.activeElement.getAttribute("aria-label") : "";
  const nut = (chu, nhan, toi, them = {}) => el("button", {
    type: "button", className: "btn-secondary btn-sm", "aria-label": nhan,
    onclick: () => { trang = toi; veBang(); $("cuonBai").scrollTop = 0; $("boLoc").scrollIntoView({ block: "nearest" }); }, ...them,
  }, chu);
  khung.replaceChildren(
    el("span", { className: "note", role: "status" }, `Bài ${dau + 1} đến ${dau + so} trong ${tong}`),
    soTrang > 1 ? el("div", { className: "cac-trang" },
      nut("‹", "Trang trước", trang - 1, { disabled: trang === 1 }),
      ...cacSoTrang(soTrang).map((n) => (n
        ? nut(String(n), `Trang ${n}`, n, n === trang ? { "aria-current": "page" } : {})
        : el("span", { className: "note", "aria-hidden": "true" }, "…"))),
      nut("›", "Trang sau", trang + 1, { disabled: trang === soTrang })) : "");
  if (giuFocus) (khung.querySelector(`[aria-label="${giuFocus}"]:not(:disabled)`) || khung.querySelector("[aria-current]"))?.focus();
}

function veBang() {
  const loc = veTab(cacBai);
  const dem = (tt) => cacBai.filter((b) => b.status === tt).length;
  const nhap = dem("Nháp"), duyet = dem("Đã duyệt"), dang = dem("Đã đăng"), loi = dem("Lỗi");
  if ($("kpiTong")) {
    $("kpiTong").textContent = String(cacBai.length);
    $("kpiNhap").textContent = String(nhap);
    $("kpiDuyet").textContent = String(duyet);
    $("kpiDang").textContent = String(dang);
    $("kpiLoiSub").textContent = `${loi} bài lỗi`;
  }
  capNhatStatusBar(`Hàng đợi: ${cacBai.length} bài (${nhap} Nháp · ${duyet} Đã duyệt · ${dang} Đã đăng · ${loi} Lỗi)`);
  veHenGio();
  const hop = cacBai.filter((b) => !loc || b.status === loc);
  const soTrang = Math.max(1, Math.ceil(hop.length / MOI_TRANG));
  trang = Math.min(trang, soTrang); // xoá hết bài ở trang cuối thì lùi về trang còn bài
  const dau = (trang - 1) * MOI_TRANG;
  const hien = hop.slice(dau, dau + MOI_TRANG);
  vePhanTrang(hop.length, soTrang, dau, hien.length);
  const o = (lop, ...con) => el("td", { className: lop }, ...con);
  $("dsBai").replaceChildren(...(hien.length
    ? hien.map((b) => el("tr", {},
      o("cot-ma", `#${b.id}`),
      o("cot-noi-dung", oNoiDung(b)),
      o("cot-gio", ...oGio(b.scheduled_at)),
      o("cot-trang-thai", nhanTrangThai(b.status)),
      o(`cot-ket-qua${b.post_url || b.error_note || b.idempotency_key ? "" : " chua"}`, oKetQua(b)),
      o("cot-nut", cacNut(b))))
    : [el("tr", {}, el("td", { colSpan: 6, className: "trong" }, cacBai.length
      ? "Không có bài trong bộ lọc đang chọn."
      : "Chưa có bài nào. Bấm Thêm bài, hoặc lên lịch từ trang Viết bài."))]));
}

async function tai() {
  cacBai = (await api("GET", "/api/posts")).posts.reverse(); // giờ đăng mới nhất đứng đầu
  veBang();
}

const laChayThu = (bai) => bai.post_url.startsWith(LINK_CHAY_THU);
const suaDuoc = (bai) => bai.status !== "Đã đăng" && !bai.post_url;
async function veNhap(bai) {
  if (laChayThu(bai)) await api("POST", `/api/posts/${bai.id}/ve-nhap`);
  else await api("PATCH", `/api/posts/${bai.id}`, { status: "Nháp" });
  thongBao(`Đã đưa bài #${bai.id} về Nháp. Muốn đăng thì duyệt lại.`);
  await tai();
}

const daDoi = () => $("suaNoiDung").value !== dangSua.content || $("suaAnh").value !== dangSua.image_ref
  || $("suaGio").value !== dangSua.scheduled_at.replace(" ", "T");
function veNutLuu() {
  const doi = suaDuoc(dangSua) && daDoi();
  $("luuSua").disabled = !doi;
  $("gioXem").replaceChildren(icon("dong-ho"), ...oGio($("suaGio").value.replace("T", " ")), ...(suaDuoc(dangSua) ? [icon("mo-ra")] : []));
  const doiBai = doi && ($("suaNoiDung").value !== dangSua.content || $("suaAnh").value !== dangSua.image_ref);
  $("ghiChuSua").textContent = doiBai && dangSua.status === "Đã duyệt" ? "Lưu xong bài sẽ về Nháp để duyệt lại." : "";
}
function veAnhXem() {
  const ref = $("suaAnh").value, sua = suaDuoc(dangSua);
  $("anhXem").hidden = !ref;
  $("vungAnhSua").hidden = !sua || Boolean(ref);
  if (ref) $("oLink").hidden = true;
  $("anhXem").replaceChildren(media(ref, "Ảnh của bài"), ref && sua ? nutTrenAnh({
    "Đổi ảnh": () => $("suaFile").click(),
    "Chọn từ kho": moKhoSua,
    "Bỏ ảnh": () => datAnh(""),
  }) : "");
  veNutLuu();
}
function datAnh(ref) { $("suaAnh").value = ref; veAnhXem(); }
const moKhoSua = an(() => chonTuKho((asset) => datAnh(asset.local_path)));

function moBai(bai) {
  dangSua = bai;
  const sua = suaDuoc(bai);
  $("tieuDeSua").textContent = `Bài #${bai.id}`;
  $("suaNoiDung").value = bai.content;
  $("suaNoiDung").readOnly = !sua;
  $("theBai").classList.toggle("sua-duoc", sua);
  ganGioSua(bai.scheduled_at.replace(" ", "T"));
  $("khungGio").hidden = $("oLink").hidden = true;
  $("gioXem").disabled = !sua;
  $("gioXem").title = sua ? "Bấm để đổi giờ đăng" : "";
  $("gioXem").setAttribute("aria-expanded", "false");
  $("suaFile").value = "";
  $("suaAnh").value = bai.image_ref;
  $("loiSua").textContent = "";
  $("luuSua").hidden = !sua;
  $("veNhapSua").hidden = !(bai.status === "Đã duyệt" || laChayThu(bai));
  $("trangThaiXem").replaceChildren(nhanTrangThai(bai.status));
  $("chanXem").hidden = !(bai.post_url || bai.error_note || bai.idempotency_key);
  $("chanXem").replaceChildren(oKetQua(bai));
  veAnhXem();
  $("hopSua").showModal();
  $("suaNoiDung").focus();
  $("suaNoiDung").setSelectionRange(0, 0);
  $("hopSua").scrollTop = 0;
}

$("gioXem").addEventListener("click", () => {
  const mo = $("khungGio").hidden;
  $("khungGio").hidden = !mo;
  $("gioXem").setAttribute("aria-expanded", String(mo));
});
$("suaNoiDung").addEventListener("input", veNutLuu);
$("chonGioSua").addEventListener("input", veNutLuu);
$("suaAnh").addEventListener("change", veAnhXem);
$("danLink").addEventListener("click", () => { $("oLink").hidden = false; $("suaAnh").focus(); });
$("khoSua").addEventListener("click", moKhoSua);
// Sửa thẳng trên bài nên lỡ tay đóng là mất chữ: hỏi lại nếu có thay đổi chưa lưu.
const dongHopSua = an(async () => {
  if (suaDuoc(dangSua) && daDoi() && !(await hoiLai({ tieuDe: "Bỏ thay đổi chưa lưu?", noiDung: `Bài #${dangSua.id} sẽ giữ nguyên như cũ.`, nut: "Bỏ thay đổi" }))) return;
  $("hopSua").close();
});
$("hopSua").addEventListener("cancel", (e) => { if (e.target === $("hopSua")) { e.preventDefault(); dongHopSua(); } });
for (const nut of $("hopSua").querySelectorAll("[data-dong-sua]")) nut.addEventListener("click", dongHopSua);
$("veNhapSua").addEventListener("click", an(async () => {
  if (daDoi() && suaDuoc(dangSua)) throw new Error("Có thay đổi chưa lưu. Bấm Lưu thay đổi, bài sẽ tự về Nháp nếu bạn đổi chữ hoặc ảnh.");
  await veNhap(dangSua);
  $("hopSua").close();
  moBai(cacBai.find((b) => b.id === dangSua.id)); // mở lại để sửa tiếp ngay
}));
const taiAnhSua = an(async (nguon) => {
  if (!suaDuoc(dangSua)) return;
  const ref = await guiFile(nguon);
  if (ref) datAnh(ref);
});
$("suaFile").addEventListener("change", async () => {
  await taiAnhSua($("suaFile"));
  $("suaFile").value = "";
});
ganThaFile($("theBai"), taiAnhSua);

$("formSua").addEventListener("submit", an(async (e) => {
  e.preventDefault();
  $("loiSua").textContent = "";
  try {
    const image_ref = $("suaAnh").value;
    const giuDuyet = dangSua.status === "Đã duyệt" && $("suaNoiDung").value === dangSua.content && image_ref === dangSua.image_ref;
    const gioMoi = $("suaGio").value.replace("T", " ");
    if (giuDuyet && gioMoi && gioMoi <= gioMacDinh().replace("T", " ")) {
      const thu = cheDo.dry_run;
      const dongY = await hoiLai({
        tieuDe: `${thu ? "Chạy thử" : "Đăng"} ngay bài #${dangSua.id}?`,
        noiDung: `Giờ đăng mới đã qua. Lưu xong, ứng dụng sẽ ${thu ? "chạy thử" : "đăng lên Fanpage"} bài này ngay.`,
        nut: "Lưu và đăng ngay", lop: thu ? "btn-primary" : "btn-that", hinh: "gui",
      });
      if (!dongY) return;
    }
    const { post } = await api("PATCH", `/api/posts/${dangSua.id}`, {
      content: $("suaNoiDung").value, scheduled_at: $("suaGio").value, image_ref,
    });
    $("hopSua").close();
    thongBao(dangSua.status === "Đã duyệt" && post.status === "Nháp"
      ? `Đã lưu bài #${post.id}. Bài về Nháp, cần duyệt lại.` : `Đã lưu bài #${post.id}.`);
    await tai();
  } catch (err) {
    $("loiSua").textContent = err.message; // hiện ngay trong hộp, vì hộp che mất thông báo góc màn hình
  }
}));

$("nutThemBai").addEventListener("click", () => {
  if (!$("noiDung").value) ganGioThem(gioMacDinh());
  $("chuAnhThem").textContent = $("linkAnh").value ? "Đã chọn ảnh, bấm để đổi" : "Thêm ảnh hoặc video";
  $("hopThem").showModal();
});

const taiAnhThem = an(async (nguon) => {
  const ref = await guiFile(nguon);
  if (ref) {
    $("linkAnh").value = ref;
    $("chuAnhThem").textContent = `Đã tải lên: ${ref}`;
  }
});
$("fileAnh").addEventListener("change", async () => {
  await taiAnhThem($("fileAnh"));
  $("fileAnh").value = "";
});
ganThaFile($("vungAnhThem"), taiAnhThem);
$("khoThem").addEventListener("click", an(() => chonTuKho((asset) => {
  $("linkAnh").value = asset.local_path;
  $("chuAnhThem").textContent = `Đã chọn từ kho: #ảnh-${asset.id}`;
})));

$("formBai").addEventListener("submit", an(async (e) => {
  e.preventDefault();
  const form = e.target;
  const image_ref = (await guiFile($("fileAnh"))) || $("linkAnh").value;
  const { post } = await api("POST", "/api/posts", {
    content: $("noiDung").value, scheduled_at: $("gioDang").value, status: $("trangThai").value, image_ref,
  });
  form.reset();
  $("chuAnhThem").textContent = "Thêm ảnh hoặc video";
  $("hopThem").close();
  thongBao(`Đã thêm bài #${post.id}.`);
  await tai();
}));

tuTaiLai(tai);
ganNutFb(an(() => taiTrangThaiFb()));
// Cập nhật bảng định kỳ để thấy bài vừa được bộ hẹn giờ tự đăng.
setInterval(() => {
  if (!document.hidden && !document.querySelector("dialog[open]")) tai().catch(() => {});
}, 15000);
an(async () => {
  hienCheDo("Tới giờ, ứng dụng sẽ tự đăng lên Fanpage.").then((c) => { cheDo = c; veBang(); }).catch((err) => thongBao(err.message));
  taiTrangThaiFb((fb) => {
    if (fb.ten) {
      $("tenTrangXem").textContent = fb.ten;
      $("chuCaiXem").textContent = fb.ten.trim()[0].toUpperCase();
    }
  }).catch((err) => thongBao(err.message));
  await tai();
})();
