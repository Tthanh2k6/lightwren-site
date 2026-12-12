// Shared by the page, the customer form (/hen/) and the server (functions/dat-lich/api.js), so all three agree on
// opening hours, sample bookings and which times are free. Columns and services are stored by index: only append, never reorder.
export const SLOTS = 18;                       // half-hour rows in one day page
const HALF = 30 * 60e3, VN = 7 * 3600e3, DAY = 24 * 3600e3;

// svcs: [name, half hours] · seed: [column, first row, half hours, name, service]
export const SETS = {
  nail: {
    open: 600, so: 'Sổ của tiệm', hSvc: 'Dịch vụ', hCol: 'Thợ', voi: ' với ', kin: 'thợ khác',
    cols: ['Thảo', 'Vy', 'Ngân'],
    svcs: [['Sơn gel', 2], ['Nối móng', 3], ['Gội đầu', 1]],
    seed: [[0, 1, 2, 'Chị Hạnh', 'Sơn gel'], [0, 8, 3, 'Chị Quyên', 'Nối móng'], [0, 14, 1, 'Bé Na', 'Gội đầu'],
      [1, 0, 3, 'Chị Trâm', 'Nối móng'], [1, 6, 2, 'Cô Oanh', 'Sơn gel'], [1, 12, 3, 'Chị Diệp', 'Nối móng'],
      [2, 3, 1, 'Cô Lài', 'Gội đầu'], [2, 9, 2, 'Chị My', 'Sơn gel'], [2, 15, 2, 'Chị Thu', 'Sơn gel']],
  },
  san: {
    open: 780, so: 'Sổ của sân', hSvc: 'Kiểu chơi', hCol: 'Sân', voi: ', ', kin: 'sân khác',
    cols: ['Sân 1', 'Sân 2', 'Sân 3'],
    svcs: [['Đánh đơn', 2], ['Đánh đôi', 3], ['Tập nhóm', 4]],
    seed: [[0, 3, 2, 'Anh Tín', 'Đánh đơn'], [0, 9, 3, 'Anh Khải', 'Đánh đôi'], [0, 14, 4, 'Cô Hoa', 'Tập nhóm'],
      [1, 0, 2, 'Chú Bình', 'Đánh đơn'], [1, 8, 4, 'Anh Đạt', 'Tập nhóm'],
      [2, 2, 3, 'Chị Ly', 'Đánh đôi'], [2, 10, 3, 'Anh Vũ', 'Đánh đôi']],
  },
  kham: {
    open: 480, so: 'Sổ của phòng khám', hSvc: 'Dịch vụ', hCol: 'Bác sĩ', voi: ' với ', kin: 'bác sĩ khác',
    cols: ['BS. Minh', 'BS. Hà', 'BS. Phúc'],
    svcs: [['Khám răng', 1], ['Trám răng', 2], ['Nhổ răng', 2]],
    seed: [[0, 0, 1, 'Anh Sơn', 'Khám răng'], [0, 3, 2, 'Chị Nga', 'Trám răng'], [0, 13, 2, 'Anh Lộc', 'Nhổ răng'],
      [1, 1, 2, 'Cô Phượng', 'Nhổ răng'], [1, 6, 1, 'Bé Bin', 'Khám răng'], [1, 12, 2, 'Chị Vân', 'Trám răng'],
      [2, 2, 1, 'Chú Tư', 'Khám răng'], [2, 10, 2, 'Anh Hiếu', 'Trám răng'], [2, 16, 1, 'Chị Ánh', 'Khám răng']],
  },
  lop: {
    open: 540, so: 'Sổ của lớp', hSvc: 'Môn học thử', hCol: 'Giáo viên', voi: ' với ', kin: 'giáo viên khác',
    cols: ['Cô Linh', 'Thầy Nam', 'Cô Mai'],
    svcs: [['Tiếng Anh', 2], ['Piano', 1], ['Học vẽ', 3]],
    seed: [[0, 2, 2, 'Bé Minh', 'Tiếng Anh'], [0, 11, 3, 'Bé Sóc', 'Học vẽ'],
      [1, 0, 1, 'Bé Khoai', 'Piano'], [1, 5, 2, 'Gia Hân', 'Tiếng Anh'], [1, 14, 2, 'Đức Anh', 'Tiếng Anh'],
      [2, 1, 3, 'Bé Bông', 'Học vẽ'], [2, 9, 1, 'Tuấn Kiệt', 'Piano'], [2, 15, 1, 'Bảo Ngọc', 'Piano']],
  },
};

// After 14:00 in Vietnam the demo opens tomorrow's page, otherwise evening visitors would be offered hours already gone.
export function dayOf(now) {
  const vn = now + VN;
  return new Date(vn % DAY < 14 * 3600e3 ? vn : vn + DAY).toISOString().slice(0, 10);
}
export const startMs = (k, d, t) => Date.parse(d + 'T00:00:00Z') - VN + SETS[k].open * 60e3 + t * HALF;
export function gio(k, t) {
  const m = SETS[k].open + t * 30;
  return `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
}
export const lau = (n) => n === 1 ? '30 phút' : n % 2 ? `${(n - 1) / 2} giờ 30` : `${n / 2} giờ`;

// rows: [{k, c, t, n}] bookings of this session. Returns a Set of "column:row" that are taken.
export function busyOf(k, rows) {
  const b = new Set();
  const add = (c, t, n) => { for (let i = 0; i < n; i++) b.add(`${c}:${t + i}`); };
  SETS[k].seed.forEach(([c, t, n]) => add(c, t, n));
  rows.forEach((r) => { if (r.k === k) add(r.c, r.t, r.n); });
  return b;
}
export function fits(k, busy, c, t, n, d, now) {
  if (t < 0 || t + n > SLOTS || startMs(k, d, t) <= now) return false;
  for (let i = 0; i < n; i++) if (busy.has(`${c}:${t + i}`)) return false;
  return true;
}
// The three free openings closest to the one just refused; same person first when equally close.
export function nearest(k, busy, c, t, n, d, now) {
  const all = [];
  SETS[k].cols.forEach((_, cc) => {
    for (let tt = 0; tt < SLOTS; tt++) if (fits(k, busy, cc, tt, n, d, now)) all.push({ c: cc, t: tt, far: Math.abs(tt - t) + (cc === c ? 0 : .5) });
  });
  return all.sort((a, b) => a.far - b.far || a.t - b.t).slice(0, 3).map(({ c, t }) => ({ c, t }));
}
