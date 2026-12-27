import { an, api, capNhatStatusBar, el, ganNutFb, hienCheDo, hoiLai, icon, nhanTrangThai, nutHinh, taiTrangThaiFb, thongBao } from "./chung.js";

const $ = (id) => document.getElementById(id);
const TEN_TRANG_THAI = {
  ok: "Xong", error: "Lỗi", skipped: "Bỏ qua",
  running: "Đang chạy", success: "Thành công", failed: "Có lỗi",
};

let loaiBuoc = {};
let cacQuyTrinh = [];
let quyTrinh = null; // quy trình đang mở, là một phần tử của cacQuyTrinh
let dangTaoMoi = false; // ô tên đang mở để tạo mới hay đổi tên
let dangMo = null; // mã bước đang mở phần sửa
let dangKeo = null; // mã bước đang kéo
let hangLuu = Promise.resolve(true);

const cacBuoc = () => quyTrinh.graph.nodes;

// Lưu lần lượt, để thay đổi sau không bị thay đổi trước ghi đè.
function luu() {
  const { id } = quyTrinh; // giữ lại mã, vì người dùng có thể chuyển quy trình trước khi tới lượt lưu
  const nodes = structuredClone(cacBuoc());
  $("trangThaiLuu").textContent = "Đang lưu...";
  hangLuu = hangLuu.then(async () => {
    try {
      await api("PUT", `/api/workflows/${id}`, { graph: { nodes } });
      $("trangThaiLuu").textContent = "Đã lưu";
      return true;
    } catch (err) {
      $("trangThaiLuu").textContent = "Chưa lưu được";
      thongBao(err.message);
      return false;
    }
  });
  return hangLuu;
}

function doiCho(tu, den) {
  if (tu < 0 || den < 0 || den >= cacBuoc().length || tu === den) return;
  const [buoc] = cacBuoc().splice(tu, 1);
  cacBuoc().splice(den, 0, buoc);
  veCacBuoc();
  luu();
}

function oCauHinh(buoc, truong) {
  const ma = `${buoc.id}-${truong.ten}`;
  const giaTri = buoc.config[truong.ten];
  const ghi = (v) => { buoc.config[truong.ten] = v; luu(); };

  if (truong.kieu === "bool") {
    return el("label", { className: "o-bat" },
      el("input", { type: "checkbox", checked: giaTri, onchange: (e) => ghi(e.target.checked) }), truong.nhan);
  }
  let o;
  if (truong.kieu === "select") {
    o = el("select", { id: ma, onchange: (e) => ghi(e.target.value) },
      ...truong.lua_chon.map((c) => el("option", { value: c.gia_tri, selected: c.gia_tri === giaTri }, c.nhan)));
  } else if (truong.kieu === "number") {
    o = el("input", {
      id: ma, type: "number", value: giaTri, min: truong.nho_nhat, max: truong.lon_nhat, step: 1, required: true,
      onchange: (e) => {
        if (e.target.reportValidity()) ghi(e.target.valueAsNumber);
        else e.target.value = buoc.config[truong.ten];
      },
    });
  } else {
    o = el("input", { id: ma, type: "text", value: giaTri, onchange: (e) => ghi(e.target.value) });
  }
  return el("div", {}, el("label", { htmlFor: ma }, truong.nhan), o);
}

function phanSua(buoc) {
  const loai = loaiBuoc[buoc.type];
  const maTen = `${buoc.id}-ten`;
  return el("div", { className: "buoc-sua" },
    el("div", { className: "note" }, loai.mo_ta),
    el("div", {},
      el("label", { htmlFor: maTen }, "Tên hiển thị"),
      el("input", {
        id: maTen, type: "text", value: buoc.label, maxLength: 120,
        onchange: (e) => { buoc.label = e.target.value.trim() || loai.ten; veCacBuoc(); luu(); },
      })),
    ...loai.truong.map((t) => oCauHinh(buoc, t)));
}

function veBuoc(buoc, i) {
  const xoaDau = () => li.classList.remove("tha-tren", "tha-duoi");
  const nuaDuoi = (e) => {
    const khung = li.getBoundingClientRect();
    return e.clientY > khung.top + khung.height / 2;
  };
  const nut = (hinh, moTa, onclick, them) => nutHinh(hinh, moTa, `bước: ${buoc.label}`, onclick, them);
  const dangSua = dangMo === buoc.id;

  const li = el("li", {
    className: `buoc${buoc.enabled ? "" : " tat"}`,
    ondragover: (e) => {
      if (!dangKeo) return;
      e.preventDefault();
      xoaDau();
      if (dangKeo !== buoc.id) li.classList.add(nuaDuoi(e) ? "tha-duoi" : "tha-tren");
    },
    ondragleave: xoaDau,
    ondrop: (e) => {
      if (!dangKeo) return;
      e.preventDefault();
      const tu = cacBuoc().findIndex((b) => b.id === dangKeo);
      let den = i + (nuaDuoi(e) ? 1 : 0);
      if (tu < den) den -= 1;
      dangKeo = null;
      xoaDau();
      doiCho(tu, den);
    },
  });
  li.append(el("div", {
    className: "buoc-dau",
    draggable: true,
    ondragstart: (e) => {
      dangKeo = buoc.id;
      e.dataTransfer.effectAllowed = "move";
      e.dataTransfer.setData("text/plain", buoc.id);
      li.classList.add("dang-keo");
    },
    ondragend: () => { dangKeo = null; li.classList.remove("dang-keo"); },
  },
  el("span", { className: "tay-keo", "aria-hidden": "true" }, icon("keo")),
  el("span", { className: "so" }, String(i + 1)),
  el("span", { className: "buoc-ten" }, buoc.label),
  el("span", { className: "actions doi-cho", style: "gap: 0; flex-wrap: nowrap" },
    nut("len", "Đưa lên", () => doiCho(i, i - 1), { disabled: i === 0 }),
    nut("xuong", "Đưa xuống", () => doiCho(i, i + 1), { disabled: i === cacBuoc().length - 1 })),
  el("label", { className: "o-bat" }, el("input", {
    type: "checkbox", className: "cong-tac", checked: buoc.enabled, "aria-label": `Bật bước: ${buoc.label}`,
    onchange: (e) => { buoc.enabled = e.target.checked; veCacBuoc(); luu(); },
  }), el("span", {}, buoc.enabled ? "Bật" : "Tắt")),
  nut(dangSua ? "dong" : "but", dangSua ? "Đóng" : "Sửa", () => { dangMo = dangSua ? null : buoc.id; veCacBuoc(); }),
  nut("thung-rac", "Xoá", an(async () => {
    if (!(await hoiLai({ tieuDe: `Xoá bước “${buoc.label}”?`, noiDung: "Bước bị bỏ khỏi quy trình này. Cần thì thêm lại ở ô Thêm bước.", nut: "Xoá bước" }))) return;
    cacBuoc().splice(cacBuoc().indexOf(buoc), 1);
    veCacBuoc();
    luu();
  }))));
  if (dangSua) li.append(phanSua(buoc));
  return li;
}

function veCacBuoc() {
  const bat = cacBuoc().filter((b) => b.enabled).length;
  capNhatStatusBar(`Quy trình “${quyTrinh.name}”: ${bat}/${cacBuoc().length} bước đang bật`);
  $("dsBuoc").replaceChildren(...(cacBuoc().length
    ? cacBuoc().map(veBuoc)
    : [el("li", { className: "note" }, "Chưa có bước nào. Thêm bước bên dưới hoặc khôi phục mặc định.")]));
}

function veNhatKy({ run, logs }) {
  const nhan = (tt) => nhanTrangThai(TEN_TRANG_THAI[tt] || tt);
  $("tomTatLuot").replaceChildren(nhan(run.status), `${run.dry_run ? "Chạy thử" : "Đăng thật"}, bắt đầu ${run.started_at}`,
    run.tom_tat.loi ? `. ${run.tom_tat.loi}` : "");
  $("nhatKy").replaceChildren(...logs.map((x) => el("li", {},
    el("div", { className: "dong-dau" }, el("span", {}, x.output.ten), nhan(x.status)),
    el("p", { className: "doan" }, x.output.thong_bao),
    x.error_message ? el("div", { className: "err-text", style: "white-space: pre-wrap" }, x.error_message) : "",
    x.output.du_lieu.tom_tat ? el("pre", {}, x.output.du_lieu.tom_tat) : "",
    el("details", {},
      el("summary", {}, `Chi tiết (${x.duration_ms} ms)`),
      el("pre", {}, JSON.stringify({ dau_vao: x.input, ket_qua: x.output.du_lieu }, null, 2))))));
}

async function taiCacLuot(chon) {
  const { id } = quyTrinh;
  const { runs } = await api("GET", `/api/workflows/${id}/runs`);
  const data = runs.length ? await api("GET", `/api/runs/${chon || runs[0].id}`) : null;
  if (quyTrinh.id !== id) return; // đã chuyển sang quy trình khác
  $("chonLuot").replaceChildren(...runs.map((r) => el("option", { value: r.id, selected: r.id === chon },
    `#${r.id}, ${r.started_at}, ${r.trigger_type === "schedule" ? "tự chạy" : "bấm tay"}, ${TEN_TRANG_THAI[r.status]}`)));
  if (!runs.length) {
    $("tomTatLuot").textContent = "Chưa có lượt nào. Bấm Chạy thử để xem từng bước.";
    $("nhatKy").replaceChildren();
    return;
  }
  veNhatKy(data);
}

function veOChon() {
  $("chonQuyTrinh").replaceChildren(...cacQuyTrinh.map((w) =>
    el("option", { value: w.id, selected: w.id === quyTrinh.id }, w.name)));
}

// Mã quy trình nằm trên địa chỉ trang, nên tải lại vẫn ở đúng quy trình đang xem.
async function mo(id) {
  quyTrinh = cacQuyTrinh.find((w) => w.id === id) || cacQuyTrinh[0];
  history.replaceState(null, "", `?id=${quyTrinh.id}`);
  dangMo = null;
  $("formTen").hidden = true;
  veOChon();
  veCacBuoc();
  await taiCacLuot();
}

// Lưu nốt thay đổi đang dở. Trả về false nếu vẫn không lưu được.
const luuXong = async () => (await hangLuu) || (await luu());

function moOTen(taoMoi) {
  dangTaoMoi = taoMoi;
  $("nhanTen").textContent = taoMoi ? "Tên quy trình mới" : "Tên mới";
  $("nutLuuTen").textContent = taoMoi ? "Tạo" : "Lưu tên";
  $("tenQuyTrinh").value = taoMoi ? "" : quyTrinh.name;
  $("formTen").hidden = false;
  $("tenQuyTrinh").focus();
}

async function chayThu() {
  $("nutChay").disabled = true;
  try {
    if (!(await luuXong())) return; // không chạy bản cũ khi thay đổi chưa lưu được
    const { id } = quyTrinh;
    const { run_id: ma } = await api("POST", `/api/workflows/${id}/run`, { dry_run: true });
    await taiCacLuot(ma);
    for (;;) {
      const data = await api("GET", `/api/runs/${ma}`);
      if (quyTrinh.id !== id) return; // người dùng đã chuyển sang quy trình khác
      veNhatKy(data);
      if (data.run.status !== "running") break;
      await new Promise((r) => setTimeout(r, 500));
    }
    await taiCacLuot(ma);
  } finally {
    $("nutChay").disabled = false;
  }
}

$("chonQuyTrinh").addEventListener("change", an(async (e) => {
  const id = Number(e.target.value);
  if (!(await luuXong())) { veOChon(); return; }
  await mo(id);
}));
$("nutTaoMoi").addEventListener("click", () => moOTen(true));
$("nutDoiTen").addEventListener("click", () => moOTen(false));
$("nutHuyTen").addEventListener("click", () => { $("formTen").hidden = true; });
$("formTen").addEventListener("submit", an(async (e) => {
  e.preventDefault();
  const name = $("tenQuyTrinh").value;
  if (!(await luuXong())) return;
  if (dangTaoMoi) {
    const { workflow } = await api("POST", "/api/workflows", { name });
    cacQuyTrinh.push(workflow);
    await mo(workflow.id);
    thongBao(`Đã tạo “${workflow.name}”. Bước Hẹn giờ đang tắt nên quy trình chưa tự chạy.`);
  } else {
    quyTrinh.name = (await api("PATCH", `/api/workflows/${quyTrinh.id}`, { name })).workflow.name;
    veOChon();
    $("formTen").hidden = true;
    thongBao("Đã đổi tên.");
  }
}));
$("nutChay").addEventListener("click", an(chayThu));
$("chonLuot").addEventListener("change", an(async (e) => veNhatKy(await api("GET", `/api/runs/${e.target.value}`))));
$("loaiMoi").addEventListener("change", (e) => { $("moTaLoai").textContent = loaiBuoc[e.target.value].mo_ta; });
$("nutThem").addEventListener("click", () => {
  const loai = loaiBuoc[$("loaiMoi").value];
  const id = `node_${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;
  // Đặt vào chỗ hợp lý: sau mọi bước thường đứng trước nó. Không vừa ý thì kéo đi chỗ khác.
  const thuTu = Object.keys(loaiBuoc);
  const sau = cacBuoc().findLastIndex((b) => thuTu.indexOf(b.type) <= thuTu.indexOf(loai.loai));
  cacBuoc().splice(sau + 1, 0, {
    id, type: loai.loai, label: loai.ten, enabled: true,
    config: Object.fromEntries(loai.truong.map((t) => [t.ten, t.mac_dinh])),
  });
  dangMo = id;
  veCacBuoc();
  luu();
});
$("nutMacDinh").addEventListener("click", an(async () => {
  if (!(await hoiLai({ tieuDe: "Khôi phục mặc định?", noiDung: "Mọi thay đổi ở các bước của quy trình này sẽ mất.", nut: "Khôi phục" }))) return;
  await hangLuu;
  quyTrinh.graph = (await api("POST", `/api/workflows/${quyTrinh.id}/mac-dinh`)).workflow.graph;
  hangLuu = Promise.resolve(true);
  $("trangThaiLuu").textContent = "Đã lưu";
  veCacBuoc();
}));

ganNutFb(an(() => taiTrangThaiFb()));
an(async () => {
  hienCheDo().catch((err) => thongBao(err.message));
  taiTrangThaiFb().catch((err) => thongBao(err.message));
  const [loai, wf] = await Promise.all([api("GET", "/api/loai-buoc"), api("GET", "/api/workflows")]);
  loaiBuoc = Object.fromEntries(loai.loai_buoc.map((l) => [l.loai, l]));
  cacQuyTrinh = wf.workflows;
  $("loaiMoi").replaceChildren(...loai.loai_buoc.map((l) => el("option", { value: l.loai }, l.ten)));
  $("moTaLoai").textContent = loai.loai_buoc[0].mo_ta;
  await mo(Number(new URLSearchParams(location.search).get("id")));
})();
