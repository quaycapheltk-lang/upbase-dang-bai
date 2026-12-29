import { api, capNhatStatusBar, el, ganNutFb, hienCheDo, icon, taiTrangThaiFb, thongBao } from "./chung.js";

const $ = (id) => document.getElementById(id);
const KHOA_NHAP = "upbase.ke-hoach.nhap.v1";

const MAU_BANG = [
  { ten: "đỏ đô", bien: "--gu-do" },
  { ten: "vàng ánh kim", bien: "--gu-vang" },
  { ten: "kem ấm", bien: "--gu-kem" },
  { ten: "xanh lá trầm", bien: "--gu-la" },
  { ten: "xanh ngọc", bien: "--gu-ngoc" },
  { ten: "xanh trời", bien: "--gu-troi" },
  { ten: "xanh navy", bien: "--gu-xanh" },
  { ten: "hồng phấn", bien: "--gu-hong" },
  { ten: "cam đất", bien: "--gu-cam" },
  { ten: "tím mận", bien: "--gu-tim" },
  { ten: "nâu gỗ", bien: "--gu-nau" },
  { ten: "trắng", bien: "--gu-trang", sang: true },
  { ten: "xám nhạt", bien: "--gu-xam", sang: true },
  { ten: "đen", bien: "--gu-den" },
];
const mauTuTen = (ten) => MAU_BANG.find((m) => m.ten.toLowerCase() === String(ten).toLowerCase());

const PHOI_SAN = {
  tet: ["đỏ đô", "vàng ánh kim", "kem ấm"],
  tuoi: ["xanh trời", "xanh lá trầm", "kem ấm"],
  sang: ["xanh navy", "vàng ánh kim", "nâu gỗ"],
  toigian: ["trắng", "đen", "xám nhạt"],
};

const PHONG_CACH = [
  { ten: "Ấm áp gia đình", moTa: "Gần gũi, sum vầy, sáng ấm" },
  { ten: "Sang trọng tinh gọn", moTa: "Sang mà ít chi tiết thừa" },
  { ten: "Tươi mới tự nhiên", moTa: "Sáng sủa, trẻ trung, thật" },
  { ten: "Tết truyền thống", moTa: "Đỏ vàng, mai đào, quà Tết" },
  { ten: "Hiện đại tối giản", moTa: "Nền trơn, gọn gàng, rõ sản phẩm" },
  { ten: "Đời thường chân thật", moTa: "Như ảnh chụp ở nhà" },
  { ten: "Tự mô tả", moTa: "Bạn tự nói gu của mình" },
];
const KHUNG_CANH = ["Bàn trà ngày Tết", "Bếp sáng", "Phòng khách", "Ngoài trời", "Nền studio trơn", "Để AI chọn"];

const BO_CUC = [
  { ten: "Sản phẩm giữa", lop: "sd-giua", xem: "bo-cuc-giua", cau: "Sản phẩm đặt chính giữa khung ảnh, cân đối hai bên, chữ đặt phía trên gọn gàng." },
  { ten: "Lệch trái chữ phải", lop: "sd-trai", xem: "bo-cuc-trai", cau: "Sản phẩm đặt lệch bên trái khung ảnh, khoảng trống bên phải để đặt dòng chữ chính." },
  { ten: "Lệch phải chữ trái", lop: "sd-phai", xem: "bo-cuc-phai", cau: "Sản phẩm đặt lệch bên phải khung ảnh, khoảng trống bên trái để đặt dòng chữ chính." },
  { ten: "Cận cảnh", lop: "sd-can", xem: "bo-cuc-can", cau: "Cận cảnh sản phẩm chiếm phần lớn khung hình, chữ nhỏ đặt gọn phía dưới." },
  { ten: "Nhìn từ trên", lop: "sd-tren", xem: "bo-cuc-tren", cau: "Góc chụp nhìn thẳng từ trên xuống (flat lay), sản phẩm bày ở giữa, chữ đặt phía trên." },
];

const KIEU_CHU = [
  { ten: "Không chân đậm", lop: "font-dam", moTa: "Rõ, dễ đọc từ xa" },
  { ten: "Có chân thanh lịch", lop: "font-chan", moTa: "Nét cổ điển, sang trọng" },
  { ten: "Viết tay mềm", lop: "font-tay", moTa: "Mềm mại, thân mật" },
];

const TEN_GOC = {
  "tren-trai": "Góc trên bên trái", "tren-phai": "Góc trên bên phải",
  "duoi-trai": "Góc dưới bên trái", "duoi-phai": "Góc dưới bên phải",
};
const CO_LOGO_SO = { nho: 0.14, vua: 0.2, lon: 0.26 };
const CO_SO_TEN = { 0.14: "nho", 0.2: "vua", 0.26: "lon" };

const params = new URLSearchParams(location.search);
const cheDoDau = params.get("che_do") === "tinh_chinh" ? "tinh_chinh" : "chien_luoc";
const ngayTuUrl = [...new Set((params.get("ngay") || "").split(",").map((s) => s.trim()).filter((s) => /^\d{4}-\d{2}-\d{2}$/.test(s)))].sort();

const state = {
  che_do: cheDoDau,
  ngay: ngayTuUrl,
  ten: "",
  tenDaSua: false,
  chien_luoc: "",
  gio: "09:00",
  theoChienLuoc: false,
  mau: ["đỏ đô", "vàng ánh kim"],
  phong_cach: "Ấm áp gia đình",
  phongCachTuMoTa: "",
  khung_canh: "Bàn trà ngày Tết",
  bo_cuc: BO_CUC[0].cau,
  co_chu: true,
  kieu_chu: "Không chân đậm",
  ti_le: "1:1",
  dongLogo: true,
  logo_id: 0,
  vi_tri_logo: "tren-trai",
  co_logo: "vua",
  san_pham_ids: [],
  tranh: "",
  ghi_chu_anh: "",
  giong_van: "",
  chiTietMo: state_cheDoLaTinhChinh(cheDoDau),
  moTungNgay: cheDoDau === "tinh_chinh",
  tungNgay: {}, // ngay -> {gio, dan_do, dac_biet}
  logoDaiDien: null,
};

function state_cheDoLaTinhChinh(cd) { return cd === "tinh_chinh"; }

function tieuDeKhoang() {
  if (!state.ngay.length) return "0 bài";
  const n = state.ngay.length;
  const dau = `${Number(state.ngay[0].slice(8))}/${Number(state.ngay[0].slice(5, 7))}`;
  const cuoi = `${Number(state.ngay.at(-1).slice(8))}/${Number(state.ngay.at(-1).slice(5, 7))}`;
  return n === 1 ? `1 bài, ${dau}` : `${n} bài, ${dau} đến ${cuoi}`;
}
function tenTuDong() {
  if (!state.ngay.length) return "";
  const dau = `${Number(state.ngay[0].slice(8))}/${Number(state.ngay[0].slice(5, 7))}`;
  const cuoi = `${Number(state.ngay.at(-1).slice(8))}/${Number(state.ngay.at(-1).slice(5, 7))}`;
  return `Kế hoạch ${dau} đến ${cuoi}`;
}

function mocDuocChonDuLieu() {
  const ten = $("tenDot").value;
  return ten !== tenTuDong();
}

// Lưu nháp localStorage
let henLuu = null;
function luuNhap() {
  clearTimeout(henLuu);
  henLuu = setTimeout(() => {
    try {
      const data = {
        che_do: state.che_do, ngay: state.ngay, ten: $("tenDot").value, tenDaSua: mocDuocChonDuLieu(),
        chien_luoc: $("chienLuoc").value, gio: state.gio, theoChienLuoc: state.theoChienLuoc,
        cach_ve: state.cach_ve,
        mau: state.mau, phong_cach: state.phong_cach, phongCachTuMoTa: state.phongCachTuMoTa,
        khung_canh: state.khung_canh, bo_cuc: state.bo_cuc, co_chu: state.co_chu, kieu_chu: state.kieu_chu,
        ti_le: state.ti_le, dongLogo: state.dongLogo, logo_id: state.logo_id, vi_tri_logo: state.vi_tri_logo,
        co_logo: state.co_logo, san_pham_ids: state.san_pham_ids, tranh: $("tranh").value,
        ghi_chu_anh: $("ghiChuAnh").value, giong_van: $("giongVan").value, moTungNgay: state.moTungNgay,
        tungNgay: state.tungNgay,
      };
      localStorage.setItem(KHOA_NHAP, JSON.stringify(data));
    } catch { /* bỏ qua khi bộ nhớ đầy */ }
  }, 250);
}

function docNhap() {
  try { return JSON.parse(localStorage.getItem(KHOA_NHAP) || "null"); } catch { return null; }
}

function mocGopGuVaoState(gu = {}) {
  if (Array.isArray(gu.mau) && gu.mau.length) state.mau = gu.mau.filter((m) => typeof m === "string").slice(0, 6);
  if (typeof gu.phong_cach === "string" && gu.phong_cach) {
    if (PHONG_CACH.slice(0, 6).some((p) => p.ten === gu.phong_cach)) {
      state.phong_cach = gu.phong_cach;
    } else {
      state.phong_cach = "Tự mô tả";
      state.phongCachTuMoTa = gu.phong_cach;
    }
  }
  if (typeof gu.khung_canh === "string" && gu.khung_canh) state.khung_canh = gu.khung_canh;
  if (typeof gu.bo_cuc === "string" && gu.bo_cuc) state.bo_cuc = gu.bo_cuc;
  if (typeof gu.co_chu === "boolean") state.co_chu = gu.co_chu;
  if (typeof gu.kieu_chu === "string" && gu.kieu_chu) state.kieu_chu = gu.kieu_chu;
  if (gu.ti_le === "4:5" || gu.ti_le === "1:1") state.ti_le = gu.ti_le;
  if (typeof gu.vi_tri_logo === "string" && TEN_GOC[gu.vi_tri_logo]) state.vi_tri_logo = gu.vi_tri_logo;
  if (gu.co_logo !== undefined) state.co_logo = CO_SO_TEN[gu.co_logo] || (CO_SO_TEN[Number(gu.co_logo)] ? CO_SO_TEN[Number(gu.co_logo)] : "vua");
  if (Array.isArray(gu.san_pham_ids)) state.san_pham_ids = gu.san_pham_ids.filter((n) => Number.isInteger(n));
  state.tranh = typeof gu.tranh === "string" ? gu.tranh : state.tranh;
  state.ghi_chu_anh = typeof gu.ghi_chu_anh === "string" ? gu.ghi_chu_anh : state.ghi_chu_anh;
  state.giong_van = typeof gu.giong_van === "string" ? gu.giong_van : state.giong_van;
  state.cach_ve = gu.cach_ve === "kho" ? "kho" : (state.cach_ve || "codex");
  if (gu.logo_id) state.logo_id = gu.logo_id;
  state.logoDaiDien = state.co_logo;
}

let dipMap = {};
let assets = [];
let logos = [];
let sanPhams = [];
let fileCuoi = null;
let chuCuTruocKhiThem = "";
let dangGui = false;

const anhUrl = (ref) => `/uploads/${encodeURIComponent(ref)}`;
const laLogoAsset = (a) => String(a.product_tag || "").toLowerCase().split(", ").includes("logo");
const laVideoAsset = (a) => /\.(mp4|mov)$/i.test(a.local_path || "");

function dinhDangNgayNgan(iso) { return `${Number(iso.slice(8))}/${Number(iso.slice(5, 7))}`; }
function thuCuaNgay(iso) {
  const [y, m, d] = iso.split("-").map(Number);
  return ["Chủ nhật", "Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7"][new Date(y, m - 1, d).getDay()];
}
function mocKhoaNgay(ngay) {
  if (!state.tungNgay[ngay]) state.tungNgay[ngay] = { gio: "", dan_do: "", dac_biet: false };
  return state.tungNgay[ngay];
}

state.cach_ve = "codex";

// --- Các hàm vẽ ---
function veDaiNgay() {
  const host = $("daiNgay");
  if (!state.ngay.length) {
    host.replaceChildren(el("span", { className: "note" }, "Đã bỏ hết ngày. Bấm Đổi ngày để chọn lại."));
    return;
  }
  host.replaceChildren(...state.ngay.map((iso) => el("button", {
    type: "button", className: "chip-ngay",
    "aria-label": `Bỏ ngày ${dinhDangNgayNgan(iso)} khỏi kế hoạch`,
    title: `Bỏ ngày ${dinhDangNgayNgan(iso)}`,
    onclick: () => {
      state.ngay = state.ngay.filter((n) => n !== iso);
      veDaiNgay();
      veDanhSachNgay();
      capNhatTongKet();
      luuNhap();
    },
  }, dinhDangNgayNgan(iso), icon("dong"))));
}

function veCheDo() {
  document.querySelector(`input[name="cheDo"][value="${state.che_do}"]`).checked = true;
  veCheDoPhu();
}
function veCheDoPhu() {
  const tinhChinh = state.che_do === "tinh_chinh";
  $("khoiTungNgay").hidden = !(tinhChinh || state.moTungNgay);
  $("nutDangRieng").hidden = tinhChinh;
  $("nutDangRieng").setAttribute("aria-expanded", String(state.moTungNgay));
  $("chiTietHon").open = tinhChinh || state.chiTietMo;
  $("nutTao").textContent = tinhChinh ? `Lên ý cho ${state.ngay.length} ngày` : `Lên ${state.ngay.length} bài`;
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

function veMau() {
  const host = $("guMau");
  const cacO = MAU_BANG.map((m) => {
    const idx = state.mau.indexOf(m.ten);
    const chon = idx !== -1;
    const mauNen = `var(${m.bien})`;
    return el("button", {
      type: "button", className: "o-mau", "aria-pressed": String(chon),
      "aria-label": `Màu ${m.ten}${chon ? `, đang ở vị trí ${idx + 1}` : ""}`,
      onclick: () => chonMau(m.ten),
    },
      el("span", { className: `sac-mau${m.sang ? " sac-sang" : ""}`, style: `background:${mauNen}` },
        chon ? String(idx + 1) : ""),
      el("span", { className: "ten-mau" }, m.ten));
  });
  // Màu khác (không nằm trong bảng)
  const mauThem = state.mau.filter((t) => !mauTuTen(t)).map((ten, i) => {
    const idx = state.mau.indexOf(ten);
    return el("button", {
      type: "button", className: "o-mau", "aria-pressed": "true",
      "aria-label": `Màu ${ten}, bấm để bỏ`,
      onclick: () => chonMau(ten),
    },
      el("span", { className: "sac-mau sac-sang", style: `background:${/^#[0-9a-f]{6}$/i.test(ten) ? ten : "var(--phu)"}` }, String(idx + 1)),
      el("span", { className: "ten-mau" }, ten));
  });
  host.replaceChildren(...cacO, ...mauThem);
  $("demMau").textContent = state.mau.length
    ? `Đã chọn ${state.mau.length}/3 màu (bấm lại để bỏ)` : "Chọn tối đa 3 màu, theo thứ tự quan trọng";
}

function chonMau(ten) {
  const i = state.mau.indexOf(ten);
  if (i >= 0) state.mau.splice(i, 1);
  else if (state.mau.length >= 3) {
    thongBao("Chỉ chọn tối đa 3 màu. Bấm một màu đang chọn để bỏ bớt.");
    return;
  } else state.mau.push(ten);
  veMau();
  capNhatXemTruoc();
  luuNhap();
}

function vePhongCach() {
  $("phongCachList").replaceChildren(...PHONG_CACH.map((p) => {
    const chon = state.phong_cach === p.ten;
    return el("button", {
      type: "button", className: "o-phong-cach", "aria-pressed": String(chon),
      onclick: () => {
        state.phong_cach = p.ten;
        vePhongCach();
        capNhatXemTruoc();
        luuNhap();
      },
    }, el("b", {}, p.ten), el("small", {}, p.moTa));
  }));
  const laTu = state.phong_cach === "Tự mô tả";
  $("oPhongCachTuMoTa").hidden = !laTu;
  if ($("phongCachChu").value !== state.phongCachTuMoTa) $("phongCachChu").value = state.phongCachTuMoTa;
}

function veChipDon(id, cacGiaTri, giaTriHien, chonFn) {
  $(id).replaceChildren(...cacGiaTri.map((v) => {
    const ten = typeof v === "string" ? v : v.ten;
    const val = typeof v === "string" ? v : (v.gia || v.ten);
    const active = giaTriHien === val;
    return el("button", {
      type: "button", className: "chip", "aria-pressed": String(active), onclick: () => chonFn(val),
    }, ten);
  }));
}

function veBoCuc() {
  $("boCucList").replaceChildren(...BO_CUC.map((b) => el("button", {
    type: "button", className: "o-bo-cuc", "aria-pressed": String(state.bo_cuc === b.cau),
    onclick: () => { state.bo_cuc = b.cau; veBoCuc(); capNhatXemTruoc(); luuNhap(); },
  }, el("span", { className: `so-do ${b.lop}`, "aria-hidden": "true" }, el("i"), el("b")), b.ten)));
}

function veKieuChu() {
  $("coChu").checked = state.co_chu;
  $("kieuChuNhom").hidden = !state.co_chu;
  $("kieuChuNhom").replaceChildren(...KIEU_CHU.map((k, i) => el("button", {
    type: "button", className: "o-kieu-chu", "aria-pressed": String(state.kieu_chu === k.ten),
    onclick: () => { state.kieu_chu = k.ten; veKieuChu(); capNhatXemTruoc(); luuNhap(); },
  }, el("span", { className: `mau-chu ${k.lop}` }, "Quà Tết"), el("small", {}, k.ten))));
  for (const b of document.querySelectorAll("[data-ti-le]")) b.setAttribute("aria-pressed", String(b.dataset.tiLe === state.ti_le));
}

function veLogo() {
  $("dongLogo").checked = state.dongLogo;
  $("logoNhom").hidden = !state.dongLogo;
  if (!logos.length) {
    $("khungLogo").replaceChildren(el("p", { className: "note" },
      "Chưa có logo PNG trong kho. ", el("a", { href: "/kho-anh" }, "Tải logo lên ở Kho ảnh"), "."));
    $("logoChinhKhoi").hidden = true;
  } else {
    $("logoChinhKhoi").hidden = false;
    $("khungLogo").replaceChildren(...logos.map((l) => el("button", {
      type: "button", className: "o-logo", "aria-pressed": String(state.logo_id === l.id),
      title: l.name, onclick: () => { state.logo_id = l.id; veLogo(); capNhatXemTruoc(); luuNhap(); },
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

function veSanPham() {
  $("sanPhamLuoi").replaceChildren(...sanPhams.map((a) => {
    const idx = state.san_pham_ids.indexOf(a.id);
    return el("button", {
      type: "button", className: "o-san-pham", "aria-pressed": String(idx >= 0),
      "aria-label": `${idx >= 0 ? `Bỏ chọn ${a.name}` : `Chọn ${a.name} làm ảnh gốc`}`,
      title: a.name,
      onclick: () => {
        if (idx >= 0) state.san_pham_ids = state.san_pham_ids.filter((id) => id !== a.id);
        else state.san_pham_ids.push(a.id);
        veSanPham();
        capNhatXemTruoc();
        luuNhap();
      },
    },
      el("img", { src: anhUrl(a.local_path), alt: "", loading: "lazy" }),
      el("span", { className: "so-chon-sp" }, String(idx + 1)));
  }));
  $("nutBoChonSanPham").hidden = !state.san_pham_ids.length;
  if (state.cach_ve === "kho") {
    $("ghiChuSanPham").textContent = "Chọn ảnh cụ thể trong kho để dùng cho đợt này (không bắt buộc).";
  } else {
    $("ghiChuSanPham").textContent = "Để trống thì AI tự chọn ảnh hợp nhất cho từng ngày. Bấm vào ảnh để giới hạn sản phẩm dùng.";
  }
}

function veCachVe() {
  document.querySelector(`input[name="cachVe"][value="${state.cach_ve}"]`).checked = true;
  $("khoiAiGu").hidden = state.cach_ve === "kho";
  $("truongTranh").hidden = state.cach_ve === "kho";
  $("truongGhiChuAnh").hidden = state.cach_ve === "kho";
  veSanPham();
}

function veDanhSachNgay() {
  const host = $("danhSachNgay");
  host.replaceChildren(...state.ngay.map((iso) => {
    const m = mocKhoaNgay(iso);
    const dip = dipMap[iso] || "";
    const inputDanDo = el("textarea", {
      rows: 1, className: "o-dan-do", id: `dan-do-${iso}`, value: m.dan_do,
      placeholder: "Ngày này nói gì? Để trống thì theo chiến lược",
      "aria-label": `Dặn riêng ngày ${dinhDangNgayNgan(iso)}`,
      oninput: (e) => { m.dan_do = e.target.value; luuNhap(); },
      onkeydown: (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
          e.preventDefault();
          const idx = state.ngay.indexOf(iso);
          const tiep = state.ngay[idx + 1];
          if (tiep) $(`dan-do-${tiep}`)?.focus();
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
          const o = $(`dan-do-${ngayDich}`);
          if (o) o.value = noiDung;
        });
        const cuoi = Math.min(start + dong.length - 1, state.ngay.length - 1);
        $(`dan-do-${state.ngay[cuoi]}`)?.focus();
        luuNhap();
      },
    });
    const inputGio = el("input", {
      type: "time", value: m.gio, "aria-label": `Giờ riêng ngày ${dinhDangNgayNgan(iso)}`,
      title: "Để trống thì theo giờ chung",
      oninput: (e) => { m.gio = e.target.value; capNhatTongKet(); luuNhap(); },
    });
    const nutSao = el("button", {
      type: "button", className: "nut-sao", "aria-pressed": String(m.dac_biet),
      "aria-label": `Ngày đặc biệt ${dinhDangNgayNgan(iso)}`, title: "Ngày đặc biệt",
      onclick: () => {
        m.dac_biet = !m.dac_biet;
        nutSao.setAttribute("aria-pressed", String(m.dac_biet));
        luuNhap();
      },
    }, icon("sao"));
    return el("div", { className: `hang-ngay${dip ? " co-dip" : ""}` },
      el("div", { className: "thong-tin-ngay" },
        el("b", {}, `${thuCuaNgay(iso)}, ${dinhDangNgayNgan(iso)}`),
        dip ? el("small", { title: dip }, dip) : null),
      nutSao, inputGio, inputDanDo);
  }));
}

function phanTramPhongChu() {
  return { "Không chân đậm": 1, "Có chân thanh lịch": 2, "Viết tay mềm": 3 }[state.kieu_chu] || 1;
}

let henDoiXem = null;
function capNhatXemTruoc() {
  const k = $("khungXem");
  const bc = BO_CUC.find((b) => b.cau === state.bo_cuc) || BO_CUC[0];
  k.className = `khung-xem ${bc.xem} ${state.ti_le === "4:5" ? "ti-le-doc" : ""} ${state.co_chu ? "co-chu-bat" : ""} vt-${state.vi_tri_logo} co-${state.co_logo} ${state.cach_ve === "kho" ? "khung-kho" : ""}`;
  k.classList.remove(`kc-1`, `kc-2`, `kc-3`);
  k.classList.add(`kc-${phanTramPhongChu()}`);

  // Màu nền: màu 1 làm chủ, màu 2 làm mảng dưới, màu 3 làm điểm nhấn
  const cssVarCuaMau = (ten, macDinh) => {
    const m = mauTuTen(ten);
    if (m) return `var(${m.bien})`;
    if (/^#[0-9a-f]{6}$/i.test(ten || "")) return ten;
    return macDinh;
  };
  $("nenMau1").style.background = cssVarCuaMau(state.mau[0], "var(--gu-kem)");
  $("nenMau2").style.background = cssVarCuaMau(state.mau[1], "var(--gu-cam)");
  $("nenMau3").style.background = cssVarCuaMau(state.mau[2], "transparent");
  // Chữ mẫu tự đổi sáng tối theo màu nền chính
  const nen = (getComputedStyle($("nenMau1")).backgroundColor.match(/[\d.]+/g) || [255, 255, 255]).map(Number);
  k.classList.toggle("nen-toi", 0.299 * nen[0] + 0.587 * nen[1] + 0.114 * nen[2] < 150);
  k.classList.toggle("logo-tren", state.dongLogo && Boolean(state.logo_id) && state.vi_tri_logo.startsWith("tren"));

  // Ảnh sản phẩm
  const spChon = sanPhams.find((a) => a.id === state.san_pham_ids[0]) || sanPhams[0];
  const imgSp = $("anhXemSanPham");
  if (spChon) {
    if (imgSp.dataset.ref !== spChon.local_path) {
      imgSp.src = anhUrl(spChon.local_path);
      imgSp.dataset.ref = spChon.local_path;
    }
    imgSp.hidden = false;
  } else {
    imgSp.removeAttribute("src");
    imgSp.hidden = true;
  }

  // Logo
  const logo = state.dongLogo && state.logo_id ? logos.find((l) => l.id === state.logo_id) : null;
  const imgLogo = $("logoXem");
  if (logo) {
    if (imgLogo.dataset.ref !== logo.local_path) {
      imgLogo.src = anhUrl(logo.local_path);
      imgLogo.dataset.ref = logo.local_path;
    }
    imgLogo.hidden = false;
  } else imgLogo.hidden = true;

  // Chuyển nhịp 110ms
  clearTimeout(henDoiXem);
  k.classList.add("doi-nhip");
  henDoiXem = setTimeout(() => k.classList.remove("doi-nhip"), 110);

  capNhatTongKet();
}

function capNhatTongKet() {
  const n = state.ngay.length;
  $("tieuDeSoBai").textContent = tieuDeKhoang();
  $("nutTao").textContent = state.che_do === "tinh_chinh" ? `Lên ý cho ${n} ngày` : `Lên ${n} bài`;
  $("tomTatBai").textContent = state.ngay.length
    ? `${n} bài, ${dinhDangNgayNgan(state.ngay[0])} đến ${dinhDangNgayNgan(state.ngay.at(-1))}` : "Chưa có ngày";

  let gioChu = state.theoChienLuoc ? "Theo chiến lược (mặc định 09:00)" : (state.gio || "Theo chiến lược");
  const gioRieng = state.ngay.filter((iso) => state.tungNgay[iso]?.gio).length;
  if (gioRieng && !state.theoChienLuoc) gioChu += ` (${gioRieng} ngày có giờ riêng)`;
  $("tomTatGio").textContent = gioChu;

  $("tomTatDuyet").textContent = state.che_do === "tinh_chinh"
    ? "Chốt ý và duyệt từng ngày" : "Duyệt một lần cho cả loạt";

  $("ghiChuXemTruoc").textContent = state.cach_ve === "kho"
    ? "Phác bố cục minh hoạ, bài đăng dùng ảnh trong kho"
    : "Phác bố cục, ảnh thật do AI vẽ";
  if (state.cach_ve === "kho") {
    $("tomTatVe").textContent = "Dùng ảnh có sẵn nên không mất thời gian vẽ.";
  } else {
    const phut = Math.ceil((n * 1.5) / 2 / 5) * 5;
    $("tomTatVe").textContent = n ? `Vẽ ${n} ảnh mất khoảng ${phut} phút, chạy nền` : "";
  }
  capNhatStatusBar(`${n} ngày đã chọn · ${state.che_do === "tinh_chinh" ? "Tinh chỉnh từng ngày" : "Lên chiến lược"}`);
}

function capNhatDemChu() {
  const val = $("chienLuoc").value;
  $("demChu").textContent = `${val.length.toLocaleString("vi-VN")} / 40.000 ký tự`;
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

// --- Gửi ---
function hienLoiGui(msg, oFocus) {
  const p = $("loiGui");
  p.textContent = msg;
  p.hidden = false;
  if (oFocus) oFocus.focus();
}

async function guiKeHoach(e) {
  e.preventDefault();
  if (dangGui) return;
  const p = $("loiGui");
  p.hidden = true;

  if (!state.ngay.length) return hienLoiGui("Bạn chưa chọn ngày nào.", $("nutDoiNgay"));
  const chienLuoc = $("chienLuoc").value.trim();
  if (chienLuoc.length < 20) {
    return hienLoiGui("Chiến lược còn quá ngắn. Hãy viết ít nhất vài câu về sản phẩm và mục tiêu của đợt này.", $("chienLuoc"));
  }
  const gioChung = state.theoChienLuoc ? "" : $("gioChung").value;
  const ten = $("tenDot").value.trim() || tenTuDong();
  const gu = {
    mau: state.mau,
    phong_cach: state.phong_cach === "Tự mô tả" ? $("phongCachChu").value.trim() : state.phong_cach,
    bo_cuc: state.bo_cuc,
    khung_canh: state.khung_canh === "Để AI chọn" ? "" : state.khung_canh,
    kieu_chu: state.kieu_chu,
    co_chu: state.co_chu,
    cach_ve: state.cach_ve,
    ti_le: state.ti_le,
    co_logo: state.co_logo,
    vi_tri_logo: state.vi_tri_logo,
    logo_id: state.dongLogo && state.logo_id ? state.logo_id : 0,
    san_pham_ids: state.san_pham_ids,
    tranh: $("tranh").value.trim(),
    ghi_chu_anh: $("ghiChuAnh").value.trim(),
    giong_van: $("giongVan").value.trim(),
  };
  const body = {
    che_do: state.che_do,
    ten,
    chien_luoc: chienLuoc,
    gio: gioChung,
    cac_ngay: state.ngay.map((iso) => ({
      ngay: iso,
      gio: state.tungNgay[iso]?.gio || "",
      dan_do: state.tungNgay[iso]?.dan_do || "",
      dac_biet: Boolean(state.tungNgay[iso]?.dac_biet),
    })),
    gu,
  };

  dangGui = true;
  const nut = $("nutTao");
  nut.disabled = true;
  nut.textContent = "Đang tạo kế hoạch...";
  try {
    const data = await api("POST", "/api/ke-hoach", body);
    try { localStorage.removeItem(KHOA_NHAP); } catch { /* bỏ qua */ }
    location.href = `/?ke_hoach=${data.id}`;
  } catch (err) {
    dangGui = false;
    nut.disabled = false;
    nut.textContent = state.che_do === "tinh_chinh" ? `Lên ý cho ${state.ngay.length} ngày` : `Lên ${state.ngay.length} bài`;
    let oFocus = $("chienLuoc");
    if (/Giờ|giờ/i.test(err.message)) oFocus = state.theoChienLuoc ? $("theoChienLuoc") : $("gioChung");
    else if (/Ngày|ngày/i.test(err.message)) oFocus = $("nutDoiNgay");
    hienLoiGui(err.message, oFocus);
  }
}

// --- Gắn sự kiện và khởi động ---
function ganSuKien() {
  for (const r of document.querySelectorAll('input[name="cheDo"]')) {
    r.addEventListener("change", () => {
      state.che_do = r.value;
      veCheDoPhu();
      capNhatTongKet();
      luuNhap();
    });
  }
  $("tenDot").addEventListener("input", () => luuNhap());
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

  $("gioChung").addEventListener("input", (e) => {
    state.gio = e.target.value;
    state.theoChienLuoc = false;
    veGio();
    capNhatTongKet();
    luuNhap();
  });
  for (const b of $("goiYGio").querySelectorAll("button")) {
    b.addEventListener("click", () => {
      state.gio = b.dataset.gio;
      state.theoChienLuoc = false;
      veGio();
      capNhatTongKet();
      luuNhap();
    });
  }
  $("theoChienLuoc").addEventListener("click", () => {
    state.theoChienLuoc = !state.theoChienLuoc;
    veGio();
    capNhatTongKet();
    luuNhap();
  });

  for (const r of document.querySelectorAll('input[name="cachVe"]')) {
    r.addEventListener("change", () => { state.cach_ve = r.value; veCachVe(); capNhatXemTruoc(); luuNhap(); });
  }
  for (const b of $("phoiSan").querySelectorAll("[data-phoi]")) {
    b.addEventListener("click", () => { state.mau = [...PHOI_SAN[b.dataset.phoi]]; veMau(); capNhatXemTruoc(); luuNhap(); });
  }
  const themMauKhac = () => {
    const chu = $("mauKhacChu").value.trim();
    if (!chu) return $("mauKhacChu").focus();
    chonMau(chu);
    $("mauKhacChu").value = "";
  };
  $("nutThemMau").addEventListener("click", themMauKhac);
  $("mauKhacChu").addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); themMauKhac(); } });
  $("mauKhacPicker").addEventListener("input", (e) => {
    $("mauKhacChu").value = e.target.value;
    if (state.mau.includes(e.target.value)) chonMau(e.target.value);
  });
  $("mauKhacPicker").addEventListener("change", (e) => {
    const ma = e.target.value;
    $("mauKhacChu").value = "";
    chonMau(ma);
  });

  $("phongCachChu").addEventListener("input", (e) => { state.phongCachTuMoTa = e.target.value; luuNhap(); });
  $("coChu").addEventListener("change", (e) => { state.co_chu = e.target.checked; veKieuChu(); capNhatXemTruoc(); luuNhap(); });
  for (const b of document.querySelectorAll("[data-ti-le]")) {
    b.addEventListener("click", () => { state.ti_le = b.dataset.tiLe; veKieuChu(); capNhatXemTruoc(); luuNhap(); });
  }
  $("dongLogo").addEventListener("change", (e) => { state.dongLogo = e.target.checked; veLogo(); capNhatXemTruoc(); luuNhap(); });
  for (const b of document.querySelectorAll("[data-goc]")) {
    b.addEventListener("click", () => { state.vi_tri_logo = b.dataset.goc; veLogo(); capNhatXemTruoc(); luuNhap(); });
  }
  for (const b of document.querySelectorAll("[data-co-logo]")) {
    b.addEventListener("click", () => { state.co_logo = b.dataset.coLogo; veLogo(); capNhatXemTruoc(); luuNhap(); });
  }
  $("nutBoChonSanPham").addEventListener("click", () => { state.san_pham_ids = []; veSanPham(); capNhatXemTruoc(); luuNhap(); });
  $("chiTietHon").addEventListener("toggle", () => { if (state.che_do !== "tinh_chinh") state.chiTietMo = $("chiTietHon").open; });
  for (const id of ["tranh", "ghiChuAnh", "giongVan"]) $(id).addEventListener("input", () => luuNhap());

  $("nutDangRieng").addEventListener("click", () => {
    state.moTungNgay = !state.moTungNgay;
    veCheDoPhu();
    luuNhap();
  });
  $("formKeHoach").addEventListener("submit", guiKeHoach);
}

function veKhungCanh() {
  veChipDon("khungCanhList", KHUNG_CANH, state.khung_canh, (v) => { state.khung_canh = v; veKhungCanh(); luuNhap(); });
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
    onclick: () => { $("giongVan").value = $("giongVan").value === g ? "" : g; veGiongVan(); luuNhap(); },
  }, g)));
}

function dienFormTuState() {
  if (!$("tenDot").value || !state.tenDaSua) $("tenDot").value = tenTuDong();
  $("chienLuoc").value = state.chien_luoc || "";
  $("tranh").value = state.tranh || "";
  $("ghiChuAnh").value = state.ghi_chu_anh || "";
  $("giongVan").value = state.giong_van || "";
  capNhatDemChu();
}

async function khoiDong() {
  const chamFb = () => taiTrangThaiFb().catch(() => {});
  ganNutFb(chamFb);
  chamFb();
  hienCheDo().catch(() => {});
  sbCanhBaoBanPhim();

  if (!ngayTuUrl.length) {
    $("trongNgay").hidden = false;
    $("sbTomTat").textContent = "Chưa chọn ngày nào";
    return;
  }
  $("formKeHoach").hidden = false;
  ganSuKien();

  // Theo dõi các tương tác sớm để dữ liệu tải nền không ghi đè chữ hay lựa chọn người dùng vừa nhập.
  let daTuSua = false;
  const oDaGo = new Set();
  for (const id of ["tenDot", "chienLuoc", "tranh", "ghiChuAnh", "giongVan", "phongCachChu"]) {
    $(id).addEventListener("input", () => { daTuSua = true; oDaGo.add(id); });
  }
  $("formKeHoach").addEventListener("change", () => { daTuSua = true; });
  $("formKeHoach").addEventListener("click", (e) => { if (e.target.closest("button")) daTuSua = true; });

  // Khôi phục nháp cục bộ và vẽ form ngay, không để người dùng gõ vào form rỗng rồi bị ghi đè.
  const nhap = docNhap();
  if (nhap) {
    if (nhap.chien_luoc) state.chien_luoc = nhap.chien_luoc;
    if (nhap.gio) state.gio = nhap.gio;
    if (typeof nhap.theoChienLuoc === "boolean") state.theoChienLuoc = nhap.theoChienLuoc;
    if (nhap.cach_ve === "kho" || nhap.cach_ve === "codex") state.cach_ve = nhap.cach_ve;
    if (Array.isArray(nhap.mau)) state.mau = nhap.mau;
    if (nhap.phong_cach) state.phong_cach = nhap.phong_cach;
    if (nhap.phongCachTuMoTa !== undefined) state.phongCachTuMoTa = nhap.phongCachTuMoTa;
    if (nhap.khung_canh) state.khung_canh = nhap.khung_canh;
    if (nhap.bo_cuc) state.bo_cuc = nhap.bo_cuc;
    if (typeof nhap.co_chu === "boolean") state.co_chu = nhap.co_chu;
    if (nhap.kieu_chu) state.kieu_chu = nhap.kieu_chu;
    if (nhap.ti_le) state.ti_le = nhap.ti_le;
    if (typeof nhap.dongLogo === "boolean") state.dongLogo = nhap.dongLogo;
    if (nhap.logo_id !== undefined) state.logo_id = nhap.logo_id;
    if (nhap.vi_tri_logo) state.vi_tri_logo = nhap.vi_tri_logo;
    if (nhap.co_logo) state.co_logo = nhap.co_logo;
    if (Array.isArray(nhap.san_pham_ids)) state.san_pham_ids = nhap.san_pham_ids;
    state.tranh = nhap.tranh ?? state.tranh;
    state.ghi_chu_anh = nhap.ghi_chu_anh ?? state.ghi_chu_anh;
    state.giong_van = nhap.giong_van ?? state.giong_van;
    if (nhap.tungNgay) state.tungNgay = nhap.tungNgay;
    if (typeof nhap.moTungNgay === "boolean") state.moTungNgay = nhap.moTungNgay;
    state.tenDaSua = Boolean(nhap.tenDaSua);
  }
  state.che_do = cheDoDau;
  dienFormTuState();
  if (nhap?.ten && nhap.tenDaSua) $("tenDot").value = nhap.ten;

  const veToanBo = () => {
    veDaiNgay();
    veCheDo();
    veGio();
    veMau();
    vePhongCach();
    veKhungCanh();
    veBoCuc();
    veKieuChu();
    veLogo();
    veCachVe();
    veDanhSachNgay();
    veGiongVan();
    capNhatXemTruoc();
  };
  veToanBo();

  // Lấy gu của kế hoạch gần nhất song song với danh mục kho ảnh
  const taiDuLieu = (async () => {
    try {
      const [lich, kho] = await Promise.all([api("GET", "/api/lich"), api("GET", "/api/assets")]);
      dipMap = lich.dip || {};
      assets = kho.assets || [];
      logos = assets.filter((a) => a.local_path && laLogoAsset(a) && a.local_path.toLowerCase().endsWith(".png"));
      sanPhams = assets.filter((a) => a.local_path && !laLogoAsset(a) && !laVideoAsset(a));

      let guCu = null, gioCu = "";
      const idGanNhat = lich.ke_hoach?.[0]?.id;
      if (idGanNhat) {
        try {
          const ct = await api("GET", `/api/ke-hoach/${idGanNhat}`);
          guCu = ct.ke_hoach?.gu || null;
          gioCu = ct.ke_hoach?.gio || "";
        } catch { /* bỏ qua nếu chưa đọc được */ }
      }
      return { guCu, gioCu };
    } catch { return { guCu: null, gioCu: "" }; }
  })();

  const { guCu, gioCu } = await taiDuLieu;

  // Chỉ áp gu đợt trước khi chưa có nháp cục bộ và người dùng chưa chỉnh form.
  if (guCu && !nhap && !daTuSua) {
    mocGopGuVaoState(guCu);
    if (guCu.cach_ve) state.cach_ve = guCu.cach_ve;
    if ("logo_id" in guCu) state.dongLogo = Boolean(guCu.logo_id);
    if (state.cach_ve !== "kho") state.cach_ve = "codex";
    if (gioCu) state.gio = gioCu;
    $("ghiNhoGuCu").textContent = "Đang dùng lại gu của đợt trước";
    if (!oDaGo.has("tranh")) $("tranh").value = state.tranh || "";
    if (!oDaGo.has("ghiChuAnh")) $("ghiChuAnh").value = state.ghi_chu_anh || "";
    if (!oDaGo.has("giongVan")) $("giongVan").value = state.giong_van || "";
  }
  // Logo mặc định: kiểm tra sau khi đã áp nháp/gu cũ để tự chuyển nếu logo cũ bị xoá.
  if (logos.length) {
    const macDinhLogo = logos.find((l) => l.name.toLowerCase().includes("asset 5")) || logos[0];
    if (!state.logo_id || !logos.some((l) => l.id === state.logo_id)) state.logo_id = macDinhLogo.id;
  }

  if (guCu && !nhap && !daTuSua) {
    veGio();
    veMau();
    vePhongCach();
    veKhungCanh();
    veBoCuc();
    veKieuChu();
    veCachVe();
    veGiongVan();
  } else {
    veSanPham();
  }
  veLogo();
  // Không vẽ lại danh sách từng ngày nếu người dùng đang gõ trong đó.
  if (!document.activeElement?.closest?.("#danhSachNgay")) veDanhSachNgay();
  capNhatXemTruoc();
}

function sbCanhBaoBanPhim() {
  const sb = $("sbCanhBao");
  sb.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); sb.click(); } });
}

khoiDong();
