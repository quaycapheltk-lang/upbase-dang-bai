import { api, capNhatStatusBar, el, ganNutFb, hienCheDo, icon, taiTrangThaiFb, thongBao } from "./chung.js";
import { taoBoStyle } from "./bo-style.js";
import { anhUrl, hoiGhimNgay, locLogo, locSanPham, logoMacDinh, TOI_DA_GHIM, veLuoiGhim } from "./ghim.js";
import { isoCua, ngayNgan, taoLichNho } from "./lich-nho.js";
import { MAU_NHAN, veChonNhan } from "./nhan-mau.js";
import { styleCoNoiDung, taoBangStyle, veKhungThu, veMotAnh } from "./style-anh.js";

const $ = (id) => document.getElementById(id);
const KHOA_NHAP = "upbase.ke-hoach.nhap.v2";
const TOI_DA_NGAY = 62;
const TEN_GOC = {
  "tren-trai": "Góc trên bên trái", "tren-phai": "Góc trên bên phải",
  "duoi-trai": "Góc dưới bên trái", "duoi-phai": "Góc dưới bên phải",
};
const CO_SO_TEN = { 0.14: "nho", 0.2: "vua", 0.26: "lon" };

const params = new URLSearchParams(location.search);
const homNay = isoCua(new Date());
const ngayTuUrl = [...new Set((params.get("ngay") || "").split(",").map((s) => s.trim()).filter((s) => /^\d{4}-\d{2}-\d{2}$/.test(s)))].sort();

const state = {
  ngay: [], ten: "", tenDaSua: false, nhan: "", chien_luoc: "", gio: "09:00", theoChienLuoc: false,
  cach_ve: "codex", bo_id: 0, styles: [], ghim_ids: [], san_pham_ids: [], co_chu: true, ti_le: "1:1",
  dongLogo: true, logo_id: 0, vi_tri_logo: "tren-trai", co_logo: "vua", giong_van: "",
  moTungNgay: false,
  tungNgay: {}, // ngay -> {gio, dan_do, dac_biet, ghim: null theo cả đợt, [] không ghim}
};

let dipMap = {};
let coBai = new Set();
let logos = [];
let sanPhams = [];
let khoAnh = "dang-tai"; // "dang-tai", "loi" hoặc "co": kho chưa đọc được thì không báo nhầm là kho trống
let fileCuoi = null;
let chuCuTruocKhiThem = "";
let dangGui = false;
let bangStyle = null;
let boStyle = null;
let veLich = () => {};

const khoang = () => `${ngayNgan(state.ngay[0])} đến ${ngayNgan(state.ngay.at(-1))}`;
const tenTuDong = () => (state.ngay.length ? `Kế hoạch ${khoang()}` : "");
const chuNut = () => `Lên ${state.ngay.length} bài`;

let henLuu = null;
function luuNhap() {
  clearTimeout(henLuu);
  henLuu = setTimeout(() => {
    state.ten = $("tenDot").value;
    state.chien_luoc = $("chienLuoc").value;
    state.giong_van = $("giongVan").value;
    boStyle.luu();
    try { localStorage.setItem(KHOA_NHAP, JSON.stringify(state)); } catch { /* bỏ qua khi bộ nhớ đầy */ }
  }, 250);
}
function docNhap() {
  try { return JSON.parse(localStorage.getItem(KHOA_NHAP) || "null"); } catch { return null; }
}

function thuCuaNgay(iso) {
  const [y, m, d] = iso.split("-").map(Number);
  return ["Chủ nhật", "Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7"][new Date(y, m - 1, d).getDay()];
}
function mocKhoaNgay(ngay) {
  if (!state.tungNgay[ngay]) state.tungNgay[ngay] = { gio: "", dan_do: "", dac_biet: false, ghim: null };
  return state.tungNgay[ngay];
}

function doiNgay(iso) {
  if (state.ngay.includes(iso)) state.ngay = state.ngay.filter((n) => n !== iso);
  else if (state.ngay.length >= TOI_DA_NGAY) { thongBao(`Mỗi đợt tối đa ${TOI_DA_NGAY} ngày.`); return; }
  else state.ngay = [...state.ngay, iso].sort();
  if (!state.tenDaSua) $("tenDot").value = tenTuDong();
  veDanhSachNgay();
  // Style gán theo ngày hiện đúng các ngày của đợt nên vẽ lại khi đợt đổi.
  if (bangStyle.coNgay()) bangStyle.ve();
  capNhatTongKet();
  luuNhap();
}

const cho = (ms) => new Promise((xong) => { setTimeout(xong, ms); });
async function docKho() {
  for (const nghi of [500, 1500, 3000, 0]) {
    try { return await api("GET", "/api/assets"); } catch { if (nghi) await cho(nghi); }
  }
  return {};
}
/** Câu báo khi kho chưa đọc xong. Trả null khi đã đọc xong. */
function baoKho() {
  if (khoAnh === "co") return null;
  if (khoAnh === "dang-tai") return el("p", { className: "note" }, "Đang mở kho ảnh...");
  return el("p", { className: "note" }, "Chưa mở được kho ảnh. ",
    el("button", { type: "button", className: "nut-chu", onclick: () => location.reload() }, "Tải lại trang"), " Phần đã viết vẫn được giữ.");
}

function veDanRieng() {
  $("khoiTungNgay").hidden = !state.moTungNgay;
  $("nutDangRieng").textContent = state.moTungNgay ? "Thu gọn" : ["Dặn riêng cho vài ngày", ...new Set(state.ngay.map((n) => dipMap[n]).filter(Boolean))].slice(0, 3).join(" · ");
  $("nutDangRieng").setAttribute("aria-expanded", String(state.moTungNgay));
}

function veGio() {
  $("gioChung").value = state.gio || "09:00";
  $("gioChung").disabled = state.theoChienLuoc;
  for (const b of $("goiYGio").querySelectorAll("button")) {
    b.setAttribute("aria-pressed", String(!state.theoChienLuoc && b.dataset.gio === state.gio));
  }
  $("theoChienLuoc").setAttribute("aria-pressed", String(state.theoChienLuoc));
  $("chuThichGio").textContent = state.theoChienLuoc
    ? "Ứng dụng sẽ đọc giờ trong chiến lược, nếu không thấy thì đăng lúc 09:00."
    : "Để trống giờ riêng của ngày nào thì ngày đó dùng giờ chung này.";
}

function veLogo() {
  $("dongLogo").checked = state.dongLogo;
  $("logoNhom").hidden = !state.dongLogo;
  if (!logos.length) {
    $("khungLogo").replaceChildren(baoKho() || el("p", { className: "note" },
      "Chưa có logo PNG trong kho. ", el("a", { href: "/kho-anh" }, "Tải logo lên ở Kho ảnh"), "."));
    $("logoChinhKhoi").hidden = true;
  } else {
    $("logoChinhKhoi").hidden = false;
    $("khungLogo").replaceChildren(...logos.map((l) => el("button", {
      type: "button", className: "o-logo", "aria-pressed": String(state.logo_id === l.id),
      title: l.name, onclick: () => { state.logo_id = l.id; veLogo(); luuNhap(); },
    },
      el("span", { className: "logo-nua-mau" },
        el("span", { className: "logo-nen-sang" }, el("img", { src: anhUrl(l.local_path), alt: "", loading: "lazy" })),
        el("span", { className: "logo-nen-toi" }, el("img", { src: anhUrl(l.local_path), alt: "", loading: "lazy" }))),
      el("small", {}, l.name))));
  }
  for (const b of document.querySelectorAll("[data-goc]")) {
    b.setAttribute("aria-pressed", String(b.dataset.goc === state.vi_tri_logo));
  }
  $("chuViTriLogo").textContent = TEN_GOC[state.vi_tri_logo];
  for (const b of document.querySelectorAll("[data-co-logo]")) {
    b.setAttribute("aria-pressed", String(b.dataset.coLogo === state.co_logo));
  }
}

function veDanhSachNgay() {
  const host = $("danhSachNgay");
  veDanRieng();
  if (!state.ngay.length) {
    host.replaceChildren(el("p", { className: "note" }, "Chọn ngày trên lịch trước, rồi dặn riêng từng ngày ở đây."));
    return;
  }
  host.replaceChildren(...state.ngay.map((iso) => {
    const m = mocKhoaNgay(iso);
    const dip = dipMap[iso] || "";
    const inputDanDo = el("textarea", {
      rows: 1, className: "o-dan-do", id: `dan-do-${iso}`, value: m.dan_do,
      placeholder: "Ngày này nói gì? Để trống thì theo chiến lược",
      "aria-label": `Dặn riêng ngày ${ngayNgan(iso)}`,
      oninput: (e) => { m.dan_do = e.target.value; luuNhap(); },
      onkeydown: (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
          e.preventDefault();
          const idx = state.ngay.indexOf(iso);
          const tiep = state.ngay[idx + 1];
          if (tiep) document.getElementById(`dan-do-${tiep}`)?.focus();
        }
      },
      onpaste: (e) => {
        const chu = e.clipboardData?.getData("text/plain") || "";
        if (!chu.includes("\n")) return;
        e.preventDefault();
        const dong = chu.replace(/\r/g, "").split("\n").map((d) => d.replace(/\t+/g, " ").trim()).filter((d, i, a) => d !== "" || i < a.length - 1);
        const start = state.ngay.indexOf(iso);
        dong.forEach((noiDung, i) => {
          const ngayDich = state.ngay[start + i];
          if (!ngayDich) return;
          mocKhoaNgay(ngayDich).dan_do = noiDung;
          const o = document.getElementById(`dan-do-${ngayDich}`);
          if (o) o.value = noiDung;
        });
        const cuoi = Math.min(start + dong.length - 1, state.ngay.length - 1);
        document.getElementById(`dan-do-${state.ngay[cuoi]}`)?.focus();
        luuNhap();
      },
    });
    const inputGio = el("input", {
      type: "time", value: m.gio, "aria-label": `Giờ riêng ngày ${ngayNgan(iso)}`,
      title: "Để trống thì theo giờ chung",
      oninput: (e) => { m.gio = e.target.value; capNhatTongKet(); luuNhap(); },
    });
    const nutSao = el("button", {
      type: "button", className: "nut-sao", "aria-pressed": String(m.dac_biet),
      "aria-label": `Ngày đặc biệt ${ngayNgan(iso)}`, title: "Ngày đặc biệt",
      onclick: () => {
        m.dac_biet = !m.dac_biet;
        nutSao.setAttribute("aria-pressed", String(m.dac_biet));
        luuNhap();
      },
    }, icon("sao"));
    const nutGhim = el("button", { type: "button", className: "nut-ghim", onclick: async () => {
      const moi = await hoiGhimNgay({ tieuDe: `Sản phẩm ngày ${ngayNgan(iso)}`, sanPhams, ids: m.ghim, chung: state.ghim_ids });
      if (moi === undefined) return;
      m.ghim = moi;
      veNutGhim();
      capNhatTongKet();
      luuNhap();
    } });
    const veNutGhim = () => {
      const anh = (m.ghim || []).map((id) => sanPhams.find((a) => a.id === id)).filter(Boolean);
      const chu = m.ghim === null ? "Theo đợt" : anh.length ? "" : "Không ghim";
      nutGhim.replaceChildren(...anh.map((a) => el("img", { src: anhUrl(a.local_path), alt: a.name })), chu);
      nutGhim.setAttribute("aria-label", `Sản phẩm ngày ${ngayNgan(iso)}: ${chu || anh.map((a) => a.name).join(", ")}`);
      nutGhim.title = "Chọn sản phẩm riêng cho ngày này";
    };
    veNutGhim();
    return el("div", { className: `hang-ngay${dip ? " co-dip" : ""}` },
      el("div", { className: "thong-tin-ngay" },
        el("b", {}, `${thuCuaNgay(iso)}, ${ngayNgan(iso)}`),
        dip ? el("small", { title: dip }, dip) : null),
      nutSao, inputGio, state.cach_ve === "kho" ? null : nutGhim, inputDanDo);
  }));
}

function veSanPham() {
  const kho = state.cach_ve === "kho";
  const khoa = kho ? "san_pham_ids" : "ghim_ids";
  veLuoiGhim($("sanPhamLuoi"), sanPhams, state[khoa], (ids) => {
    state[khoa] = ids;
    if (!kho) boStyle.doiGhim();
    veSanPham();
    capNhatTongKet();
    luuNhap();
  }, kho ? 0 : TOI_DA_GHIM, baoKho());
  $("tenSanPham").textContent = kho ? "Ảnh được dùng cho đợt này" : "Sản phẩm ghim cho cả đợt";
  $("nutBoChonSanPham").textContent = kho ? "Bỏ chọn hết" : "Bỏ ghim hết";
  $("nutBoChonSanPham").hidden = !state[khoa].length;
  $("ghiChuSanPham").textContent = kho
    ? "Để trống thì AI tự chọn ảnh hợp nhất trong kho cho từng ngày."
    : `Ảnh ghim luôn gửi kèm khi vẽ, AI không được đổi hay bỏ. Tối đa ${TOI_DA_GHIM} ảnh.`;
}

function veCachVe() {
  document.querySelector(`input[name="cachVe"][value="${state.cach_ve}"]`).checked = true;
  $("khoiAiGu").hidden = state.cach_ve === "kho";
  $("khoiVeThu").hidden = state.cach_ve === "kho";
  veSanPham();
}

function veKhoVaChu() {
  $("coChu").checked = state.co_chu;
  for (const b of document.querySelectorAll("[data-ti-le]")) b.setAttribute("aria-pressed", String(b.dataset.tiLe === state.ti_le));
}

function chuStyle() {
  const ds = state.styles.filter(styleCoNoiDung);
  if (state.cach_ve === "kho") return "Ảnh có sẵn";
  if (!ds.length) return "Agent tự chọn";
  if (ds.length === 1) return ds[0].ten;
  return `${ds.length} style`;
}

function capNhatTongKet() {
  const n = state.ngay.length;
  $("tieuDeSoBai").textContent = n ? `${n} bài, ${khoang()}` : "Chưa chọn ngày nào";
  $("nutTao").textContent = chuNut();
  $("tomTatBai").textContent = n ? `${n} bài` : "Chưa có ngày";
  let gioChu = state.theoChienLuoc ? "Theo chiến lược" : (state.gio || "Theo chiến lược");
  const gioRieng = state.ngay.filter((iso) => state.tungNgay[iso]?.gio).length;
  if (gioRieng) gioChu += `, ${gioRieng} ngày giờ riêng`;
  $("tomTatGio").textContent = gioChu;
  $("tomTatStyle").textContent = chuStyle();
  $("tomTatDuyet").textContent = "Một lần cho cả loạt";
  const phut = Math.ceil((n * 1.5) / 2 / 5) * 5;
  $("tomTatVe").textContent = state.cach_ve === "kho" ? "Dùng ảnh có sẵn nên không mất thời gian vẽ."
    : n ? `Vẽ ${n} ảnh mất khoảng ${phut} phút, chạy nền` : "";

  const thieu = state.cach_ve === "kho" ? [] : state.ngay.filter((iso) => !(state.tungNgay[iso]?.ghim ?? state.ghim_ids).length);
  $("nhacGhim").hidden = !thieu.length;
  $("nhacGhim").textContent = !thieu.length ? "" : thieu.length === n
    ? "Chưa ghim sản phẩm nào. AI sẽ tự chọn ảnh thật trong kho cho từng ngày."
    : `Chưa ghim sản phẩm cho ngày ${thieu.slice(0, 4).map(ngayNgan).join(", ")}${thieu.length > 4 ? ` và ${thieu.length - 4} ngày nữa` : ""}. AI sẽ tự chọn trong kho.`;
  capNhatStatusBar(`${n} ngày đã chọn`);
}

function capNhatDemChu() {
  $("demChu").textContent = `${$("chienLuoc").value.length.toLocaleString("vi-VN")} / 40.000 ký tự`;
}

function veGiongVan() {
  const ds = [
    "Ấm áp, chân thành",
    "Vui tươi, trẻ trung",
    "Sang trọng, ngắn gọn",
    "Tự nhiên, gần gũi",
    "Tư vấn rõ ràng, tin cậy",
  ];
  $("giongVanChips").replaceChildren(...ds.map((g) => el("button", {
    type: "button", className: "chip", "aria-pressed": String($("giongVan").value === g),
    onclick: () => { $("giongVan").value = $("giongVan").value === g ? "" : g; state.giong_van = $("giongVan").value; veGiongVan(); luuNhap(); },
  }, g)));
}

// --- Đọc file chiến lược ---
async function docTepVao(chuaFile) {
  const file = chuaFile?.files?.[0] || chuaFile;
  if (!file) return;
  const loiTruoc = $("chienLuoc").value;
  const form = new FormData();
  form.append("file", file);
  $("nutChonFile").disabled = true;
  $("thongTinFile").textContent = `Đang đọc ${file.name}...`;
  try {
    const res = await fetch("/api/ke-hoach/doc-tep", { method: "POST", body: form });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || "Không đọc được file này.");
    chuCuTruocKhiThem = loiTruoc;
    const moi = data.noi_dung || "";
    const gop = loiTruoc.trim() ? `${loiTruoc.trimEnd()}\n\n${moi}` : moi;
    if (gop.length > 40000) {
      $("chienLuoc").value = gop.slice(0, 40000);
      data.bi_cat = true;
    } else {
      $("chienLuoc").value = gop;
    }
    fileCuoi = data.ten || file.name;
    $("nutHoanTac").hidden = false;
    capNhatDemChu();
    veThongTinFile(data.bi_cat);
    $("chienLuoc").focus();
    luuNhap();
  } catch (err) {
    thongBao(err.message);
    $("thongTinFile").textContent = "";
  } finally {
    $("nutChonFile").disabled = false;
    $("fileChienLuoc").value = "";
  }
}

function veThongTinFile(biCat) {
  const host = $("thongTinFile");
  if (!fileCuoi) { host.textContent = ""; return; }
  host.replaceChildren(`${fileCuoi} · ${$("chienLuoc").value.length.toLocaleString("vi-VN")} ký tự`);
  if (biCat) host.append(" ", el("b", { className: "bi-cat" }, "Đã cắt bớt phần vượt quá 40.000 ký tự"));
}

function ganKeoThaFile() {
  const khung = $("khuVucTha");
  const coFile = (e) => [...(e.dataTransfer?.types || [])].includes("Files");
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
    const f = e.dataTransfer.files[0];
    if (f) docTepVao(f);
  });
}

// --- Vẽ thử và gửi ---
const guGui = () => ({
  styles: state.styles.filter(styleCoNoiDung), ghim_ids: state.cach_ve === "kho" ? [] : state.ghim_ids,
  san_pham_ids: state.cach_ve === "kho" ? state.san_pham_ids : [], cach_ve: state.cach_ve,
  co_chu: state.co_chu, ti_le: state.ti_le, co_logo: state.co_logo, vi_tri_logo: state.vi_tri_logo,
  logo_id: state.dongLogo ? state.logo_id : 0, giong_van: $("giongVan").value.trim(),
});

const CHU_THU_TRONG = "Xem một ảnh theo style và sản phẩm đã ghim, ưng rồi hẵng chạy cả đợt.";
async function veThu(style = state.styles.find(styleCoNoiDung)) {
  const noiDung = $("chienLuoc").value.trim();
  if (!noiDung) { thongBao("Nhập chiến lược trước để ảnh thử hợp nội dung."); $("chienLuoc").focus(); return; }
  const nut = $("nutVeThu");
  if (nut.disabled) return;
  nut.disabled = true;
  veKhungThu($("khungThu"), { dang: true });
  try {
    const kq = await veMotAnh({ style: style || null, ghim_ids: state.ghim_ids, noi_dung: noiDung, chu_tren_anh: "", gu: guGui() });
    veKhungThu($("khungThu"), { kq });
    if (kq.canh_bao) thongBao(kq.canh_bao);
  } catch (err) { veKhungThu($("khungThu"), { loi: err.message }); } finally { nut.disabled = false; }
}

function hienLoiGui(msg, oFocus) {
  $("loiGui").textContent = msg;
  $("loiGui").hidden = false;
  oFocus?.focus();
}

async function guiKeHoach(e) {
  e.preventDefault();
  if (dangGui) return;
  $("loiGui").hidden = true;
  if (!state.ngay.length) { hienLoiGui("Bạn chưa chọn ngày nào.", $("lichNho")); return; }
  const chienLuoc = $("chienLuoc").value.trim();
  if (chienLuoc.length < 20) {
    hienLoiGui("Chiến lược còn quá ngắn. Hãy viết ít nhất vài câu về sản phẩm và mục tiêu của đợt này.", $("chienLuoc"));
    return;
  }
  dangGui = true;
  const nut = $("nutTao");
  nut.disabled = true;
  nut.textContent = "Đang tạo kế hoạch...";
  try {
    const data = await api("POST", "/api/ke-hoach", {
      che_do: "chien_luoc", ten: $("tenDot").value.trim() || tenTuDong(), mau: state.nhan, chien_luoc: chienLuoc,
      gio: state.theoChienLuoc ? "" : $("gioChung").value, gu: guGui(),
      cac_ngay: state.ngay.map((iso) => {
        const m = state.tungNgay[iso] || {};
        return { ngay: iso, gio: m.gio || "", dan_do: m.dan_do || "", dac_biet: Boolean(m.dac_biet), ghim_ids: state.cach_ve === "kho" ? null : m.ghim ?? null };
      }),
    });
    clearTimeout(henLuu);
    await boStyle.luu();
    try { localStorage.removeItem(KHOA_NHAP); } catch { /* bỏ qua */ }
    location.href = `/?ke_hoach=${data.id}`;
  } catch (err) {
    dangGui = false;
    nut.disabled = false;
    nut.textContent = chuNut();
    let oFocus = $("chienLuoc");
    if (/sản phẩm/i.test(err.message)) oFocus = $("nutBoChonSanPham");
    else if (/ngày/i.test(err.message)) oFocus = $("lichNho");
    else if (/giờ/i.test(err.message)) oFocus = $("gioChung");
    hienLoiGui(err.message, oFocus);
  }
}

// --- Gắn sự kiện và khởi động ---
function ganSuKien() {
  const doi = (sua, ve) => { sua(); ve(); capNhatTongKet(); luuNhap(); };
  for (const r of document.querySelectorAll('input[name="cachVe"]')) r.addEventListener("change", () => doi(() => { state.cach_ve = r.value; }, () => { veCachVe(); veDanhSachNgay(); }));
  $("tenDot").addEventListener("input", () => { state.tenDaSua = Boolean($("tenDot").value.trim()); luuNhap(); });
  $("chienLuoc").addEventListener("input", () => {
    capNhatDemChu();
    if (fileCuoi) veThongTinFile(false);
    luuNhap();
  });
  $("nutChonFile").addEventListener("click", () => $("fileChienLuoc").click());
  $("fileChienLuoc").addEventListener("change", () => docTepVao($("fileChienLuoc")));
  $("nutHoanTac").addEventListener("click", () => {
    $("chienLuoc").value = chuCuTruocKhiThem;
    $("nutHoanTac").hidden = true;
    fileCuoi = null;
    veThongTinFile(false);
    capNhatDemChu();
    luuNhap();
  });
  ganKeoThaFile();
  const datGio = (gio) => doi(() => { state.gio = gio; state.theoChienLuoc = false; }, veGio);
  $("gioChung").addEventListener("input", (e) => datGio(e.target.value));
  for (const b of $("goiYGio").querySelectorAll("button")) b.addEventListener("click", () => datGio(b.dataset.gio));
  $("theoChienLuoc").addEventListener("click", () => doi(() => { state.theoChienLuoc = !state.theoChienLuoc; }, veGio));
  $("coChu").addEventListener("change", (e) => doi(() => { state.co_chu = e.target.checked; }, veKhoVaChu));
  for (const b of document.querySelectorAll("[data-ti-le]")) b.addEventListener("click", () => doi(() => { state.ti_le = b.dataset.tiLe; }, veKhoVaChu));
  $("dongLogo").addEventListener("change", (e) => doi(() => { state.dongLogo = e.target.checked; }, veLogo));
  for (const b of document.querySelectorAll("[data-goc]")) b.addEventListener("click", () => doi(() => { state.vi_tri_logo = b.dataset.goc; }, veLogo));
  for (const b of document.querySelectorAll("[data-co-logo]")) b.addEventListener("click", () => doi(() => { state.co_logo = b.dataset.coLogo; }, veLogo));
  $("nutBoChonSanPham").addEventListener("click", () => doi(() => { state[state.cach_ve === "kho" ? "san_pham_ids" : "ghim_ids"] = []; boStyle.ve(); }, veSanPham));
  $("giongVan").addEventListener("input", () => { state.giong_van = $("giongVan").value; veGiongVan(); luuNhap(); });
  $("nutDangRieng").addEventListener("click", () => {
    doi(() => { state.moTungNgay = !state.moTungNgay; }, veDanRieng);
    if (state.moTungNgay) $("nutDangRieng").scrollIntoView({ block: "start", behavior: "smooth" });
  });
  $("nutVeThu").addEventListener("click", () => veThu());
  $("formKeHoach").addEventListener("submit", guiKeHoach);
}

function dungLaiGu(gu, gio) {
  const layIds = (ds, kho) => (Array.isArray(ds) ? ds.filter((i) => kho.some((a) => a.id === i)) : []);
  // Ngày gán riêng của đợt cũ không còn nghĩa, đưa hết về luân phiên.
  state.styles = (gu.styles || []).map((s) => ({ ...s, dung: "luan_phien", ngay: [] }));
  state.cach_ve = gu.cach_ve === "kho" ? "kho" : "codex";
  state.ghim_ids = layIds(gu.ghim_ids, sanPhams);
  state.san_pham_ids = layIds(gu.san_pham_ids, sanPhams);
  state.co_chu = gu.co_chu !== false;
  state.ti_le = gu.ti_le === "4:5" ? "4:5" : "1:1";
  if (TEN_GOC[gu.vi_tri_logo]) state.vi_tri_logo = gu.vi_tri_logo;
  state.co_logo = CO_SO_TEN[gu.co_logo] || "vua";
  state.dongLogo = Boolean(gu.logo_id);
  state.logo_id = gu.logo_id || 0;
  state.giong_van = gu.giong_van || "";
  if (gio) state.gio = gio;
  $("giongVan").value = state.giong_van;
  $("ghiNhoGuCu").textContent = " · Đang dùng lại style của đợt trước";
}

async function khoiDong() {
  const chamFb = () => taiTrangThaiFb().catch(() => {});
  ganNutFb(chamFb);
  chamFb();
  hienCheDo().catch(() => {});
  $("sbCanhBao").addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); $("sbCanhBao").click(); } });

  // Khôi phục nháp trước khi vẽ, không để người dùng gõ vào form rỗng rồi bị ghi đè.
  const nhap = docNhap();
  if (nhap) for (const k of Object.keys(state)) if (nhap[k] !== undefined && typeof nhap[k] === typeof state[k]) state[k] = nhap[k];
  state.ngay = (ngayTuUrl.length ? ngayTuUrl : state.ngay).filter((n) => n >= homNay);
  $("tenDot").value = state.tenDaSua ? state.ten : tenTuDong();
  $("chienLuoc").value = state.chien_luoc;
  $("giongVan").value = state.giong_van;
  capNhatDemChu();

  let daTuSua = false;
  for (const kieu of ["input", "change", "click"]) {
    $("formKeHoach").addEventListener(kieu, (e) => { if (kieu !== "click" || e.target.closest("button")) daTuSua = true; });
  }
  ganSuKien();
  bangStyle = taoBangStyle($("bangStyle"), {
    state, veThu, layChienLuoc: () => $("chienLuoc").value, layNgay: () => state.ngay,
    khiDoi: () => { capNhatTongKet(); luuNhap(); },
  });
  veLich = taoLichNho($("lichNho"), {
    layNgay: () => state.ngay, doi: doiNgay, choPhep: (iso) => iso >= homNay,
    dauNgay: (iso) => ({ lop: coBai.has(iso) ? "ln-co-bai" : "", chu: [dipMap[iso], coBai.has(iso) ? "đã có bài" : ""].filter(Boolean).join(", ") }),
  });
  veKhungThu($("khungThu"), { chuTrong: CHU_THU_TRONG });
  const veToanBo = () => { veDanRieng(); veGio(); bangStyle.ve(); veKhoVaChu(); veLogo(); veCachVe(); veGiongVan(); veDanhSachNgay(); capNhatTongKet(); };
  boStyle = taoBoStyle($("boStyle"), {
    state, laySanPham: () => sanPhams,
    apDung: ({ chiLuuNhap }) => {
      if (!chiLuuNhap) {
        $("giongVan").value = state.giong_van;
        $("ghiNhoGuCu").textContent = "";
        veToanBo();
      }
      luuNhap();
    },
  });
  const veNhan = () => veChonNhan($("mauNhan"), state.nhan, (ma) => { state.nhan = ma; luuNhap(); });
  veNhan();
  veToanBo();

  const [lich, kho] = await Promise.all([
    api("GET", "/api/lich").catch(() => ({})), docKho(),
  ]);
  dipMap = lich.dip || {};
  khoAnh = kho.assets ? "co" : "loi";
  coBai = new Set((lich.muc || []).map((m) => m.ngay));
  logos = locLogo(kho.assets || []);
  sanPhams = locSanPham(kho.assets || []);
  if (!state.nhan) {
    // Chọn sẵn màu chưa dùng ở các đợt gần đây để lịch dễ phân biệt.
    const daDung = (lich.ke_hoach || []).slice(0, MAU_NHAN.length - 1).map((k) => k.mau);
    state.nhan = (MAU_NHAN.find(([m]) => !daDung.includes(m)) || MAU_NHAN[0])[0];
    veNhan();
  }
  const ganNhat = lich.ke_hoach?.[0]?.id;
  if (ganNhat && !nhap) {
    const cu = await api("GET", `/api/ke-hoach/${ganNhat}`).catch(() => null);
    if (cu?.ke_hoach?.gu && !daTuSua) dungLaiGu(cu.ke_hoach.gu, cu.ke_hoach.gio);
  }
  if (logos.length && !logos.some((l) => l.id === state.logo_id)) {
    state.logo_id = logoMacDinh(logos).id;
  }
  if (kho.assets) {
    const con = (ids) => ids.filter((i) => sanPhams.some((a) => a.id === i));
    state.ghim_ids = con(state.ghim_ids);
    state.san_pham_ids = con(state.san_pham_ids);
    for (const m of Object.values(state.tungNgay)) if (m.ghim?.length) { m.ghim = con(m.ghim); if (!m.ghim.length) m.ghim = null; }
  }
  if (kho.assets) await boStyle.khoiDong({ coNhap: Boolean(nhap) || daTuSua, dangSua: daTuSua });
  veLich();
  if (daTuSua) {
    // Người dùng đang gõ dở: chỉ vẽ phần cần dữ liệu kho, không động vào ô đang nhập.
    veLogo();
    veSanPham();
    if (!document.activeElement?.closest?.("#danhSachNgay")) veDanhSachNgay();
    capNhatTongKet();
  } else veToanBo();
}

khoiDong();
