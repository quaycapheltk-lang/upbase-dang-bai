// Lưới lịch cuộn liền theo tuần: tháng này nối thẳng sang tháng sau, mọi tuần cao bằng nhau.
// Khi mở một ngày (hoặc trên điện thoại) lưới thu lại, chỉ hiện đúng một tháng.
import { el, icon } from "./chung.js";
import { dauThang, dauTuanISO, dm, iconTT, lopTT, nhanTT, sangISO, themNgayISO, tuISO } from "./lich-chung.js";

const CHU_COT = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"];
const CAO_DONG = 21; // một dòng bài trong ô, khớp với .dong-bai trong lich-thang.css
const maThang = (d) => sangISO(d).slice(0, 7);
const cuoiThang = (d) => sangISO(new Date(d.getFullYear(), d.getMonth() + 1, 0));

export function taoLuoiThang(ctx) {
  const luoi = document.getElementById("luoiNgay");
  const oTheoNgay = new Map();
  let hang = [];          // các hàng tuần: { node, t2 }
  let tu = "", den = "";  // thứ Hai đầu và Chủ Nhật cuối đang dựng
  let motThang = null;    // chế độ thu gọn: chỉ hiện tháng này
  let soDong = 3;
  let dangTuCuon = false;

  const caoHang = () => hang.find((h) => !h.node.hidden)?.node.offsetHeight || 0;

  function dongBai(m) {
    const loi = m.trang_thai === "loi";
    return el("div", {
      className: `dong-bai ${lopTT(m)}`, style: `--mau-dot:${ctx.mauCua(m)}`,
      title: [m.gio, m.chu_de, nhanTT(m), ctx.tenDot(m), m.canh_bao].filter(Boolean).join(" · "),
    },
      el("b", {}, m.gio || ""), el("span", { className: "ten-bai" }, m.chu_de || "(Chưa đặt tên)"),
      m.can_duyet ? el("span", { className: "nhan-duyet" }, m.qua_gio ? "Quá giờ" : "Chờ duyệt") : "",
      m.canh_bao && !loi && !m.dang_lam ? icon("canh-bao") : iconTT(m));
  }

  function toO(rec) {
    const { o, iso } = rec;
    const ds = ctx.mucTheoNgay().get(iso) || [];
    const chuKy = JSON.stringify([soDong, ctx.homNay(), ds.map((m) => [m.ngay_id, m.post_id, m.trang_thai, m.gio, m.chu_de, m.dang_lam, m.canh_bao, m.can_duyet, m.qua_gio, ctx.mauCua(m)])]);
    if (rec.chuKy === chuKy) return;
    rec.chuKy = chuKy;
    const dip = ctx.dipCua(iso), ngay = Number(iso.slice(8)), thang = Number(iso.slice(5, 7));
    const quaKhu = iso < ctx.homNay();
    o.classList.toggle("qua-khu", quaKhu);
    o.classList.toggle("hom-nay", iso === ctx.homNay());
    o.classList.toggle("ngay-trong", !ds.length && !quaKhu);
    if (iso === ctx.homNay()) o.setAttribute("aria-current", "date"); else o.removeAttribute("aria-current");
    o.setAttribute("aria-label", [dm(iso), dip, ds.length ? `${ds.length} bài: ${ds.map((m) => `${m.gio} ${nhanTT(m)}`).join(", ")}` : quaKhu ? "đã qua" : "trống"].filter(Boolean).join(", "));

    // Đủ chỗ thì hiện hết; thiếu chỗ thì bớt một dòng để ghi "+N bài".
    const hien = ds.length <= soDong ? ds : ds.slice(0, Math.max(0, soDong - 1));
    const an = ds.slice(hien.length), anDuyet = an.filter((m) => m.can_duyet).length;
    o.replaceChildren(
      el("div", { className: "o-dau" },
        el("span", { className: "so-ngay" }, String(ngay)),
        ngay === 1 ? el("span", { className: "nhan-thang" }, `Tháng ${thang}`) : "",
        dip ? el("span", { className: "o-dip", title: dip }, dip) : ""),
      el("div", { className: "o-bai" }, ...hien.map(dongBai),
        an.length ? el("span", { className: `them-bai${anDuyet ? " can-duyet" : ""}` }, `+${an.length} bài${anDuyet ? `, ${anDuyet} chờ duyệt` : ""}`) : ""),
      el("div", { className: "dot-mini" }, ...[...ds].sort((a, b) => Number(b.can_duyet) - Number(a.can_duyet)).slice(0, 3).map((m) => el("i", { className: m.trang_thai === "loi" || m.qua_gio ? "dot-loi" : m.can_duyet ? "dot-duyet" : m.dang_lam ? "dot-chay" : "", style: `background:${ctx.mauCua(m)}` }))),
    );
  }

  function taoTuan(t2) {
    const ngayTuan = Array.from({ length: 7 }, (_, i) => themNgayISO(t2, i));
    const node = el("div", { className: "tuan-hang", role: "row" },
      el("button", {
        type: "button", className: "nut-tuan", "data-tuan": JSON.stringify(ngayTuan), tabindex: "-1",
        title: `Chọn tuần từ ${dm(t2)}`, "aria-label": `Chọn cả tuần từ ${dm(t2)}`,
      }, el("span", { className: "vach-tuan" })),
      ...ngayTuan.map((iso) => {
        const ngay = Number(iso.slice(8));
        const lop = ["o-ngay"];
        if (Number(iso.slice(5, 7)) % 2 === 0) lop.push("thang-chan");
        if (ngay <= 7) lop.push("dau-thang");
        if (ngay === 1 && tuISO(iso).getDay() !== 1) lop.push("ngay-mot");
        const o = el("div", { className: lop.join(" "), role: "gridcell", "data-ngay": iso, tabindex: "-1", "aria-selected": "false" });
        const rec = { o, iso, chuKy: "" };
        oTheoNgay.set(iso, rec);
        toO(rec);
        return o;
      }));
    return { node, t2 };
  }

  // Dựng thêm tuần cho đủ khoảng cần xem, giữ nguyên chỗ đang cuộn.
  function baoDam(a, b) {
    const a2 = dauTuanISO(a), b2 = themNgayISO(dauTuanISO(b), 6);
    if (!hang.length) { tu = a2; den = themNgayISO(a2, -1); }
    const truoc = [], sau = [];
    for (let t = a2; t < tu; t = themNgayISO(t, 7)) truoc.push(taoTuan(t));
    for (let t = themNgayISO(den, 1); t < b2; t = themNgayISO(t, 7)) sau.push(taoTuan(t));
    if (!truoc.length && !sau.length) return;
    const cuon = luoi.scrollTop;
    if (truoc.length) { (hang[0]?.node || null) ? hang[0].node.before(...truoc.map((h) => h.node)) : luoi.append(...truoc.map((h) => h.node)); tu = a2; }
    luoi.append(...sau.map((h) => h.node));
    if (b2 > den) den = b2;
    hang = [...truoc, ...hang, ...sau];
    if (truoc.length) luoi.scrollTop = cuon + truoc.length * caoHang();
  }

  function apMotThang() {
    const dau = motThang && dauTuanISO(sangISO(motThang)), cuoi = motThang && cuoiThang(motThang);
    for (const h of hang) h.node.hidden = Boolean(motThang) && (h.t2 < dau || h.t2 > cuoi);
    luoi.classList.toggle("mot-thang", Boolean(motThang));
    const ma = motThang && maThang(motThang);
    for (const r of oTheoNgay.values()) r.o.classList.toggle("ngoai-thang", Boolean(ma) && !r.iso.startsWith(ma));
  }

  // Đưa tuần chứa ngày lên hàng thứ `cach` của khung nhìn (0 là trên cùng).
  function cuonToi(iso, cach = 0) {
    if (motThang) return;
    const i = hang.findIndex((h) => h.t2 === dauTuanISO(iso));
    if (i < 0) return;
    dangTuCuon = true;
    luoi.scrollTop = Math.max(0, i - cach) * caoHang();
    requestAnimationFrame(() => { dangTuCuon = false; });
  }

  function hienNgay(iso) {
    baoDam(iso, iso);
    if (motThang) return;
    const cao = caoHang(), i = hang.findIndex((h) => h.t2 === dauTuanISO(iso));
    const soHang = Math.floor((luoi.clientHeight - 26) / cao);
    if (i * cao < luoi.scrollTop - 1) cuonToi(iso, 0);
    else if ((i + 1) * cao > luoi.scrollTop + luoi.clientHeight - 25) cuonToi(iso, Math.max(0, soHang - 1));
  }

  // Mở lưới ở đúng tháng. gon = true thì chỉ hiện tháng đó.
  function moThang(d, { gon = false, theoNgay = null } = {}) {
    motThang = gon ? dauThang(d) : null;
    baoDam(sangISO(dauThang(d)), gon ? cuoiThang(d) : themNgayISO(cuoiThang(d), 35));
    apMotThang();
    doDong();
    if (!gon) cuonToi(theoNgay || sangISO(dauThang(d)), theoNgay ? 1 : 0);
  }

  function doDong() {
    if (motThang) return;
    const moi = Math.max(1, Math.floor((caoHang() - 34) / CAO_DONG));
    if (moi === soDong) return;
    soDong = moi;
    capNhatTheoDuLieu();
  }

  function capNhatTheoDuLieu() { for (const rec of oTheoNgay.values()) toO(rec); }

  // Dải chọn: ngày liền nhau dính thành một dải, chỉ bo góc ở hai đầu cả cụm.
  function capNhatLopChon(chonSet) {
    for (const [iso, { o }] of oTheoNgay) {
      const sel = chonSet.has(iso);
      o.classList.toggle("dang-chon", sel);
      o.setAttribute("aria-selected", String(sel));
      o.classList.toggle("dai-dau", sel && !chonSet.has(themNgayISO(iso, -1)));
      o.classList.toggle("dai-cuoi", sel && !chonSet.has(themNgayISO(iso, 1)));
    }
  }

  function datRovingNoi(iso, coFocus = true) {
    for (const rec of oTheoNgay.values()) rec.o.tabIndex = rec.iso === iso ? 0 : -1;
    if (coFocus) { hienNgay(iso); oTheoNgay.get(iso)?.o.focus({ preventScroll: true }); }
  }

  luoi.replaceChildren(el("div", { className: "hang-dau-thang", role: "row" },
    el("span", { className: "goc-tuan", role: "columnheader", "aria-label": "Chọn cả tuần" }),
    ...CHU_COT.map((t) => el("div", { className: "cot-dau", role: "columnheader" }, t))));

  // Cuộn tới đâu, tên tháng trên đầu đổi theo tới đó; gần hết thì dựng thêm.
  luoi.addEventListener("scroll", () => {
    if (motThang || !hang.length) return;
    const cao = caoHang();
    if (!dangTuCuon && cao) {
      const h = hang[Math.min(hang.length - 1, Math.round(luoi.scrollTop / cao) + 1)];
      ctx.khiCuon(dauThang(tuISO(h.t2)));
    }
    if (luoi.scrollTop + luoi.clientHeight * 2 > luoi.scrollHeight) baoDam(den, themNgayISO(den, 70));
  }, { passive: true });
  new ResizeObserver(doDong).observe(luoi);

  return { luoi, baoDam, moThang, hienNgay, capNhatTheoDuLieu, capNhatLopChon, datRovingNoi };
}
