import { an, api, el, ganNutFb, hienCheDo, taiTrangThaiFb, thongBao } from "./chung.js";
const $ = (id) => document.getElementById(id);
const fmt = new Intl.NumberFormat("vi-VN");
const hienSo = (value) => value == null ? "—" : fmt.format(value);
const cot = { views: "Lượt xem", reactions: "Cảm xúc", comments: "Bình luận", shares: "Chia sẻ" };
let rows = [];
let connected = false;
let refreshing = false;
let thang = null; // tiến độ bài của tháng này, lấy từ lịch

function ve() {
  $("metaState").textContent = connected
    ? `${rows.length} bài đã đăng có liên kết Meta trong nguyên mẫu.`
    : "Chưa cấu hình khóa đọc Meta. Các bài chạy thử không có số liệu.";
  $("capNhatSo").disabled = refreshing || !connected || !rows.length;
  const the = Object.entries(cot).map(([k, ten]) => {
    const daCo = rows.map((r) => r.metrics[k]).filter(Number.isInteger);
    return el("article", {}, el("span", {}, ten), el("b", {}, hienSo(daCo.length ? daCo.reduce((a, b) => a + b, 0) : null)),
      el("small", {}, `${daCo.length}/${rows.length} bài có số`));
  });
  let soBaiTuongTac = 0;
  let tongTuongTac = 0;
  for (const r of rows) {
    const vals = [r.metrics.reactions, r.metrics.comments, r.metrics.shares].filter(Number.isInteger);
    if (vals.length) {
      soBaiTuongTac += 1;
      tongTuongTac += vals.reduce((a, b) => a + b, 0);
    }
  }
  the.push(el("article", {},
    el("span", {}, "Tổng tương tác"),
    el("b", {}, hienSo(soBaiTuongTac ? tongTuongTac : null)),
    el("small", {}, `${soBaiTuongTac}/${rows.length} bài có số`)));
  if (thang) {
    the.unshift(el("article", {}, el("span", {}, `Tiến độ tháng ${thang.so}`),
      el("b", {}, thang.tong ? `${Math.round((thang.xong / thang.tong) * 100)}%` : "—"),
      el("small", {}, thang.tong ? `${thang.xong}/${thang.tong} bài trong lịch đã đăng` : "Tháng này chưa có bài trong lịch")));
  }
  $("theMeta").replaceChildren(...the);

  const top = rows.filter((r) => Number.isInteger(r.metrics.views)).sort((a, b) => b.metrics.views - a.metrics.views).slice(0, 8);
  $("bieuDoMeta").replaceChildren(...(top.length ? top.map((r) => el("div", { className: "vach-meta" },
    el("a", { href: r.url, target: "_blank", rel: "noreferrer", title: r.title }, `Bài #${r.id}`),
    el("progress", { value: r.metrics.views, max: Math.max(top[0].metrics.views, 1), "aria-label": `Lượt xem bài ${r.id}` }),
    el("b", {}, hienSo(r.metrics.views))))
    : [el("p", { className: "note" }, "Chưa có lượt xem do Meta trả về.")]));
  $("dongMeta").replaceChildren(...(rows.length ? rows.map((r) => el("tr", {},
    el("td", {}, el("a", { href: r.url, target: "_blank", rel: "noreferrer" }, r.title || `Bài #${r.id}`)),
    ...Object.keys(cot).map((k) => el("td", {}, hienSo(r.metrics[k]))),
    el("td", {}, r.metrics.fetched_at || "Chưa có"),
    el("td", {}, el("button", { type: "button", className: "btn-secondary btn-sm", disabled: !connected || refreshing,
      onclick: () => an(() => capNhat(r.id))() }, "Đọc số"))))
    : [el("tr", {}, el("td", { colSpan: 7, className: "note" }, "Chưa có bài đăng thật để theo dõi."))]));
  $("sbTomTat").textContent = `${rows.filter((r) => r.metrics.fetched_at).length} bài đã có số liệu lưu`;
}
async function capNhat(id) {
  if (refreshing) return;
  refreshing = true;
  $("loiMeta").textContent = "";
  ve();
  try {
    const { posts, results } = await api("POST", "/api/insights/refresh", id ? { post_id: id } : {});
    rows = posts;
    $("loiMeta").textContent = results.filter((r) => r.error).map((r) => `#${r.id}: ${r.error}`).join("\n");
    thongBao(`Đã lưu số liệu ${results.filter((r) => r.saved).length}/${results.length} bài.`);
  } finally { refreshing = false; ve(); }
}
$("capNhatSo").addEventListener("click", () => an(() => capNhat())());
ganNutFb(an(() => taiTrangThaiFb()));
an(async () => {
  hienCheDo().catch((err) => thongBao(err.message));
  taiTrangThaiFb().catch((err) => thongBao(err.message));
  let lich;
  [{ posts: rows, connected }, lich] = await Promise.all([api("GET", "/api/insights"), api("GET", "/api/lich").catch(() => null)]);
  if (lich) {
    const d = new Date();
    const muc = lich.muc.filter((m) => m.ngay.startsWith(`${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-`));
    // Bài chạy thử không lên Trang nên không tính là đã đăng.
    thang = { so: d.getMonth() + 1, tong: muc.length, xong: muc.filter((m) => m.trang_thai === "da_dang" && !m.chay_thu).length };
  }
  ve();
})();
