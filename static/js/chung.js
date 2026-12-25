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
  if (!res.ok) throw new Error(data.error || "Có lỗi xảy ra.");
  return data;
}

export const api = (method, path, body) => goi(path, body === undefined ? { method } : {
  method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
});

// Nhãn màu theo trạng thái. Tên lớp CSS không được có dấu cách.
export const nhanTrangThai = (chu, mau = chu) => el("span", { className: `pill s-${mau.replaceAll(" ", "-")}` }, chu);

// Gửi file đang chọn trong ô, trả về tên file đã lưu. Không chọn file thì trả về chuỗi rỗng.
export async function guiFile(o) {
  if (!o.files.length) return "";
  const form = new FormData();
  form.append("file", o.files[0]);
  return (await goi("/api/uploads", { method: "POST", body: form })).image_ref;
}

export function thongBao(text) {
  const toast = document.getElementById("toast");
  toast.textContent = text;
  toast.classList.add("hien");
  clearTimeout(thongBao.hen);
  thongBao.hen = setTimeout(() => toast.classList.remove("hien"), 5000);
}

// Bọc hàm xử lý sự kiện: lỗi thì hiện thông báo thay vì im lặng, và khoá nút tới khi xong để không bấm hai lần.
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

export async function hienCheDo(luuYDangThat = "Nút Chạy thử ở trang này vẫn chỉ giả lập.") {
  const cauHinh = await api("GET", "/api/config");
  const banner = document.getElementById("modeBanner");
  banner.className = `banner ${cauHinh.dry_run ? "dry" : "live"}`;
  banner.textContent = cauHinh.dry_run
    ? "CHẾ ĐỘ CHẠY THỬ: không đăng thật lên Facebook."
    : `ỨNG DỤNG ĐANG BẬT ĐĂNG THẬT. ${luuYDangThat}`;
  return cauHinh;
}

// Hàng nút lọc theo trạng thái, kèm số lượng. Trả về hàm vẽ lại; hàm đó cho biết đang lọc gì ("" là tất cả).
export function boLoc(khung, cacTrangThai, khiDoi) {
  let dangChon = "";
  return (ds) => {
    khung.replaceChildren(...["", ...cacTrangThai].map((tt) => el("button", {
      type: "button", className: `tab${tt === dangChon ? " active" : ""}`, "aria-pressed": String(tt === dangChon),
      onclick: () => { dangChon = tt; khiDoi(); khung.querySelector(".active").focus(); },
    }, `${tt || "Tất cả"} (${tt ? ds.filter((x) => x.status === tt).length : ds.length})`)));
    return dangChon;
  };
}

// Quay lại thẻ này thì lấy dữ liệu mới, vì quy trình có thể vừa chạy ở thẻ khác.
export function tuTaiLai(tai) {
  document.addEventListener("visibilitychange", () => { if (!document.hidden) an(tai)(); });
}
