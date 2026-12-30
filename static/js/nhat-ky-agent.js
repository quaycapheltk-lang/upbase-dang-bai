import { an, api, el, ganNutFb, hienCheDo, taiTrangThaiFb, thongBao } from "./chung.js";
const $ = (id) => document.getElementById(id);
const hang = (chu, phu) => el("li", {}, el("b", {}, chu), phu ? el("small", {}, phu) : "");
let docLan = 0;

function rutBaiHoc(baoCao) {
  const { runs, errors, edits, drafts = {}, posts = {} } = baoCao;
  const kq = [];
  const tongChay = runs.reduce((s, r) => s + r.total, 0);
  const thanhCong = runs.filter((r) => r.status === "success").reduce((s, r) => s + r.total, 0);
  if (tongChay) {
    kq.push(`Tỷ lệ lượt chạy thành công: ${thanhCong}/${tongChay} lượt (${Math.round((thanhCong / tongChay) * 100)}%).`);
  } else {
    kq.push("Chưa có lượt đăng nào trong kỳ.");
  }
  if (edits.length) {
    const dau = edits[0];
    kq.push(`Yêu cầu chỉnh sửa lặp nhiều nhất là “${dau.note}” (${dau.total} lần). Lần tới nên ghi sẵn ý này vào chủ đề đợt viết.`);
  }
  if (errors.length) {
    const e = errors[0];
    kq.push(`Lỗi gặp nhiều nhất: ${e.loi} (${e.total} lần)`);
  }
  if (drafts.total) {
    kq.push(`Bản nháp trong kỳ: ${drafts.total} mục (${drafts.manual || 0} tự viết tay · ${drafts.ai || 0} do AI tạo).`);
  }
  const tongBai = Object.values(posts).reduce((s, v) => s + v, 0);
  if (tongBai) {
    kq.push(`Bài đăng trong kỳ: ${tongBai} bài (${posts["Đã đăng"] || 0} đã đăng · ${posts["Đã duyệt"] || 0} đã duyệt · ${posts["Nháp"] || 0} nháp · ${posts["Lỗi"] || 0} lỗi).`);
  }
  return kq;
}

const so = (n) => (n === null || n === undefined ? "không rõ" : n.toLocaleString("vi-VN"));
const lau = (giay) => (giay < 60 ? `${Math.round(giay)} giây` : `${Math.floor(giay / 60)} phút ${Math.round(giay % 60)} giây`);

function veToken({ theo_viec: viec, luot, tu }) {
  const tong = (v) => v.vao + v.ra;
  const lonNhat = Math.max(1, ...viec.map(tong));
  $("tokenTheoViec").replaceChildren(...viec.map((v) => el("div", { className: "vach-meta" },
    el("span", {}, v.viec, el("small", {}, `${v.luot} lượt`)),
    el("progress", { max: lonNhat, value: tong(v), "aria-label": `Token cho việc ${v.viec}` }),
    el("b", {}, v.khong_bao === v.luot ? "không rõ" : so(tong(v))))));
  const thieu = viec.reduce((s, v) => s + v.khong_bao, 0);
  $("ghiChuToken").textContent = !tu ? "Sổ token bắt đầu ghi từ lượt AI tiếp theo. Các lượt trước đó không có số để xem lại."
    : `Số do chính công cụ AI báo về, ghi từ ${tu.slice(0, 16)}. Phần vẽ hình của Codex có thể chưa nằm trong số này.${thieu ? ` Có ${thieu} lượt không báo số.` : ""}`;
  $("logAi").replaceChildren(...(luot.length ? luot.map((l) => el("tr", {},
    el("td", {}, `${l.created_at.slice(8, 10)}/${l.created_at.slice(5, 7)} ${l.created_at.slice(11, 16)}`),
    el("td", {}, el("b", {}, l.viec)), el("td", {}, l.cho), el("td", { title: l.model }, l.may),
    el("td", { className: "so" }, so(l.token_vao)), el("td", { className: "so" }, so(l.token_ra)),
    el("td", { className: "so" }, lau(l.giay)),
    el("td", { className: l.loi ? "log-loi" : "" }, l.loi || "Xong")))
    : [el("tr", {}, el("td", { colSpan: 8 }, "Chưa có lượt AI nào trong kỳ."))]));
}

async function tai() {
  const lan = ++docLan;
  const ngay = $("ngayBaoCao").value;
  const baoCao = await api("GET", `/api/agent-report/${ngay}`);
  if (lan !== docLan) return;
  const { runs, errors, notes, edits, drafts = {}, since, token } = baoCao;
  const tongToken = token.theo_viec.reduce((s, v) => s + v.vao + v.ra, 0);
  veToken(token);
  const dem = (chon) => runs.filter(chon).reduce((s, r) => s + r.total, 0);
  const cards = [
    ["Lượt chạy thử", dem((r) => r.dry_run)],
    ["Lượt chạy thật", dem((r) => !r.dry_run)],
    ["Lượt có lỗi", dem((r) => r.status === "failed")],
    ["Bản nháp trong kỳ", drafts.total || 0],
    ["Token AI đã dùng", so(tongToken)],
  ];
  $("theAgent").replaceChildren(...cards.map(([ten, so]) => el("article", {}, el("span", {}, ten), el("b", {}, String(so)))));
  $("baiHocAgent").replaceChildren(...rutBaiHoc(baoCao).map((chu) => el("li", {}, chu)));
  $("nhanXet").replaceChildren(...(edits.length ? edits.map((x) => hang(x.note, `${x.total} lần AI sửa theo lời dặn này`))
    : [hang("Chưa có lần AI sửa bài trong kỳ.")]));
  $("loiAgent").replaceChildren(...(errors.length ? errors.map((x) =>
    hang(x.loi || "Không rõ lý do", `${x.total} lần · ${x.dry_run ? "Chạy thử" : "Chạy thật"} · gần nhất ${x.gan_nhat}`))
    : [hang("Không có lỗi nào trong kỳ.")]));
  $("ghiNhan").replaceChildren(...(notes.length ? notes.map((n) =>
    hang(n.note, `${n.created_at} · ${n.draft_id ? `AI sửa bản nháp #${n.draft_id}` : "Ghi chú rà soát"}`))
    : [hang("Chưa có ghi nhận trong kỳ.")]));
  $("sbTomTat").textContent = `Từ ${since}`;
}
$("ngayBaoCao").addEventListener("change", an(tai));
$("ghiNhanForm").addEventListener("submit", an(async (e) => {
  e.preventDefault();
  await api("POST", "/api/agent-report/notes", { note: $("nhapGhiNhan").value });
  $("nhapGhiNhan").value = "";
  await tai();
  thongBao("Đã lưu ghi chú.");
}));
ganNutFb(an(() => taiTrangThaiFb()));
an(async () => {
  hienCheDo().catch((err) => thongBao(err.message));
  taiTrangThaiFb().catch((err) => thongBao(err.message));
  await tai();
})();
