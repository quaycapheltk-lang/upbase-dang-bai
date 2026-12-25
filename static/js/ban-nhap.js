import { an, api, boLoc, el, gioMacDinh, guiFile, hienCheDo, hoiLai, nhanTrangThai, thongBao, tuTaiLai } from "./chung.js";

const $ = (id) => document.getElementById(id);
const CAC_TRANG_THAI = ["Ý tưởng", "AI đang viết", "Chờ duyệt", "Sẵn sàng"];

let cacBanNhap = [];
let cacMau = [];
let mauDangSua = null;

const veTab = boLoc($("boLoc"), CAC_TRANG_THAI, () => veDanhSach());

const mauCua = (draft) => cacMau.find((m) => m.id === draft.prompt_template_id);

// Mẫu đang tắt chỉ hiện khi chính đề bài đó đang dùng nó.
function luaChonMau(dangDung = null) {
  return [el("option", { value: "" }, "Lời dặn mặc định"),
    ...cacMau.filter((m) => m.is_active || m.id === dangDung).map((m) =>
      el("option", { value: m.id, selected: m.id === dangDung }, m.is_active ? m.name : `${m.name} (đang tắt)`))];
}

function suaMau(mau) {
  mauDangSua = mau;
  $("tieuDeFormMau").textContent = mau ? `Sửa mẫu “${mau.name}”` : "Thêm mẫu mới";
  $("nutLuuMau").textContent = mau ? "Lưu mẫu" : "Thêm mẫu";
  $("nutHuyMau").hidden = !mau;
  $("tenMau").value = mau?.name ?? "";
  $("loiDan").value = mau?.system_prompt ?? "";
  $("khungDeBai").value = mau?.user_template ?? "";
  if (mau) $("tenMau").focus();
}

async function taiMau() {
  cacMau = (await api("GET", "/api/templates")).templates;
  const dangChon = Number($("chonMau").value) || null;
  $("chonMau").replaceChildren(...luaChonMau());
  if (cacMau.some((m) => m.id === dangChon && m.is_active)) $("chonMau").value = dangChon;
  $("demMau").textContent = cacMau.length ? `${cacMau.length} mẫu` : "chưa có mẫu nào";
  $("dsMau").replaceChildren(...cacMau.map((m) => el("li", { className: m.is_active ? "" : "tat" },
    el("div", { className: "than-mau" },
      el("strong", {}, m.name),
      el("div", { className: "note" }, m.system_prompt || m.user_template)),
    el("div", { className: "actions" },
      el("label", { className: "o-bat" }, el("input", {
        type: "checkbox", checked: Boolean(m.is_active), "aria-label": `Bật mẫu: ${m.name}`,
        onchange: an(async (e) => {
          await api("PATCH", `/api/templates/${m.id}`, { is_active: e.target.checked });
          await Promise.all([taiMau(), tai()]);
        }),
      }), "Bật"),
      el("button", { type: "button", className: "btn-secondary btn-sm", "aria-label": `Sửa mẫu: ${m.name}`, onclick: () => suaMau(m) }, "Sửa")))));
}

function phanDeBai(draft, loi) {
  const cacO = [oNhap(draft, "brief_title", "Tiêu đề"), oNhap(draft, "brief_input", "Thông tin cho AI", true)];
  const mau = el("select", { id: `mau-${draft.id}` }, ...luaChonMau(draft.prompt_template_id));
  return el("div", {},
    el("p", { className: "note" }, loi ? "AI chưa viết được. Xem lý do ở trên rồi bấm Thử lại." : "Chờ AI viết ở lượt chạy quy trình tới."),
    el("details", { id: `sua-${draft.id}` },
      el("summary", {}, "Sửa đề bài"),
      ...cacO.map((o) => o.khung),
      el("label", { htmlFor: mau.id }, "Mẫu lời nhắc"), mau,
      el("div", { className: "actions", style: "margin-top: 12px" }, el("button", {
        className: "btn-secondary",
        onclick: an(async () => {
          await api("PATCH", `/api/drafts/${draft.id}`, {
            ...Object.fromEntries(cacO.map((o) => [o.cot, o.doc()])), prompt_template_id: $(mau.id).value || null,
          });
          thongBao("Đã lưu đề bài.");
          await tai();
        }),
      }, "Lưu đề bài"))));
}

function oNhap(draft, cot, nhan, nhieuDong) {
  const id = `${cot}-${draft.id}`;
  return {
    khung: el("div", { style: "margin-bottom: 10px" },
      el("label", { htmlFor: id }, nhan),
      el(nhieuDong ? "textarea" : "input", { id, value: draft[cot], ...(nhieuDong ? {} : { type: "text" }) })),
    doc: () => $(id).value,
    cot,
  };
}

function phanDuyet(draft) {
  const cacO = [
    oNhap(draft, "generated_caption", "Caption", true),
    oNhap(draft, "generated_cta", "Lời kêu gọi"),
    oNhap(draft, "generated_hashtags", "Hashtag"),
  ];
  const luu = () => api("PATCH", `/api/drafts/${draft.id}`, Object.fromEntries(cacO.map((o) => [o.cot, o.doc()])));
  const gio = el("input", { type: "datetime-local", id: `gio-${draft.id}`, value: gioMacDinh() });
  const nguoi = el("input", { type: "text", id: `nguoi-${draft.id}`, placeholder: "Tên của bạn" });
  const anh = el("input", { type: "text", id: `anh-${draft.id}`, placeholder: "https://..." });
  const file = el("input", { type: "file", id: `file-${draft.id}`, accept: "image/png,image/jpeg,image/webp,image/gif,.mp4,.mov" });
  return el("div", {},
    ...cacO.map((o) => o.khung),
    el("div", { className: "grid" },
      el("div", {}, el("label", { htmlFor: gio.id }, "Ngày giờ đăng"), gio),
      el("div", {}, el("label", { htmlFor: nguoi.id }, "Người duyệt"), nguoi),
      el("div", {}, el("label", { htmlFor: file.id }, "Ảnh hoặc video từ máy (tuỳ chọn)"), file),
      el("div", {}, el("label", { htmlFor: anh.id }, "Hoặc dán link ảnh, video"), anh)),
    el("div", { className: "actions", style: "margin-top: 12px" },
      el("button", {
        className: "btn-primary",
        onclick: an(async () => {
          await luu();
          const { post } = await api("POST", `/api/drafts/${draft.id}/duyet`, {
            scheduled_at: $(gio.id).value, reviewer: $(nguoi.id).value, image_ref: (await guiFile($(file.id))) || $(anh.id).value,
          });
          thongBao(`Đã duyệt thành bài đăng #${post.id}.`);
          await tai();
        }),
      }, "Duyệt thành bài đăng"),
      el("button", { className: "btn-secondary", onclick: an(async () => { await luu(); thongBao("Đã lưu bản nháp."); }) }, "Lưu sửa đổi"),
      el("button", {
        className: "btn-secondary",
        onclick: an(async () => {
          if (!(await hoiLai({ tieuDe: "Cho AI viết lại?", noiDung: "AI sẽ viết đè lên bản hiện tại ở lượt chạy tới.", nut: "Viết lại", lop: "btn-primary" }))) return;
          await api("POST", `/api/drafts/${draft.id}/viet-lai`);
          await tai();
        }),
      }, "Cho AI viết lại")));
}

function veBanNhap(draft) {
  const loi = draft.review_note.startsWith("[Lỗi AI]");
  const than = { "Chờ duyệt": () => phanDuyet(draft),
    "Sẵn sàng": () => el("p", { style: "white-space: pre-wrap" }, draft.generated_caption),
    "AI đang viết": () => el("p", { className: "note" }, "AI đang viết, trang sẽ tự cập nhật khi xong."),
    "Ý tưởng": () => phanDeBai(draft, loi),
  }[draft.status]();
  return el("section", { className: "card" },
    el("div", { className: "actions", style: "justify-content: space-between; margin-bottom: 8px" },
      el("h2", { style: "margin: 0" }, `#${draft.id} ${draft.brief_title}`),
      nhanTrangThai(draft.status)),
    draft.brief_input ? el("p", { className: "note", style: "white-space: pre-wrap" }, draft.brief_input) : "",
    mauCua(draft) ? el("p", { className: "note" }, `Mẫu lời nhắc: ${mauCua(draft).name}`) : "",
    draft.review_note ? el("p", { className: loi ? "err-text" : "note" }, draft.review_note) : "",
    than,
    el("div", { className: "actions", style: "margin-top: 8px" },
      loi ? el("button", {
        className: "btn-primary btn-sm",
        onclick: an(async () => { await api("POST", `/api/drafts/${draft.id}/viet-lai`); await tai(); }),
      }, "Thử lại") : "",
      draft.status === "AI đang viết" ? "" : el("button", {
        className: "btn-danger btn-sm",
        onclick: an(async () => {
          if (!(await hoiLai({ tieuDe: `Xoá bản nháp #${draft.id}?`, noiDung: "Đề bài và bản AI viết sẽ mất, không lấy lại được.", nut: "Xoá bản nháp" }))) return;
          await api("DELETE", `/api/drafts/${draft.id}`);
          await tai();
        }),
      }, "Xoá")));
}

function veDanhSach() {
  const loc = veTab(cacBanNhap);
  const hien = loc ? cacBanNhap.filter((d) => d.status === loc) : cacBanNhap;
  // Giữ lại những ô người dùng đang gõ dở khi vẽ lại danh sách.
  const dangGo = [...$("dsBanNhap").querySelectorAll("[data-dang-go]")];
  const dangMo = [...$("dsBanNhap").querySelectorAll("details[open]")];
  $("dsBanNhap").replaceChildren(...(hien.length
    ? hien.map(veBanNhap)
    : [el("p", { className: "card trong" }, cacBanNhap.length ? `Không có bản nháp nào ở trạng thái ${loc}.` : "Chưa có đề bài nào. Thêm đề bài đầu tiên ở khung trên.")]));
  for (const o of dangMo) if ($(o.id)) $(o.id).open = true;
  for (const o of dangGo) $(o.id)?.replaceWith(o);
}

async function tai() {
  cacBanNhap = (await api("GET", "/api/drafts")).drafts.reverse();
  veDanhSach();
  clearTimeout(tai.hen);
  if (cacBanNhap.some((d) => d.status === "AI đang viết")) tai.hen = setTimeout(an(tai), 3000);
}

$("dsBanNhap").addEventListener("input", (e) => { e.target.dataset.dangGo = "1"; });

$("formDeBai").addEventListener("submit", an(async (e) => {
  e.preventDefault();
  await api("POST", "/api/drafts", { brief_title: $("tieuDe").value, brief_input: $("thongTin").value, prompt_template_id: $("chonMau").value || null });
  e.target.reset();
  thongBao("Đã thêm đề bài. Sang trang Quy trình và bấm Chạy thử để AI viết.");
  await tai();
}));

$("formMau").addEventListener("submit", an(async (e) => {
  e.preventDefault();
  const noi_dung = { name: $("tenMau").value, system_prompt: $("loiDan").value, user_template: $("khungDeBai").value };
  await (mauDangSua ? api("PATCH", `/api/templates/${mauDangSua.id}`, noi_dung) : api("POST", "/api/templates", noi_dung));
  thongBao(mauDangSua ? "Đã lưu mẫu." : "Đã thêm mẫu. Chọn mẫu này khi tạo đề bài.");
  suaMau(null);
  await taiMau();
  await tai();
}));
$("nutHuyMau").addEventListener("click", () => suaMau(null));

tuTaiLai(tai);
an(async () => {
  hienCheDo().catch((err) => thongBao(err.message));
  await taiMau();
  await tai();
})();
