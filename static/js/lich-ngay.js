// Cảnh ngày: mọi bài trong ngày xếp trên một trục giờ dọc, sửa tại chỗ thì tự lưu.
import { api, dongHoChay, el, hoiLai, icon, iconChay, guiFile, khungCho, khungChu, thongBao } from "./chung.js";
import { chonTuKho, ganThaFile, laVideo, nutTrenAnh, TEP_NHAN } from "./kho-anh.js";
import { ganLanChuotNgay } from "./lich-lan.js";
import { dm, iconTT, lopTT, nhanTT, tieuDeNgay } from "./lich-chung.js";

function textareaTuGian(props, giaTri) {
  const t = el("textarea", { rows: 1, ...props });
  t.value = giaTri || "";
  const dan = () => { t.style.height = "auto"; t.style.height = `${t.scrollHeight + 2}px`; };
  t.addEventListener("input", dan);
  requestAnimationFrame(dan);
  return t;
}

export function taoCanhNgay(ctx) {
  let iso = null;
  let oDangMoLoiDan = ""; // "viet" | "ve" | ""
  let chuLoiDan = "";
  let doiLich = null;        // ô Đổi lịch đang mở: { khoa, ngay, gio }, giữ qua các lần vẽ lại
  let chuKy = "";           // dấu của dữ liệu đang hiện, không đổi thì không vẽ lại
  let choVe = false;        // có dữ liệu mới nhưng người dùng đang gõ hoặc đang bấm
  let dangNhan = false;
  let soDangLuu = 0;
  let dangLuu = Promise.resolve(true); // các lần tự lưu nối đuôi nhau; nút Duyệt chờ lưu xong
  const loiLuuTheoNgay = new Map();
  const taiTruoc = new Set();
  const dangMo = new Set();  // bài đang mở phần "Chỉnh bài" hoặc xem hết chữ, giữ qua các lần vẽ lại
  let hoatCanhDangChay = null, henRa = null, huongRa = 1;

  function layMucNgay(ngay = iso) {
    return (ctx.mucTheoNgay().get(ngay) || []).slice().sort((a, b) => a.gio.localeCompare(b.gio));
  }

  function oConTroDangGo() {
    const a = document.activeElement;
    return a && document.getElementById("khungChiTiet")?.contains(a) && (a.tagName === "TEXTAREA" || a.tagName === "INPUT");
  }

  const kyHieu = () => JSON.stringify([iso, layMucNgay()]);

  function veLaiKhiRanh() {
    if (!iso || henRa) return;
    if (kyHieu() === chuKy) { choVe = false; return; }
    if (dangNhan || oConTroDangGo() || soDangLuu > 0) { choVe = true; return; }
    const khung = document.getElementById("khungChiTiet");
    const cuon = khung.scrollTop;
    ve();
    khung.scrollTop = cuon;
  }

  // Tự lưu: ghi nền, giữ nguyên ô đang mở. Chỉ vẽ lại nếu bài đổi trạng thái.
  function tuLuu(m, thayDoi, loiNhan = "Đã lưu", giuLoi = true) {
    const luc = iso, cu = m.trang_thai;
    const cot = Object.keys(thayDoi);
    soDangLuu++;
    dangLuu = dangLuu.then(async () => {
      try {
        const { muc } = await api("PATCH", `/api/ke-hoach/ngay/${m.ngay_id}`, thayDoi);
        for (const k of cot) loiLuuTheoNgay.get(m.ngay_id)?.delete(k);
        Object.assign(m, muc);
        const cungBai = iso === luc && muc.ngay === luc && muc.trang_thai === cu;
        if (cungBai) choVe = false;
        ctx.thayMuc(muc, cungBai);
        if (cungBai) {
          chuKy = kyHieu();
        }
        thongBao(cu === "da_duyet" && muc.trang_thai === "cho_duyet" ? "Đã lưu. Bài về Chờ duyệt." : loiNhan);
        return true;
      } catch (err) {
        if (giuLoi) {
          const loi = loiLuuTheoNgay.get(m.ngay_id) || new Map();
          for (const k of cot) loi.set(k, err.message);
          loiLuuTheoNgay.set(m.ngay_id, loi);
        }
        thongBao(err.message);
        return false;
      }
      finally {
        soDangLuu = Math.max(0, soDangLuu - 1);
        if (soDangLuu === 0 && choVe) hoi();
      }
    });
    return dangLuu;
  }

  async function choLuuNgay(ngayId) {
    await dangLuu;
    const loi = loiLuuTheoNgay.get(ngayId)?.values().next().value;
    if (loi) thongBao(`Hãy sửa phần chưa lưu của ngày này. ${loi}`);
    return !loi;
  }

  function luuChu(m, cot, giaTri) {
    if (giaTri.trim() === (m[cot] || "").trim()) loiLuuTheoNgay.get(m.ngay_id)?.delete(cot);
    else tuLuu(m, { [cot]: giaTri });
  }

  function dangLoiDan(ngayId, loai) {
    const khoa = `${loai}:${ngayId}`;
    if (oDangMoLoiDan !== khoa) return "";
    const o = el("input", {
      type: "text", maxlength: 1000, value: chuLoiDan,
      placeholder: loai === "viet" ? "Ví dụ: viết gọn hơn, nhắc tới giờ tan làm" : "Ví dụ: nền ấm hơn, bỏ bớt chữ trên ảnh",
      "aria-label": "Dặn ngắn cho lần làm lại",
      oninput: () => { chuLoiDan = o.value; },
    });
    const gui = el("button", {
      type: "button", className: "btn-primary btn-sm",
      onclick: async (e) => {
        const b = e.currentTarget;
        b.disabled = true;
        try {
          if (!await choLuuNgay(ngayId)) { b.disabled = false; return; }
          const m = await api("POST", `/api/ke-hoach/ngay/${ngayId}/${loai === "viet" ? "viet-lai" : "ve-lai"}`, { loi_dan: o.value });
          oDangMoLoiDan = "";
          chuLoiDan = "";
          ctx.thayMuc(m.muc);
          thongBao(loai === "viet" ? "Đang viết lại bài này." : "Đang vẽ lại ảnh.");
        } catch (err) { thongBao(err.message); b.disabled = false; }
      },
    }, "Gửi dặn");
    o.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); gui.click(); } });
    setTimeout(() => o.focus(), 0);
    return el("div", { className: "loi-dan-tai-cho" }, o, gui, el("button", { type: "button", className: "btn-nhat btn-sm", onclick: () => { oDangMoLoiDan = ""; chuLoiDan = ""; ve(); } }, "Huỷ"));
  }

  function cacOY(m) {
    const khoa = m.trang_thai !== "chot_y";
    const oNhap = (ten, cot, readonly) => {
      const ta = textareaTuGian({ "aria-label": ten, readOnly: readonly }, m[cot] || "");
      if (!readonly) ta.addEventListener("blur", () => luuChu(m, cot, ta.value));
      return el("div", { className: "truong-y" }, el("label", {}, ten), ta);
    };
    return [
      oNhap("Chủ đề", "chu_de", khoa), oNhap("Góc viết", "goc", khoa), oNhap("Cảnh trong ảnh", "canh", khoa),
      oNhap("Chữ trên ảnh", "chu_tren_anh", khoa), oNhap("Dặn dò", "dan_do", false),
      el("label", { className: "o-bat" }, el("input", { type: "checkbox", checked: Boolean(m.dac_biet), onchange: (e) => tuLuu(m, { dac_biet: e.currentTarget.checked }) }), "Ngày đặc biệt"),
    ];
  }

  // Nút chính theo trạng thái. Mỗi bài chỉ có một việc nổi bật nhất.
  function nutChinh(m) {
    if (m.ngay_id === null) {
      return m.trang_thai === "da_dang" ? [] : [el("a", { className: "btn-link btn-secondary btn-sm", href: `/bai-dang?tim=${encodeURIComponent(m.chu_de || "")}` }, icon("but"), m.can_duyet ? "Xem và duyệt ở trang Bài đăng" : "Sửa ở trang Bài đăng")];
    }
    if (m.trang_thai === "cho_duyet" && !m.qua_gio) {
      return [el("button", {
        type: "button", className: "btn-that btn-sm",
        onclick: async (e) => {
          const b = e.currentTarget;
          b.disabled = true;
          try {
            if (!await choLuuNgay(m.ngay_id)) { b.disabled = false; return; }
            const kq = await api("POST", `/api/ke-hoach/ngay/${m.ngay_id}/duyet`);
            ctx.thayMuc(kq.muc);
            if (layMucNgay().some((x) => x.can_duyet)) { thongBao("Đã duyệt bài này."); return; }
            const keTiep = ctx.timNgayChoDuyetKeTiep(iso, m.ke_hoach_id);
            thongBao(keTiep ? "Đã duyệt bài. Sang ngày chờ duyệt kế tiếp." : "Đã duyệt bài này. Không còn bài nào chờ duyệt.");
            if (keTiep && keTiep !== iso) ctx.chuyenNgay(keTiep, 1);
          } catch (err) { thongBao(err.message); b.disabled = false; }
        },
      }, "Duyệt bài này")];
    }
    if (m.trang_thai === "da_duyet") {
      return [el("button", {
        type: "button", className: "btn-secondary btn-sm",
        onclick: async (e) => {
          e.currentTarget.disabled = true;
          try { const kq = await api("POST", `/api/ke-hoach/ngay/${m.ngay_id}/bo-duyet`); ctx.thayMuc(kq.muc); }
          catch (err) { thongBao(err.message); ve(); }
        },
      }, "Bỏ duyệt")];
    }
    if (m.trang_thai !== "loi" && !m.qua_gio) return [];
    const nut = [];
    if (m.noi_dung) { // bài đã viết xong, thường chỉ lỡ giờ đăng
      const ngayMoi = el("input", { type: "date", value: iso < ctx.homNay() ? ctx.homNay() : iso, min: ctx.homNay(), "aria-label": "Ngày đăng lại" });
      const gioMoi = el("input", { type: "time", value: m.gio || "09:00", "aria-label": "Giờ đăng lại" });
      nut.push(ngayMoi, gioMoi, el("button", {
        type: "button", className: "btn-primary btn-sm",
        onclick: async (e) => {
          const b = e.currentTarget;
          b.disabled = true;
          let daDoi = false;
          try {
            if (!await choLuuNgay(m.ngay_id)) { b.disabled = false; return; }
            await api("PATCH", `/api/ke-hoach/ngay/${m.ngay_id}`, { ngay: ngayMoi.value, gio: gioMoi.value });
            daDoi = true;
            await api("POST", `/api/ke-hoach/ngay/${m.ngay_id}/duyet`);
            thongBao("Đã đổi giờ và duyệt bài.");
            await ctx.taiLai();
            if (ngayMoi.value && ngayMoi.value !== iso) ctx.chuyenNgay(ngayMoi.value, 1);
          } catch (err) {
            thongBao(err.message);
            if (daDoi) await ctx.taiLai().catch(() => {});
            b.disabled = false;
          }
        },
      }, m.qua_gio ? "Đổi giờ và duyệt" : "Đổi giờ và duyệt lại"));
    }
    if (m.post_id === null && m.trang_thai === "loi") {
      nut.push(el("button", {
        type: "button", className: "btn-secondary btn-sm",
        onclick: async (e) => {
          const b = e.currentTarget;
          b.disabled = true;
          try { await api("POST", `/api/ke-hoach/${m.ke_hoach_id}/chay-tiep`); thongBao("Đang làm lại bài này."); await ctx.taiLai(); }
          catch (err) { thongBao(err.message); b.disabled = false; }
        },
      }, "Làm lại bài"));
    }
    return nut;
  }

  function nutLamLai(m) {
    if (m.ngay_id === null || ["len_y", "chot_y", "da_dang"].includes(m.trang_thai)) return [];
    const batLoiDan = async (loai) => {
      if (!await choLuuNgay(m.ngay_id)) return;
      const k = `${loai}:${m.ngay_id}`;
      if (oDangMoLoiDan !== k) chuLoiDan = "";
      oDangMoLoiDan = oDangMoLoiDan === k ? "" : k;
      ve();
    };
    const styles = ctx.dotCua(m)?.styles || [];
    const chonStyle = el("select", {
      "aria-label": "Style ảnh của bài này",
      onchange: () => tuLuu(m, { style_id: chonStyle.value }, "Đã đổi style. Bấm Vẽ lại ảnh để áp dụng."),
    }, ...styles.map((x) => el("option", { value: x.id }, x.ten)));
    chonStyle.value = m.style_id || "";
    return [
      el("div", { className: "hang-lam-lai" },
        el("button", { type: "button", className: "btn-secondary btn-sm", onclick: () => batLoiDan("viet") }, "Viết lại"),
        el("button", { type: "button", className: "btn-secondary btn-sm", onclick: () => batLoiDan("ve") }, "Vẽ lại ảnh"),
        styles.length > 1 ? chonStyle : ""),
      dangLoiDan(m.ngay_id, "viet"), dangLoiDan(m.ngay_id, "ve"),
    ];
  }

  function khoiChinh(m) {
    if (m.ngay_id === null || m.trang_thai === "da_dang") return "";
    const khoa = `chinh:${m.ngay_id}`;
    return el("details", {
      className: "chinh-bai", open: dangMo.has(khoa) || m.trang_thai === "chot_y",
      ontoggle: (e) => { if (e.currentTarget.open) dangMo.add(khoa); else dangMo.delete(khoa); },
    }, el("summary", {}, m.trang_thai === "chot_y" ? "Ý của bài này" : "Chỉnh bài"), ...nutLamLai(m).filter(Boolean), ...cacOY(m));
  }

  function chuBai(m) {
    if (m.ngay_id !== null && !["da_dang", "len_y", "chot_y"].includes(m.trang_thai) && (m.noi_dung || m.trang_thai !== "viet")) {
      const ta = textareaTuGian({ className: "chu-bai", "aria-label": "Nội dung bài", placeholder: "Chưa có nội dung" }, m.noi_dung || "");
      ta.addEventListener("blur", () => luuChu(m, "noi_dung", ta.value));
      return ta;
    }
    if (!m.noi_dung) return "";
    const khoa = `chu:${m.ngay_id}:${m.post_id}`;
    const chu = el("p", { className: `chu-bai${dangMo.has(khoa) ? "" : " thu-gon"}` }, m.noi_dung);
    if (m.noi_dung.length < 320 && m.noi_dung.split("\n").length <= 6) { chu.classList.remove("thu-gon"); return chu; }
    const nut = el("button", {
      type: "button", className: "btn-nhat btn-sm nut-xem-het",
      onclick: () => { const mo = chu.classList.toggle("thu-gon"); if (mo) dangMo.delete(khoa); else dangMo.add(khoa); nut.textContent = mo ? "Xem hết" : "Thu gọn"; },
    }, dangMo.has(khoa) ? "Thu gọn" : "Xem hết");
    return el("div", {}, chu, nut);
  }

  const doiAnhDuoc = (m) => m.ngay_id !== null && !m.dang_lam && !["len_y", "chot_y", "viet", "da_dang"].includes(m.trang_thai);

  async function doiAnh(m, ref) {
    if (!await choLuuNgay(m.ngay_id)) throw new Error("Hãy sửa phần chưa lưu của bài này trước.");
    const daDuyet = m.trang_thai === "da_duyet";
    const { muc } = await api("PATCH", `/api/ke-hoach/ngay/${m.ngay_id}`, { image_ref: ref });
    ctx.thayMuc(muc);
    thongBao(`Đã gắn ${laVideo(ref) ? "video" : "ảnh"} vào bài.${daDuyet && muc.trang_thai === "cho_duyet" ? " Bài về Chờ duyệt." : ""}${m.image_ref ? " Tệp cũ vẫn ở trong kho." : ""}`);
  }

  async function taiAnhTuMay(m, nguon) {
    if (!nguon.files.length) return;
    try {
      thongBao(`Đang tải ${nguon.files[0].name}...`);
      await doiAnh(m, await guiFile(nguon));
    } catch (err) { thongBao(err.message); }
  }

  // Đổi ảnh hoặc video ngay trên bài: lấy từ kho hay từ máy đều được, tệp mới cũng tự vào kho.
  function khungAnh(m) {
    const anh = anhBai(m);
    if (!doiAnhDuoc(m)) return anh;
    const tep = el("input", { type: "file", hidden: true, accept: TEP_NHAN, "aria-label": "Tải ảnh hoặc video từ máy", onchange: async () => { await taiAnhTuMay(m, tep); tep.value = ""; } });
    const nut = nutTrenAnh({
      "Chọn từ kho": () => chonTuKho((asset) => doiAnh(m, asset.local_path)).catch((err) => thongBao(err.message)),
      "Tải từ máy": () => tep.click(),
    });
    return el("div", { className: `khung-anh-bai${anh ? "" : " chua-co"}` }, anh || el("p", { className: "note" }, "Bài chưa có ảnh hoặc video. Kéo thả một tệp vào đây cũng được."), nut, tep);
  }

  function anhBai(m) {
    if (!m.image_ref) {
      if (m.trang_thai !== "ve") return "";
      return el("div", { className: "anh-bai cho-anh" }, m.dang_lam ? khungCho("Đang vẽ ảnh", "Đợi chút nhé, thường một đến hai phút.", m.lam_tu * 1000) : "Ảnh sẽ hiện ở đây");
    }
    const src = /^https?:\/\//i.test(m.image_ref) ? m.image_ref : `/uploads/${encodeURIComponent(m.image_ref)}`;
    if (laVideo(m.image_ref)) return el("div", { className: "anh-bai" }, el("video", { src, controls: true, preload: "metadata" }));
    return el("button", {
      type: "button", className: "anh-bai", "aria-label": "Xem ảnh to",
      onclick: () => {
        const hop = el("dialog", { className: "hop-anh-to", onclick: () => hop.close(), onclose: () => hop.remove() }, el("img", { src, alt: m.chu_de || "Ảnh bài đăng" }));
        document.body.append(hop);
        hop.showModal();
      },
    }, el("img", { src, alt: m.chu_de || "Ảnh bài đăng" }));
  }

  // Phần khách sẽ thấy, xếp như một bài Facebook: tên Trang, chữ, rồi ảnh hết bề ngang.
  function baiFacebook(m) {
    const chu = m.dang_lam && m.trang_thai === "viet" && !m.noi_dung ? khungChu(4) : chuBai(m);
    const anh = khungAnh(m);
    if (!chu && !anh) return "";
    const ten = ctx.tenTrang();
    const bai = el("div", { className: "bai-facebook" },
      el("div", { className: "dau-trang-fb" },
        el("span", { className: "anh-trang-fb", "aria-hidden": "true" }, ten[0].toUpperCase()),
        el("div", {}, el("b", { className: "ten-trang-fb" }, ten), el("small", {}, `${dm(iso)}${m.gio ? ` lúc ${m.gio}` : ""}`))),
      chu ? el("div", { className: "chu-fb" }, chu) : "",
      anh);
    if (doiAnhDuoc(m)) ganThaFile(bai, (nguon) => taiAnhTuMay(m, nguon));
    return bai;
  }

  // Bài thử và bài chưa kịp lấy số thì nói thẳng là chưa có, không hiện số 0.
  function soLieu(m) {
    if (m.trang_thai !== "da_dang") return "";
    if (!m.so_lieu) return el("span", { className: "so-bai note" }, m.chay_thu ? "Bài thử, chưa có số liệu" : "Chưa có số liệu");
    const so = (n) => el("b", {}, Number(n || 0).toLocaleString("vi-VN"));
    const { views, reactions, comments, shares } = m.so_lieu;
    return el("span", { className: "so-bai", title: `${reactions || 0} cảm xúc, ${comments || 0} bình luận, ${shares || 0} chia sẻ` },
      views === null ? "" : el("span", {}, so(views), " lượt xem"), el("span", {}, so((reactions || 0) + (comments || 0) + (shares || 0)), " tương tác"));
  }

  // Ô giờ của trình duyệt có khi hiện AM/PM, nên dùng ô chữ 24 giờ: "8", "8h30", "0830", "8:30" đều hiểu.
  function docGio(chu) {
    const k = /^(\d{1,2})(?:\s*[:hg.]?\s*(\d{2}))?\s*[hg]?$/i.exec(chu.trim());
    if (!k || Number(k[1]) > 23 || Number(k[2] || 0) > 59) return "";
    return `${k[1].padStart(2, "0")}:${k[2] || "00"}`;
  }

  // Dời bài sang ngày giờ khác, chữ, ảnh và trạng thái duyệt giữ nguyên. Bài lỡ giờ của đợt đã có nút Đổi giờ và duyệt.
  const khoaLich = (m) => `${m.ngay_id}:${m.post_id}`;
  const doiLichDuoc = (m) => !m.dang_lam && !["da_dang", "loi"].includes(m.trang_thai) && !(m.qua_gio && m.ngay_id !== null);

  function nutDoiLich(m) {
    if (!doiLichDuoc(m)) return [];
    const mo = doiLich?.khoa === khoaLich(m);
    return [el("button", {
      type: "button", className: "btn-secondary btn-sm", "aria-expanded": String(mo),
      onclick: () => {
        doiLich = mo ? null : { khoa: khoaLich(m), ngay: iso < ctx.homNay() ? ctx.homNay() : iso, gio: m.gio || "09:00" };
        ve();
        document.querySelector(".o-doi-lich")?.scrollIntoView({ block: "nearest" });  // ảnh cao thì ô này nằm dưới mép màn
      },
    }, icon("dong-ho"), "Đổi lịch")];
  }

  function oDoiLich(m) {
    if (doiLich?.khoa !== khoaLich(m) || !doiLichDuoc(m)) return "";
    const chon = doiLich;
    const ngay = el("input", { type: "date", value: chon.ngay, min: ctx.homNay(), "aria-label": "Ngày đăng mới", oninput: () => { chon.ngay = ngay.value; } });
    const gio = el("input", { type: "text", inputMode: "numeric", maxLength: 5, value: chon.gio, "aria-label": "Giờ đăng mới, kiểu 24 giờ", oninput: () => { chon.gio = gio.value; } });
    const luu = el("button", {
      type: "button", className: "btn-primary btn-sm",
      onclick: async () => {
        const gioMoi = docGio(gio.value), ngayMoi = ngay.value;
        if (!ngayMoi) { thongBao("Hãy chọn ngày đăng."); return; }
        if (!gioMoi) { thongBao("Gõ giờ kiểu 24 giờ, ví dụ 08:30 hoặc 20:00."); return; }
        // Bài đã duyệt mà dời về giờ đã qua sẽ bị đăng ngay, nên chặn từ đây.
        if (new Date(`${ngayMoi}T${gioMoi}`) <= new Date()) { thongBao("Đã qua giờ đăng, hãy chọn giờ muộn hơn."); return; }
        // Mỗi đợt một bài một ngày: ngày mới đã có bài của cùng đợt thì hỏi đổi chỗ.
        const kia = m.ngay_id !== null && ngayMoi !== iso && layMucNgay(ngayMoi).find((x) => x.ke_hoach_id === m.ke_hoach_id);
        if (kia && !(await hoiLai({
          tieuDe: "Đổi chỗ hai bài?", nut: "Đổi chỗ", lop: "btn-primary",
          noiDung: `Ngày ${dm(ngayMoi)} đã có bài "${kia.chu_de}" của cùng đợt. Bài đó sẽ chuyển về ${kia.gio} ngày ${dm(iso)}.`,
        }))) return;
        luu.disabled = true;
        try {
          if (m.ngay_id === null) await api("PATCH", `/api/posts/${m.post_id}`, { scheduled_at: `${ngayMoi} ${gioMoi}` });
          else {
            if (!await choLuuNgay(m.ngay_id)) { luu.disabled = false; return; }
            await api("PATCH", `/api/ke-hoach/ngay/${m.ngay_id}`, { ngay: ngayMoi, gio: gioMoi, doi_cho: Boolean(kia) });
          }
          doiLich = null;
          await ctx.taiLai();
          const trung = layMucNgay(ngayMoi).some((x) => x.gio === gioMoi && khoaLich(x) !== khoaLich(m));
          thongBao(`Đã dời bài sang ${gioMoi} ngày ${dm(ngayMoi)}.${trung ? " Giờ này đang có bài khác, nên chọn giờ lệch ra." : ""}`);
          if (ngayMoi !== iso) ctx.chuyenNgay(ngayMoi, ngayMoi > iso ? 1 : -1); else ve();
        } catch (err) { thongBao(err.message); luu.disabled = false; }
      },
    }, "Lưu lịch mới");
    gio.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); luu.click(); } });
    return el("div", { className: "hang-nut o-doi-lich" }, ngay, gio, luu,
      el("button", { type: "button", className: "btn-nhat btn-sm", onclick: () => { doiLich = null; ve(); } }, "Huỷ"));
  }

  function mocGio(m) {
    if (m.ngay_id === null || m.trang_thai === "da_dang") return el("b", { className: "moc-gio" }, m.gio || "");
    const inp = el("input", { type: "text", inputMode: "numeric", maxLength: 5, className: "moc-gio", value: m.gio || "09:00", "aria-label": "Giờ đăng, bấm để đổi", title: "Bấm để đổi giờ" });
    inp.addEventListener("change", async () => {
      const gio = docGio(inp.value);
      if (!gio) { thongBao("Gõ giờ kiểu 24 giờ, ví dụ 08:30 hoặc 20:00."); inp.value = m.gio; return; }
      inp.value = gio;
      if (gio === m.gio) return;
      if (!await tuLuu(m, { gio: inp.value, ngay: iso }, "Đã đổi giờ đăng.", false)) inp.value = m.gio;
    });
    return inp;
  }

  // Dòng báo nhẹ: AI đang làm thật, đang xếp hàng, chờ có lượt lại, hay đợt đang tạm dừng.
  function baoTienDo(m) {
    if (m.trang_thai === "chot_y") return el("p", { className: "note" }, "Sửa ý bên dưới, rồi ra lịch bấm Viết và vẽ.");
    if (m.trang_thai !== "viet" && m.trang_thai !== "ve") return "";
    const viet = m.trang_thai === "viet";
    if (m.dang_lam) {
      return viet ? el("p", { className: "bao-lam", role: "status" }, iconChay(), "AI đang viết bài này, đợi chút nhé.", dongHoChay(m.lam_tu * 1000))
        : el("p", { className: "bao-lam", role: "status" }, iconChay(), "Chữ xong rồi, AI đang vẽ ảnh.");
    }
    const viec = viet ? "viết" : "vẽ ảnh";
    if (ctx.dotCua(m)?.trang_thai === "tam_dung") return el("p", { className: "note" }, `Đợt đang tạm dừng, bài này chưa ${viec}. Ra lịch bấm Chạy tiếp để làm tiếp.`);
    if (m.hen_lai && new Date(m.hen_lai.replace(" ", "T")) > new Date()) return el("p", { className: "note" }, `AI sẽ tự thử lại lúc ${m.hen_lai.slice(11, 16)}.`);
    return el("p", { className: "note" }, `Đang xếp hàng chờ ${viec}, tới lượt AI sẽ tự làm.`);
  }

  // Bài đã xong nhưng chưa ai duyệt: nói rõ là chưa đăng và hạn duyệt.
  function baoDuyet(m) {
    if (!m.can_duyet) return "";
    const [lop, hinh, chu] = m.qua_gio
      ? [" qua-gio", "canh-bao", `Đã qua ${m.gio} mà chưa duyệt nên bài không đăng. ${m.ngay_id === null ? "Bấm Đổi lịch để chọn giờ mới." : "Chọn giờ mới rồi duyệt."}`]
      : ["", "mat", `Bài đang chờ duyệt. Duyệt trước ${m.gio} ${iso === ctx.homNay() ? "hôm nay" : `ngày ${dm(iso)}`} thì bài mới tự đăng.`];
    return el("p", { className: `bao-duyet${lop}` }, icon(hinh), chu);
  }

  function moc(m) {
    const loi = m.trang_thai === "loi" ? m.loi || "Bài bị lỗi khi dựng." : m.loi && !m.canh_bao?.includes(m.loi) && !m.loi.includes("Chạy thử") ? m.loi : "";
    const nut = [...nutChinh(m), ...nutDoiLich(m)];
    const lienKet = m.trang_thai === "da_dang" && !m.chay_thu && m.post_url;
    return el("li", { className: `moc${m.dang_lam ? " dang-lam" : m.qua_gio ? " qua-gio" : m.can_duyet ? " can-duyet" : ""}`, style: `--mau-dot:${ctx.mauCua(m)}` },
      mocGio(m),
      el("article", { className: "the-bai", "aria-label": m.chu_de || "Bài đăng" },
        el("header", { className: "dau-bai" },
          el("span", { className: "nhan-dot" }, el("i", { className: "cham-dot", style: "background:var(--mau-dot)" }), ctx.tenDot(m)),
          el("span", { className: `muc-tt ${lopTT(m)}` }, iconTT(m), nhanTT(m)),
          soLieu(m),
          lienKet ? el("a", { className: "btn-link btn-nhat nut-hinh btn-sm nut-toi-bai", href: m.post_url, target: "_blank", rel: "noopener", title: "Tới bài trên Facebook", "aria-label": "Tới bài trên Facebook" }, icon("mo-ngoai")) : ""),
        el("div", { className: "ghi-noi-bo" },
          el("h3", {}, m.chu_de || "(Chưa đặt tên)"),
          m.canh_bao ? el("p", { className: "canh-bao-bai" }, icon("canh-bao"), m.canh_bao) : "",
          loi ? el("p", { className: "err-text" }, loi) : "",
          baoTienDo(m),
          baoDuyet(m)),
        baiFacebook(m),
        nut.length ? el("div", { className: "hang-nut" }, ...nut) : "",
        oDoiLich(m),
        khoiChinh(m)));
  }

  function ve() {
    const khung = document.getElementById("khungChiTiet");
    if (!iso) return;
    chuKy = kyHieu();
    choVe = false;
    const ds = layMucNgay();
    const soLam = ds.filter((m) => m.dang_lam).length;
    const soDuyet = ds.filter((m) => m.can_duyet).length;
    const dip = ctx.dipCua(iso);
    const conDang = iso >= ctx.homNay();
    const nutThem = (lop, chu) => el("a", { className: `btn-link ${lop} btn-sm`, href: `/ke-hoach?ngay=${iso}` }, icon("them"), chu);

    khung.replaceChildren(el("div", { className: "ruot-chi-tiet" },
      el("div", { className: "dau-chi-tiet" },
        el("div", { className: "tieu-de-ngay" },
          el("h2", {}, tieuDeNgay(iso)),
          dip ? el("span", { className: "nhan-dip" }, icon("sao"), dip) : "",
          ds.length ? el("span", { className: "note" }, `${ds.length} bài`) : "",
          soLam ? el("span", { className: "muc-tt tt-chay" }, iconChay(), `AI đang làm ${soLam} bài`) : "",
          soDuyet ? el("span", { className: "muc-tt tt-duyet" }, icon("mat"), `${soDuyet} bài chờ duyệt`) : ""),
        el("div", { className: "dieuhuong-ngay" },
          ds.length && conDang ? nutThem("btn-secondary", "Thêm bài") : "",
          el("button", { type: "button", className: "btn-nhat btn-sm", onclick: () => ctx.chuyenNgay(ctx.themNgayISO(iso, -1), -1), "aria-label": "Ngày trước" }, icon("trai"), "Trước"),
          el("button", { type: "button", className: "btn-nhat btn-sm", onclick: () => ctx.chuyenNgay(ctx.themNgayISO(iso, 1), 1), "aria-label": "Ngày sau" }, "Sau", icon("phai")))),
      ds.length
        ? el("ol", { className: "truc-gio" }, ...ds.map(moc))
        : el("div", { className: "ngay-trong-chi-tiet" },
          el("p", {}, "Ngày này chưa có bài nào."),
          conDang ? nutThem("btn-that", "Lên bài cho ngày này") : el("span", { className: "note" }, "Ngày đã qua."))));
  }

  function taiTruocAnhKe(ngay) {
    for (const d of [ctx.themNgayISO(ngay, -1), ctx.themNgayISO(ngay, 1)]) {
      for (const m of layMucNgay(d)) {
        if (m.image_ref && !taiTruoc.has(m.image_ref) && !m.image_ref.startsWith("http") && !laVideo(m.image_ref)) {
          taiTruoc.add(m.image_ref);
          const im = new Image();
          im.src = `/uploads/${encodeURIComponent(m.image_ref)}`;
        }
      }
    }
  }

  // Rời ô đang gõ trước khi đổi ngày để phần vừa gõ được lưu.
  function roiONhap() { if (oConTroDangGo()) document.activeElement.blur(); }

  function chuyen(ngayMoi, huong = 1, khoiTao = false) {
    roiONhap();
    const cu = iso;
    iso = ngayMoi;
    doiLich = null;
    oDangMoLoiDan = "";
    chuLoiDan = "";
    huongRa = huong >= 0 ? 1 : -1;
    taiTruocAnhKe(iso);
    const khung = document.getElementById("khungChiTiet");
    if (henRa && !khoiTao) return; // bài cũ đang lùi ra; lát nữa hiện luôn ngày mới nhất
    clearTimeout(henRa);
    henRa = null;
    hoatCanhDangChay?.cancel();
    hoatCanhDangChay = null;
    if (khoiTao || !cu || cu === ngayMoi || ctx.giamChuyenDong()) {
      ve();
      khung.scrollTop = 0;
    } else {
      const cuNoi = khung.querySelector(".ruot-chi-tiet");
      if (cuNoi?.animate) {
        hoatCanhDangChay = cuNoi.animate([{ opacity: 1, transform: "translateX(0)" }, { opacity: 0, transform: `translateX(${-16 * huongRa}px)` }], { duration: 90, easing: "ease-in", fill: "forwards" });
      }
      henRa = setTimeout(() => {
        henRa = null;
        ve();
        khung.scrollTop = 0;
        const moiNoi = khung.querySelector(".ruot-chi-tiet");
        if (moiNoi?.animate) {
          hoatCanhDangChay = moiNoi.animate([{ opacity: 0, transform: `translateX(${16 * huongRa}px)` }, { opacity: 1, transform: "translateX(0)" }], { duration: 160, easing: "cubic-bezier(.2, 0, .38, .9)" });
        }
      }, 90);
    }
  }

  document.addEventListener("keydown", (e) => {
    if (!iso || !document.getElementById("sanChinh").classList.contains("che-do-ngay")) return;
    if (oConTroDangGo() || document.querySelector("dialog[open]")) return;
    if (e.key === "ArrowRight") { e.preventDefault(); ctx.chuyenNgay(ctx.themNgayISO(iso, 1), 1); }
    else if (e.key === "ArrowLeft") { e.preventDefault(); ctx.chuyenNgay(ctx.themNgayISO(iso, -1), -1); }
    else if (e.key === "ArrowUp" || e.key === "ArrowDown") {
      // Lên xuống nhảy một tuần khi đang ở lịch nhỏ; ngoài ra để trang cuộn như thường.
      if (!document.activeElement?.closest?.("#luoiNgay")) return;
      e.preventDefault();
      const h = e.key === "ArrowUp" ? -1 : 1;
      ctx.chuyenNgay(ctx.themNgayISO(iso, 7 * h), h);
    }
  });

  ganLanChuotNgay(ctx, () => iso);

  // Có dữ liệu mới trong lúc gõ hoặc bấm: đợi buông tay rồi mới vẽ lại.
  const hoi = () => setTimeout(() => { if (choVe) veLaiKhiRanh(); }, 0);
  document.addEventListener("pointerdown", (e) => { if (e.button === 0) dangNhan = true; }, true);
  for (const ten of ["pointerup", "pointercancel"]) document.addEventListener(ten, () => setTimeout(() => { dangNhan = false; hoi(); }, 0), true);
  window.addEventListener("blur", () => { if (dangNhan) { dangNhan = false; hoi(); } });
  document.getElementById("khungChiTiet").addEventListener("focusout", hoi);

  return {
    get iso() { return iso; },
    mo(ngay, khoiTao = false, huong = 1) { chuyen(ngay, huong, khoiTao); },
    dong() { roiONhap(); clearTimeout(henRa); henRa = null; iso = null; },
    veLai: veLaiKhiRanh,
  };
}
