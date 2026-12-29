// Dải kế hoạch nằm giữa thanh trên và lưới tháng.
import { api, el, hoiLai, icon, iconChay, thongBao } from "./chung.js";
import { dm } from "./lich-chung.js";
import { bienNhan } from "./nhan-mau.js";

function demCuaKH(kh, mucKH) {
  const dem = { ...Object.fromEntries(Object.keys(kh.dem).map((k) => [k, 0])), ...kh.dem };
  if (mucKH.length) {
    for (const k of Object.keys(dem)) dem[k] = 0;
    for (const m of mucKH) dem[m.trang_thai] = (dem[m.trang_thai] || 0) + 1;
  }
  return dem;
}

function choDuyetDuoc(kh, dem) {
  if (dem.len_y || dem.viet || dem.ve) return false;
  if (kh.trang_thai === "len_y" || kh.trang_thai === "tam_dung") return false;
  return dem.cho_duyet > 0;
}

export function dangChayNen(data) {
  return data.muc.some((m) => m.dang_lam) || data.ke_hoach.some((k) => k.trang_thai === "len_y" || (k.trang_thai === "dang_dung" && ((k.dem?.viet || 0) + (k.dem?.ve || 0) > 0)));
}

export function taoDaiKeHoach({ host, apiLichLai, moNgay, moThangCua }) {
  let data = { ke_hoach: [], muc: [] };
  let chuKy = "";
  let idNoiBat = null;
  let moHet = false;
  let dangNhan = false;
  let choVe = false;

  const thaNhan = () => {
    if (!dangNhan) return;
    setTimeout(() => {
      dangNhan = false;
      if (choVe) { choVe = false; ve(); }
    }, 0);
  };
  host.addEventListener("pointerdown", (e) => { if (e.button === 0) dangNhan = true; }, true);
  for (const ten of ["pointerup", "pointercancel"]) document.addEventListener(ten, thaNhan, true);
  window.addEventListener("blur", thaNhan);

  function mucCuaKH(id) {
    return data.muc.filter((m) => m.ke_hoach_id === id).sort((a, b) => a.ngay.localeCompare(b.ngay));
  }

  function hanhDong(kh, mucKH, dem, nut) {
    const id = kh.id;
    const goi = async (duong, sau) => {
      try { await api("POST", `/api/ke-hoach/${id}/${duong}`); await sau?.(); await apiLichLai(); }
      catch (err) { thongBao(err.message); }
    };
    const choDuyet = mucKH.filter((m) => m.trang_thai === "cho_duyet");
    const choChot = mucKH.filter((m) => m.trang_thai === "chot_y");

    if (dem.len_y > 0 || kh.trang_thai === "len_y") {
      nut(el("span", { className: "kh-dang-chay" }, el("i", { className: "cham-song" }), `Đang chia ý cho ${kh.tong || mucKH.length} ngày`));
      return;
    }
    if (kh.trang_thai === "cho_chot") {
      nut(
        el("button", { type: "button", className: "btn-primary btn-sm", onclick: (e) => goiDung(e.currentTarget) }, `Viết và vẽ ${kh.tong || mucKH.length} bài`),
        el("button", { type: "button", className: "btn-secondary btn-sm", onclick: () => { if (choChot[0]) { moThangCua(choChot[0].ngay); moNgay(choChot[0].ngay); } } }, "Xem ý"),
      );
      return;
    }
    const khiCoLoi = dem.loi > 0 || kh.trang_thai === "loi";
    if (khiCoLoi) {
      const mucLoi = mucKH.find((m) => m.trang_thai === "loi");
      const coLoiDung = kh.trang_thai === "loi" || mucKH.some((m) => m.trang_thai === "loi" && m.post_id === null);
      const cau = kh.loi || mucLoi?.loi || "Có ngày bị lỗi khi dựng bài.";
      nut(
        el("span", { className: "kh-loi", title: cau }, icon("canh-bao"), cau.length > 64 ? `${cau.slice(0, 64)}...` : cau),
        coLoiDung
          ? el("button", { type: "button", className: "btn-secondary btn-sm", onclick: () => goi("chay-tiep") }, "Thử lại")
          : el("button", { type: "button", className: "btn-secondary btn-sm", onclick: () => { if (mucLoi) { moThangCua(mucLoi.ngay); moNgay(mucLoi.ngay); } } }, "Xem ngày lỗi"),
      );
      if (!choDuyetDuoc(kh, dem)) return;
    }
    if (kh.trang_thai === "tam_dung") {
      nut(el("button", { type: "button", className: "btn-primary btn-sm", onclick: () => goi("chay-tiep") }, "Chạy tiếp"));
      return;
    }
    if (choDuyetDuoc(kh, dem)) {
      if (kh.che_do === "chien_luoc") {
        const n = choDuyet.length;
        const dsNgay = choDuyet.map((m) => m.ngay).sort();
        const cb = choDuyet.filter((m) => m.canh_bao).length;
        const khoang = dsNgay.length ? `${dm(dsNgay[0])} đến ${dm(dsNgay[dsNgay.length - 1])}` : `${dm(kh.tu)} đến ${dm(kh.den)}`;
        nut(
          el("button", {
            type: "button", className: "btn-primary btn-sm",
            onclick: async (e) => {
              const b = e.currentTarget;
              const dongY = await hoiLai({
                tieuDe: `Duyệt ${n} bài?`,
                noiDung: `Bạn sắp duyệt ${n} bài từ ${khoang}.${cb ? ` Trong đó có ${cb} bài có cảnh báo cần xem lại.` : ""} Bài đã duyệt sẽ tự đăng đúng giờ hẹn.`,
                nut: `Duyệt ${n} bài`, lop: "btn-primary", hinh: "tich",
              });
              if (!dongY) return;
              b.disabled = true;
              try {
                const kq = await api("POST", `/api/ke-hoach/${id}/duyet`);
                let tin = `Đã duyệt ${kq.da_duyet} bài.`;
                if (kq.bo_qua?.length) {
                  tin += ` Bỏ qua ${kq.bo_qua.length} ngày: ${kq.bo_qua.slice(0, 3).map((x) => `${dm(x.ngay)} (${x.ly_do})`).join("; ")}${kq.bo_qua.length > 3 ? "..." : ""}.`;
                }
                thongBao(tin);
                await apiLichLai();
              } catch (err) { thongBao(err.message); b.disabled = false; }
            },
          }, `Duyệt ${n} bài`),
          el("button", { type: "button", className: "btn-secondary btn-sm", onclick: () => { if (choDuyet[0]) { moThangCua(choDuyet[0].ngay); moNgay(choDuyet[0].ngay); } } }, "Xem từng bài"),
        );
      } else {
        nut(el("button", { type: "button", className: "btn-primary btn-sm", onclick: () => { if (choDuyet[0]) { moThangCua(choDuyet[0].ngay); moNgay(choDuyet[0].ngay); } } }, "Duyệt từng ngày"));
      }
      return;
    }
    if (kh.trang_thai === "dang_dung") {
      nut(el("button", { type: "button", className: "btn-secondary btn-sm", onclick: () => goi("tam-dung") }, "Tạm dừng"));
      return;
    }
    nut(el("span", { className: "sub" }, "Đang chờ bạn xem lại các ngày"));

    async function goiDung(b) {
      b.disabled = true;
      try { await api("POST", `/api/ke-hoach/${id}/dung`); thongBao("Bắt đầu viết và vẽ các bài."); await apiLichLai(); }
      catch (err) { thongBao(err.message); b.disabled = false; }
    }
  }

  function dongKH(kh) {
    if (kh.trang_thai === "luu_tru") return null; // đợt đã hủy, chỉ còn giữ tên và màu cho bài đã đăng
    const mucKH = mucCuaKH(kh.id);
    if (!mucKH.length) return null;
    const dem = demCuaKH(kh, mucKH);
    const xong = dem.da_duyet + dem.da_dang;
    const dangLam = dem.viet + dem.ve;
    const lam = mucKH.filter((m) => m.dang_lam);
    const loi = dem.loi;
    if (xong === mucKH.length) return null; // xong hết thì dải tự gọn đi, lịch đã nói đủ

    const cacPhan = [];
    if (xong) cacPhan.push(el("i", { className: "seg-xong", style: `flex:${xong}` }));
    if (dangLam) cacPhan.push(el("i", { className: "seg-dang", style: `flex:${dangLam}` }));
    if (loi) cacPhan.push(el("i", { className: "seg-loi", style: `flex:${loi}` }));
    if (dem.cho_duyet) cacPhan.push(el("i", { className: "seg-cho", style: `flex:${dem.cho_duyet}` }));
    const du = mucKH.length - xong - dangLam - loi - dem.cho_duyet;
    if (du > 0) cacPhan.push(el("i", { className: "seg-con", style: `flex:${du}` }));
    const thanh = el("span", { className: `kh-thanh${lam.length ? " dang-chay" : ""}`, role: "progressbar", "aria-valuemin": "0", "aria-valuemax": String(mucKH.length), "aria-valuenow": String(xong), "aria-label": `${xong} trên ${mucKH.length} bài đã duyệt` }, ...cacPhan);

    const phan = [`${xong}/${mucKH.length} đã duyệt`];
    if (dem.cho_duyet) phan.push(`${dem.cho_duyet} chờ duyệt`);
    for (const [buoc, chu] of [["viet", "đang viết"], ["ve", "đang vẽ"]]) {
      const n = lam.filter((m) => m.trang_thai === buoc).length;
      if (n) phan.push(`${chu} ${n}`);
    }
    const cho = dangLam - lam.filter((m) => m.trang_thai === "viet" || m.trang_thai === "ve").length;
    if (cho > 0) phan.push(kh.trang_thai === "tam_dung" ? `${cho} chưa làm` : `${cho} chờ tới lượt`);
    if (loi) phan.push(`${loi} lỗi`);
    const chuTienDo = el("span", { className: "kh-tiend-do" }, lam.length ? iconChay() : "", phan.join(" · "));

    const hanh = [];
    hanhDong(kh, mucKH, dem, (...ds) => hanh.push(...ds));

    const hang = el("div", { className: `kh-dong${kh.id === idNoiBat ? " noi-bat" : ""}`, "data-kh": String(kh.id) },
      el("div", { className: "kh-ten", title: `${kh.ten} (${dm(kh.tu)} đến ${dm(kh.den)})` }, el("i", { className: "cham-dot", style: `background:${bienNhan(kh.mau)}` }), kh.ten),
      el("div", { className: "kh-giua" }, thanh, chuTienDo),
      el("div", { className: "kh-nut" }, ...hanh,
        el("button", {
          type: "button", className: "btn-nhat nut-hinh btn-sm nut-xoa", title: "Huỷ kế hoạch", "aria-label": `Huỷ kế hoạch ${kh.ten}`,
          onclick: async () => {
            const daDang = mucKH.filter((m) => m.trang_thai === "da_dang").length;
            const ok = await hoiLai({
              tieuDe: "Huỷ kế hoạch này?",
              noiDung: `Kế hoạch "${kh.ten}" sẽ bị gỡ khỏi lịch cùng các bài chưa đăng. ${daDang ? `${daDang} bài đã đăng lên Trang vẫn giữ nguyên.` : "Bài đã đăng lên Trang (nếu có) vẫn giữ nguyên."}`,
              nut: "Huỷ kế hoạch", hinh: "thung-rac",
            });
            if (!ok) return;
            try {
              await api("DELETE", `/api/ke-hoach/${kh.id}`);
              thongBao("Đã huỷ kế hoạch. Bài đã đăng vẫn giữ nguyên.");
              await apiLichLai();
            } catch (err) { thongBao(err.message); }
          },
        }, icon("thung-rac"))));

    return hang;
  }

  function ve() {
    const dong = data.ke_hoach.map(dongKH).filter(Boolean);
    const gioiHan = moHet ? dong : dong.slice(0, 2);
    const noiChu = el("div", { className: "kh-danh-sach" }, ...gioiHan);
    const nutThem = dong.length > 2
      ? el("button", { type: "button", className: "btn-nhat btn-sm kh-xem-them", onclick: () => { moHet = !moHet; ve(); } }, moHet ? "Thu gọn" : `Xem thêm (${dong.length - 2} kế hoạch)`)
      : "";
    host.replaceChildren(...(dong.length ? [noiChu, nutThem] : []));
    host.hidden = !dong.length;
  }

  return {
    capNhat(d, noiBatId = null) {
      data = d;
      if (noiBatId !== null) idNoiBat = Number(noiBatId);
      // Dữ liệu không đổi thì để yên, kẻo nút bị thay ngay lúc đang bấm.
      const moi = JSON.stringify([d.ke_hoach, idNoiBat, d.muc.filter((m) => m.ke_hoach_id !== null).map((m) => [m.ke_hoach_id, m.ngay, m.trang_thai, m.dang_lam, m.loi, m.canh_bao])]);
      if (moi === chuKy) return;
      chuKy = moi;
      if (dangNhan) { choVe = true; return; }
      choVe = false;
      ve();
    },
    phanCanh() {
      host.classList.add("kh-nhay");
      setTimeout(() => host.classList.remove("kh-nhay"), 1200);
    },
  };
}
