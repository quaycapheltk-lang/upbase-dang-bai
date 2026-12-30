import { cacThe, ganThaFile, locKho, media, nhanTep, taoLocLoai, theoNgay } from "./kho-anh.js";
import { an, api, capNhatStatusBar, el, ganNutFb, guiFile, hienCheDo, hoiLai, icon, nutHinh, taiTrangThaiFb, thongBao } from "./chung.js";

const $ = (id) => document.getElementById(id);
let tatCa = [];
let theLoc = "";
const loai = taoLocLoai(() => ve());
$("locThe").before(loai.khung);
const thuong = (chu) => chu.toLowerCase();

async function luu(a, doi) {
  Object.assign(a, (await api("PATCH", `/api/assets/${a.id}`, doi)).asset);
  ve();
}

function oThe(a) {
  const them = el("input", { type: "text", className: "them-the", placeholder: "+ thẻ", maxLength: 200, "aria-label": `Thêm thẻ cho ${a.name}` });
  them.setAttribute("list", "dsThe");
  // Lưu khi bấm Enter, chọn gợi ý hoặc rời ô. Enter xong thì con trỏ ở lại để gõ thẻ tiếp theo.
  them.addEventListener("change", an(async () => {
    if (!them.value.trim()) return;
    await luu(a, { the: [...cacThe(a), them.value].join(",") });
  }));
  them.addEventListener("keydown", (e) => {
    if (e.key !== "Enter" || !them.value.trim()) return;
    e.preventDefault();
    them.blur();
    tieuDiem = a.id;
  });
  return el("div", { className: "o-the" },
    ...cacThe(a).map((t) => el("span", { className: "the" }, t,
      el("button", { type: "button", title: "Bỏ thẻ", "aria-label": `Bỏ thẻ ${t} khỏi ${a.name}`, onclick: an(() => luu(a, { the: cacThe(a).filter((x) => x !== t).join(",") })) }, icon("dong")))),
    them);
}
let tieuDiem = null;

function veLocThe() {
  const dem = new Map();
  for (const a of tatCa) for (const t of cacThe(a)) dem.set(thuong(t), { ten: dem.get(thuong(t))?.ten ?? t, so: (dem.get(thuong(t))?.so ?? 0) + 1 });
  if (!dem.has(theLoc)) theLoc = "";
  const ds = [...dem].sort((x, y) => y[1].so - x[1].so);
  $("dsThe").replaceChildren(...ds.map(([, t]) => el("option", { value: t.ten })));
  $("locThe").hidden = !ds.length;
  $("locThe").replaceChildren(...ds.map(([khoa, t]) => el("button", {
    type: "button", className: "gio-chip", "aria-pressed": String(khoa === theLoc),
    onclick: () => { theLoc = khoa === theLoc ? "" : khoa; ve(); },
  }, `${t.ten} (${t.so})`)));
}

function ve() {
  veLocThe();
  const tuKhoa = $("timKho").value.trim();
  const khop = locKho(tatCa, tuKhoa).filter((a) => !theLoc || cacThe(a).some((t) => thuong(t) === theLoc));
  loai.ve(khop);
  const hien = loai.loc(khop);
  const chuaThe = tatCa.filter((a) => !a.product_tag).length;
  $("demKho").textContent = `${tatCa.length} tệp`;
  capNhatStatusBar(`Kho ảnh: ${tatCa.length} tệp${chuaThe ? ` · ${chuaThe} tệp chưa có thẻ` : ""}${hien.length < tatCa.length ? ` · Đang lọc còn ${hien.length}` : ""}`);
  if (!hien.length) {
    $("luoiKhoTrang").replaceChildren(el("p", { className: "note trong-kho" },
      tatCa.length ? loai.trong() : "Kho đang trống. Thả ảnh vào khung phía trên để bắt đầu."));
    return;
  }
  $("luoiKhoTrang").replaceChildren(...theoNgay(hien, (a) => {
    const ten = el("input", { type: "text", className: "ten-anh", value: a.name, title: "Bấm để đổi tên", "aria-label": `Tên tệp #${a.id}` });
    ten.addEventListener("change", an(async () => {
      try { await luu(a, { ten: ten.value }); } catch (err) { ten.value = a.name; throw err; }
    }));
    ten.addEventListener("keydown", (e) => { if (e.key === "Enter") ten.blur(); });
    return el("article", { className: "the-kho the-kho-day-du", "data-ma": a.id },
      el("div", { className: "khung-media-kho" },
        a.local_path ? media(a.local_path, a.name) : el("span", { className: "note" }, "Thiếu tệp"),
        ...nhanTep(a)),
      ten,
      oThe(a),
      el("div", { className: "actions nut-kho" },
        el("button", {
          type: "button", className: "btn-secondary btn-sm",
          onclick: an(async () => {
            await navigator.clipboard.writeText(`#ảnh-${a.id}`);
            thongBao(`Đã chép #ảnh-${a.id}. Dán vào chủ đề để dùng đúng ảnh này.`);
          }),
        }, `Chép #ảnh-${a.id}`),
        nutHinh("thung-rac", "Xoá", `tệp #${a.id}`, an(async () => {
          if (!(await hoiLai({
            tieuDe: `Xoá tệp #${a.id} khỏi kho?`,
            noiDung: `${a.name}\n\nBài trong lịch đã gắn tệp này vẫn giữ ảnh.`,
            nut: "Xoá khỏi kho",
          }))) return;
          await api("DELETE", `/api/assets/${a.id}`);
          thongBao(`Đã xoá tệp #${a.id} khỏi kho.`);
          await tai();
        }))));
  }));
  if (tieuDiem) document.querySelector(`[data-ma="${tieuDiem}"] .them-the`)?.focus();
  tieuDiem = null;
}

async function tai() {
  tatCa = (await api("GET", "/api/assets")).assets;
  ve();
}

const taiLen = an(async (nguon) => {
  const tep = [...nguon.files];
  if (!tep.length) return;
  let xong = 0;
  try {
    for (const f of tep) { await guiFile({ files: [f] }, true, $("theMoi").value); xong += 1; }
    thongBao(`Đã thêm ${xong} tệp vào kho${$("theMoi").value.trim() ? ", kèm thẻ" : ""}.`);
    $("theMoi").value = "";
  } catch (err) {
    throw new Error(tep.length > 1 ? `Đã thêm ${xong}/${tep.length} tệp rồi dừng: ${err.message}` : err.message);
  } finally { await tai(); }
});

$("fileKho").addEventListener("change", async () => {
  await taiLen($("fileKho"));
  $("fileKho").value = "";
});
ganThaFile($("vungTaiKho"), taiLen, true);
$("timKho").addEventListener("input", ve);

ganNutFb(an(() => taiTrangThaiFb()));
an(async () => {
  hienCheDo().catch((err) => thongBao(err.message));
  taiTrangThaiFb().catch((err) => thongBao(err.message));
  await tai();
})();
