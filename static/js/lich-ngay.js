// Cảnh ngày: bài trên Fanpage, cột làm việc, tự lưu, chuyển ngày.
import { api, el, icon, thongBao } from "./chung.js";
import { chonTuKho } from "./kho-anh.js";
import { ganLanChuotNgay } from "./lich-lan.js";
import { dm, nhanTT, tieuDeNgay } from "./lich-chung.js";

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
  let tab = 0;
  let tenTrang = "Trang của bạn";
  let oDangMoLoiDan = ""; // "viet" | "ve" | ""
  let chuLoiDan = "";
  let chuKy = "";           // dấu của dữ liệu đang hiện, không đổi thì không vẽ lại
  let choVe = false;        // có dữ liệu mới nhưng người dùng đang gõ hoặc đang bấm
  let dangNhan = false;
  let soDangLuu = 0;
  let dangLuu = Promise.resolve(true); // các lần tự lưu nối đuôi nhau; nút Duyệt chờ lưu xong
  const loiLuuTheoNgay = new Map();
  const taiTruoc = new Set();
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
          const dau = document.querySelector("#khungChiTiet .chu-de-ngay");
          if (dau && layMucNgay()[tab]?.ngay_id === m.ngay_id) dau.textContent = muc.chu_de || "";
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

  function veY(m) {
    if (m.ngay_id === null) return "";
    const chiTietChot = m.trang_thai === "chot_y";
    const oNhap = (ten, cot, dong = 2, readonly = false) => {
      const ta = textareaTuGian({ "aria-label": ten, readOnly: readonly }, m[cot] || "");
      if (!readonly) ta.addEventListener("blur", () => luuChu(m, cot, ta.value));
      return el("div", { className: "truong-y" }, el("label", {}, ten), ta);
    };
    const oChuDe = oNhap("Chủ đề", "chu_de", 1, !chiTietChot);
    const oGoc = oNhap("Góc viết", "goc", 2, !chiTietChot);
    const oCanh = oNhap("Cảnh trong ảnh", "canh", 2, !chiTietChot);
    const oChuAnh = oNhap("Chữ trên ảnh", "chu_tren_anh", 1, !chiTietChot);
    const oDan = oNhap("Dặn dò", "dan_do", 2, false);
    const cbDacBiet = el("input", {
      type: "checkbox", checked: Boolean(m.dac_biet),       onchange: (e) => tuLuu(m, { dac_biet: e.currentTarget.checked }),
    });
    const chiTiet = el("details", { className: "gop-y", open: chiTietChot },
      el("summary", {}, "Ý của ngày này"),
      oChuDe, oGoc, oCanh, oChuAnh, oDan,
      el("label", { className: "o-bat" }, cbDacBiet, "Ngày đặc biệt"),
    );
    return chiTiet;
  }

  function cotLamViec(m) {
    const khoi = [];
    const lopTT = { cho_duyet: "p-cho", da_duyet: "p-ok", da_dang: "p-ok", loi: "p-loi" }[m.trang_thai] || "p-nhap";
    khoi.push(el("div", { className: "cot-phan" },
      el("div", { className: "nhan-nho" }, "Trạng thái"),
      el("div", { className: "hang-tt" }, el("span", { className: `pill ${lopTT}` }, nhanTT(m)), m.dang_lam ? el("i", { className: "cham-song", title: "Đang được làm" }) : "")));

    if (m.ngay_id !== null && m.trang_thai !== "da_dang") {
      const inp = el("input", { type: "time", value: m.gio || "09:00", "aria-label": "Giờ đăng" });
      inp.addEventListener("change", async () => {
        if (!inp.value || inp.value === m.gio) return;
        if (!await tuLuu(m, { gio: inp.value, ngay: iso }, "Đã đổi giờ đăng.", false)) inp.value = m.gio;
      });
      khoi.push(el("div", { className: "cot-phan" }, el("label", { className: "nhan-nho" }, "Giờ đăng"), inp));
    } else if (m.gio) {
      khoi.push(el("div", { className: "cot-phan" }, el("div", { className: "nhan-nho" }, "Giờ đăng"), el("div", { className: "gio-to" }, m.gio)));
    }

    if (m.canh_bao) khoi.push(el("p", { className: "canh-bao-cot" }, icon("canh-bao"), m.canh_bao));
    if (m.loi && m.trang_thai !== "loi" && !m.canh_bao?.includes(m.loi)) {
      // Chỉ hiện lỗi thật sự cần biết.
      if (m.loi.includes("Chạy thử") && m.trang_thai !== "da_dang") khoi.push(el("p", { className: "note" }, m.loi));
      else khoi.push(el("p", { className: "err-text" }, m.loi));
    }

    const hanh = el("div", { className: "cot-hanh-dong" });

    if (m.ngay_id === null) {
      hanh.append(el("a", { className: "btn-link btn-secondary", href: `/bai-dang?tim=${encodeURIComponent(m.chu_de || "")}` }, "Mở trong Bài đăng"));
      if (m.trang_thai === "da_dang" && !m.chay_thu && m.post_url) hanh.append(el("a", { className: "btn-link btn-primary", href: m.post_url, target: "_blank", rel: "noopener" }, "Xem trên Facebook", icon("mo-ngoai")));
    } else if (m.trang_thai === "cho_duyet") {
      hanh.append(el("button", {
        type: "button", className: "btn-that",
        onclick: async (e) => {
          const b = e.currentTarget;
          b.disabled = true;
          try {
            const ok = await choLuuNgay(m.ngay_id);
            if (!ok) { b.disabled = false; return; }
            const kq = await api("POST", `/api/ke-hoach/ngay/${m.ngay_id}/duyet`);
            ctx.thayMuc(kq.muc);
            const keTiep = ctx.timNgayChoDuyetKeTiep(iso, m.ke_hoach_id);
            thongBao(keTiep ? "Đã duyệt bài. Sang ngày chờ duyệt kế tiếp." : "Đã duyệt bài này.");
            if (keTiep && keTiep !== iso) ctx.chuyenNgay(keTiep, 1);
          } catch (err) { thongBao(err.message); b.disabled = false; }
        },
      }, "Duyệt bài này"));
    } else if (m.trang_thai === "da_duyet") {
      khoi.push(el("p", { className: "note se-dang" }, `Sẽ tự đăng lúc ${m.gio} ngày ${dm(iso)}`));
      hanh.append(el("button", {
        type: "button", className: "btn-secondary",
        onclick: async (e) => {
          e.currentTarget.disabled = true;
          try { const kq = await api("POST", `/api/ke-hoach/ngay/${m.ngay_id}/bo-duyet`); ctx.thayMuc(kq.muc); }
          catch (err) { thongBao(err.message); ve(); }
        },
      }, "Bỏ duyệt"));
    } else if (m.trang_thai === "chot_y") {
      khoi.push(el("p", { className: "note" }, "Sửa ý bên dưới rồi quay ra kế hoạch để viết và vẽ."));
    } else if (m.trang_thai === "viet" || m.trang_thai === "ve" || m.dang_lam) {
      khoi.push(el("p", { className: "note" }, m.trang_thai === "viet" ? "Bộ dựng đang viết chữ cho bài này. Bạn có thể quay lại sau ít phút." : "Bộ dựng đang vẽ ảnh cho bài này. Bạn có thể quay lại sau ít phút."));
    } else if (m.trang_thai === "loi") {
      khoi.push(el("p", { className: "err-text" }, m.loi || "Bài bị lỗi khi dựng."));
      const thuLai = el("button", {
        type: "button", className: "btn-secondary",
        onclick: async (e) => {
          const b = e.currentTarget;
          b.disabled = true;
          try { await api("POST", `/api/ke-hoach/${m.ke_hoach_id}/chay-tiep`); thongBao("Đang làm lại bài này."); await ctx.taiLai(); }
          catch (err) { thongBao(err.message); b.disabled = false; }
        },
      }, "Làm lại bài");
      if (m.noi_dung) { // bài đã viết xong, thường chỉ lỡ giờ đăng
        const macDinhNgay = iso < ctx.homNay() ? ctx.homNay() : iso;
        const ngayMoi = el("input", { type: "date", value: macDinhNgay, min: ctx.homNay(), "aria-label": "Ngày đăng lại" });
        const gioMoi = el("input", { type: "time", value: m.gio || "09:00", "aria-label": "Giờ đăng lại" });
        hanh.append(
          el("div", { className: "chon-gio-lai" }, ngayMoi, gioMoi),
          el("button", {
            type: "button", className: "btn-primary",
            onclick: async (e) => {
              const b = e.currentTarget;
              b.disabled = true;
              let daDoi = false;
              try {
                const ok = await choLuuNgay(m.ngay_id);
                if (!ok) { b.disabled = false; return; }
                await api("PATCH", `/api/ke-hoach/ngay/${m.ngay_id}`, { ngay: ngayMoi.value, gio: gioMoi.value });
                daDoi = true;
                await api("POST", `/api/ke-hoach/ngay/${m.ngay_id}/duyet`);
                thongBao("Đã đổi giờ và duyệt lại bài.");
                await ctx.taiLai();
                if (ngayMoi.value && ngayMoi.value !== iso) ctx.chuyenNgay(ngayMoi.value, 1);
              } catch (err) {
                thongBao(err.message);
                if (daDoi) await ctx.taiLai().catch(() => {});
                b.disabled = false;
              }
            },
          }, "Đổi giờ và duyệt lại"));
      }
      if (m.post_id === null) hanh.append(thuLai);
    } else if (m.trang_thai === "da_dang") {
      if (m.chay_thu) khoi.push(el("p", { className: "note" }, "Bài này chỉ đăng thử, chưa lên Facebook thật."));
      else if (m.post_url) hanh.append(el("a", { className: "btn-link btn-primary", href: m.post_url, target: "_blank", rel: "noopener" }, "Xem trên Facebook", icon("mo-ngoai")));
    }

    if (m.ngay_id !== null && m.trang_thai !== "len_y" && m.trang_thai !== "chot_y" && m.trang_thai !== "da_dang") {
      const batLoiDan = async (loai) => {
        if (!await choLuuNgay(m.ngay_id)) return;
        const k = `${loai}:${m.ngay_id}`;
        if (oDangMoLoiDan !== k) chuLoiDan = "";
        oDangMoLoiDan = oDangMoLoiDan === k ? "" : k;
        ve();
      };
      const phu = el("div", { className: "cot-hanh-phu" },
        el("button", { type: "button", className: "btn-nhat btn-sm", onclick: () => batLoiDan("viet") }, "Viết lại"),
        el("button", { type: "button", className: "btn-nhat btn-sm", onclick: () => batLoiDan("ve") }, "Vẽ lại ảnh"),
        el("button", {
          type: "button", className: "btn-nhat btn-sm",
          onclick: () => chonTuKho(async (asset) => {
            const ref = asset.local_path || asset.image_ref || "";
            const kq = await api("PATCH", `/api/ke-hoach/ngay/${m.ngay_id}`, { image_ref: ref });
            ctx.thayMuc(kq.muc);
            thongBao("Đã đổi ảnh cho bài.");
          }),
        }, "Chọn ảnh từ kho"));
      khoi.push(phu, dangLoiDan(m.ngay_id, "viet"), dangLoiDan(m.ngay_id, "ve"));
    }
    khoi.push(hanh, veY(m));
    return el("aside", { className: "cot-lam-viec" }, ...khoi.filter(Boolean));
  }

  function cotBaiFB(m) {
    const coTheSua = m.ngay_id !== null && m.trang_thai !== "da_dang" && m.trang_thai !== "len_y";
    const ta = textareaTuGian({
      className: "chu-bai-fb", "aria-label": "Nội dung bài trên Facebook", readOnly: !coTheSua,
      placeholder: m.trang_thai === "viet" || m.trang_thai === "chot_y" ? "Chờ viết nội dung..." : "Chưa có nội dung",
    }, m.noi_dung || "");
    ta.addEventListener("blur", () => {
      if (coTheSua) luuChu(m, "noi_dung", ta.value);
    });

    const khungAnh = el("div", { className: "anh-fb-chi-tiet" });
    if (m.image_ref) {
      const media = /^https?:\/\//i.test(m.image_ref) || !/\.(mp4|mov)$/i.test(m.image_ref)
        ? el("img", { src: m.image_ref.startsWith("http") ? m.image_ref : `/uploads/${encodeURIComponent(m.image_ref)}`, alt: m.chu_de || "Ảnh bài đăng", tabindex: "0", role: "button", "aria-label": "Xem ảnh to" })
        : el("video", { src: `/uploads/${encodeURIComponent(m.image_ref)}`, controls: true });
      const xemTo = () => {
        if (media.tagName !== "IMG") return;
        const anh = el("img", { src: media.src, alt: media.alt });
        const hop = el("dialog", { className: "hop-anh-to", onclick: () => hop.close(), onclose: () => hop.remove() }, anh);
        document.body.append(hop);
        hop.showModal();
      };
      media.addEventListener("click", xemTo);
      media.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); xemTo(); } });
      khungAnh.append(media);
    } else if (m.trang_thai === "ve") {
      khungAnh.append(el("div", { className: "cho-anh" }, el("i", { className: "cham-song" }), "Đang vẽ ảnh..."));
    }

    return el("article", { className: "bai-fb-ngay" },
      el("div", { className: "dau-fb-ngay" },
        el("span", { className: "anh-trang" }, (tenTrang.trim()[0] || "T").toUpperCase()),
        el("div", { className: "thong-tin-trang" }, el("b", {}, tenTrang), el("span", { className: "note" }, `${m.gio || ""} · ${tieuDeNgay(iso)}`))),
      ta, khungAnh);
  }

  function ve() {
    const khung = document.getElementById("khungChiTiet");
    if (!iso) return;
    chuKy = kyHieu();
    choVe = false;
    const ds = layMucNgay();
    if (tab >= ds.length) tab = Math.max(0, ds.length - 1);
    const m = ds[tab];
    const dip = ctx.dipCua(iso);
    const chuDe = m?.chu_de || dip || "Chưa có bài";

    const tieuDe = el("div", { className: "dau-chi-tiet" },
      el("div", { className: "tieu-de-ngay" },
        el("h2", {}, tieuDeNgay(iso)),
        dip ? el("span", { className: "nhan-dip" }, icon("sao"), dip) : "",
        el("span", { className: "chu-de-ngay" }, chuDe)),
      el("div", { className: "dieuhuong-ngay" },
        el("button", { type: "button", className: "btn-nhat btn-sm", onclick: () => ctx.chuyenNgay(ctx.themNgayISO(iso, -1), -1), "aria-label": "Ngày trước" }, icon("trai"), "Trước"),
        el("button", { type: "button", className: "btn-nhat btn-sm", onclick: () => ctx.chuyenNgay(ctx.themNgayISO(iso, 1), 1), "aria-label": "Ngày sau" }, "Sau", icon("phai"))));

    const noiDung = [];
    if (ds.length > 1) {
      noiDung.push(el("div", { className: "tab-gio", role: "tablist", "aria-label": "Các bài trong ngày" },
        ...ds.map((b, i) => el("button", {
          type: "button", role: "tab", className: `btn-secondary btn-sm${i === tab ? " tab-dang-chon" : ""}`, "aria-selected": String(i === tab),
          onclick: () => { tab = i; ve(); },
        }, b.gio || `Bài ${i + 1}`))));
    }
    if (!m) {
      noiDung.push(el("div", { className: "ngay-trong-chi-tiet" },
        el("p", {}, "Ngày này chưa có bài nào."),
        iso >= ctx.homNay()
          ? el("a", { className: "btn-link btn-that", href: `/ke-hoach?che_do=tinh_chinh&ngay=${iso}` }, "Lên bài cho ngày này")
          : el("span", { className: "note" }, "Ngày đã qua.")));
    } else {
      noiDung.push(el("div", { className: "hai-cot-ngay" }, cotBaiFB(m), cotLamViec(m)));
    }

    const ruot = el("div", { className: "ruot-chi-tiet" }, tieuDe, ...noiDung);
    khung.replaceChildren(ruot);
  }

  function taiTruocAnhKe(ngay) {
    for (const d of [ctx.themNgayISO(ngay, -1), ctx.themNgayISO(ngay, 1)]) {
      for (const m of layMucNgay(d)) {
        if (m.image_ref && !taiTruoc.has(m.image_ref) && !m.image_ref.startsWith("http")) {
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
    tab = 0;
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
    set tenTrang(v) { if (v) tenTrang = v; },
    mo(ngay, khoiTao = false, huong = 1) { chuyen(ngay, huong, khoiTao); },
    dong() { roiONhap(); clearTimeout(henRa); henRa = null; iso = null; },
    veLai: veLaiKhiRanh,
  };
}
