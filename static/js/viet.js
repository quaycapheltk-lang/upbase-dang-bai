import { choAnhVe } from "./style-anh.js";
import { hoiVeAnh } from "./ve-bai-le.js";
import { chonTuKho, ganThaFile, media, nutTrenAnh } from "./kho-anh.js";
import { oChonGio } from "./lich.js";
import { api, capNhatStatusBar, el, ganNutFb, gioMacDinh, guiFile, hienCheDo, hoiLai, icon, khungCho, nhanTrangThai, taiTrangThaiFb, thongBao } from "./chung.js";

const $ = (id) => document.getElementById(id);
const GOI_Y = {
  "Ngắn hơn": "Rút ngắn còn khoảng một nửa, giữ ý chính.",
  "Vui hơn": "Giọng vui và hóm hơn, vẫn tự nhiên.",
  "Bớt quảng cáo": "Bớt giọng bán hàng, viết như đang kể chuyện.",
  "Câu đầu hút hơn": "Chỉ viết lại câu mở đầu cho cuốn hút hơn, giữ nguyên phần còn lại.",
  "Thêm lời mời": "Thêm một câu cuối mời người đọc bình luận hoặc nhắn tin.",
};
const DANG_CHAY = ["Đang chờ", "AI đang viết"];

let ds = []; // các bài máy chủ đang có, mới nhất trước
let chon = Number(new URLSearchParams(location.search).get("bai")) || null;
let chayThu = true;
const ban = new Map(); // mã bài -> việc đang làm; bài khác vẫn thao tác được
// Chữ và ảnh vừa sửa nhưng chưa đăng, giữ theo từng bài để đổi qua lại hay tải lại trang không mất.
const tam = JSON.parse(localStorage.getItem("baiDangSua") || "{}");
const luuTam = (id, them) => {
  if (them) tam[id] = { ...tam[id], ...them }; else delete tam[id];
  localStorage.setItem("baiDangSua", JSON.stringify(tam));
};

// Lượt vẽ đang chạy, giữ theo bài để tải lại trang vẫn thấy và ảnh xong vẫn vào đúng bài.
const DANG_VE = "Đang vẽ ảnh";
const dangVe = JSON.parse(localStorage.getItem("baiDangVe") || "{}"); // mã bài -> { ma, luc }
const nhoVe = (id, luot) => {
  if (luot) dangVe[id] = luot; else delete dangVe[id];
  localStorage.setItem("baiDangVe", JSON.stringify(dangVe));
};

const ngayGio = (gio) => `${gio.slice(11, 16)} ngày ${gio.slice(8, 10)}/${gio.slice(5, 7)}`;
const chay = (viec) => viec().catch((err) => thongBao(err.message));
const bai = () => ds.find((b) => b.id === chon);
const suaDuoc = (b) => Boolean(b?.sua_duoc);
const chuCua = (b) => (suaDuoc(b) ? tam[b.id]?.chu : undefined) ?? b.chu;
const laChayThu = (b) => b?.trang_thai === "Đã đăng" && b.link.includes("/dry-run/");
const anhCua = (b) => (suaDuoc(b) ? tam[b.id]?.anh : undefined) ?? b.anh;

function veDs() {
  const dangChay = ds.filter((b) => DANG_CHAY.includes(b.trang_thai)).length;
  const soVe = ds.filter((b) => dangVe[b.id]).length;
  const dangLam = [dangChay && `Đang viết ${dangChay} bài`, soVe && `Đang vẽ ${soVe} ảnh`].filter(Boolean).join(" · ");
  $("tienDo").textContent = dangLam ? dangLam : ds.length ? `${ds.length} bài` : "";
  capNhatStatusBar(`Viết bài: ${ds.length} bài${dangLam ? ` · ${dangLam}` : ""}`);
  const tieuDiem = document.activeElement?.dataset?.ma;
  $("ds").replaceChildren(...(ds.length ? ds.map((b) => el("li", {}, el("button", {
    type: "button", "data-ma": b.id, "aria-current": String(b.id === chon), onclick: () => mo(b.id, true),
  }, el("b", {}, b.tieu_de), nhanTrangThai(dangVe[b.id] ? DANG_VE : b.trang_thai)))) : [el("li", { className: "trong" }, "Chưa có bài nào.")]));
  if (tieuDiem) $("ds").querySelector(`[data-ma="${tieuDiem}"]`)?.focus();
}

function veAnh(b) {
  const anh = b ? anhCua(b) : "";
  const luot = b && dangVe[b.id];
  const dau = `${chon}${anh}${suaDuoc(b)}${luot?.ma || ""}`;
  $("anhFb").hidden = !anh && !luot;
  if ($("anhFb").dataset.anh === dau) return; // giữ nguyên để ảnh không nháy
  $("anhFb").dataset.anh = dau;
  $("anhFb").classList.toggle("co-khung-cho", Boolean(anh && luot));
  if (luot) { // vẽ lại thì ảnh cũ mờ đi phía dưới
    $("anhFb").replaceChildren(...(anh ? [media(anh, "Ảnh cũ của bài")] : []),
      khungCho(anh ? "Đang vẽ lại ảnh" : DANG_VE, "Thường mất một đến hai phút. Bạn cứ làm bài khác, xong ảnh tự vào bài này.", luot.luc));
    return;
  }
  if (!anh) { $("anhFb").replaceChildren(); return; }
  $("anhFb").replaceChildren(media(anh, "Ảnh của bài"), suaDuoc(b) ? nutTrenAnh({
    "Đổi ảnh": () => $("fileAnh").click(),
    "Chọn từ kho": moKho,
    "Vẽ lại": veAnhBai,
    "Bỏ ảnh": () => chay(() => ganAnh(b, "")),
  }) : "");
}

function veKetQua(b) {
  const o = $("ketQua");
  const loi = b?.loi && ["Lỗi", "Viết lỗi", "Đã duyệt"].includes(b.trang_thai);
  o.className = loi ? "loi" : "";
  o.title = loi ? b.loi : "";
  const thu = laChayThu(b);
  o.replaceChildren(loi ? b.loi
    : b?.trang_thai === "Đã duyệt" ? `Đã lên lịch ${ngayGio(b.gio)}. Tới giờ ứng dụng sẽ tự đăng.`
    : b?.trang_thai === "Nháp" && b.ghi_chu_anh && anhCua(b) === b.anh ? `${b.ghi_chu_anh}. Bấm vào ảnh để đổi.`
    : b?.trang_thai !== "Đã đăng" ? "" : thu ? "Đã chạy thử, không có gì lên Facebook."
      : b.link ? el("a", { href: b.link, target: "_blank", rel: "noreferrer" }, "Mở bài trên Facebook") : "Đã đăng.");
}

function veBai() {
  const b = bai();
  const viec = ban.get(chon);
  const dangViet = Boolean(b) && (DANG_CHAY.includes(b.trang_thai) || viec === "Đang sửa");
  const chuaCoChu = !b || ["Chưa viết", "Viết lỗi"].includes(b.trang_thai);
  const dung = suaDuoc(b) && !viec;

  $("trangThai").textContent = !b ? "Xem trước" : viec ? `${viec}...` : dung ? "Xem trước, bấm vào chữ để sửa" : b.trang_thai;
  $("dangViet").hidden = !dangViet;
  $("chuDangViet").textContent = viec === "Đang sửa" ? "AI đang sửa bài, đợi chút nhé" : b?.trang_thai === "Đang chờ" ? "Đang chờ tới lượt viết, đợi chút nhé" : "AI đang viết bài, đợi chút nhé";
  $("choTrong").hidden = dangViet || !chuaCoChu;
  $("choTrong").textContent = b ? b.tieu_de : "Nhập chủ đề rồi bấm Viết. Bài sẽ hiện ở đây.";
  $("noiDung").hidden = dangViet || chuaCoChu;
  $("noiDung").readOnly = !dung;
  const chu = b ? chuCua(b) : "";
  if ($("noiDung").value !== chu) $("noiDung").value = chu;
  veAnh(b);
  veKetQua(b);

  for (const nut of [...$("goiY").children, $("nutSua"), $("loiDan"), $("fileAnh")]) nut.disabled = !dung;
  $("vungAnh").hidden = !dung || Boolean(anhCua(b)) || Boolean(dangVe[b.id]); // có ảnh rồi thì các nút nằm ngay trên ảnh
  $("nutVeNhap").hidden = !(b?.trang_thai === "Đã duyệt" || laChayThu(b));
  $("nutVeNhap").disabled = Boolean(viec);
  $("nutLuuNhap").disabled = !dung;
  const viTri = ds.findIndex((muc) => muc.id === b?.id);
  $("baiTruoc").disabled = viTri < 1;
  $("baiSau").disabled = viTri < 0 || viTri >= ds.length - 1;
  $("viTriBai").textContent = viTri >= 0 ? `${viTri + 1}/${ds.length}` : "";
  $("viTriBai").title = ds.length > 1 ? "Cuộn chuột hoặc bấm mũi tên để chuyển bài" : "Chỉ có 1 bài";
  $("nutChep").disabled = !b || dangViet || chuaCoChu;
  $("nutXoa").hidden = Boolean(b?.post_id); // bài trong lịch thì đưa về Nháp, không xoá ở đây
  $("nutXoa").disabled = Boolean(viec) || Boolean(b?.post_id) || !["Nháp", "Chưa viết", "Viết lỗi"].includes(b?.trang_thai);
  $("nutLenLich").disabled = !dung || !chuCua(b).trim();
  $("nutLenLich").textContent = b?.trang_thai === "Đã duyệt" ? "Đổi giờ" : "Lên lịch";
  const vietDuoc = Boolean(b) && chuaCoChu;
  $("nutDang").disabled = Boolean(viec) || !(dung && chuCua(b).trim() || vietDuoc);
  $("nutDang").textContent = viec === "Đang gửi" ? "Đang gửi..." : vietDuoc ? (b.trang_thai === "Viết lỗi" ? "Viết lại" : "Viết bài này")
    : b?.trang_thai === "Đã đăng" ? "Đã đăng" : b?.trang_thai === "Lỗi" ? "Đăng lại" : chayThu ? "Đăng thử ngay" : "Đăng lên Facebook";
}

function mo(id, nguoiBam = false) {
  chon = id;
  history.replaceState(null, "", id ? `/viet?bai=${id}` : "/viet");
  veDs();
  veBai();
  document.querySelector(".vung-cuon").scrollTop = 0;
  if (nguoiBam && matchMedia("(max-width: 799px)").matches) $("cotBai").scrollIntoView({ behavior: "smooth" });
}

let hen;
async function tai() {
  clearTimeout(hen);
  try {
    ds = (await api("GET", "/api/viet")).bai;
    if (!bai()) {
      const coChu = ds.find((b) => chuCua(b).trim() && ![...DANG_CHAY, "Chưa viết", "Viết lỗi"].includes(b.trang_thai));
      chon = coChu?.id ?? ds[0]?.id ?? null;
    }
    for (const id of Object.keys(dangVe)) theoVe(Number(id));
    veDs();
    veBai();
  } finally {
    clearTimeout(hen);
    if (ds.some((b) => DANG_CHAY.includes(b.trang_thai))) hen = setTimeout(() => chay(tai), 1200);
  }
}

// Làm một việc trên một bài: chỉ khoá bài đó, xong thì lấy lại dữ liệu thật từ máy chủ.
async function lam(id, ten, viec) {
  if (ban.has(id)) return;
  ban.set(id, ten);
  veBai();
  try { await viec(); } finally { ban.delete(id); await tai(); }
}

$("formViet").addEventListener("submit", (e) => {
  e.preventDefault();
  if ($("nutViet").disabled) return;
  $("nutViet").disabled = true;
  $("nutViet").textContent = "Đang gửi...";
  chay(async () => {
    const { ids } = await api("POST", "/api/viet", { yeu_cau: $("yeuCau").value, so_bai: 1 });
    chon = ids.at(-1); // bài nằm trên cùng danh sách
    await tai();
    mo(chon);
    $("ds").scrollTop = 0;
  }).finally(() => { $("nutViet").disabled = false; $("nutViet").textContent = "Viết bài"; });
});
$("yeuCau").addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) $("formViet").requestSubmit(); });

const sua = (loiDan) => chay(() => {
  const b = bai();
  return lam(b.id, "Đang sửa", async () => {
    await api("POST", `/api/viet/${b.id}/sua`, { noi_dung: chuCua(b), loi_dan: loiDan });
    if (tam[b.id]) { delete tam[b.id].chu; luuTam(b.id, {}); }
    $("loiDan").value = "";
  });
});
$("goiY").append(...Object.entries(GOI_Y).map(([ten, loiDan]) => el("button", { type: "button", onclick: () => sua(loiDan) }, ten)));
$("formSua").addEventListener("submit", (e) => { e.preventDefault(); sua($("loiDan").value); });

$("noiDung").addEventListener("input", () => {
  if (!suaDuoc(bai())) return;
  luuTam(chon, { chu: $("noiDung").value });
  $("nutDang").disabled = $("nutLenLich").disabled = !$("noiDung").value.trim();
});
// Lưu luôn lên máy chủ để trang Bài đăng thấy cùng một bản. Ô trống thì chưa lưu.
async function luu(b) {
  if (!suaDuoc(b)) return;
  if (b.post_id && !chuCua(b).trim()) throw new Error("Bài trong lịch cần có nội dung.");
  if (b.post_id) await api("PATCH", `/api/posts/${b.post_id}`, { content: chuCua(b), image_ref: anhCua(b) });
  else await api("PATCH", `/api/viet/${b.id}/nhap`, { noi_dung: chuCua(b), image_ref: anhCua(b) });
}
$("noiDung").addEventListener("change", () => chay(async () => {
  const b = bai();
  if (!b || ban.has(b.id)) return;
  await luu(b);
  if (!ban.has(b.id)) await tai();
}));

$("nutTuViet").addEventListener("click", () => chay(async () => {
  $("nutTuViet").disabled = true;
  try {
    const { id } = await api("POST", "/api/viet/tu-viet", {});
    chon = id;
    await tai();
    mo(id);
    $("noiDung").focus();
  } finally { $("nutTuViet").disabled = false; }
}));

$("nutLuuNhap").addEventListener("click", () => chay(async () => {
  await luu(bai());
  await tai();
  thongBao("Đã lưu bản nháp.");
}));

function ganAnh(b, ref) {
  if (!suaDuoc(b)) return;
  return lam(b.id, "Đang gắn ảnh", async () => { luuTam(b.id, { anh: ref }); await luu(b); });
}
function taiAnh(nguon) {
  const b = bai();
  if (suaDuoc(b) && nguon.files.length) return chay(async () => ganAnh(b, await guiFile(nguon)));
}
$("fileAnh").addEventListener("change", async () => { await taiAnh($("fileAnh")); $("fileAnh").value = ""; });
ganThaFile(document.querySelector(".bai-fb"), taiAnh); // thả tệp vào đâu trên bài cũng được
const moKho = () => {
  const b = bai();
  chay(() => chonTuKho((asset) => ganAnh(b, asset.local_path)));
};
$("nutKhoAnh").addEventListener("click", moKho);

// Vẽ ở nền: chỉ khóa bài đang vẽ, bài khác vẫn làm được. Ảnh xong luôn nằm trong kho.
function veAnhBai() {
  const b = bai();
  chay(async () => {
    const chu = chuCua(b).trim();
    if (!chu) { $("noiDung").focus(); throw new Error("Viết nội dung trước để ảnh vẽ cho hợp."); }
    const body = await hoiVeAnh({ chu, veLai: Boolean(anhCua(b)) });
    if (!body) return;
    const { ma } = await api("POST", "/api/ve-anh", body);
    nhoVe(b.id, { ma, luc: Date.now() });
    theoVe(b.id);
    veDs();
    if (chon === b.id) $("anhFb").scrollIntoView({ block: "nearest" });
  });
}
// Theo một lượt vẽ tới khi xong, kể cả lượt bắt đầu trước khi tải lại trang.
function theoVe(id) {
  if (ban.has(id)) return;
  if (!suaDuoc(ds.find((b) => b.id === id))) { nhoVe(id, null); return; } // bài đã xoá hoặc đã đăng, ảnh vẫn nằm trong kho
  chay(() => lam(id, DANG_VE, async () => {
    let kq;
    try { kq = await choAnhVe(dangVe[id].ma); } catch (err) {
      if (err.status || err.veHong) nhoVe(id, null); // mất kết nối thì giữ lại để hỏi tiếp
      throw err;
    }
    nhoVe(id, null);
    luuTam(id, { anh: kq.image_ref });
    await luu(ds.find((b) => b.id === id));
    thongBao(kq.canh_bao || "Đã vẽ xong và gắn vào bài. Ảnh cũng được lưu trong kho.");
  }));
}
$("nutVeAnh").addEventListener("click", veAnhBai);

$("nutVeNhap").addEventListener("click", () => chay(async () => {
  const b = bai();
  await lam(b.id, "Đang đưa về Nháp", () => (laChayThu(b)
    ? api("POST", `/api/posts/${b.post_id}/ve-nhap`)
    : api("PATCH", `/api/posts/${b.post_id}`, { status: "Nháp" })));
  thongBao("Đã đưa bài về Nháp. Muốn đăng thì lên lịch lại.");
}));

function chuyenBai(buoc) {
  const den = ds[ds.findIndex((b) => b.id === chon) + buoc];
  if (den) mo(den.id);
}
$("baiTruoc").addEventListener("click", () => chuyenBai(-1));
$("baiSau").addEventListener("click", () => chuyenBai(1));
const vungCuon = document.querySelector(".vung-cuon");
let cuonBai = 0;
vungCuon.addEventListener("wheel", (e) => {
  if (e.ctrlKey || e.altKey || e.target.closest("input, button, video") || !e.deltaY) return;
  const buoc = Math.sign(e.deltaY);
  const oChu = e.target.closest("textarea");
  if (oChu && (buoc > 0
    ? oChu.scrollTop + oChu.clientHeight < oChu.scrollHeight - 2
    : oChu.scrollTop > 0)) return;
  const oRia = buoc > 0
    ? vungCuon.scrollTop + vungCuon.clientHeight >= vungCuon.scrollHeight - 2
    : vungCuon.scrollTop <= 0;
  if (!oRia || Date.now() - cuonBai < 450) return;
  const den = ds[ds.findIndex((b) => b.id === chon) + buoc];
  if (!den) return;
  e.preventDefault();
  cuonBai = Date.now();
  mo(den.id);
}, { passive: false });

$("nutChep").addEventListener("click", () => chay(async () => { await navigator.clipboard.writeText($("noiDung").value); thongBao("Đã chép chữ của bài."); }));

$("nutXoa").addEventListener("click", () => chay(async () => {
  const b = bai();
  if (!(await hoiLai({ tieuDe: "Xoá bài này?", noiDung: b.tieu_de, nut: "Xoá", hinh: "thung-rac" }))) return;
  await lam(b.id, "Đang xoá", async () => { await api("DELETE", `/api/viet/${b.id}`); luuTam(b.id, null); });
  mo(chon);
}));

const ganGioLich = oChonGio($("gioLich"), $("chonGioLich"));
let baiLich = null; // giữ đúng bài lúc mở hộp, kể cả khi danh sách tự tải lại
$("nutLenLich").addEventListener("click", () => {
  baiLich = bai();
  $("loiLich").textContent = "";
  ganGioLich(baiLich.trang_thai === "Đã duyệt" ? baiLich.gio : gioMacDinh());
  $("hopLich").showModal();
});
$("huyLich").addEventListener("click", () => $("hopLich").close());
$("formLich").addEventListener("submit", (e) => {
  e.preventDefault();
  const b = baiLich;
  chay(() => lam(b.id, "Đang lên lịch", async () => {
    try {
      await api("POST", `/api/viet/${b.id}/len-lich`, { noi_dung: chuCua(b), image_ref: anhCua(b), scheduled_at: $("gioLich").value });
    } catch (err) { $("loiLich").textContent = err.message; return; }
    luuTam(b.id, null);
    $("hopLich").close();
    thongBao(`Đã lên lịch ${ngayGio($("gioLich").value.replace("T", " "))}. Tới giờ ứng dụng sẽ tự đăng.`);
  }));
});

$("nutDang").addEventListener("click", () => chay(async () => {
  const b = bai();
  if (!suaDuoc(b)) { await lam(b.id, "Đang gửi", () => api("POST", `/api/viet/${b.id}/viet`)); return; }
  chayThu = (await api("GET", "/api/config")).dry_run; // ứng dụng có thể vừa mở lại ở chế độ khác
  if (!chayThu && !(await hoiLai({
    tieuDe: `Đăng công khai lên ${$("tenTrang").textContent}?`, noiDung: "Mọi người xem Trang sẽ thấy bài này ngay.", nut: "Đăng ngay", lop: "btn-that", hinh: "gui",
  }))) return;
  if (!chuCua(b).trim()) throw new Error("Cần nhập nội dung bài.");
  await lam(b.id, "Đang gửi", async () => {
    await api("POST", `/api/viet/${b.id}/dang`, { noi_dung: chuCua(b), image_ref: anhCua(b) });
    luuTam(b.id, null); // chữ và ảnh giờ nằm trong bài đăng
  });
}));

async function hoiFacebook() {
  await taiTrangThaiFb((fb) => {
    chayThu = fb.dry_run;
    if (fb.ten) { $("tenTrang").textContent = fb.ten; $("chuCai").textContent = fb.ten[0].toUpperCase(); }
    veBai();
  });
}
ganNutFb(() => chay(hoiFacebook));

veBai();
chay(tai);
chay(() => hienCheDo("Tới giờ đã hẹn, ứng dụng sẽ tự đăng lên Fanpage."));
chay(hoiFacebook);
