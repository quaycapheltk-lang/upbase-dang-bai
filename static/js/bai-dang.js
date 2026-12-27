import { an, api, boLoc, capNhatStatusBar, el, ganNutFb, gioMacDinh, guiFile, hienCheDo, hoiLai, icon, nhanTrangThai, nutHinh, taiTrangThaiFb, thongBao, tuTaiLai } from "./chung.js";

const $ = (id) => document.getElementById(id);
const LINK_CHAY_THU = "https://facebook.com/dry-run/";

let cacBai = [];
let cheDo = { dry_run: true };
const dangXemHet = new Set(); // mã các bài dài đang mở hết
let dangSua = null; // bài đang mở trong hộp sửa

const veTab = boLoc($("boLoc"), ["Nháp", "Đã duyệt", "Đã đăng", "Lỗi"], () => veBang());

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
  const doi = (status) => async () => {
    await api("PATCH", `/api/posts/${bai.id}`, { status });
    thongBao(`Đã chuyển bài #${bai.id} sang ${status}.`);
    await tai();
  };
  const nuts = [];
  if (bai.status === "Nháp" || bai.status === "Lỗi") nuts.push(nut("Duyệt", "btn-secondary", doi("Đã duyệt")));
  if (bai.status === "Đã duyệt") nuts.push(nut("Về Nháp", "btn-nhat", doi("Nháp")));
  if (bai.status !== "Đã đăng") nuts.push(nut("Sửa", "btn-nhat", async () => moHopSua(bai)));
  if (bai.post_url.startsWith(LINK_CHAY_THU)) {
    nuts.push(nut("Đưa về Nháp", "btn-nhat", async () => {
      await api("POST", `/api/posts/${bai.id}/ve-nhap`);
      thongBao(`Đã đưa bài #${bai.id} về Nháp. Duyệt lại để chạy thử lần nữa.`);
      await tai();
    }));
  }
  nuts.push(nutHinh("thung-rac", "Xoá", `bài #${bai.id}`, an(async () => {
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

// Bài dài chỉ hiện ba dòng đầu; bấm "Xem hết" để đọc cả bài trước khi duyệt.
function oNoiDung(bai) {
  const dai = bai.content.length > 160 || bai.content.split("\n").length > 3;
  const chu = el("p", { className: bai.content ? "doan" : "note" }, bai.content || "Chưa có nội dung");
  const nut = dai ? el("button", { type: "button", className: "nut-chu", "aria-label": `Xem hết hoặc thu gọn bài #${bai.id}`, onclick: () => {
    if (!dangXemHet.delete(bai.id)) dangXemHet.add(bai.id);
    ve();
  } }) : "";
  const ve = () => {
    const het = !dai || dangXemHet.has(bai.id);
    chu.classList.toggle("gon", !het);
    if (nut) { nut.textContent = het ? "Thu gọn" : "Xem hết"; nut.ariaExpanded = String(het); }
  };
  ve();
  return el("div", {}, oAnh(bai.image_ref), el("div", { className: "than" }, chu, nut));
}

function oGio(gio) {
  const [ngay, luc] = gio.split(" ");
  return [ngay.split("-").reverse().join("/"), " ", el("span", {}, luc)];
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
  const hien = loc ? cacBai.filter((b) => b.status === loc) : cacBai;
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
      ? `Không có bài nào ở trạng thái ${loc}.`
      : "Chưa có bài nào. Bấm Thêm bài, hoặc duyệt một bản nháp AI."))]));
}

async function tai() {
  cacBai = (await api("GET", "/api/posts")).posts;
  veBang();
}

function moHopSua(bai) {
  dangSua = bai;
  $("tieuDeSua").textContent = `Sửa bài #${bai.id}`;
  $("suaNoiDung").value = bai.content;
  $("suaGio").value = bai.scheduled_at.replace(" ", "T");
  $("suaFile").value = "";
  $("suaAnh").value = bai.image_ref;
  $("loiSua").textContent = "";
  $("ghiChuSua").hidden = bai.status !== "Đã duyệt";
  $("hopSua").showModal();
}

$("formSua").addEventListener("submit", an(async (e) => {
  e.preventDefault();
  $("loiSua").textContent = "";
  try {
    const image_ref = (await guiFile($("suaFile"))) || $("suaAnh").value;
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
  if (!$("noiDung").value) $("gioDang").value = gioMacDinh();
  $("hopThem").showModal();
});

$("formBai").addEventListener("submit", an(async (e) => {
  e.preventDefault();
  const form = e.target;
  const image_ref = (await guiFile($("fileAnh"))) || $("linkAnh").value;
  const { post } = await api("POST", "/api/posts", {
    content: $("noiDung").value, scheduled_at: $("gioDang").value, status: $("trangThai").value, image_ref,
  });
  form.reset();
  $("hopThem").close();
  thongBao(`Đã thêm bài #${post.id}.`);
  await tai();
}));

// Nút khoá cho tới khi biết đang chạy thử hay đăng thật, để không ai bấm nhầm.
async function taiCheDo() {
  cheDo = await hienCheDo("Nút Đăng thật sẽ đưa bài lên Fanpage.");
  $("nutQuet").className = cheDo.dry_run ? "btn-secondary" : "btn-that";
  $("nutThemBai").className = cheDo.dry_run ? "btn-primary" : "btn-secondary"; // khi đăng thật, nút cam là nút nổi nhất
  $("nutQuet").replaceChildren(icon(cheDo.dry_run ? "thu" : "gui"), cheDo.dry_run ? "Chạy thử bài đến giờ" : "Đăng thật bài đến giờ");
}

$("nutQuet").addEventListener("click", an(async () => {
  const truocDo = cheDo.dry_run;
  await taiCheDo(); // ứng dụng có thể vừa mở lại ở chế độ khác khi trang này vẫn mở
  if (cheDo.dry_run !== truocDo) { thongBao("Chế độ chạy vừa thay đổi. Xem lại dải báo đầu trang rồi bấm lại."); return; }
  if (!cheDo.dry_run) {
    await tai();
    const bayGio = gioMacDinh().replace("T", " ");
    const den = cacBai.filter((b) => b.status === "Đã duyệt" && b.scheduled_at <= bayGio && !b.post_url && !b.idempotency_key);
    if (!den.length) { thongBao("Chưa có bài nào vừa Đã duyệt, vừa đến giờ và chưa có link."); return; }
    if (!(await hoiLai({
      tieuDe: `Đăng thật ${den.length} bài lên Fanpage?`,
      noiDung: `Người theo dõi sẽ thấy ngay: ${den.map((b) => `#${b.id}`).join(", ")}.\nHãy đọc lại nội dung trước khi đăng.`,
      nut: `Đăng thật ${den.length} bài`, lop: "btn-that", hinh: "gui",
    }))) return;
  }
  const { due_count: tong, processed, dry_run: thu } = await api("POST", "/api/run-due");
  const xong = processed.filter((x) => x.ok).length;
  thongBao(tong
    ? `${thu ? "Chạy thử" : "Đăng thật"}: ${xong} bài thành công, ${tong - xong} bài chưa được.`
    : "Chưa có bài nào vừa Đã duyệt, vừa đến giờ và chưa có link.");
  await tai();
}));

tuTaiLai(tai);
ganNutFb(an(() => taiTrangThaiFb()));
an(async () => {
  taiCheDo().then(() => { $("nutQuet").disabled = false; }).catch((err) => thongBao(err.message));
  taiTrangThaiFb().catch((err) => thongBao(err.message));
  await tai();
})();
