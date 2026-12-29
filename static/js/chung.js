// Hàm dùng chung cho các trang. Mọi dữ liệu hiện ra đều đi qua textContent nên không chèn được mã lạ.

export function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key in node) node[key] = value;
    else node.setAttribute(key, value);
  }
  node.append(...children.filter((c) => c !== null && c !== undefined && c !== ""));
  return node;
}

async function goi(path, options) {
  let res;
  try {
    res = await fetch(path, options);
  } catch {
    throw new Error("Không kết nối được ứng dụng. Kiểm tra cửa sổ lệnh còn chạy không.");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw Object.assign(new Error(data.error || "Có lỗi xảy ra."), { status: res.status });
  return data;
}

export const api = (method, path, body) => goi(path, body === undefined ? { method } : {
  method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
});

export function icon(ten) {
  const NS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("class", "icon");
  svg.setAttribute("aria-hidden", "true");
  const use = document.createElementNS(NS, "use");
  use.setAttribute("href", `/static/icon.svg#${ten}`);
  svg.append(use);
  return svg;
}

/** Icon xoay nhẹ: chỉ dùng khi việc đang chạy thật. */
export function iconChay() {
  const svg = icon("dang-chay");
  svg.classList.add("xoay");
  return svg;
}

// Đồng hồ "đã chạy bao lâu". Một nhịp chung cho cả trang, tự tìm các đồng hồ đang hiện.
const chuDongHo = (tu) => {
  const giay = Math.max(0, Math.floor((Date.now() - tu) / 1000));
  return `Đã chạy ${Math.floor(giay / 60)}:${String(giay % 60).padStart(2, "0")}`;
};
setInterval(() => { for (const o of document.querySelectorAll("[data-chay-tu]")) o.textContent = chuDongHo(Number(o.dataset.chayTu)); }, 1000);
export const dongHoChay = (tu) => (tu ? el("span", { className: "dong-ho-chay", "aria-hidden": "true", "data-chay-tu": String(tu) }, chuDongHo(tu)) : "");

/** Khung ảnh lúc AI đang vẽ. tu: lúc bắt đầu (mili giây), bỏ trống thì không đếm giờ. */
export function khungCho(ten, ghiChu, tu = 0) {
  return el("div", { className: "khung-cho", role: "status" }, el("strong", {}, iconChay(), ten), el("span", {}, ghiChu), dongHoChay(tu));
}

/** Các dòng xám thay cho chữ lúc AI đang viết. */
export const khungChu = (soDong = 4) => el("div", { className: "dang-viet", "aria-hidden": "true" }, ...Array.from({ length: soDong }, () => el("i", {})));

// Mỗi trạng thái có [kiểu màu trong chung.css, icon trong icon.svg].
const KIEU_NHAN = {
  "Nháp": ["nhap", "but"], "Đã duyệt": ["cho", "dong-ho"], "Đã đăng": ["ok", "tich"], "Lỗi": ["loi", "canh-bao"],
  "Ý tưởng": ["nhap", "bong-den"], "AI đang viết": ["thuong", "dang-chay"], "Chờ duyệt": ["cho", "mat"], "Sẵn sàng": ["ok", "tich"],
  "Đang chờ": ["nhap", "dong-ho"], "Chưa viết": ["nhap", "bong-den"], "Viết lỗi": ["loi", "canh-bao"],
  "Xong": ["ok", "tich"], "Thành công": ["ok", "tich"], "Có lỗi": ["loi", "canh-bao"],
  "Bỏ qua": ["thuong", "bo-qua"], "Đang chạy": ["thuong", "dang-chay"], "Đang vẽ ảnh": ["thuong", "dang-chay"],
};
export function nhanTrangThai(chu) {
  const [mau, hinh] = KIEU_NHAN[chu] ?? ["thuong", "bo-qua"];
  return el("span", { className: `pill p-${mau}` }, hinh === "dang-chay" ? iconChay() : icon(hinh), chu);
}

// Hộp hỏi lại trước việc khó hoàn tác. Trả về true khi người dùng đồng ý; Esc hoặc Huỷ là false.
export function hoiLai({ tieuDe, noiDung, nut, lop = "btn-danger", hinh = "" }) {
  return new Promise((xong) => {
    const hop = el("dialog", { className: "hop-hoi", "aria-labelledby": "tieuDeHoi", "aria-describedby": "noiDungHoi" },
      el("form", { method: "dialog" },
        el("h2", { id: "tieuDeHoi" }, tieuDe),
        el("p", { id: "noiDungHoi" }, noiDung),
        el("div", { className: "actions" },
          el("button", { className: "btn-nhat", value: "", autofocus: true }, "Huỷ"),
          el("button", { className: lop, value: "dong-y" }, hinh ? icon(hinh) : "", nut))));
    hop.addEventListener("close", () => { hop.remove(); xong(hop.returnValue === "dong-y"); });
    document.body.append(hop);
    hop.showModal();
  });
}

// Nút có data-mo="mã hộp" thì mở hộp đó, nút có data-dong thì đóng hộp đang chứa nó.
document.addEventListener("click", (e) => {
  const nut = e.target.closest("[data-mo], [data-dong]");
  if (nut?.dataset.mo) document.getElementById(nut.dataset.mo).showModal();
  else nut?.closest("dialog").close();
});

// Nút chỉ có hình cho thao tác lặp ở từng dòng.
export const nutHinh = (hinh, moTa, cuaGi, onclick, them = {}) => el("button", {
  type: "button", className: `btn-nhat nut-hinh${hinh === "thung-rac" ? " nut-xoa" : ""}`,
  title: moTa, "aria-label": `${moTa} ${cuaGi}`, onclick, ...them,
}, icon(hinh));

export async function guiFile(o, chiTiet = false, the = "") {
  if (!o.files.length) return "";
  const form = new FormData();
  form.append("file", o.files[0]);
  if (the) form.append("the", the);
  const data = await goi("/api/uploads", { method: "POST", body: form });
  return chiTiet ? data : data.image_ref;
}

export function thongBao(text) {
  const toast = document.getElementById("toast");
  toast.textContent = text;
  if (toast.matches(":popover-open")) toast.hidePopover();
  toast.showPopover();
  toast.classList.add("hien");
  clearTimeout(thongBao.hen);
  thongBao.hen = setTimeout(() => toast.classList.remove("hien"), 5000);
}

export const an = (fn) => async (...args) => {
  const nguon = args[0]?.submitter ?? args[0]?.currentTarget;
  const nut = nguon instanceof HTMLButtonElement ? nguon : null;
  if (nut) nut.disabled = true;
  try { await fn(...args); } catch (err) { thongBao(err.message); } finally { if (nut) nut.disabled = false; }
};

export function gioMacDinh() {
  const now = new Date();
  now.setMinutes(now.getMinutes() - now.getTimezoneOffset());
  return now.toISOString().slice(0, 16);
}

export async function hienCheDo(luuYDangThat = "Fanpage đang bật đăng thật") {
  const cauHinh = await api("GET", "/api/config");
  const banner = document.getElementById("modeBanner");
  if (banner) {
    banner.className = `banner ${cauHinh.dry_run ? "dry" : "live"}`;
    banner.replaceChildren(icon(cauHinh.dry_run ? "thu" : "canh-bao"), el("span", {},
      el("b", {}, cauHinh.dry_run ? "CHẠY THỬ" : "ĐANG BẬT ĐĂNG THẬT"),
      cauHinh.dry_run ? " · Không đăng lên Facebook" : ` · ${luuYDangThat}`));
  }
  return cauHinh;
}

// Đồng bộ trạng thái kết nối Facebook trên thanh Command Bar, Icon Rail và Status Bar ở mọi trang.
export async function taiTrangThaiFb(onCapNhat) {
  const nut = document.getElementById("noiFb");
  const chu = document.getElementById("chuFb");
  const rail = document.getElementById("railFb");
  const railChu = document.getElementById("railFbChu");
  const sbWarn = document.getElementById("sbCanhBao");
  if (chu) chu.textContent = "Đang hỏi Facebook...";
  try {
    const fb = await api("GET", "/api/facebook");
    const ten = fb.ten || "Facebook";
    const vietTat = ten.split(/\s+/).map((w) => w[0]).join("").slice(0, 2).toUpperCase() || "FB";
    const lyDo = fb.ok
      ? (fb.dry_run ? "chạy thử" : "đã nối")
      : (fb.loi && fb.loi.includes("Meta mã 190") ? "khóa hết hạn" : "chưa nối được");
    if (nut) {
      nut.className = `noi-fb ${fb.ok ? "ok" : "loi"}`;
      nut.title = fb.loi || "Bấm để kiểm tra lại kết nối Facebook";
    }
    if (chu) chu.textContent = `${ten}: ${lyDo}`;
    if (rail) {
      rail.className = `rail-avatar ${fb.ok ? "ok" : "loi"}`;
      rail.title = `${ten}: ${lyDo}${fb.loi ? ` (${fb.loi})` : ""}`;
    }
    if (railChu) railChu.textContent = vietTat;
    if (sbWarn) {
      sbWarn.textContent = fb.ok ? "" : `Cảnh báo: ${ten} (${lyDo}) — Bấm kiểm tra lại`;
    }
    if (onCapNhat) onCapNhat(fb);
    return fb;
  } catch (err) {
    if (chu) chu.textContent = "Facebook: lỗi kiểm tra";
    if (nut) nut.className = "noi-fb loi";
    throw err;
  }
}

export function capNhatStatusBar(tomTat) {
  const o = document.getElementById("sbTomTat");
  if (o) o.textContent = tomTat;
}

// Gắn sự kiện bấm kiểm tra lại Facebook ở cả 3 vị trí cố định trên shell.
export function ganNutFb(ham) {
  for (const id of ["noiFb", "railFb", "sbCanhBao"]) {
    const nut = document.getElementById(id);
    if (nut) nut.addEventListener("click", ham);
  }
}

// Hàng nút lọc theo trạng thái, kèm số lượng. Trả về hàm vẽ lại; hàm đó cho biết đang lọc gì ("" là tất cả).
export function boLoc(khung, cacTrangThai, khiDoi) {
  let dangChon = "";
  return (ds) => {
    khung.replaceChildren(...["", ...cacTrangThai].map((tt) => el("button", {
      type: "button", className: `tab${tt === dangChon ? " active" : ""}`, "aria-pressed": String(tt === dangChon),
      onclick: () => { dangChon = tt; khiDoi(); khung.querySelector(".active").focus(); },
    }, tt || "Tất cả", el("span", {}, `(${tt ? ds.filter((x) => x.status === tt).length : ds.length})`))));
    return dangChon;
  };
}

export function tuTaiLai(tai) {
  document.addEventListener("visibilitychange", () => { if (!document.hidden) an(tai)(); });
}
