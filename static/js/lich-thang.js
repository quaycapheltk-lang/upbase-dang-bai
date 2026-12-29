import { api, capNhatStatusBar, el, ganNutFb, hienCheDo, icon, taiTrangThaiFb, thongBao } from "./chung.js";
import { dm, dauThang, khoangNgay, sangISO, tenThang, themNgayISO, tuISO } from "./lich-chung.js";
import { taoBoChon } from "./lich-chon.js";
import { taoDaiKeHoach, dangChayNen } from "./lich-ke-hoach.js";
import { taoCanhNgay } from "./lich-ngay.js";
import { taoLuoiThang } from "./lich-luoi.js";

const $ = (id) => document.getElementById(id);
const params = new URLSearchParams(location.search);
const soNgayThang = (y, m) => new Date(y, m, 0).getDate();

let data = { hom_nay: sangISO(new Date()), bay_gio: "09:00", muc: [], ke_hoach: [], dip: {} };
let mucMap = new Map();
let keHoachNgaySet = new Set();
let thangDangXem = dauThang(new Date());
let ngayDangXem = null;
let focusISO = null;
let mocKeHoach = null;
let boLich = null;

function homNay() { return data.hom_nay || sangISO(new Date()); }
function isoTrongThang(d) {
  const thangHien = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
  if (homNay().startsWith(thangHien)) return homNay();
  return `${thangHien}-01`;
}
const giamChuyenDong = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function chiMuc() {
  mucMap = new Map();
  keHoachNgaySet = new Set();
  for (const m of data.muc) {
    if (!mucMap.has(m.ngay)) mucMap.set(m.ngay, []);
    mucMap.get(m.ngay).push(m);
    if (m.ke_hoach_id !== null) keHoachNgaySet.add(m.ngay);
  }
}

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
  const soChoDuyet = data.muc.filter((x) => x.trang_thai === "cho_duyet").length;
  capNhatStatusBar(`${soBai} bài trên lịch · ${soChoDuyet} bài chờ duyệt`);
}

const luoiApi = taoLuoiThang({
  homNay, mucTheoNgay: () => mucMap, themNgayISO, sangISO, tuISO, isoTrongThang,
  dipCua: (iso) => data.dip[iso] || "", keHoachCuaNgay: (iso) => keHoachNgaySet.has(iso),
  coTheChon: (iso) => iso >= homNay() && !keHoachNgaySet.has(iso),
});

const ctxChon = {
  get thangDangXem() { return thangDangXem; },
  set thangDangXem(v) { thangDangXem = v; },
  homNay, mucTheoNgay: () => mucMap, keHoachCuaNgay: (iso) => keHoachNgaySet.has(iso),
  oTheoNgay: new Map(), khoangNgay, dm, themNgayISO, tuISO, sangISO,
  soNgayThang, cuoiThangCua: (iso) => `${iso.slice(0, 8)}${String(soNgayThang(Number(iso.slice(0, 4)), Number(iso.slice(5, 7)))).padStart(2, "0")}`,
  isoTrongThang, moNgay: (iso) => moNgay(iso), dangXemNgay: () => Boolean(ngayDangXem), thongBao, manHinhNho: () => window.innerWidth <= 760,
  datRoving(iso, f) { focusISO = iso; luoiApi.datRovingNoi(iso, f); },
  baoDamThangChua(iso) {
    if (iso.slice(0, 7) !== `${thangDangXem.getFullYear()}-${String(thangDangXem.getMonth() + 1).padStart(2, "0")}`) {
      thangDangXem = dauThang(tuISO(iso));
      dungLuoi();
    }
  },
  veChon(chonSet, runs) {
    luoiApi.capNhatLopChon(chonSet, runs);
  },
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
      ? `1 ngày: ${dm(ds[0])}`
      : `${ds.length} ngày, ${dm(ds[0])} đến ${dm(ds[ds.length - 1])}`;
    $("chuDaChon").textContent = chu;
    const q = `ngay=${ds.join(",")}`;
    $("linkChienLuoc").href = `/ke-hoach?che_do=chien_luoc&${q}`;
    $("linkTinhChinh").href = `/ke-hoach?che_do=tinh_chinh&${q}`;
  },
};
const boChon = taoBoChon(ctxChon);
ctxChon.coTheChon = boChon.coTheChon;

const daiKH = taoDaiKeHoach({
  host: $("daiKeHoach"), apiLichLai: () => taiDuLieu(), moNgay: (iso) => moNgay(iso),
  moThangCua: (iso) => { thangDangXem = dauThang(tuISO(iso)); },
});

const ctxNgay = {
  homNay, mucTheoNgay: () => mucMap, dipCua: (iso) => data.dip[iso] || "",
  themNgayISO, giamChuyenDong,
  thayMuc(m, giuChiTiet = false) {
    const i = data.muc.findIndex((x) => (m.ngay_id !== null && x.ngay_id === m.ngay_id) || (m.ngay_id === null && x.post_id === m.post_id && x.ngay === m.ngay));
    if (i >= 0) data.muc[i] = m; else data.muc.push(m);
    chiMuc();
    capNhatVungThayDoi(giuChiTiet);
    daiKH.capNhat(data, mocKeHoach);
  },
  timNgayChoDuyetKeTiep(isoHien, khId) {
    const ds = data.muc.filter((m) => m.trang_thai === "cho_duyet" && m.ngay > isoHien && (khId == null || m.ke_hoach_id === khId)).sort((a, b) => a.ngay.localeCompare(b.ngay));
    if (ds[0]) return ds[0].ngay;
    const batKy = data.muc.filter((m) => m.trang_thai === "cho_duyet" && m.ngay !== isoHien).sort((a, b) => a.ngay.localeCompare(b.ngay));
    return batKy[0]?.ngay || null;
  },
  chuyenNgay: (ngay, huong) => chuyenNgayTrongCanh(ngay, huong),
  taiLai: () => taiDuLieu(),
};
const canhNgay = taoCanhNgay(ctxNgay);

function capNhatVungThayDoi(giuChiTiet = false) {
  luoiApi.capNhatTheoDuLieu();
  danhDauNgayMo();
  boChon.baoChon(false);
  tomTatThang();
  if (!giuChiTiet) canhNgay.veLai();
}

function dungLuoi() {
  ctxChon.thangDangXem = thangDangXem;
  luoiApi.dungMoi(thangDangXem, focusISO || isoTrongThang(thangDangXem));
  danhDauNgayMo();
  ctxChon.oTheoNgay = luoiApi.luoi ? layMapO() : new Map();
  boChon.baoChon(false);
  capNhatThongSoPhu();
  const trangTrong = data.muc.every((m) => m.ngay.slice(0, 7) !== `${thangDangXem.getFullYear()}-${String(thangDangXem.getMonth() + 1).padStart(2, "0")}`);
  $("goiKhung").hidden = !trangTrong;
}

function danhDauNgayMo() {
  for (const o of $("luoiNgay").querySelectorAll(".ngay-dang-mo")) o.classList.remove("ngay-dang-mo");
  if (ngayDangXem) $("luoiNgay").querySelector(`[data-ngay="${ngayDangXem}"]`)?.classList.add("ngay-dang-mo");
}

function layMapO() {
  // lấy lại map từ các ô thực tế để tính dải chọn chính xác
  const m = new Map();
  for (const o of $("luoiNgay").querySelectorAll("[data-ngay]")) {
    const row = o.closest(".tuan-hang");
    const iso = o.dataset.ngay;
    m.set(iso, { iso, tuan: Number(row?.dataset.tuanIdx || 0), cot: [...o.parentElement.querySelectorAll("[data-ngay]")].indexOf(o) });
  }
  return m;
}

function doiThang(n) {
  thangDangXem = new Date(thangDangXem.getFullYear(), thangDangXem.getMonth() + n, 1);
  dungLuoi();
}

$("nutThangTruoc").addEventListener("click", () => doiThang(-1));
$("nutThangSau").addEventListener("click", () => doiThang(1));
$("nutHomNay").addEventListener("click", () => {
  const d = tuISO(homNay());
  const doi = thangDangXem.getMonth() !== d.getMonth() || thangDangXem.getFullYear() !== d.getFullYear();
  thangDangXem = dauThang(d);
  focusISO = homNay();
  dungLuoi();
  if (doi) luoiApi.datRovingNoi(homNay(), false);
  if (ngayDangXem) moNgay(homNay());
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
    dungLuoi();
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
  data = moi;
  chiMuc();
  daiKH.capNhat(data, mocKeHoach);
  if (ngayDangXem) {
    capNhatVungThayDoi();
  } else {
    luoiApi.capNhatTheoDuLieu();
    boChon.baoChon(false);
    capNhatThongSoPhu();
    const ma = `${thangDangXem.getFullYear()}-${String(thangDangXem.getMonth() + 1).padStart(2, "0")}`;
    $("goiKhung").hidden = data.muc.some((m) => m.ngay.startsWith(ma));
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
ganNutFb(() => taiTrangThaiFb().catch((e) => thongBao(e.message)));
taiTrangThaiFb((fb) => { if (fb.ten) canhNgay.tenTrang = fb.ten; }).catch(() => {});
hienCheDo("Tới giờ đã hẹn, ứng dụng sẽ tự đăng lên Fanpage.").catch(() => {});

(async () => {
  try {
    await taiDuLieu();
    mocKeHoach = params.get("ke_hoach");
    if (mocKeHoach) {
      const kh = data.ke_hoach.find((k) => k.id === Number(mocKeHoach));
      if (kh && kh.tu) { thangDangXem = dauThang(tuISO(kh.tu)); }
    }
    dungLuoi();
    daiKH.capNhat(data, mocKeHoach);
    if (mocKeHoach) daiKH.phanCanh();
    const ngayUrl = params.get("ngay");
    if (ngayUrl && /^\d{4}-\d{2}-\d{2}$/.test(ngayUrl)) moNgay(ngayUrl, true);
  } catch (err) {
    $("sbTomTat").textContent = err.message;
    thongBao(err.message);
  }
})();
