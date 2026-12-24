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

export async function api(method, path, body) {
  let res;
  try {
    res = await fetch(path, {
      method,
      headers: body === undefined ? {} : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new Error("Không kết nối được ứng dụng. Kiểm tra cửa sổ lệnh còn chạy không.");
  }
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Có lỗi xảy ra.");
  return data;
}

export function thongBao(text) {
  const toast = document.getElementById("toast");
  toast.textContent = text;
  toast.style.display = "block";
  clearTimeout(thongBao.hen);
  thongBao.hen = setTimeout(() => { toast.style.display = "none"; }, 4500);
}

// Bọc hàm xử lý sự kiện: lỗi thì hiện thông báo thay vì im lặng.
export const an = (fn) => async (...args) => {
  try { await fn(...args); } catch (err) { thongBao(err.message); }
};

export function gioMacDinh() {
  const now = new Date();
  now.setMinutes(now.getMinutes() - now.getTimezoneOffset());
  return now.toISOString().slice(0, 16);
}

export async function hienCheDo() {
  const { dry_run: thu } = await api("GET", "/api/config");
  const banner = document.getElementById("modeBanner");
  banner.className = `banner ${thu ? "dry" : "live"}`;
  banner.textContent = thu
    ? "CHẾ ĐỘ CHẠY THỬ: không đăng thật lên Facebook."
    : "ỨNG DỤNG ĐANG BẬT ĐĂNG THẬT. Nút Chạy thử ở trang này vẫn chỉ giả lập.";
}
