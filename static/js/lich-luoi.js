// Dựng và vá lưới tháng: 7 cột T2-CN, nút chọn tuần ở mép trái, đường kẻ mảnh.
import { el, icon } from "./chung.js";
import { anhCua, dauTrangThaiMuc, dm, iconTT, nhanTT, TT } from "./lich-chung.js";

const CHU_COT = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"];

export function taoLuoiThang(ctx) {
  const luoi = document.getElementById("luoiNgay");
  const oTheoNgay = new Map();
  let tuanCuaNgay = new Map();
  let thangIdx = 0;

  function taoO(iso, homNay, tuanIdx, cotIdx) {
    const ds = ctx.mucTheoNgay().get(iso) || [];
    const m = ds[0];
    const dip = ctx.dipCua(iso);
    const ngoaiThang = Number(iso.slice(5, 7)) - 1 !== thangIdx;
    const quaKhu = iso < homNay;
    const laHomNay = iso === homNay;
    const keHoach = ctx.keHoachCuaNgay(iso);
    const dacBiet = ds.some((x) => x.dac_biet);

    const lop = ["o-ngay"];
    if (ngoaiThang) lop.push("ngoai-thang");
    if (quaKhu) lop.push("qua-khu");
    if (laHomNay) lop.push("hom-nay");
    if (m) lop.push("co-bai");
    else if (!quaKhu) lop.push("ngay-trong");

    const soNhan = el("span", { className: "so-ngay" }, String(Number(iso.slice(8, 10))));
    const dau = el("div", { className: "o-dau" },
      soNhan,
      dip ? el("span", { className: "o-dip", title: dip }, dip) : "",
      dacBiet || dip ? el("span", { className: `sao-dip${dacBiet ? " dac-biet" : ""}`, title: dacBiet ? "Ngày đặc biệt" : dip }, icon("sao")) : "",
    );

    const baiKhoi = el("div", { className: "o-bai" });
    if (m) {
      const baiChu = el("div", { className: "bai-chu" },
        el("div", { className: "bai-gio" }, m.gio || "", m.dang_lam ? el("i", { className: "cham-song", title: "Đang làm" }) : ""),
        el("div", { className: "bai-chu-de" }, m.chu_de || "(Chưa đặt chủ đề)"));
      baiKhoi.append(
        el("div", { className: "bai-dau" }, m.image_ref ? el("div", { className: "o-thumb" }, anhCua(m.image_ref, m.chu_de)) : el("div", { className: "o-thumb thumb-chu" }, icon("but")), baiChu),
        el("div", { className: "bai-trang-thai" },
          el("span", { className: "tt-trai" }, dauTrangThaiMuc(m), m.canh_bao ? el("span", { className: "co-canh-bao", title: m.canh_bao }, icon("canh-bao")) : ""),
          ds.length > 1 ? el("span", { className: "them-bai" }, `+${ds.length - 1} bài`) : ""));
    }

    const chuDauTu = el("span", { className: "goi-trong" }, quaKhu || keHoach ? "" : "Trống, kéo để chọn");
    const dotMini = el("span", { className: `dot-mini ${m ? (TT[m.trang_thai] || TT.len_y).lop : ""}${m?.trang_thai === "loi" ? " dot-loi" : ""}` },
      m ? iconTT(m) : "");

    const aria = [
      `${Number(iso.slice(8, 10))}/${Number(iso.slice(5, 7))}`,
      dip || "",
      m ? `${ds.length} bài: ${nhanTT(m)}` : (quaKhu ? "đã qua" : (keHoach ? "đã có trong kế hoạch" : "trống")),
    ].filter(Boolean).join(", ");

    const o = el("div", {
      className: lop.join(" "), role: "gridcell", "data-ngay": iso,
      tabindex: "-1", "aria-selected": "false", "aria-label": aria,
    }, dau, baiKhoi, chuDauTu, dotMini);

    const oRow = { o, iso, tuan: tuanIdx, cot: cotIdx, tuIndex: tuanIdx, mLen: ds.length, chuKy: ds.map((x) => `${x.ngay_id}:${x.post_id}:${x.trang_thai}:${x.gio}:${x.chu_de}:${x.image_ref}:${x.dang_lam}:${x.canh_bao}`).join("|") };
    oTheoNgay.set(iso, oRow);
    tuanCuaNgay.set(iso, tuanIdx);
    return o;
  }

  function dungMoi(thangDangXem, focusISO) {
    oTheoNgay.clear();
    tuanCuaNgay = new Map();
    const homNay = ctx.homNay();
    const nam = thangDangXem.getFullYear();
    thangIdx = thangDangXem.getMonth();
    const dau = new Date(nam, thangIdx, 1);
    const lech = (dau.getDay() + 6) % 7;
    const batDau = ctx.themNgayISO(ctx.sangISO(dau), -lech);
    const cuoi = new Date(nam, thangIdx + 1, 0);
    const lechCuoi = 6 - ((cuoi.getDay() + 6) % 7);
    const ketThuc = ctx.themNgayISO(ctx.sangISO(cuoi), lechCuoi);
    const soTuan = Math.round(Math.round((ctx.tuISO(ketThuc) - ctx.tuISO(batDau)) / 864e5) / 7) + 1;

    const head = el("div", { className: "hang-dau-thang", role: "row" },
      el("span", { className: "goc-tuan", role: "columnheader", "aria-label": "Chọn cả tuần" }),
      ...CHU_COT.map((t) => el("div", { className: "cot-dau", role: "columnheader" }, t)));

    const rows = [];
    for (let t = 0; t < soTuan; t++) {
      const isoT2 = ctx.themNgayISO(batDau, t * 7);
      const ngayTuan = Array.from({ length: 7 }, (_, i) => ctx.themNgayISO(isoT2, i));
      const nutTuan = el("button", {
        type: "button", className: "nut-tuan", "data-tuan": JSON.stringify(ngayTuan),
        title: `Chọn tuần từ ${dm(isoT2)}`, "aria-label": `Chọn cả tuần từ ${dm(isoT2)}`,
        tabindex: "-1",
      }, el("span", { className: "vach-tuan" }));
      const daXong = ngayTuan[6] < homNay && !ngayTuan.some((x) => ctx.mucTheoNgay().has(x));
      rows.push(el("div", { className: `tuan-hang${daXong ? " tuan-xong" : ""}`, role: "row", "data-tuan-idx": String(t) },
        nutTuan, ...ngayTuan.map((iso, i) => taoO(iso, homNay, t, i))));
    }
    luoi.replaceChildren(head, ...rows);
    luoi.style.setProperty("--so-tuan", String(soTuan));
    ctx.oTheoNgay = oTheoNgay;
    capNhatLopChon(new Set(), []);
    datRovingNoi(oTheoNgay.has(focusISO) ? focusISO : ctx.isoTrongThang(thangDangXem), false);
  }

  // Vá chỉ những ô đổi dữ liệu, không dựng lại lưới để giữ focus và vùng đang kéo.
  function capNhatTheoDuLieu() {
    if (!oTheoNgay.size) return;
    const dauChuKy = (iso) => (ctx.mucTheoNgay().get(iso) || []).map((m) => `${m.ngay_id}:${m.post_id}:${m.trang_thai}:${m.gio}:${m.chu_de}:${m.image_ref}:${m.dang_lam}:${m.canh_bao}`).join("|");
    const active = document.activeElement?.dataset?.ngay;
    for (const [iso, rec] of [...oTheoNgay]) {
      const moi = dauChuKy(iso);
      if (rec.chuKy === moi) continue;
      const moiO = taoO(iso, ctx.homNay(), rec.tuan, rec.cot);
      moiO.tabIndex = rec.o.tabIndex;
      rec.o.replaceWith(moiO);
    }
    if (active && oTheoNgay.has(active)) {
      const o = oTheoNgay.get(active).o;
      if (document.activeElement !== o) o.focus({ preventScroll: true });
    }
  }

  function capNhatLopChon(chonSet, runs) {
    for (const [iso, rec] of oTheoNgay) {
      const sel = chonSet.has(iso);
      rec.o.classList.toggle("dang-chon", sel);
      rec.o.setAttribute("aria-selected", String(sel));
      rec.o.classList.toggle("bi-bo-qua", false);
    }
    // Vẽ dải liền bằng lớp đầu/giữa/cuối theo từng tuần trên nền lưới.
    for (const rec of oTheoNgay.values()) rec.o.classList.remove("dai-dau", "dai-giua", "dai-cuoi", "dai-don");
    for (const r of runs) {
      const ds = [...oTheoNgay.values()].filter((rec) => rec.tuan === r.tuan && rec.cot >= r.tuCot && rec.cot <= r.denCot);
      ds.forEach((rec, i) => {
        if (ds.length === 1) rec.o.classList.add("dai-don");
        else if (i === 0) rec.o.classList.add("dai-dau");
        else if (i === ds.length - 1) rec.o.classList.add("dai-cuoi");
        else rec.o.classList.add("dai-giua");
      });
    }
  }

  function datRovingNoi(iso, coFocus = true) {
    for (const rec of oTheoNgay.values()) rec.o.tabIndex = rec.iso === iso ? 0 : -1;
    const o = oTheoNgay.get(iso);
    if (o && coFocus) o.o.focus({ preventScroll: true });
    if (o) o.o.setAttribute("aria-current", o.iso === ctx.homNay() ? "date" : "false");
  }

  return { dungMoi, capNhatTheoDuLieu, capNhatLopChon, datRovingNoi, luoi };
}
