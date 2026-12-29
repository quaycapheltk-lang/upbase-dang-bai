// Lăn chuột đổi ngày: trên lịch nhỏ mỗi nấc một ngày; trên khung chi tiết thì cuộn bình thường,
// chỉ đổi ngày khi cú lăn bắt đầu lúc nội dung đã sát mép.
const chuanHoaDelta = (e) => (e.deltaMode === 1 ? e.deltaY * 18 : e.deltaMode === 2 ? e.deltaY * 300 : e.deltaY);

export function ganLanChuotNgay(ctx, layISO) {
  const lich = document.getElementById("khungLuoiThang");
  const khung = document.getElementById("khungChiTiet");

  // Gom delta tới ngưỡng thì sang một ngày, rồi khoá một nhịp cho bàn di chuột có quán tính.
  function boDem(nguong, khoaMs) {
    let tich = 0, khoaToi = 0, nghi = null;
    return (d) => {
      clearTimeout(nghi);
      nghi = setTimeout(() => { tich = 0; }, 180);
      if (performance.now() < khoaToi) return;
      tich += d;
      if (Math.abs(tich) < nguong) return;
      const huong = tich > 0 ? 1 : -1;
      tich = 0;
      khoaToi = performance.now() + khoaMs;
      ctx.chuyenNgay(ctx.themNgayISO(layISO(), huong), huong);
    };
  }

  const demLich = boDem(24, 140), demKhung = boDem(40, 350);
  lich.addEventListener("wheel", (e) => {
    if (!layISO() || e.ctrlKey) return;
    e.preventDefault();
    demLich(chuanHoaDelta(e));
  }, { passive: false });

  let satMepTuDau = null, hetLan = null;
  khung.addEventListener("wheel", (e) => {
    if (!layISO() || e.ctrlKey || !e.deltaY) return;
    const d = chuanHoaDelta(e);
    if (satMepTuDau === null) {
      satMepTuDau = d > 0 ? khung.scrollTop + khung.clientHeight >= khung.scrollHeight - 1 : khung.scrollTop <= 1;
    }
    clearTimeout(hetLan);
    hetLan = setTimeout(() => { satMepTuDau = null; }, 240);
    if (!satMepTuDau) return;
    e.preventDefault();
    demKhung(d);
  }, { passive: false });
}
