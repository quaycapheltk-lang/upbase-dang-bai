import { an, api, el, gioMacDinh, hienCheDo, thongBao } from "./chung.js";

const $ = (id) => document.getElementById(id);
const MAU = { "Ý tưởng": "Nháp", "AI đang viết": "Nháp", "Chờ duyệt": "Đã duyệt", "Sẵn sàng": "Đã đăng" };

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
  return el("div", {},
    ...cacO.map((o) => o.khung),
    el("div", { className: "grid" },
      el("div", {}, el("label", { htmlFor: gio.id }, "Ngày giờ đăng"), gio),
      el("div", {}, el("label", { htmlFor: nguoi.id }, "Người duyệt"), nguoi),
      el("div", { className: "full" }, el("label", { htmlFor: anh.id }, "Link ảnh (tuỳ chọn)"), anh)),
    el("div", { className: "actions", style: "margin-top: 12px" },
      el("button", {
        className: "btn-ok",
        onclick: an(async () => {
          await luu();
          const { post } = await api("POST", `/api/drafts/${draft.id}/duyet`, {
            scheduled_at: gio.value, reviewer: nguoi.value, image_ref: anh.value,
          });
          thongBao(`Đã duyệt thành bài đăng #${post.id}.`);
          await tai();
        }),
      }, "Duyệt thành bài đăng"),
      el("button", { className: "btn-secondary", onclick: an(async () => { await luu(); thongBao("Đã lưu bản nháp."); }) }, "Lưu sửa đổi"),
      el("button", {
        className: "btn-secondary",
        onclick: an(async () => {
          if (!confirm("AI sẽ viết đè lên bản hiện tại ở lượt chạy tới. Tiếp tục?")) return;
          await api("POST", `/api/drafts/${draft.id}/viet-lai`);
          await tai();
        }),
      }, "Cho AI viết lại")));
}

function veBanNhap(draft) {
  const loi = draft.review_note.startsWith("[Lỗi AI]");
  const than = { "Chờ duyệt": () => phanDuyet(draft),
    "Sẵn sàng": () => el("p", { style: "white-space: pre-wrap" }, draft.generated_caption),
    "AI đang viết": () => el("p", { className: "note" }, "AI đang viết, tải lại trang sau ít phút."),
    "Ý tưởng": () => el("p", { className: "note" }, loi ? "AI chưa viết được." : "Chờ AI viết ở lượt chạy quy trình tới."),
  }[draft.status]();
  return el("section", { className: "card" },
    el("div", { className: "actions", style: "justify-content: space-between" },
      el("h2", { style: "margin: 0" }, `#${draft.id} ${draft.brief_title}`),
      el("span", { className: `pill s-${MAU[draft.status]}` }, draft.status)),
    draft.brief_input ? el("p", { className: "note", style: "white-space: pre-wrap" }, draft.brief_input) : "",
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
          if (!confirm(`Xoá bản nháp #${draft.id}?`)) return;
          await api("DELETE", `/api/drafts/${draft.id}`);
          await tai();
        }),
      }, "Xoá")));
}

async function tai() {
  const { drafts } = await api("GET", "/api/drafts");
  $("dsBanNhap").replaceChildren(...(drafts.length
    ? drafts.reverse().map(veBanNhap)
    : [el("p", { className: "note" }, "Chưa có đề bài nào.")]));
}

$("formDeBai").addEventListener("submit", an(async (e) => {
  e.preventDefault();
  await api("POST", "/api/drafts", { brief_title: $("tieuDe").value, brief_input: $("thongTin").value });
  e.target.reset();
  thongBao("Đã thêm đề bài. Sang trang Quy trình và bấm Chạy thử để AI viết.");
  await tai();
}));

an(async () => { await Promise.all([hienCheDo(), tai()]); })();
