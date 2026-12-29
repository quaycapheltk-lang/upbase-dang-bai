// Chọn ngày bằng kéo chuột, bàn phím, và vẽ dải chọn liền mạch.

export function taoBoChon(ctx) {
  const chon = new Set();
  let neo = null;          // ngày neo khi Shift+mũi tên
  let mocBam = null;       // ngày mốc cho Shift+bấm
  let keo = null;          // phiên kéo chuột
  let focusISO = ctx.isoTrongThang(ctx.thangDangXem);

  const coTheChon = (iso) => iso >= ctx.homNay() && !ctx.keHoachCuaNgay(iso);
  const mucCua = (iso) => (ctx.mucTheoNgay().get(iso) || []).filter(Boolean);

  function danhSachChon() {
    return [...chon].sort();
  }

  function docVung(list = danhSachChon()) {
    if (!list.length) return "";
    if (list.length === 1) return `${ctx.dm(list[0])} đã chọn`;
    const lienTiep = list.every((x, i) => i === 0 || Math.round((new Date(x) - new Date(list[i - 1])) / 864e5) === 1);
    if (lienTiep && list.length >= 2) return `${ctx.dm(list[0])} đến ${ctx.dm(list[list.length - 1])}, ${list.length} ngày`;
    return `Đã chọn ${list.length} ngày`;
  }

  function baoChon(ghiAm = true) {
    cacRun = tinhRun();
    ctx.veChon(chon, cacRun);
    ctx.tomTatChon(danhSachChon());
    if (ghiAm) {
      const chu = docVung();
      if (chu) document.getElementById("vungDoc").textContent = chu;
    }
  }

  // Gom các ngày chọn thành dải theo từng tuần (liên tục cả qua hàng tuần).
  function tinhRun() {
    const ds = danhSachChon();
    const runs = [];
    const idx = (iso) => {
      const tuan = ctx.oTheoNgay.get(iso)?.tuan ?? -1;
      return tuan >= 0 ? { tuan, cot: (ctx.tuISO(iso).getDay() + 6) % 7 } : null;
    };
    let cur = null;
    for (const iso of ds) {
      const p = idx(iso);
      if (!p) continue;
      if (cur && cur.tuan === p.tuan && p.cot === cur.denCot + 1) cur.denCot = p.cot;
      else { cur = { tuan: p.tuan, tuCot: p.cot, denCot: p.cot }; runs.push(cur); }
    }
    return runs;
  }
  let cacRun = [];

  function chonTap(hop, thayThe = true) {
    if (thayThe) chon.clear();
    for (const iso of hop) if (coTheChon(iso)) chon.add(iso);
    baoChon();
  }

  function chonKhoang(a, b, thayThe = true, giuMoc = false) {
    const m = new Map();
    for (const iso of ctx.khoangNgay(a, b)) m.set(iso, iso);
    if (thayThe) chon.clear();
    for (const iso of m.values()) if (coTheChon(iso)) chon.add(iso);
    if (giuMoc && a) mocBam = a;
    baoChon();
  }

  function bamNgay(iso, e) {
    focusISO = iso;
    if (ctx.dangXemNgay()) { ctx.moNgay(iso); return; }
    if (ctx.manHinhNho() && !e.shiftKey && !e.ctrlKey && !e.metaKey) {
      ctx.moNgay(iso);
      return;
    }
    if (e.shiftKey && mocBam) {
      chonKhoang(mocBam, iso, !e.ctrlKey && !e.metaKey, true);
      return;
    }
    if (e.ctrlKey || e.metaKey) {
      if (chon.has(iso)) chon.delete(iso); else if (coTheChon(iso)) chon.add(iso);
      mocBam = iso;
      baoChon();
      return;
    }
    if (mucCua(iso).length) {
      ctx.moNgay(iso);
      return;
    }
    if (!coTheChon(iso)) {
      if (iso < ctx.homNay()) ctx.thongBao("Ngày đã qua, không lên kế hoạch mới được.");
      else ctx.thongBao("Ngày này đã thuộc một kế hoạch.");
      return;
    }
    if (chon.has(iso) && chon.size === 1) chon.delete(iso);
    else if (chon.has(iso)) { chon.clear(); chon.add(iso); }
    else { chon.clear(); chon.add(iso); }
    mocBam = iso;
    ctx.datRoving(iso, true);
    baoChon();
  }

  ctx.ganSuKienLuoi = (luoi) => {
    luoi.addEventListener("pointerdown", (e) => {
      if (e.button !== 0) return;
      if (e.target.closest(".nut-tuan")) return;
      const o = e.target.closest("[data-ngay]");
      if (!o || !luoi.contains(o)) return;
      const iso = o.dataset.ngay;
      focusISO = iso;
      keo = {
        id: e.pointerId, x0: e.clientX, y0: e.clientY, isoDau: iso, isoCuoi: iso,
        diChuyen: false, daKeoQuaO: false, ctrl: e.ctrlKey || e.metaKey, truoc: new Set(chon),
      };
      try { luoi.setPointerCapture(e.pointerId); } catch { /* trình duyệt cũ */ }
      if (e.shiftKey && mocBam && !ctx.dangXemNgay()) {
        chonKhoang(mocBam, iso, !keo.ctrl, true);
        keo.diChuyen = true; // đã chốt dải, pointerup không bấm lại
        keo.laShift = true;
      }
      e.preventDefault();
    });

    luoi.addEventListener("pointermove", (e) => {
      if (!keo || e.pointerId !== keo.id || ctx.dangXemNgay()) return;
      const dx = Math.abs(e.clientX - keo.x0), dy = Math.abs(e.clientY - keo.y0);
      if (!keo.diChuyen && Math.hypot(dx, dy) < 6) return;
      const elDuo = document.elementFromPoint(e.clientX, e.clientY);
      const o = elDuo?.closest?.("[data-ngay]");
      if (o && luoi.contains(o)) {
        const iso = o.dataset.ngay;
        if (iso !== keo.isoCuoi) {
          if (!keo.diChuyen) { keo.diChuyen = true; luoi.classList.add("dang-keo"); }
          keo.daKeoQuaO = true;
          keo.isoCuoi = iso;
          veNhapChon(keo.isoDau, iso, keo.ctrl ? keo.truoc : null);
        }
      }
    });

    const ketThuc = (e, huy) => {
      if (!keo || e.pointerId !== keo.id) return;
      const k = keo;
      keo = null;
      luoi.classList.remove("dang-keo");
      try { luoi.releasePointerCapture(e.pointerId); } catch { /* đã nhả */ }
      ctx.keoBoQua([]);
      if (huy) {
        chon.clear();
        for (const x of k.truoc) chon.add(x);
        baoChon(false);
        return;
      }
      if (!k.daKeoQuaO && !k.laShift) bamNgay(k.isoDau, e);
      else baoChon(true);
    };
    luoi.addEventListener("pointerup", (e) => ketThuc(e, false));
    luoi.addEventListener("pointercancel", (e) => ketThuc(e, true));

    luoi.addEventListener("click", (e) => {
      const nutTuan = e.target.closest(".nut-tuan");
      if (nutTuan) {
        const list = JSON.parse(nutTuan.dataset.tuan).filter(coTheChon);
        if (!list.length) { ctx.thongBao("Tuần này không còn ngày nào chọn được."); return; }
        const daChonHet = list.every((x) => chon.has(x));
        for (const x of list) if (daChonHet) chon.delete(x); else chon.add(x);
        mocBam = list[0];
        baoChon();
        return;
      }
      if (e.detail === 0) {
        // Bấm bằng Enter/Space trên nút hoặc trợ năng.
        const o = e.target.closest("[data-ngay]");
        if (o && !keo) bamNgay(o.dataset.ngay, e);
      }
    });

    luoi.addEventListener("keydown", (e) => {
      const o = e.target.closest("[data-ngay]");
      if (!o || ctx.dangXemNgay()) return; // cảnh ngày tự xử lý phím ở lich-ngay.js
      const iso = o.dataset.ngay;
      let dich = 0;
      if (e.key === "ArrowLeft") dich = -1;
      else if (e.key === "ArrowRight") dich = 1;
      else if (e.key === "ArrowUp") dich = -7;
      else if (e.key === "ArrowDown") dich = 7;
      if (dich) {
        e.preventDefault();
        const moi = ctx.themNgayISO(iso, dich);
        focusISO = moi;
        ctx.baoDamThangChua(moi);
        if (e.shiftKey) {
          const m = neo || mocBam || iso;
          neo = m;
          mocBam = m;
          chonKhoang(m, moi, true, true);
        } else neo = null;
        ctx.datRoving(moi, true);
        return;
      }
      if (e.key === "Home" || e.key === "End") {
        e.preventDefault();
        const moi = e.key === "Home" ? iso.slice(0, 8) + "01" : ctx.cuoiThangCua(iso);
        if (e.shiftKey) chonKhoang(neo || mocBam || iso, moi, true, true);
        neo = e.shiftKey ? neo : null;
        ctx.baoDamThangChua(moi);
        ctx.datRoving(moi, true);
        return;
      }
      if (e.key === "PageUp" || e.key === "PageDown") {
        e.preventDefault();
        const d = ctx.tuISO(iso);
        d.setMonth(d.getMonth() + (e.key === "PageUp" ? -1 : 1));
        const ngay = Math.min(Number(iso.slice(8, 10)), ctx.soNgayThang(d.getFullYear(), d.getMonth() + 1));
        const moi = ctx.sangISO(new Date(d.getFullYear(), d.getMonth(), ngay));
        ctx.baoDamThangChua(moi);
        ctx.datRoving(moi, true);
        return;
      }
      if (e.key === " " || e.key === "Spacebar") {
        e.preventDefault();
        if (coTheChon(iso)) {
          if (chon.has(iso)) chon.delete(iso); else chon.add(iso);
          mocBam = iso;
          baoChon();
        }
      } else if (e.key === "Enter") {
        e.preventDefault();
        ctx.moNgay(iso);
      } else if (e.key === "Escape") {
        e.preventDefault();
        chon.clear();
        neo = null;
        baoChon();
      }
    });
  };

  function veNhapChon(a, b, truoc) {
    const giu = truoc || null;
    const ds = new Set(giu ? [...giu] : []);
    const khoang = ctx.khoangNgay(a, b);
    for (const x of khoang) if (coTheChon(x)) ds.add(x);
    chon.clear();
    for (const x of ds) chon.add(x);
    cacRun = tinhRun();
    ctx.veChon(chon, cacRun);
    ctx.tomTatChon([...chon].sort());
    ctx.keoBoQua(khoang.filter((x) => !coTheChon(x)));
  }

  return {
    chonSet: chon,
    baoChon,
    tinhRun,
    coTheChon,
    chonTap,
    xoa() { chon.clear(); baoChon(); },
    chonCacNgay(ds, thayThe = true) { chonTap(ds, thayThe); },
    setFocusISO(iso) { focusISO = iso; },
    getFocusISO() { return focusISO; },
    coKeo() { return Boolean(keo); },
  };
}
