import { api, capNhatStatusBar, el, ganNutFb, hienCheDo, icon, taiTrangThaiFb, thongBao } from "./chung.js";
import { danhDauDuyet, dm, dauThang, khoangNgay, pad2, sangISO, tenThang, themNgayISO, tuISO } from "./lich-chung.js";
import { taoBoChon } from "./lich-chon.js";
import { taoDaiKeHoach, dangChayNen } from "./lich-ke-hoach.js";
import { taoCanhNgay } from "./lich-ngay.js";
import { taoLuoiThang } from "./lich-luoi.js";
import { bienNhan } from "./nhan-mau.js";

const $ = (id) => document.getElementById(id);
const params = new URLSearchParams(location.search);
const soNgayThang = (y, m) => new Date(y, m, 0).getDate();

let data = { hom_nay: sangISO(new Date()), bay_gio: "09:00", muc: [], ke_hoach: [], dip: {} };
let mucMap = new Map();
let mucLoc = new Map();    // như mucMap nhưng chỉ gồm bài qua bộ lọc, dùng để vẽ lưới
let dotMap = new Map();
const loc = { trangThai: "", dot: "" };
let thangDangXem = dauThang(new Date());
let ngayDangXem = null;
let focusISO = null;
let mocKeHoach = null;

function homNay() { return data.hom_nay || sangISO(new Date()); }
function isoTrongThang(d) {
  const thangHien = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
  if (homNay().startsWith(thangHien)) return homNay();
  return `${thangHien}-01`;
}
const giamChuyenDong = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

const mauCua = (m) => (m.ke_hoach_id === null ? "var(--muted)" : bienNhan(dotMap.get(m.ke_hoach_id)?.mau));
const tenDot = (m) => (m.ke_hoach_id === null ? "Tự đăng" : dotMap.get(m.ke_hoach_id)?.ten || "");

// Bài cần duyệt, gần giờ đăng nhất đứng trước; bài đã lỡ giờ đứng đầu.
const dsCanDuyet = () => data.muc.filter((m) => m.can_duyet).sort((a, b) => `${a.ngay} ${a.gio}`.localeCompare(`${b.ngay} ${b.gio}`));

function quaLoc(m) {
  if (loc.trangThai === "duyet") { if (!m.can_duyet) return false; }
  else if (loc.trangThai && (m.trang_thai === "da_dang") !== (loc.trangThai === "da_dang")) return false;
  if (loc.dot === "tu_dang") return m.ke_hoach_id === null;
  return !loc.dot || m.ke_hoach_id === Number(loc.dot);
}

function chiMuc() {
  mucMap = new Map();
  mucLoc = new Map();
  dotMap = new Map(data.ke_hoach.map((k) => [k.id, k]));
  const them = (map, m) => { if (map.has(m.ngay)) map.get(m.ngay).push(m); else map.set(m.ngay, [m]); };
  for (const m of [...data.muc].sort((a, b) => (a.gio || "").localeCompare(b.gio || ""))) {
    danhDauDuyet(m, homNay(), data.bay_gio);
    them(mucMap, m);
    if (quaLoc(m)) them(mucLoc, m);
  }
}

function veLocDot() {
  const coBai = new Set(data.muc.map((m) => m.ke_hoach_id));
  const ds = [["", "Mọi chiến lược"], ...data.ke_hoach.filter((k) => coBai.has(k.id)).map((k) => [String(k.id), k.ten]), ...(coBai.has(null) ? [["tu_dang", "Tự đăng"]] : [])];
  if (!ds.some(([ma]) => ma === loc.dot)) { loc.dot = ""; chiMuc(); }
  const o = $("locDot"), dau = JSON.stringify(ds);
  if (o.dataset.dau === dau) return;
  o.dataset.dau = dau;
  o.replaceChildren(...ds.map(([ma, ten]) => el("option", { value: ma }, ten)));
  o.value = loc.dot;
}

function doiLoc() {
  for (const n of $("locTrangThai").children) n.setAttribute("aria-pressed", String(n.dataset.loc === loc.trangThai));
  $("chamDot").style.background = loc.dot ? (loc.dot === "tu_dang" ? "var(--muted)" : bienNhan(dotMap.get(Number(loc.dot))?.mau)) : "transparent";
  chiMuc();
  luoiApi.capNhatTheoDuLieu();
}
$("locTrangThai").addEventListener("click", (e) => {
  const n = e.target.closest("[data-loc]");
  if (n) { loc.trangThai = n.dataset.loc; doiLoc(); }
});
$("locDot").addEventListener("change", (e) => { loc.dot = e.target.value; doiLoc(); });

function tomTatThang() {
  const y = thangDangXem.getFullYear(), m = thangDangXem.getMonth();
  const dau = `${y}-${String(m + 1).padStart(2, "0")}-01`;
  const cuoi = `${y}-${String(m + 1).padStart(2, "0")}-${String(soNgayThang(y, m + 1)).padStart(2, "0")}`;
  const tu = dau > homNay() ? dau : homNay();
  if (tu > cuoi) { $("tomTatThang").textContent = "Tháng này đã qua"; return; }
  let coBai = 0, trong = 0;
  for (let d = tu; d <= cuoi; d = themNgayISO(d, 1)) {
    if ((mucMap.get(d) || []).length) coBai++; else trong++;
  }
  $("tomTatThang").textContent = `${coBai} ngày có bài, ${trong} ngày trống`;
}

function capNhatThongSoPhu() {
  $("tieuDeThang").textContent = tenThang(thangDangXem);
  tomTatThang();
  const soBai = data.muc.length;
  const cho = dsCanDuyet(), lo = cho.filter((m) => m.qua_gio).length, gan = cho.find((m) => !m.qua_gio);
  capNhatStatusBar(`${soBai} bài trên lịch · ${cho.length} bài chờ duyệt`);
  $("nutCanDuyet").hidden = !cho.length;
  $("nutCanDuyet").classList.toggle("co-qua-gio", lo > 0);
  $("chuCanDuyet").textContent = `${cho.length} bài chờ duyệt`;
  $("chuGanNhat").textContent = lo ? `${lo} bài quá giờ` : gan ? `gần nhất ${gan.gio} ${gan.ngay === homNay() ? "hôm nay" : dm(gan.ngay)}` : "";
  $("nutCanDuyet").title = "Mở lần lượt từng ngày có bài chờ duyệt";
}

const manHinhNho = () => window.innerWidth <= 760;
const luoiApi = taoLuoiThang({
  homNay, mucTheoNgay: () => mucLoc, dipCua: (iso) => data.dip[iso] || "", mauCua, tenDot,
  khiCuon(d) { if (d.getTime() !== thangDangXem.getTime()) { thangDangXem = d; capNhatThongSoPhu(); } },
});

const ctxChon = {
  homNay, mucTheoNgay: () => mucMap, thangDangXem, khoangNgay, dm, themNgayISO, tuISO, sangISO,
  soNgayThang, cuoiThangCua: (iso) => `${iso.slice(0, 8)}${pad2(soNgayThang(Number(iso.slice(0, 4)), Number(iso.slice(5, 7))))}`,
  isoTrongThang, moNgay: (iso) => moNgay(iso), dangXemNgay: () => Boolean(ngayDangXem), thongBao, manHinhNho,
  datRoving(iso, f) { focusISO = iso; luoiApi.datRovingNoi(iso, f); },
  baoDamThangChua(iso) {
    if (manHinhNho() && dauThang(tuISO(iso)).getTime() !== thangDangXem.getTime()) { thangDangXem = dauThang(tuISO(iso)); dungLuoi(); }
    else luoiApi.hienNgay(iso);
  },
  veChon: (chonSet) => luoiApi.capNhatLopChon(chonSet),
  keoBoQua(danhSachBoQua) {
    for (const o of $("luoiNgay").querySelectorAll(".bi-bo-qua")) o.classList.remove("bi-bo-qua");
    for (const iso of danhSachBoQua) {
      for (const o of $("luoiNgay").querySelectorAll(`[data-ngay="${iso}"]`)) o.classList.add("bi-bo-qua");
    }
  },
  tomTatChon(ds) {
    const thanh = $("thanhHanhDong");
    thanh.hidden = ds.length === 0;
    if (!ds.length) return;
    const chu = ds.length === 1
      ? `${dm(ds[0])}, 1 ngày`
      : `${dm(ds[0])} → ${dm(ds[ds.length - 1])}, ${ds.length} ngày`;
    $("chuDaChon").textContent = chu;
    const q = `ngay=${ds.join(",")}`;
    $("linkChienLuoc").href = `/ke-hoach?che_do=chien_luoc&${q}`;
    $("linkTinhChinh").href = `/ke-hoach?che_do=tinh_chinh&${q}`;
  },
};
const boChon = taoBoChon(ctxChon);

const daiKH = taoDaiKeHoach({
  host: $("daiKeHoach"), apiLichLai: () => taiDuLieu(), moNgay: (iso) => moNgay(iso),
  moThangCua: (iso) => { thangDangXem = dauThang(tuISO(iso)); },
});

let tenTrang = "Fanpage";
const ctxNgay = {
  tenTrang: () => tenTrang,
  homNay, mucTheoNgay: () => mucMap, dipCua: (iso) => data.dip[iso] || "",
  themNgayISO, giamChuyenDong, mauCua, tenDot, dotCua: (m) => dotMap.get(m.ke_hoach_id),
  thayMuc(m, giuChiTiet = false) {
    const i = data.muc.findIndex((x) => (m.ngay_id !== null && x.ngay_id === m.ngay_id) || (m.ngay_id === null && x.post_id === m.post_id && x.ngay === m.ngay));
    if (i >= 0) data.muc[i] = m; else data.muc.push(m);
    chiMuc();
    capNhatVungThayDoi(giuChiTiet);
    daiKH.capNhat(data, mocKeHoach);
  },
  timNgayChoDuyetKeTiep(isoHien, khId) {
    const ds = dsCanDuyet().filter((m) => m.ngay !== isoHien);
    return (ds.find((m) => m.ngay > isoHien && (khId == null || m.ke_hoach_id === khId)) || ds[0])?.ngay || null;
  },
  chuyenNgay: (ngay, huong) => chuyenNgayTrongCanh(ngay, huong),
  taiLai: () => taiDuLieu(),
};
const canhNgay = taoCanhNgay(ctxNgay);

function capNhatVungThayDoi(giuChiTiet = false) {
  luoiApi.capNhatTheoDuLieu();
  danhDauNgayMo();
  boChon.baoChon(false);
  capNhatThongSoPhu();
  if (!giuChiTiet) canhNgay.veLai();
}

function dungLuoi(theoNgay = null) {
  luoiApi.moThang(thangDangXem, { gon: Boolean(ngayDangXem) || manHinhNho(), theoNgay });
  luoiApi.datRovingNoi(focusISO || isoTrongThang(thangDangXem), false);
  danhDauNgayMo();
  boChon.baoChon(false);
  capNhatThongSoPhu();
  $("goiKhung").hidden = data.muc.length > 0;
}

function danhDauNgayMo() {
  for (const o of $("luoiNgay").querySelectorAll(".ngay-dang-mo")) o.classList.remove("ngay-dang-mo");
  if (ngayDangXem) $("luoiNgay").querySelector(`[data-ngay="${ngayDangXem}"]`)?.classList.add("ngay-dang-mo");
}

function doiThang(n) {
  thangDangXem = new Date(thangDangXem.getFullYear(), thangDangXem.getMonth() + n, 1);
  dungLuoi();
}

$("nutThangTruoc").addEventListener("click", () => doiThang(-1));
$("nutThangSau").addEventListener("click", () => doiThang(1));
$("nutHomNay").addEventListener("click", () => {
  if (ngayDangXem) { moNgay(homNay()); return; }
  thangDangXem = dauThang(tuISO(homNay()));
  focusISO = homNay();
  dungLuoi(homNay());
});
$("nutChonTrong").addEventListener("click", () => {
  const y = thangDangXem.getFullYear(), m = thangDangXem.getMonth() + 1;
  const dau = `${y}-${String(m).padStart(2, "0")}-01`;
  const cuoi = `${y}-${String(m).padStart(2, "0")}-${String(soNgayThang(y, m)).padStart(2, "0")}`;
  const trong = khoangNgay(dau, cuoi).filter((x) => x >= homNay() && !(mucMap.get(x) || []).length && boChon.coTheChon(x));
  boChon.chonCacNgay(trong, false);
  if (!trong.length) thongBao("Không còn ngày trống nào để chọn trong tháng này.");
});
$("nutCaThang").addEventListener("click", () => {
  const y = thangDangXem.getFullYear(), m = thangDangXem.getMonth() + 1;
  const dau = `${y}-${String(m).padStart(2, "0")}-01`;
  const cuoi = `${y}-${String(m).padStart(2, "0")}-${String(soNgayThang(y, m)).padStart(2, "0")}`;
  boChon.chonCacNgay(khoangNgay(dau, cuoi), false);
});
$("nutCanDuyet").addEventListener("click", () => {
  const ngay = [...new Set(dsCanDuyet().map((m) => m.ngay))];
  if (!ngay.length) return;
  if (ngayDangXem && ngay.length === 1 && ngay[0] === ngayDangXem) { thongBao("Các bài chờ duyệt đều nằm trong ngày này."); return; }
  moNgay((ngayDangXem && ngay.find((x) => x > ngayDangXem)) || ngay[0]);
});
$("nutBoChon").addEventListener("click", () => boChon.xoa());
$("nutVeLich").addEventListener("click", () => dongNgay());

// Chuyển giữa cảnh tháng và cảnh ngày bằng View Transition (FLIP dự phòng).
function doiCanh(lamThayDoi) {
  if (!giamChuyenDong() && document.startViewTransition) {
    document.startViewTransition(() => lamThayDoi()).ready.catch(() => {});
  } else {
    lamThayDoi();
  }
}

function moNgay(iso, khoiTao = false, huong = 1) {
  if (ngayDangXem === iso && !khoiTao) return;
  if (ngayDangXem && !khoiTao) { chuyenNgayTrongCanh(iso, iso >= ngayDangXem ? 1 : -1, true); return; }
  focusISO = iso;
  const url = new URL(location.href);
  url.searchParams.set("ngay", iso);
  if (!khoiTao) history.pushState({ ngay: iso }, "", url);
  const d = tuISO(iso);
  if (d.getMonth() !== thangDangXem.getMonth() || d.getFullYear() !== thangDangXem.getFullYear()) {
    thangDangXem = dauThang(d);
  }
  ngayDangXem = iso;
  doiCanh(() => {
    $("sanChinh").classList.add("che-do-ngay");
    $("khungChiTiet").hidden = false;
    $("nutVeLich").hidden = false;
    dungLuoi();
    canhNgay.mo(iso, true);
  });
}

function chuyenNgayTrongCanh(iso, huong, quaMini = false) {
  focusISO = iso;
  const url = new URL(location.href);
  url.searchParams.set("ngay", iso);
  history.replaceState({ ngay: iso }, "", url);
  const d = tuISO(iso);
  if (d.getMonth() !== thangDangXem.getMonth() || d.getFullYear() !== thangDangXem.getFullYear()) {
    thangDangXem = dauThang(d);
    dungLuoi();
  }
  ngayDangXem = iso;
  danhDauNgayMo();
  if (quaMini) luoiApi.datRovingNoi(iso, false);
  canhNgay.mo(iso, false, huong);
}

function dongNgay(coFocus = true, capNhatURL = true) {
  if (!ngayDangXem) return;
  const cu = ngayDangXem;
  if (capNhatURL) {
    const url = new URL(location.href);
    url.searchParams.delete("ngay");
    history.pushState({}, "", url);
  }
  canhNgay.dong();
  ngayDangXem = null;
  doiCanh(() => {
    $("sanChinh").classList.remove("che-do-ngay");
    $("khungChiTiet").hidden = true;
    $("nutVeLich").hidden = true;
    dungLuoi(cu);
    if (coFocus) luoiApi.datRovingNoi(cu, true);
  });
}

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && ngayDangXem && !document.querySelector("dialog[open]")) {
    const a = document.activeElement;
    if (a && (a.tagName === "TEXTAREA" || a.tagName === "INPUT")) { a.blur(); return; } // lần đầu lưu, lần sau về lịch
    e.preventDefault();
    dongNgay(true, true);
  }
});

window.addEventListener("popstate", () => {
  const n = new URLSearchParams(location.search).get("ngay");
  if (n) {
    if (ngayDangXem !== n) moNgay(n, true);
  } else if (ngayDangXem) dongNgay(true, false);
});

async function taiDuLieu() {
  const moi = await api("GET", "/api/lich");
  const dangLam = new Set(data.muc.filter((m) => m.trang_thai === "viet" || m.trang_thai === "ve").map((m) => m.ngay_id));
  data = moi;
  chiMuc();
  const vuaXong = data.muc.filter((m) => m.can_duyet && dangLam.has(m.ngay_id)).length;
  if (vuaXong) thongBao(`${vuaXong} bài vừa vẽ xong, đang chờ duyệt.`);
  veLocDot();
  daiKH.capNhat(data, mocKeHoach);
  if (ngayDangXem) {
    capNhatVungThayDoi();
  } else {
    luoiApi.capNhatTheoDuLieu();
    boChon.baoChon(false);
    capNhatThongSoPhu();
    $("goiKhung").hidden = data.muc.length > 0;
  }
  datLichLamMoi();
}

let henLamMoi = null;
function datLichLamMoi() {
  clearTimeout(henLamMoi);
  const cho = dangChayNen(data) ? 2500 : 30000;
  henLamMoi = setTimeout(async () => {
    if (!document.hidden) {
      try { await taiDuLieu(); } catch { datLichLamMoi(); }
    } else datLichLamMoi();
  }, cho);
}
document.addEventListener("visibilitychange", () => { if (!document.hidden) taiDuLieu().catch(() => {}); });

ctxChon.ganSuKienLuoi(luoiApi.luoi);
let nhoTruoc = manHinhNho();
window.addEventListener("resize", () => { if (manHinhNho() !== nhoTruoc) { nhoTruoc = manHinhNho(); dungLuoi(); } });
// Tên Trang về sau thì điền thẳng vào thẻ đang mở, không vẽ lại để khỏi mất chữ đang gõ.
function nhanTenTrang(fb) {
  if (!fb.ten) return;
  tenTrang = fb.ten;
  for (const o of document.querySelectorAll(".ten-trang-fb")) o.textContent = tenTrang;
  for (const o of document.querySelectorAll(".anh-trang-fb")) o.textContent = tenTrang[0].toUpperCase();
}
ganNutFb(() => taiTrangThaiFb(nhanTenTrang).catch((e) => thongBao(e.message)));
taiTrangThaiFb(nhanTenTrang).catch(() => {});
hienCheDo("Tới giờ đã hẹn, ứng dụng sẽ tự đăng lên Fanpage.").catch(() => {});

(async () => {
  try {
    await taiDuLieu();
    mocKeHoach = params.get("ke_hoach");
    if (mocKeHoach) {
      const kh = data.ke_hoach.find((k) => k.id === Number(mocKeHoach));
      if (kh && kh.tu) { focusISO = kh.tu; thangDangXem = dauThang(tuISO(kh.tu)); }
    }
    const bat = data.muc.map((m) => m.ngay).sort()[0] || homNay();
    luoiApi.baoDam(bat < themNgayISO(homNay(), -60) ? bat : themNgayISO(homNay(), -60), themNgayISO(homNay(), 120));
    dungLuoi(focusISO || homNay());
    daiKH.capNhat(data, mocKeHoach);
    if (mocKeHoach) daiKH.phanCanh();
    const ngayUrl = params.get("ngay");
    if (ngayUrl && /^\d{4}-\d{2}-\d{2}$/.test(ngayUrl)) moNgay(ngayUrl, true);
  } catch (err) {
    $("sbTomTat").textContent = err.message;
    thongBao(err.message);
  }
})();
