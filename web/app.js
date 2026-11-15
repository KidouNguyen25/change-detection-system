import * as api from './api.js';

const app = document.getElementById('app');
const BG = '<img class="bg" alt="Biển Đồng Châu, Tiền Hải, Thái Bình" src="assets/thai-binh-dong-chau.jpg">';
const TYPES = { uav: 'UAV', flycam: 'Flycam', sentinel2: 'Sentinel-2' };
const CLASSES = [
  { id: '1', name: 'Tăng cây', sub: 'Xanh lên trên nền trống, bùn, lỗ tán' },
  { id: '2', name: 'Mất cây', sub: 'Không còn tán xanh' },
  { id: '3', name: 'Thay đổi trên tán cũ', sub: 'Còn cây, tán xanh lên hoặc giảm xanh' },
  { id: '0', name: 'Không thay đổi', sub: '' },
];

let user = null;
let timer = null; // bộ hẹn giờ thăm dò của trang chi tiết
let routeSeq = 0;
let currentRouteView = null;
let tabListeners = {};

const TAB_STORAGE_KEY = 'cds_new_tabs_v1';
const todayVnStr = () => new Intl.DateTimeFormat('en-CA', {
  timeZone: 'Asia/Ho_Chi_Minh',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
}).format(new Date());

const DEFAULT_S2_AOI_TEXT = JSON.stringify({
  type: 'Polygon',
  coordinates: [[
    [106.52, 20.53], [106.62, 20.53], [106.62, 20.60], [106.52, 20.60], [106.52, 20.53],
  ]],
}, null, 2);

const tabStore = {
  uav: {
    form: { ten: '', khu: '', tinh: '', huyen: '', ngayTruoc: '', ngaySau: '', nguoi: '', donvi: '', ghichu: '', min: '50' },
    files: { before: null, after: null },
    uploaded: {},
    progress: {},
    created: null,
    busy: false,
    err: '',
    hasNewResult: false,
    lastJobId: null,
  },
  flycam: {
    form: { ten: '', khu: '', ghichu: '', min: '100' },
    items: [],
    created: null,
    busy: false,
    err: '',
    hasNewResult: false,
    lastJobId: null,
  },
  sentinel2: {
    form: {
      ten: 'Phân tích biến động Sentinel-2 Thái Thụy',
      khu: 'Thái Thụy, Thái Bình',
      aoiMode: 'file',
      aoi: DEFAULT_S2_AOI_TEXT,
      aoiSourceName: 'Mặc định (Thái Thụy)',
      targetDate: todayVnStr(),
      compareMode: 'auto',
      compareDate: '',
      cloudThreshold: '20',
      nguoi: '',
      donvi: '',
      ghichu: '',
    },
    findingPair: false,
    pair: null,
    pairAoi: null,
    pairCloud: null,
    pairErr: null,
    previews: {},
    busy: false,
    created: null,
    err: '',
    errObj: null,
    hasNewResult: false,
    lastJobId: null,
  },
};

function loadTabStore() {
  try {
    const raw = sessionStorage.getItem(TAB_STORAGE_KEY);
    if (!raw) return;
    const saved = JSON.parse(raw);
    for (const key of ['uav', 'flycam', 'sentinel2']) {
      if (saved && saved[key] && typeof saved[key] === 'object') {
        Object.assign(tabStore[key].form, saved[key]);
      }
    }
  } catch { /* bỏ qua nếu sessionStorage không hợp lệ */ }
}

function saveTabStore() {
  try {
    sessionStorage.setItem(TAB_STORAGE_KEY, JSON.stringify({
      uav: tabStore.uav.form,
      flycam: tabStore.flycam.form,
      sentinel2: tabStore.sentinel2.form,
    }));
  } catch { /* bỏ qua giới hạn bộ nhớ trình duyệt */ }
}

loadTabStore();

function isTabRunning(key) {
  return Boolean(tabStore[key].busy || (key === 'sentinel2' && tabStore.sentinel2.findingPair));
}

function tabBadgeText(key) {
  if (isTabRunning(key)) return ' · Đang chạy';
  if (tabStore[key].hasNewResult) return ' · Mới';
  return '';
}

function analysisNavBadgeText() {
  if (['uav', 'flycam', 'sentinel2'].some(isTabRunning)) return ' · Đang chạy';
  if (['uav', 'flycam', 'sentinel2'].some((k) => tabStore[k].hasNewResult)) return ' · Mới';
  return '';
}

function refreshTabIndicators() {
  const navBadge = document.querySelector('[data-nav-badge="new"]');
  if (navBadge) navBadge.textContent = analysisNavBadgeText();
  for (const key of ['uav', 'flycam', 'sentinel2']) {
    const el = document.querySelector(`[data-tab-badge="${key}"]`);
    if (el) el.textContent = tabBadgeText(key);
  }
}

function notifyTab(key) {
  refreshTabIndicators();
  if (typeof tabListeners[key] === 'function') tabListeners[key]();
}

function analysisTabsHtml(active) {
  const tabs = [
    ['uav', '#/new', 'UAV, có tọa độ'],
    ['flycam', '#/new/flycam', 'Flycam, không tọa độ'],
    ['sentinel2', '#/new/sentinel2', 'Sentinel-2 (Vệ tinh)'],
  ];
  return `<nav class="tabs" role="tablist" aria-label="Loại phân tích">${tabs.map(([key, href, label]) => {
    const badge = `<span class="tab-badge" data-tab-badge="${key}">${tabBadgeText(key)}</span>`;
    return key === active
      ? `<span role="tab" aria-selected="true" aria-current="page">${label}${badge}</span>`
      : `<a href="${href}" role="tab" aria-selected="false">${label}${badge}</a>`;
  }).join('')}</nav>`;
}

// ---------- tiện ích ----------
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const $ = (sel, root = app) => root.querySelector(sel);
const fmt = (n, d) => Number(n).toLocaleString('vi-VN', { minimumFractionDigits: d, maximumFractionDigits: d });
const fmtDate = (iso) => (iso ? new Date(iso).toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' }) : '');
const fmtDateTime = (iso) => (iso ? new Date(iso).toLocaleString('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' }) : '');
const fmtDay = (ymd) => (ymd ? ymd.split('-').reverse().join('/') : '');
const fmtSize = (b) => (b >= 1073741824 ? fmt(b / 1073741824, 1) + ' GB' : fmt(b / 1048576, 1) + ' MB');
const chipClass = (s) => (s === 'done' ? 'done' : s === 'running' ? 'running' : s === 'failed' ? 'failed' : '');

function go(hash) { if (location.hash === hash) route(); else location.hash = hash; }
api.setUnauthorizedHandler(() => { user = null; go('#/login'); });

// ---------- khung chung ----------
const ICONS = {
  jobs: '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"></path>',
  new: '<path d="M12 5v14M5 12h14"></path>',
  profile: '<circle cx="12" cy="8" r="4"></circle><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"></path>',
};
function sidebar(active, body, wide) {
  const item = (key, href, label) => {
    const badge = key === 'new' ? `<span class="tab-badge" data-nav-badge="new">${analysisNavBadgeText()}</span>` : '';
    return `<a href="${href}"${key === active ? ' aria-current="page"' : ''}><svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">${ICONS[key]}</svg>${label}${badge}</a>`;
  };
  return `<aside class="panel${wide ? ' wide' : ''}">
    <div class="brand">Hệ thống biến động</div>
    <nav class="nav" aria-label="Điều hướng chính">${item('jobs', '#/jobs', 'Việc')}${item('new', '#/new', 'Phân tích')}${item('profile', '#/profile', 'Hồ sơ')}</nav>
    ${body}
    <div class="side-foot"><span>${esc(user.display_name || user.username)}</span><a href="#/login" id="logout">Đăng xuất</a></div>
  </aside>`;
}
function bindLogout() {
  $('#logout').onclick = async (e) => { e.preventDefault(); try { await api.logout(); } catch { /* bỏ qua */ } user = null; go('#/login'); };
}

function confirmDialog(title, text, okLabel) {
  return new Promise((resolve) => {
    const m = document.createElement('div');
    m.className = 'modal';
    m.innerHTML = `<div class="panel" role="dialog" aria-modal="true" aria-labelledby="dlg-t"><h2 id="dlg-t">${esc(title)}</h2><div>${esc(text)}</div>
      <div class="acts"><a href="#" class="link" id="dlg-no">Hủy</a><button type="button" class="btn danger" id="dlg-ok">${esc(okLabel)}</button></div></div>`;
    const opener = document.activeElement;
    const close = (v) => { m.remove(); if (opener && opener.focus) opener.focus(); resolve(v); };
    m.querySelector('#dlg-no').onclick = (e) => { e.preventDefault(); close(false); };
    m.querySelector('#dlg-ok').onclick = () => close(true);
    m.onkeydown = (e) => {
      if (e.key === 'Escape') close(false);
      if (e.key !== 'Tab') return;
      const f = [...m.querySelectorAll('a[href],button')];
      const first = f[0], last = f[f.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    };
    document.body.appendChild(m);
    m.querySelector('#dlg-ok').focus();
  });
}

// ---------- đăng nhập ----------
function loginPage() {
  app.innerHTML = `<div class="page">${BG}<div class="layout">
    <form class="panel login" id="f">
      <div class="brand-login">Hệ thống biến động</div>
      <h1>Đăng nhập</h1>
      <div><label for="u">Tên đăng nhập</label><input id="u" type="text" placeholder="nguyenvana" autocomplete="username" required aria-required="true" aria-describedby="e"></div>
      <div><label for="p">Mật khẩu</label><input id="p" type="password" placeholder="Tối thiểu 12 ký tự" autocomplete="current-password" required aria-required="true" aria-describedby="e"></div>
      <div class="err" id="e" role="alert" aria-live="assertive"></div>
      <button class="btn primary" type="submit">Đăng nhập</button>
      <div class="rows">
        <div><b>UAV</b><span>Ảnh có tọa độ, ra SHP và diện tích</span></div>
        <div><b>Flycam</b><span>Ảnh không tọa độ, báo theo pixel</span></div>
      </div>
    </form></div></div>`;
  $('#f').onsubmit = async (e) => {
    e.preventDefault();
    const btn = $('button[type=submit]');
    btn.disabled = true;
    try { user = await api.login($('#u').value.trim(), $('#p').value); go('#/jobs'); }
    catch (err) { $('#e').textContent = err.message; btn.disabled = false; }
  };
}

// ---------- danh sách việc ----------
const STATUS_FILTER = [['', 'Mọi trạng thái'], ['running', 'Đang tính'], ['queued', 'Trong hàng đợi'], ['done', 'Hoàn thành'], ['failed', 'Lỗi']];
const TYPE_FILTER = [['', 'Mọi loại'], ['uav', 'UAV'], ['flycam', 'Flycam'], ['sentinel2', 'Sentinel-2']];
const opts = (list) => list.map(([v, l]) => `<option value="${v}">${l}</option>`).join('');

function jobsPage() {
  const filters = `<div class="side-body">
    <h2>Bộ lọc</h2>
    <div><label for="tim">Tên việc</label><input id="tim" type="search" placeholder="Tìm theo tên"></div>
    <div><label for="tt">Trạng thái</label><select id="tt">${opts(STATUS_FILTER)}</select></div>
    <div><label for="loai">Loại</label><select id="loai">${opts(TYPE_FILTER)}</select></div>
    <div><label for="nguoi">Người tạo</label><select id="nguoi">${opts([['', 'Mọi người tạo'], ['me', 'Việc của tôi']])}</select></div>
    <a class="btn primary" href="#/new">Phân tích mới</a></div>`;
  app.innerHTML = `<div class="page">${BG}<div class="layout">${sidebar('jobs', filters)}
    <main class="panel"><header class="jobs-head"><h1>Công việc</h1></header>
    <div class="scroll-x"><div class="table"><div class="row head"><span>Tên việc</span><span>Loại</span><span>Trạng thái</span><span>Khu vực</span><span>Ngày tạo</span><span>Người tạo</span><span></span></div>
    <div id="rows" aria-live="polite"></div></div></div></main></div></div>`;
  bindLogout();

  const seq = routeSeq;
  let jobs = [];
  const draw = () => {
    const q = $('#tim').value.trim().toLowerCase();
    const shown = jobs.filter((j) => (j.name || '').toLowerCase().includes(q));
    $('#rows').innerHTML = shown.length ? shown.map(jobRow).join('') : '<div class="empty">Không có việc nào.</div>';
  };
  const load = async () => {
    clearTimeout(timer);
    if (seq !== routeSeq) return;
    try {
      jobs = await api.listJobs({ status: $('#tt').value, jobType: $('#loai').value, mine: $('#nguoi').value === 'me' });
      if (seq !== routeSeq) return;
      draw();
      if (jobs.some((j) => ['submitted', 'queued', 'running'].includes(j.status))) {
        timer = setTimeout(load, 3000);
      }
    } catch (err) {
      if (seq === routeSeq) $('#rows').innerHTML = `<div class="empty err">${esc(err.message)}</div>`;
    }
  };
  ['#tt', '#loai', '#nguoi'].forEach((s) => ($(s).onchange = load));
  $('#tim').oninput = draw;
  $('#rows').onclick = async (e) => {
    const delBtn = e.target.closest('button[data-del]');
    if (delBtn) {
      const id = delBtn.dataset.del;
      if (!(await confirmDialog('Xóa việc', `Xóa việc "${delBtn.dataset.name}"? Việc bị ẩn khỏi danh sách và xóa hẳn sau 7 ngày.`, 'Xóa'))) return;
      try { await api.deleteJob(id); jobs = jobs.filter((j) => j.job_id !== id); draw(); }
      catch (err) { alert(err.message); }
      return;
    }
    const saveBtn = e.target.closest('button[data-save]');
    if (saveBtn) {
      const id = saveBtn.dataset.save;
      try { await api.saveJob(id); jobs = jobs.map(j => j.job_id === id ? { ...j, saved: true, saved_at: new Date().toISOString(), expires_at: new Date(Date.now() + 30*24*60*60*1000).toISOString() } : j); draw(); }
      catch (err) { alert(err.message); }
      return;
    }
    const unsaveBtn = e.target.closest('button[data-unsave]');
    if (unsaveBtn) {
      const id = unsaveBtn.dataset.unsave;
      try { await api.unsaveJob(id); jobs = jobs.map(j => j.job_id === id ? { ...j, saved: false, saved_at: null, expires_at: j.finished_at ? new Date(new Date(j.finished_at).getTime() + 7*24*60*60*1000).toISOString() : null } : j); draw(); }
      catch (err) { alert(err.message); }
      return;
    }
  };
  load();
}

function jobRow(j) {
  const running = j.status === 'running';
  const pct = Math.round((j.progress || 0) * 100);
  const saved = j.saved === true;
  const expiresAt = j.expires_at ? fmtDateTime(j.expires_at) : (j.status === 'done' ? (saved ? '—' : '7 ngày sau hoàn thành') : '—');
  const saveBtn = j.status === 'done' && !running
    ? saved
      ? `<button type="button" class="btn small" data-unsave="${j.job_id}" data-name="${esc(j.name)}" title="Bỏ lưu (chuyển về 7 ngày)">Bỏ lưu</button>`
      : `<button type="button" class="btn primary small" data-save="${j.job_id}" data-name="${esc(j.name)}" title="Lưu (giữ 30 ngày)">Lưu</button>`
    : '';
  const archiveBtn = !running
    ? `<button type="button" class="btn sm-danger" data-del="${j.job_id}" data-name="${esc(j.name)}">Xóa</button>`
    : '';
  const savedBadge = saved ? `<span class="chip done" style="margin-left:6px">Đã lưu</span>` : '';
  const expiresInfo = j.status === 'done' && !running ? `<span class="date row-expire" title="Hết hạn xóa">${esc(expiresAt)}</span>` : '';
  return `<div class="row">
    <a class="name" href="#/jobs/${j.job_id}">${esc(j.name || 'Không tên')}</a>
    <span>${esc(TYPES[j.job_type] || j.job_type)}</span>
    <div class="stat"><span class="chip ${chipClass(j.status)}">${esc(j.status_label)}</span>${savedBadge}
      ${running ? `<div class="bar" role="progressbar" aria-label="Tiến độ" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${pct}"><div><i style="width:${pct}%"></i></div><span>${pct}%</span></div>` : ''}
      ${j.status === 'failed' && j.message ? `<span class="err">${esc(j.message)}</span>` : ''}</div>
    <span>${esc((j.metadata && j.metadata.area_name) || '')}</span>
    <span class="date">${fmtDate(j.created_at)}</span>
    <span>${esc(j.created_by && j.created_by.username)}</span>
    <span class="row-actions">${saveBtn}${archiveBtn}${expiresInfo}</span>
  </div>`;
}

// ---------- phân tích mới (UAV) ----------
async function runUavSubmit() {
  const st = tabStore.uav;
  if (st.busy) return;
  st.busy = true;
  st.err = '';
  st.hasNewResult = false;
  st.lastJobId = null;
  notifyTab('uav');
  const f = st.form;
  try {
    if (!st.created) {
      st.created = await api.createJob({
        job_type: 'uav',
        name: f.ten.trim() || undefined,
        params: { min_area_m2: Number(f.min) || 50 },
        metadata: {
          area_name: f.khu.trim(), province_id: f.tinh || null, district_id: f.huyen || null,
          captured_before: f.ngayTruoc || null, captured_after: f.ngaySau || null,
          operator_name: f.nguoi.trim(), organization: f.donvi.trim(), note: f.ghichu.trim(),
        },
      });
    }
    for (const role of ['before', 'after']) {
      if (st.uploaded[role]) continue;
      st.progress[role] = 0;
      notifyTab('uav');
      st.uploaded[role] = await api.uploadFile(st.created.upload_urls[role], st.files[role], (p) => {
        st.progress[role] = p;
        notifyTab('uav');
      });
      notifyTab('uav');
    }
    await api.submitJob(st.created.submit_url);
    const jobId = st.created.job.job_id;
    st.busy = false;
    st.lastJobId = jobId;
    st.created = null;
    st.files = { before: null, after: null };
    st.uploaded = {};
    st.progress = {};
    if (currentRouteView === 'uav') {
      refreshTabIndicators();
      go('#/jobs/' + jobId);
      return;
    }
    st.hasNewResult = true;
    notifyTab('uav');
  } catch (ex) {
    st.err = ex.message || 'Lỗi gửi việc.';
    st.busy = false;
    notifyTab('uav');
  }
}

function newPage() {
  const st = tabStore.uav;
  st.hasNewResult = false;
  refreshTabIndicators();
  const f = st.form;
  if (!f.nguoi && user) f.nguoi = user.display_name || '';

  const field = (id, label, type = 'text', extra = '') => `<div><label for="${id}">${label}</label><input id="${id}" type="${type}" ${extra}></div>`;
  const UAV_MIN_DATE = '1990-01-01';
  const todayVn = todayVnStr();
  const dateField = (id, label) => `<div><label for="${id}">${label}</label><input id="${id}" type="date" min="${UAV_MIN_DATE}" max="${todayVn}" aria-describedby="${id}-err"><small id="${id}-err" class="err" role="alert" style="display:block;margin-top:4px"></small></div>`;

  app.innerHTML = `<div class="page">${BG}<div class="layout">
    ${sidebar('new', `<div class="side-body"><h2>Kiểm tra</h2><ul class="check" id="check" aria-live="polite"></ul></div>`)}
    <main class="panel new"><form id="f" novalidate>
      <div class="new-head"><h1>Phân tích mới</h1>${analysisTabsHtml('uav')}</div>
      <div class="drops" id="drops"></div>
      <div class="info"><h2>Thông tin việc</h2>
        <div class="full"><label for="ten">Tên việc</label><input id="ten" type="text"></div>
        <div class="full"><label for="khu">Khu vực</label><input id="khu" type="text"></div>
        <div><label for="tinh">Tỉnh</label><select id="tinh"><option value="">Đang tải…</option></select></div>
        <div><label for="huyen">Huyện</label><select id="huyen" disabled><option value="">Chọn huyện</option></select></div>
        <small id="region-status" role="status" aria-live="polite" style="display:block;grid-column:1/-1;color:var(--muted)">Đang tải…</small>
        ${dateField('ngay-truoc', 'Ngày chụp ảnh trước')}${dateField('ngay-sau', 'Ngày chụp ảnh sau')}
        ${field('nguoi', 'Người thực hiện', 'text')}${field('donvi', 'Đơn vị công tác')}
        <div class="full"><label for="ghichu">Ghi chú</label><textarea id="ghichu" rows="2" placeholder="Không bắt buộc"></textarea></div>
        ${field('min', 'Diện tích tối thiểu (m²)', 'number', 'min="0" style="font-variant-numeric:tabular-nums"')}
      </div>
      <div class="new-foot"><span class="err" id="e" role="alert"></span>${st.lastJobId ? `<a class="link" href="#/jobs/${esc(st.lastJobId)}">Xem kết quả vừa gửi</a>` : ''}<a class="link" href="#/jobs">Hủy</a><button class="btn primary" type="submit" id="go">${st.busy ? 'Đang tải lên…' : 'Gửi tính toán'}</button></div>
    </form></main></div></div>`;
  bindLogout();

  const bindVal = (sel, key) => {
    const el = $(sel);
    el.value = f[key] ?? '';
    el.addEventListener('input', () => { f[key] = el.value; saveTabStore(); });
  };
  bindVal('#ten', 'ten');
  bindVal('#khu', 'khu');
  bindVal('#ngay-truoc', 'ngayTruoc');
  bindVal('#ngay-sau', 'ngaySau');
  bindVal('#nguoi', 'nguoi');
  bindVal('#donvi', 'donvi');
  bindVal('#ghichu', 'ghichu');
  bindVal('#min', 'min');

  const drops = $('#drops');
  const check = () => {
    const item = (role) => (st.files[role] ? '<span class="ok">Hợp lệ</span>' : '<span class="no">Còn thiếu</span>');
    $('#check').innerHTML = `<li><span>Ảnh trước</span>${item('before')}</li><li><span>Ảnh sau</span>${item('after')}</li>
      <li><span>Hai ảnh chồng lấp</span><span>Chưa kiểm tra</span></li>
      <li><span>Thông tin việc</span>${$('#ten').value.trim() ? '<span class="ok">Đã nhập</span>' : '<span>Chưa nhập</span>'}</li>`;
  };
  const drawDrop = (role) => {
    const label = role === 'before' ? 'Ảnh trước' : 'Ảnh sau';
    const el = drops.querySelector(`[data-role=${role}]`);
    const file = st.files[role];
    if (file) {
      const info = st.uploaded[role] ? `${fmt(st.uploaded[role].width, 0)} × ${fmt(st.uploaded[role].height, 0)} px, ${st.uploaded[role].band_count} kênh` : '';
      el.className = 'drop';
      el.innerHTML = `<div class="top"><span class="title">${label}</span><span class="chip done">Hợp lệ</span></div>
        <span class="fname">${esc(file.name)}</span><span>${fmtSize(file.size)}</span>
        ${role in st.progress ? `<div class="bar" role="progressbar" aria-label="Tiến độ tải ${label}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.round(st.progress[role] * 100)}"><div><i style="width:${Math.round(st.progress[role] * 100)}%"></i></div><span>${Math.round(st.progress[role] * 100)}%</span></div>` : ''}
        ${info ? `<span>${info}</span>` : ''}
        <button type="button" class="btn small" data-pick${st.busy ? ' disabled' : ''}>Đổi ảnh</button>`;
    } else {
      el.className = 'drop empty-drop';
      el.innerHTML = `<svg aria-hidden="true" width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="var(--text)" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12M7 10l5 5 5-5M4 21h16"></path></svg>
        <span class="title">${label}</span><span>Kéo thả tệp vào đây, hoặc</span>
        <button type="button" class="btn primary small" data-pick${st.busy ? ' disabled' : ''}>Chọn tệp</button>`;
    }
    check();
  };
  const setFile = (role, file) => {
    if (!file || st.busy) return;
    if (!/\.tiff?$/i.test(file.name)) { $('#e').textContent = 'Chỉ nhận tệp GeoTIFF (.tif, .tiff).'; return; }
    $('#e').textContent = '';
    st.err = '';
    st.files[role] = file;
    delete st.uploaded[role];
    delete st.progress[role];
    if (st.created) st.created = null;
    drawDrop(role);
  };
  ['before', 'after'].forEach((role) => {
    const el = document.createElement('div');
    el.dataset.role = role;
    drops.appendChild(el);
    const input = document.createElement('input');
    input.type = 'file'; input.accept = '.tif,.tiff'; input.hidden = true;
    input.onchange = () => { setFile(role, input.files[0]); input.value = ''; };
    el.onclick = (e) => { if (e.target.closest('[data-pick]')) input.click(); };
    el.ondragover = (e) => { e.preventDefault(); el.classList.add('over'); };
    el.ondragleave = () => { el.classList.remove('over'); };
    el.ondrop = (e) => { e.preventDefault(); el.classList.remove('over'); setFile(role, e.dataTransfer.files[0]); };
    drawDrop(role);
  });
  $('#ten').addEventListener('input', check);

  const syncUavUi = () => {
    $('#e').textContent = st.err || '';
    const goBtn = $('#go');
    goBtn.disabled = st.busy;
    goBtn.textContent = st.busy ? 'Đang tải lên…' : 'Gửi tính toán';
    ['before', 'after'].forEach(drawDrop);
  };
  tabListeners.uav = syncUavUi;
  syncUavUi();

  // tỉnh, huyện
  const tinhEl = $('#tinh');
  const huyenEl = $('#huyen');
  const regionStatus = $('#region-status');
  const loadDistricts = async (code, restoreDistrict) => {
    huyenEl.innerHTML = '<option value="">Chọn huyện</option>';
    huyenEl.disabled = true;
    regionStatus.style.color = 'var(--muted)';
    regionStatus.textContent = '';
    if (!code) return;
    huyenEl.innerHTML = '<option value="">Đang tải…</option>';
    regionStatus.textContent = 'Đang tải…';
    try {
      const list = await api.districts(code);
      huyenEl.innerHTML = '<option value="">Chọn huyện</option>' + list.map((d) => `<option value="${esc(d.code ?? d.id)}">${esc(d.name)}</option>`).join('');
      if (restoreDistrict) huyenEl.value = restoreDistrict;
      huyenEl.disabled = false;
      regionStatus.textContent = '';
    } catch {
      huyenEl.innerHTML = '<option value="">Chọn huyện</option>';
      regionStatus.style.color = 'var(--danger)';
      regionStatus.textContent = 'Không tải được danh sách quận huyện. Bạn vẫn có thể gửi việc mà không cần chọn huyện.';
    }
  };
  api.provinces().then((list) => {
    tinhEl.innerHTML = '<option value="">Chọn tỉnh</option>' + list.map((p) => `<option value="${esc(p.code ?? p.id)}">${esc(p.name)}</option>`).join('');
    regionStatus.style.color = 'var(--muted)';
    regionStatus.textContent = '';
    if (f.tinh) {
      tinhEl.value = f.tinh;
      if (tinhEl.value) loadDistricts(tinhEl.value, f.huyen);
    }
  }).catch(() => {
    tinhEl.innerHTML = '<option value="">Chọn tỉnh</option>';
    regionStatus.style.color = 'var(--danger)';
    regionStatus.textContent = 'Không tải được danh sách tỉnh thành. Bạn vẫn có thể gửi việc mà không cần chọn tỉnh/huyện.';
  });
  tinhEl.onchange = () => {
    f.tinh = tinhEl.value;
    f.huyen = '';
    saveTabStore();
    loadDistricts(f.tinh, '');
  };
  huyenEl.onchange = () => { f.huyen = huyenEl.value; saveTabStore(); };

  const validateUavDate = (id) => {
    const el = $('#' + id);
    const errEl = $('#' + id + '-err');
    const val = el.value;
    if (!val) { errEl.textContent = ''; return true; }
    const ok = /^\d{4}-\d{2}-\d{2}$/.test(val) && val >= UAV_MIN_DATE && val <= todayVn;
    errEl.textContent = ok ? '' : 'Ngày phải nằm trong khoảng 01/01/1990 đến hôm nay';
    return ok;
  };
  ['ngay-truoc', 'ngay-sau'].forEach((id) => {
    $('#' + id).addEventListener('blur', () => validateUavDate(id));
    $('#' + id).addEventListener('change', () => validateUavDate(id));
  });

  $('#f').onsubmit = async (e) => {
    e.preventDefault();
    if (st.busy) return;
    st.err = '';
    const err = $('#e');
    err.textContent = '';
    if (!st.files.before || !st.files.after) { err.textContent = 'Cần chọn đủ ảnh trước và ảnh sau.'; return; }
    if (!validateUavDate('ngay-truoc') || !validateUavDate('ngay-sau')) {
      err.textContent = 'Ngày phải nằm trong khoảng 01/01/1990 đến hôm nay';
      return;
    }
    runUavSubmit();
  };
}

// ---------- phân tích mới (flycam) ----------
async function runFlycamSubmit() {
  const st = tabStore.flycam;
  if (st.busy) return;
  st.busy = true;
  st.err = '';
  st.hasNewResult = false;
  st.lastJobId = null;
  notifyTab('flycam');
  const f = st.form;
  try {
    if (!st.created) {
      st.created = await api.createJob({
        job_type: 'flycam', name: f.ten.trim() || undefined,
        params: { min_pixels: Number(f.min) || 100 },
        metadata: { area_name: f.khu.trim(), operator_name: user ? (user.display_name || '') : '', note: f.ghichu.trim() },
      });
    }
    for (const [i, it] of st.items.entries()) {
      if (it.done) continue;
      it.progress = 0;
      notifyTab('flycam');
      await api.uploadFile(`/api/jobs/${st.created.job.job_id}/images/${i + 1}`, it.file,
        (p) => { it.progress = p; notifyTab('flycam'); }, it.name.trim() || undefined);
      it.done = true;
      notifyTab('flycam');
    }
    await api.submitJob(st.created.submit_url);
    const jobId = st.created.job.job_id;
    st.busy = false;
    st.lastJobId = jobId;
    st.created = null;
    st.items = [];
    if (currentRouteView === 'flycam') {
      refreshTabIndicators();
      go('#/jobs/' + jobId);
      return;
    }
    st.hasNewResult = true;
    notifyTab('flycam');
  } catch (ex) {
    st.err = ex.message || 'Lỗi gửi việc.';
    st.busy = false;
    st.items.forEach((it) => { if (!it.done) delete it.progress; });
    notifyTab('flycam');
  }
}

function newFlycamPage() {
  const st = tabStore.flycam;
  st.hasNewResult = false;
  refreshTabIndicators();
  const f = st.form;
  app.innerHTML = `<div class="page">${BG}<div class="layout">
    ${sidebar('new', '')}
    <main class="panel new"><form id="f" novalidate>
      <div class="new-head"><h1>Phân tích mới</h1>${analysisTabsHtml('flycam')}</div>
      <div class="drops"><div class="drop empty-drop" id="drop">
        <span class="title">Ảnh flycam</span><span>Kéo thả nhiều ảnh vào đây, hoặc</span>
        <button type="button" class="btn primary small" id="pick"${st.busy ? ' disabled' : ''}>Chọn ảnh</button>
        <input id="files" type="file" accept=".jpg,.jpeg,.png,.tif,.tiff" multiple hidden></div></div>
      <div class="fly-list" id="list" aria-live="polite"></div>
      <div class="info"><h2>Thông tin việc</h2>
        <div class="full"><label for="ten">Tên việc</label><input id="ten" type="text"></div>
        <div class="full"><label for="khu">Khu vực</label><input id="khu" type="text"></div>
        <div class="full"><label for="ghichu">Ghi chú</label><textarea id="ghichu" rows="2" placeholder="Không bắt buộc"></textarea></div>
        <div><label for="min">Vùng tối thiểu (điểm ảnh)</label><input id="min" type="number" min="1"></div>
      </div>
      <div class="new-foot"><span class="err" id="e" role="alert"></span>${st.lastJobId ? `<a class="link" href="#/jobs/${esc(st.lastJobId)}">Xem kết quả vừa gửi</a>` : ''}<a class="link" href="#/jobs">Hủy</a><button class="btn primary" type="submit" id="go">${st.busy ? 'Đang tải lên…' : 'Gửi tính toán'}</button></div>
    </form></main></div></div>`;
  bindLogout();

  const bindVal = (sel, key) => {
    const el = $(sel);
    el.value = f[key] ?? '';
    el.addEventListener('input', () => { f[key] = el.value; saveTabStore(); });
  };
  bindVal('#ten', 'ten');
  bindVal('#khu', 'khu');
  bindVal('#ghichu', 'ghichu');
  bindVal('#min', 'min');

  const stem = (n) => n.replace(/\.[^.]+$/, '');
  const draw = () => {
    $('#list').innerHTML = st.items.map((it, i) => `<div class="fly-item">
      <span class="fname">${esc(it.file.name)} (${fmtSize(it.file.size)})</span>
      <input type="text" data-name="${i}" value="${esc(it.name)}" placeholder="${esc(stem(it.file.name))}" aria-label="Tên ảnh ${esc(it.file.name)}"${st.busy ? ' disabled' : ''}>
      <span>${it.done ? 'Đã tải' : it.progress != null ? Math.round(it.progress * 100) + '%' : `<button type="button" class="btn small" data-rm="${i}"${st.busy ? ' disabled' : ''}>Bỏ</button>`}</span></div>`).join('');
  };
  const syncFlycamUi = () => {
    $('#e').textContent = st.err || '';
    $('#pick').disabled = st.busy;
    $('#go').disabled = st.busy;
    $('#go').textContent = st.busy ? 'Đang tải lên…' : 'Gửi tính toán';
    draw();
  };
  tabListeners.flycam = syncFlycamUi;
  syncFlycamUi();

  const add = (list) => {
    if (st.busy) return;
    const ok = [...list].filter((fItem) => /\.(jpe?g|png|tiff?)$/i.test(fItem.name));
    st.err = ok.length < list.length ? 'Chỉ nhận ảnh JPEG, PNG hoặc TIFF.' : '';
    $('#e').textContent = st.err;
    st.created = null;
    ok.forEach((fItem) => st.items.push({ file: fItem, name: '' }));
    st.items.forEach((it) => { delete it.done; delete it.progress; });
    draw();
  };
  $('#pick').onclick = () => { if (!st.busy) $('#files').click(); };
  $('#files').onchange = (e) => { add(e.target.files); e.target.value = ''; };
  const drop = $('#drop');
  drop.ondragover = (e) => { e.preventDefault(); drop.classList.add('over'); };
  drop.ondragleave = () => drop.classList.remove('over');
  drop.ondrop = (e) => { e.preventDefault(); drop.classList.remove('over'); add(e.dataTransfer.files); };
  $('#list').oninput = (e) => { if (e.target.dataset.name) st.items[e.target.dataset.name].name = e.target.value; };
  $('#list').onclick = (e) => {
    const b = e.target.closest('button[data-rm]');
    if (!b || st.busy) return;
    st.items.splice(Number(b.dataset.rm), 1);
    st.created = null;
    st.items.forEach((it) => { delete it.done; delete it.progress; });
    draw();
  };

  $('#f').onsubmit = (e) => {
    e.preventDefault();
    if (st.busy) return;
    st.err = '';
    const err = $('#e');
    err.textContent = '';
    if (!st.items.length) { err.textContent = 'Cần chọn ít nhất một ảnh.'; return; }
    runFlycamSubmit();
  };
}

// ---------- phân tích mới (sentinel-2) ----------
function showSentinel2Error(target, err) {
  target.textContent = err && err.message ? err.message : 'Lỗi không xác định.';
  if (err && (err.status === 409 || /Khóa Earth Engine|Hồ sơ/i.test(err.message || ''))) {
    const link = document.createElement('a');
    link.className = 'btn small';
    link.href = '#/profile';
    link.textContent = 'Mở Hồ sơ để tải lại khóa';
    link.style.marginTop = '8px';
    target.append(document.createElement('br'), link);
    return;
  }
  if (!err || !err.serverReason || !(err.status === 503 || (err.status >= 400 && err.status < 500))) return;
  const hint = document.createElement('small');
  hint.className = 'err';
  hint.textContent = 'Thử tăng ngưỡng mây hoặc chọn ngày khác.';
  target.append(document.createElement('br'), hint);
}

function s2TideWarningHtml(pair) {
  const hasWarnings = Array.isArray(pair && pair.warnings) && pair.warnings.length > 0;
  if (!pair || (!pair.fallback && pair.tide_rule_met !== false && !hasWarnings)) return '';
  const warnLines = Array.isArray(pair.warnings) && pair.warnings.length
    ? pair.warnings.map((w) => `<div>${esc(w)}</div>`).join('')
    : '<div>Không có cặp cảnh đạt điều kiện triều thấp (30% thấp nhất trong ±45 ngày).</div>';
  const bPct = pair.before && pair.before.tide_percentile != null ? `${fmt(pair.before.tide_percentile, 1)}%` : '—';
  const aPct = pair.after && pair.after.tide_percentile != null ? `${fmt(pair.after.tide_percentile, 1)}%` : '—';
  return `<div class="s2-tide-warn" role="alert" style="padding:10px 12px;border:1px solid var(--c3);background:rgba(245,158,11,.12);color:var(--c3);font-size:12px;line-height:1.45;display:flex;flex-direction:column;gap:4px">${warnLines}<div>Phân vị triều: Cảnh trước <b>${bPct}</b> · Cảnh sau <b>${aPct}</b></div></div>`;
}

async function runSentinel2FindPair(dateVal, aoi, cloudThreshold, compareDate) {
  const st = tabStore.sentinel2;
  if (st.findingPair) return;
  st.findingPair = true;
  st.pair = null;
  st.pairAoi = aoi;
  st.pairCloud = cloudThreshold;
  st.pairErr = null;
  st.previews = {};
  notifyTab('sentinel2');
  try {
    const pair = await api.getSentinel2Pair(dateVal, aoi, cloudThreshold, compareDate);
    st.pair = pair;
    ['before', 'after'].forEach((role) => {
      const scene = pair[role];
      st.previews[role] = { status: 'loading' };
      api.getSentinel2SceneImage({ sceneId: scene.scene_id, sceneDate: scene.date, aoi, kind: 'preview' })
        .then((blob) => {
          st.previews[role] = { status: 'ok', url: URL.createObjectURL(blob) };
          notifyTab('sentinel2');
        })
        .catch((ex) => {
          st.previews[role] = { status: 'err', message: ex.message || 'lỗi không xác định.' };
          notifyTab('sentinel2');
        });
    });
    if (currentRouteView !== 'sentinel2') st.hasNewResult = true;
  } catch (err) {
    st.pair = null;
    st.pairErr = err;
    if (currentRouteView !== 'sentinel2') st.hasNewResult = true;
  } finally {
    st.findingPair = false;
    notifyTab('sentinel2');
  }
}

async function runSentinel2Submit(payload) {
  const st = tabStore.sentinel2;
  if (st.busy) return;
  st.busy = true;
  st.err = '';
  st.errObj = null;
  notifyTab('sentinel2');
  try {
    if (!st.created) st.created = await api.createJob(payload);
    await api.submitJob(st.created.submit_url);
    const jobId = st.created.job.job_id;
    st.created = null;
    st.lastJobId = jobId;
    if (currentRouteView === 'sentinel2') {
      go('#/jobs/' + jobId);
    } else {
      st.hasNewResult = true;
    }
  } catch (ex) {
    st.errObj = ex;
    st.err = ex && ex.message ? ex.message : 'Lỗi không xác định.';
    if (currentRouteView !== 'sentinel2') st.hasNewResult = true;
  } finally {
    st.busy = false;
    notifyTab('sentinel2');
  }
}

function newSentinel2Page() {
  const st = tabStore.sentinel2;
  st.hasNewResult = false;
  refreshTabIndicators();

  const S2_MIN_DATE = '2015-06-23';
  const todayVn = todayVnStr();
  if (!st.form.targetDate) st.form.targetDate = todayVn;
  if (!st.form.nguoi && user.display_name) st.form.nguoi = user.display_name;

  const field = (id, label, type = 'text', extra = '') => `<div><label for="${id}">${label}</label><input id="${id}" type="${type}" ${extra}></div>`;

  app.innerHTML = `<div class="page">${BG}<div class="layout">
    ${sidebar('new', `<div class="side-body"><h2>Lưu ý mô hình</h2><p style="font-size:12px;line-height:1.5;margin:0">Hệ thống tự động lựa chọn cặp cảnh Sentinel-2 đạt chuẩn: mây trong ranh &le; 20%, phủ ranh &ge; 99%, &ge; 95% điểm mẫu sạch, mực triều thuộc 30% thấp nhất; tìm trong ±45 ngày quanh ngày chọn và cùng ngày năm trước (mở thêm ±15 ngày nếu không có cảnh đạt). Hai cảnh xét riêng, không cần bằng nhau. Độ phân giải không gian 10 m.</p></div>`)}
    <main class="panel new"><form id="f" novalidate>
      <div class="new-head"><h1>Phân tích mới</h1>${analysisTabsHtml('sentinel2')}</div>
      <div class="info"><h2>Thông tin & Vùng nghiên cứu</h2>
        <div class="full"><label for="ten">Tên việc</label><input id="ten" type="text" value="${esc(st.form.ten)}"></div>
        <div class="full"><label for="khu">Khu vực</label><input id="khu" type="text" value="${esc(st.form.khu)}"></div>
        <div class="full glass-box" id="aoi-box">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;flex-wrap:wrap;gap:8px">
            <span style="font-size:13px;font-weight:600;color:var(--text)">Vùng nghiên cứu (AOI)</span>
            <div class="seg" role="group" aria-label="Cách nhập vùng nghiên cứu">
              <button type="button" data-aoi-mode="file" aria-pressed="${st.form.aoiMode === 'paste' ? 'false' : 'true'}">Tải tệp</button>
              <button type="button" data-aoi-mode="paste" aria-pressed="${st.form.aoiMode === 'paste' ? 'true' : 'false'}">Dán GeoJSON</button>
            </div>
          </div>
          <div id="aoi-panel-file" ${st.form.aoiMode === 'paste' ? 'hidden' : ''}>
            <label for="aoi-file">Tải tệp vùng nghiên cứu (shapefile .zip, KML, KMZ hoặc GeoJSON)</label>
            <input id="aoi-file" type="file" accept=".zip,.kml,.kmz,.geojson,.json" aria-describedby="aoi-file-status">
            <small id="aoi-file-status" role="status" aria-live="polite" style="color:var(--muted)">Shapefile cần đủ .shp, .dbf và .prj trong một tệp .zip; hệ tọa độ khác WGS84 sẽ được tự đổi.</small>
          </div>
          <div id="aoi-panel-paste" ${st.form.aoiMode === 'paste' ? '' : 'hidden'}>
            <label for="aoi">Dán AOI (GeoJSON Polygon, tọa độ WGS84 Thái Thụy: Kinh độ 106–107, Vĩ độ 20–21)</label>
            <textarea id="aoi" rows="5" spellcheck="false" class="mono" aria-describedby="aoi-hint">${esc(st.form.aoi || DEFAULT_S2_AOI_TEXT)}</textarea>
            <small id="aoi-hint" style="color:var(--muted)">Định dạng GeoJSON Polygon hoặc MultiPolygon, tọa độ [Kinh độ, Vĩ độ]</small>
          </div>
          <div class="aoi-preview-wrap" id="aoi-preview-wrap">
            <div id="aoi-preview-map" class="aoi-preview-map" aria-label="Bản đồ xem trước vùng nghiên cứu"></div>
            <div id="aoi-preview-meta" class="aoi-preview-meta" aria-live="polite"></div>
          </div>
        </div>
        <div class="full glass-box">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;flex-wrap:wrap;gap:8px">
            <label for="target-date" style="margin:0;font-size:13px;font-weight:600;color:var(--text)">Ngày phân tích mục tiêu (Năm nay)</label>
            <span class="chip done">Tự động chọn cảnh theo triều &amp; mây</span>
          </div>
          <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">
            <input id="target-date" type="date" min="${S2_MIN_DATE}" max="${todayVn}" value="${esc(st.form.targetDate)}" aria-describedby="target-date-err" style="max-width:220px">
            <button type="button" class="btn primary small" id="btn-find-pair">Tìm cặp cảnh tối ưu</button>
          </div>
          <small id="target-date-err" class="err" role="alert" style="display:block;margin-top:6px"></small>
          <div style="margin-top:10px">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;flex-wrap:wrap;gap:8px">
              <span style="font-size:13px;font-weight:600;color:var(--text)">Ngày kỳ trước</span>
              <div class="seg" role="group" aria-label="Cách chọn ngày kỳ trước">
                <button type="button" data-compare-mode="auto" aria-pressed="${st.form.compareMode === 'custom' ? 'false' : 'true'}">Tự động (hệ thống tìm cùng kỳ năm trước)</button>
                <button type="button" data-compare-mode="custom" aria-pressed="${st.form.compareMode === 'custom' ? 'true' : 'false'}">Chọn ngày so sánh</button>
              </div>
            </div>
            <div id="compare-date-wrap" ${st.form.compareMode === 'custom' ? '' : 'hidden'}>
              <input id="compare-date" type="date" min="${S2_MIN_DATE}" max="${todayVn}" value="${esc(st.form.compareDate || '')}" aria-describedby="compare-date-err" aria-label="Ngày so sánh" style="max-width:220px">
              <small id="compare-date-err" class="err" role="alert" style="display:block;margin-top:6px"></small>
            </div>
          </div>
          <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:10px">
            <label for="cloud-threshold-number" style="margin:0">Ngưỡng mây (%)</label>
            <input id="cloud-threshold-number" type="number" min="0" max="100" step="1" value="${esc(st.form.cloudThreshold || '20')}" style="max-width:90px">
            <input id="cloud-threshold-range" type="range" min="0" max="100" step="1" value="${esc(st.form.cloudThreshold || '20')}" style="max-width:220px">
            <span style="font-size:12px;color:var(--muted)">Ngưỡng mây tối đa trong ranh giới</span>
          </div>
          <div id="pair-result-box" style="margin-top:12px" aria-live="polite" role="status">
            <span style="font-size:12px;color:var(--muted)">Chọn ngày và nhấn "Tìm cặp cảnh tối ưu" để hệ thống tự động lọc cảnh ít mây (&le;20%), triều thấp theo Open-Meteo, hiện cả cảnh năm trước.</span>
          </div>
        </div>
        ${field('nguoi', 'Người thực hiện', 'text', `value="${esc(st.form.nguoi)}"`)}${field('donvi', 'Đơn vị công tác', 'text', `value="${esc(st.form.donvi)}"`)}
        <div class="full"><label for="ghichu">Ghi chú</label><textarea id="ghichu" rows="2" placeholder="Không bắt buộc">${esc(st.form.ghichu)}</textarea></div>
      </div>
      <div class="new-foot"><span class="err" id="e" role="alert"></span>${st.lastJobId ? `<a class="btn small" href="#/jobs/${esc(st.lastJobId)}">Xem việc vừa tạo</a>` : ''}<a class="link" href="#/jobs">Hủy</a><button class="btn primary" type="submit" id="go">Gửi tính toán</button></div>
    </form></main></div></div>`;
  bindLogout();

  const bindSave = (id, key) => {
    const el = $(id);
    if (!el) return;
    el.addEventListener('input', () => { st.form[key] = el.value; saveTabStore(); });
  };
  bindSave('#ten', 'ten');
  bindSave('#khu', 'khu');
  bindSave('#nguoi', 'nguoi');
  bindSave('#donvi', 'donvi');
  bindSave('#ghichu', 'ghichu');

  const setAoiMode = (mode) => {
    st.form.aoiMode = mode;
    saveTabStore();
    document.querySelectorAll('[data-aoi-mode]').forEach((btn) => {
      btn.setAttribute('aria-pressed', btn.dataset.aoiMode === mode ? 'true' : 'false');
    });
    $('#aoi-panel-file').hidden = mode !== 'file';
    $('#aoi-panel-paste').hidden = mode !== 'paste';
    if (aoiMap) aoiMap.invalidateSize();
  };
  document.querySelectorAll('[data-aoi-mode]').forEach((btn) => {
    btn.onclick = () => setAoiMode(btn.dataset.aoiMode);
  });

  let aoiMap = null;
  let aoiLayer = null;

  const ringAreaM2 = (ring) => {
    if (!Array.isArray(ring) || ring.length < 3) return 0;
    const rad = Math.PI / 180;
    const r = 6378137;
    let sum = 0;
    for (let i = 0; i < ring.length - 1; i++) {
      const [lng1, lat1] = ring[i];
      const [lng2, lat2] = ring[i + 1];
      sum += (lng2 - lng1) * rad * (2 + Math.sin(lat1 * rad) + Math.sin(lat2 * rad));
    }
    return Math.abs(sum) * r * r / 2;
  };

  const ringVertices = (ring) => {
    if (!Array.isArray(ring) || ring.length === 0) return 0;
    const first = ring[0];
    const last = ring[ring.length - 1];
    const closed = ring.length > 1 && first[0] === last[0] && first[1] === last[1];
    return closed ? ring.length - 1 : ring.length;
  };

  const computeAoiMetrics = (geom) => {
    const polys = geom.type === 'Polygon' ? [geom.coordinates] : geom.coordinates;
    let vertices = 0;
    let areaM2 = 0;
    for (const poly of polys) {
      if (!Array.isArray(poly) || poly.length === 0) continue;
      vertices += ringVertices(poly[0]);
      areaM2 += ringAreaM2(poly[0]);
      for (let i = 1; i < poly.length; i++) {
        vertices += ringVertices(poly[i]);
        areaM2 -= ringAreaM2(poly[i]);
      }
    }
    return { vertices, areaHa: Math.max(0, areaM2) / 10000 };
  };

  const updateAoiPreview = (geom) => {
    const meta = $('#aoi-preview-meta');
    const mapHost = $('#aoi-preview-map');
    if (!geom) {
      meta.innerHTML = `<span class="err">AOI không hợp lệ, chưa thể vẽ xem trước.</span>`;
      if (aoiLayer && aoiMap) { aoiMap.removeLayer(aoiLayer); aoiLayer = null; }
      return;
    }
    const { vertices, areaHa } = computeAoiMetrics(geom);
    meta.innerHTML = `<span>Nguồn: <b>${esc(st.form.aoiSourceName || 'Mặc định (Thái Thụy)')}</b></span><span>Số đỉnh: <b>${fmt(vertices, 0)}</b></span><span>Diện tích: <b>${fmt(areaHa, 2)} ha</b></span>`;
    const leaflet = window.L;
    if (!leaflet || !mapHost) return;
    if (!aoiMap) {
      aoiMap = leaflet.map(mapHost, { attributionControl: false }).setView([20.54, 106.57], 11);
      leaflet.tileLayer(
        'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        { maxZoom: 20 },
      ).addTo(aoiMap);
    }
    if (aoiLayer) aoiMap.removeLayer(aoiLayer);
    aoiLayer = leaflet.geoJSON(geom, {
      style: { color: '#22D3EE', weight: 2, fillColor: '#22D3EE', fillOpacity: 0.16 },
    }).addTo(aoiMap);
    const bounds = aoiLayer.getBounds();
    if (bounds && bounds.isValid()) aoiMap.fitBounds(bounds, { padding: [16, 16] });
  };

  $('#aoi-file').addEventListener('change', async (event) => {
    const file = event.target.files && event.target.files[0];
    const status = $('#aoi-file-status');
    if (!file) return;
    status.style.color = 'var(--muted)';
    status.textContent = 'Đang đọc tệp...';
    try {
      const data = await api.uploadAoiFile(file);
      const aoiJson = JSON.stringify(data.aoi);
      $('#aoi').value = aoiJson;
      st.form.aoi = aoiJson;
      st.form.aoiSourceName = file.name;
      saveTabStore();
      updateAoiPreview(data.aoi);
      status.textContent = `Đã nạp vùng từ tệp ${file.name}.`;
    } catch (err) {
      status.style.color = 'var(--danger)';
      status.textContent = err.message || 'Không đọc được tệp.';
      event.target.value = '';
    }
  });

  $('#aoi').addEventListener('input', () => {
    st.form.aoi = $('#aoi').value;
    st.form.aoiSourceName = 'Dán GeoJSON';
    saveTabStore();
    try {
      const parsed = JSON.parse($('#aoi').value);
      if (parsed && ['Polygon', 'MultiPolygon'].includes(parsed.type)) updateAoiPreview(parsed);
      else updateAoiPreview(null);
    } catch {
      updateAoiPreview(null);
    }
  });

  try {
    updateAoiPreview(JSON.parse($('#aoi').value));
  } catch {
    updateAoiPreview(null);
  }

  const parseAoi = () => {
    try {
      const parsed = JSON.parse($('#aoi').value);
      if (!parsed || !parsed.type || !['Polygon', 'MultiPolygon'].includes(parsed.type)) {
        throw new Error('AOI phải là GeoJSON Polygon hoặc MultiPolygon.');
      }
      return parsed;
    } catch (err) {
      throw new Error('Định dạng AOI không hợp lệ: ' + err.message);
    }
  };

  const numberThreshold = $('#cloud-threshold-number');
  const rangeThreshold = $('#cloud-threshold-range');
  const readThreshold = () => {
    const value = Number(numberThreshold.value);
    if (!Number.isFinite(value) || value < 0 || value > 100) throw new Error('Ngưỡng mây phải là số từ 0 đến 100.');
    return Math.round(value);
  };
  const syncThreshold = (value) => {
    const rounded = Math.min(100, Math.max(0, Math.round(Number(value))));
    numberThreshold.value = String(rounded);
    rangeThreshold.value = String(rounded);
    st.form.cloudThreshold = String(rounded);
    saveTabStore();
  };
  rangeThreshold.oninput = () => syncThreshold(rangeThreshold.value);
  numberThreshold.oninput = () => {
    const value = Number(numberThreshold.value);
    if (Number.isFinite(value)) syncThreshold(value);
  };
  numberThreshold.onblur = () => {
    if (numberThreshold.value === '') syncThreshold(10);
    else syncThreshold(numberThreshold.value);
  };

  const dateInput = $('#target-date');
  const dateErr = $('#target-date-err');
  const compareDateInput = $('#compare-date');
  const compareDateErr = $('#compare-date-err');
  const compareDateWrap = $('#compare-date-wrap');
  const isValidTargetDate = (val) => /^\d{4}-\d{2}-\d{2}$/.test(val) && val >= S2_MIN_DATE && val <= todayVn;
  const compareDateErrorMsg = (val) => {
    if (st.form.compareMode !== 'custom') return '';
    if (!isValidTargetDate(val)) return 'Ngày so sánh phải nằm trong khoảng 23/06/2015 đến hôm nay';
    if (isValidTargetDate(dateInput.value) && val >= dateInput.value) return 'Ngày so sánh phải trước ngày phân tích mục tiêu';
    return '';
  };
  const syncFindPairBtn = () => {
    const ok = isValidTargetDate(dateInput.value) && !compareDateErrorMsg(compareDateInput.value);
    if (!st.findingPair && !st.busy) $('#btn-find-pair').disabled = !ok;
  };
  const validateTargetDate = () => {
    const ok = isValidTargetDate(dateInput.value);
    dateErr.textContent = ok ? '' : 'Ngày phải nằm trong khoảng 23/06/2015 đến hôm nay';
    syncFindPairBtn();
    return ok;
  };
  const validateCompareDate = () => {
    const msg = compareDateErrorMsg(compareDateInput.value);
    compareDateErr.textContent = msg;
    syncFindPairBtn();
    return !msg;
  };
  const setCompareMode = (mode) => {
    st.form.compareMode = mode === 'custom' ? 'custom' : 'auto';
    saveTabStore();
    document.querySelectorAll('[data-compare-mode]').forEach((btn) => {
      btn.setAttribute('aria-pressed', btn.dataset.compareMode === st.form.compareMode ? 'true' : 'false');
    });
    compareDateWrap.hidden = st.form.compareMode !== 'custom';
    if (st.form.compareMode === 'custom') validateCompareDate();
    else {
      compareDateErr.textContent = '';
      syncFindPairBtn();
    }
  };
  document.querySelectorAll('[data-compare-mode]').forEach((btn) => {
    btn.onclick = () => setCompareMode(btn.dataset.compareMode);
  });
  const setFindingState = (locked) => {
    ['#target-date', '#compare-date', '#cloud-threshold-number', '#cloud-threshold-range', '#aoi-file', '#aoi'].forEach((sel) => {
      const el = $(sel);
      if (el) el.disabled = locked;
    });
    $('#btn-find-pair').disabled = locked || !isValidTargetDate(dateInput.value) || Boolean(compareDateErrorMsg(compareDateInput.value));
    document.querySelectorAll('[data-aoi-mode], [data-compare-mode]').forEach((el) => { el.disabled = locked; });
  };

  const saveBlob = (blob, name) => {
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = name;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  };

  const renderPreviewHost = (host, role, scene) => {
    if (!host) return;
    const prev = st.previews[role];
    if (prev && prev.status === 'ok') {
      if (host.querySelector('img')) return;
      const img = document.createElement('img');
      img.alt = `Ảnh xem trước cảnh Sentinel-2 ngày ${scene.date}`;
      img.style.cssText = 'width:100%;height:auto;max-height:360px;object-fit:contain;background:var(--card)';
      img.src = prev.url;
      host.textContent = '';
      host.appendChild(img);
    } else if (prev && prev.status === 'err') {
      host.textContent = 'Không tải được ảnh xem trước: ' + prev.message;
    } else {
      host.innerHTML = '<small style="color:var(--muted)">Đang tải ảnh xem trước...</small>';
    }
  };

  let lastPairRenderKey = '';
  const renderPairBox = () => {
    const box = $('#pair-result-box');
    if (!box) return;
    const pairKey = st.findingPair
      ? 'finding'
      : st.pairErr
        ? `err:${st.pairErr.message || ''}`
        : st.pair
          ? `pair:${st.pair.before.scene_id}:${st.pair.after.scene_id}`
          : 'idle';

    if (pairKey !== lastPairRenderKey) {
      lastPairRenderKey = pairKey;
      if (st.findingPair) {
        box.className = '';
        box.innerHTML = `<div class="s2-loading" aria-busy="true"><div class="s2-loading-row"><span class="s2-spinner" aria-hidden="true"></span><span>Đang tìm cặp cảnh…</span></div><div class="s2-progress-track" aria-hidden="true"><div class="s2-progress-bar"></div></div></div>`;
        return;
      }
      if (st.pairErr) {
        box.className = 'err';
        showSentinel2Error(box, st.pairErr);
        return;
      }
      if (!st.pair) {
        box.className = '';
        box.innerHTML = '<span style="font-size:12px;color:var(--muted)">Chọn ngày và nhấn "Tìm cặp cảnh tối ưu" để hệ thống tự động lọc cảnh ít mây (&le;20%), triều thấp theo Open-Meteo, hiện cả cảnh năm trước.</span>';
        return;
      }

      const pair = st.pair;
      const b = pair.before;
      const a = pair.after;
      const usedCloud = pair.cloud_threshold_used ?? st.pairCloud ?? 20;
      box.className = '';
      box.innerHTML = `
        <div class="s2-pair-grid">
          <div style="display:flex;flex-direction:column;gap:4px;font-size:12px">
            <div style="font-weight:600;color:var(--accent)">Ảnh năm trước (Trước): Ngày ${esc(b.date)}</div>
            <div class="mono" style="font-size:11px;color:var(--text);word-break:break-all">${esc(b.scene_id)}</div>
            <div>Mây trong ranh: <b>${fmt(b.aoi_cloud_pct, 1)}%</b> · Phủ ranh: <b>${fmt(b.coverage_pct, 1)}%</b> · Điểm mẫu sạch: <b>${fmt(b.sample_clean_pct, 1)}%</b></div>
            <div>Mực triều: <b>${b.tide_level_m} m</b>${b.tide_rate_m_per_hour != null ? ` (${b.tide_rate_m_per_hour > 0 ? '+' : ''}${b.tide_rate_m_per_hour} m/h)` : ''}${b.tide_percentile != null ? ` · Phân vị triều: <b>${fmt(b.tide_percentile, 1)}%</b>` : ''}</div>
            <div class="s2-scene-preview" data-scene="before" style="min-height:48px"><small style="color:var(--muted)">Đang tải ảnh xem trước...</small></div>
            <div><button type="button" class="btn small" data-dl="before">Tải ảnh cảnh (GeoTIFF: B2, B3, B4, B8)</button></div>
          </div>
          <div style="display:flex;flex-direction:column;gap:4px;font-size:12px">
            <div style="font-weight:600;color:var(--ok)">Ảnh năm nay (Sau): Ngày ${esc(a.date)}</div>
            <div class="mono" style="font-size:11px;color:var(--text);word-break:break-all">${esc(a.scene_id)}</div>
            <div>Mây trong ranh: <b>${fmt(a.aoi_cloud_pct, 1)}%</b> · Phủ ranh: <b>${fmt(a.coverage_pct, 1)}%</b> · Điểm mẫu sạch: <b>${fmt(a.sample_clean_pct, 1)}%</b></div>
            <div>Mực triều: <b>${a.tide_level_m} m</b>${a.tide_rate_m_per_hour != null ? ` (${a.tide_rate_m_per_hour > 0 ? '+' : ''}${a.tide_rate_m_per_hour} m/h)` : ''}${a.tide_percentile != null ? ` · Phân vị triều: <b>${fmt(a.tide_percentile, 1)}%</b>` : ''}</div>
            <div class="s2-scene-preview" data-scene="after" style="min-height:48px"><small style="color:var(--muted)">Đang tải ảnh xem trước...</small></div>
            <div><button type="button" class="btn small" data-dl="after">Tải ảnh cảnh (GeoTIFF: B2, B3, B4, B8)</button></div>
          </div>
          <div style="grid-column:1/-1;border-top:1px solid var(--border);padding-top:8px;display:flex;flex-direction:column;gap:6px;font-size:12px">
            ${s2TideWarningHtml(pair)}
            <div>Chênh lệch mực triều: <b>${pair.tide_delta_m} m</b> · Nguồn triều: <i>${esc(pair.tide_source || 'Open-Meteo Marine')}</i></div>
            ${!pair.fallback && pair.tide_rule_met !== false && pair.warnings && pair.warnings.length ? `<div style="color:var(--c3)">Cảnh báo: ${pair.warnings.map(esc).join('; ')}</div>` : ''}
            ${pair.tide_notice ? `<small style="color:var(--muted)">${esc(pair.tide_notice)}</small>` : ''}
            <div>Ngưỡng mây đã dùng: <b>${fmt(usedCloud, 0)}%</b></div>
            <div><button type="button" class="btn small" id="btn-pair-info">Tải thông tin cặp cảnh (JSON)</button></div>
          </div>
        </div>`;

      const scenes = { before: b, after: a };
      Object.entries(scenes).forEach(([role, scene]) => {
        const host = box.querySelector(`[data-scene="${role}"]`);
        const button = box.querySelector(`[data-dl="${role}"]`);
        button.onclick = async () => {
          const label = button.textContent;
          button.disabled = true;
          button.textContent = 'Đang tạo tệp, vui lòng chờ...';
          try {
            const blob = await api.getSentinel2SceneImage({ sceneId: scene.scene_id, sceneDate: scene.date, aoi: st.pairAoi || parseAoi(), kind: 'geotiff' });
            saveBlob(blob, `${scene.scene_id}.tif`);
          } catch (ex) {
            host.insertAdjacentHTML('beforeend', `<div class="err" role="alert">${esc(ex.message || 'Không tải được tệp.')}</div>`);
          } finally {
            button.disabled = false;
            button.textContent = label;
          }
        };
      });
      $('#btn-pair-info').onclick = () => {
        saveBlob(new Blob([JSON.stringify(pair, null, 2)], { type: 'application/json' }), `cap_canh_${b.date}_${a.date}.json`);
      };
    }

    if (st.pair) {
      ['before', 'after'].forEach((role) => {
        renderPreviewHost(box.querySelector(`[data-scene="${role}"]`), role, st.pair[role]);
      });
    }
  };

  const syncS2Ui = () => {
    setFindingState(st.findingPair || st.busy);
    const goBtn = $('#go');
    if (goBtn) {
      goBtn.disabled = st.busy || st.findingPair;
      goBtn.textContent = st.busy ? 'Đang gửi…' : 'Gửi tính toán';
    }
    const errEl = $('#e');
    if (errEl) {
      if (st.errObj) showSentinel2Error(errEl, st.errObj);
      else errEl.textContent = st.err || '';
    }
    renderPairBox();
  };

  tabListeners.sentinel2 = syncS2Ui;
  syncS2Ui();

  const findPair = () => {
    if (st.findingPair) return;
    const box = $('#pair-result-box');
    if (!validateTargetDate()) {
      st.pairErr = new Error('Ngày phải nằm trong khoảng 23/06/2015 đến hôm nay');
      st.pair = null;
      renderPairBox();
      return;
    }
    if (!validateCompareDate()) {
      st.pairErr = new Error(compareDateErr.textContent || 'Ngày so sánh không hợp lệ');
      st.pair = null;
      renderPairBox();
      return;
    }
    const dateVal = dateInput.value;
    const compareDateVal = st.form.compareMode === 'custom' ? compareDateInput.value : undefined;
    let cloudThreshold;
    try {
      cloudThreshold = readThreshold();
    } catch (err) {
      st.pairErr = err;
      st.pair = null;
      renderPairBox();
      return;
    }
    let aoi;
    try {
      aoi = parseAoi();
    } catch (err) {
      st.pairErr = err;
      st.pair = null;
      renderPairBox();
      return;
    }
    box.className = '';
    runSentinel2FindPair(dateVal, aoi, cloudThreshold, compareDateVal);
  };

  $('#btn-find-pair').onclick = findPair;
  dateInput.addEventListener('blur', validateTargetDate);
  dateInput.addEventListener('input', () => {
    st.form.targetDate = dateInput.value;
    saveTabStore();
    if (st.form.compareMode === 'custom') validateCompareDate();
  });
  dateInput.addEventListener('change', () => {
    st.form.targetDate = dateInput.value;
    saveTabStore();
    validateTargetDate();
    if (st.form.compareMode === 'custom') validateCompareDate();
  });
  compareDateInput.addEventListener('blur', validateCompareDate);
  compareDateInput.addEventListener('input', () => {
    st.form.compareDate = compareDateInput.value;
    saveTabStore();
    validateCompareDate();
  });
  compareDateInput.addEventListener('change', () => {
    st.form.compareDate = compareDateInput.value;
    saveTabStore();
    validateCompareDate();
  });

  $('#f').onsubmit = (e) => {
    e.preventDefault();
    if (st.busy) return;
    st.err = '';
    st.errObj = null;
    const err = $('#e');
    err.textContent = '';
    const v = (id) => $(id).value.trim();

    const name = v('#ten');
    if (!name) { err.textContent = 'Vui lòng nhập tên việc.'; return; }

    const targetDate = dateInput.value;
    if (!validateTargetDate()) { err.textContent = 'Ngày phải nằm trong khoảng 23/06/2015 đến hôm nay'; return; }
    if (!validateCompareDate()) { err.textContent = compareDateErr.textContent; return; }
    const compareDate = st.form.compareMode === 'custom' ? compareDateInput.value : undefined;

    let cloudThreshold;
    try {
      cloudThreshold = readThreshold();
    } catch (ex) {
      err.textContent = ex.message;
      return;
    }

    let aoi;
    try {
      aoi = parseAoi();
    } catch (ex) {
      err.textContent = ex.message;
      return;
    }

    const s2Params = {
      target_date: targetDate,
      aoi,
      cloud_threshold: cloudThreshold,
    };
    if (compareDate) s2Params.compare_date = compareDate;

    runSentinel2Submit({
      job_type: 'sentinel2',
      name,
      params: s2Params,
      metadata: {
        area_name: v('#khu') || 'Thái Thụy, Thái Bình',
        captured_before: st.pair ? st.pair.before.date : undefined,
        captured_after: st.pair ? st.pair.after.date : targetDate,
        operator_name: v('#nguoi'),
        organization: v('#donvi'),
        note: v('#ghichu'),
      },
    });
  };
}

// ---------- hồ sơ ----------
function profilePage() {
  const isAdmin = user.role === 'admin';
  const body = `<div class="side-body"><h1 class="small">Tài khoản</h1><dl>
    <dt>Đăng nhập</dt><dd>${esc(user.username)}</dd>
    <dt>Tên</dt><dd>${esc(user.display_name)}</dd>
    <dt>Vai trò</dt><dd>${isAdmin ? 'Quản trị' : 'Người dùng'}</dd>
    <dt>Quyền</dt><dd>${isAdmin ? 'Xem và xóa mọi việc' : 'Xem mọi việc, xóa việc của mình'}</dd></dl>
    <a class="btn primary" href="#/profile/password">Đổi mật khẩu</a></div>`;
  app.innerHTML = `<div class="page">${BG}<div class="layout">${sidebar('profile', body)}
    <main class="panel keys">
      <section aria-labelledby="ee-t">
        <h2 id="ee-t">Google Earth Engine</h2>
        <div id="ee-status" role="status" aria-live="polite"><p>Đang kiểm tra trạng thái...</p></div>
        <form class="keys-form" id="ee-form" novalidate style="display:flex;flex-direction:column;gap:12px;align-items:stretch">
          <div class="k-name">
            <label for="ee-file">Tệp khóa JSON của tài khoản dịch vụ Google (service account)</label>
            <input id="ee-file" type="file" accept=".json,application/json" aria-describedby="ee-file-info">
            <small id="ee-file-info" role="status" aria-live="polite" style="color:var(--muted)">Chọn tệp .json tải từ Google Cloud (Keys, Add key, JSON). Hệ thống tự đọc dự án và email trong tệp.</small>
          </div>
          <div style="font-size:12px;color:var(--muted);line-height:1.4">
            Khóa được mã hóa an toàn trên máy chủ và chỉ dùng khi phân tích Sentinel-2. Khóa không bao giờ hiển thị lại sau khi lưu. Khuyến nghị chỉ gửi qua kết nối bảo mật HTTPS.
          </div>
          <div class="err" id="ee-err" role="alert"></div>
          <p id="ee-msg" role="status" style="color:var(--ok);margin:0;font-size:12px"></p>
          <div style="display:flex;gap:12px;align-items:center">
            <button class="btn primary" type="submit" id="btn-ee-save">Lưu khóa Earth Engine</button>
          </div>
        </form>
      </section>

      <section aria-labelledby="keys-t" style="margin-top:32px;padding-top:24px;border-top:1px solid var(--border)">
        <h2 id="keys-t">Khóa API</h2>
        <form class="keys-form" id="keys-f">
          <div class="k-name"><label for="key-name">Tên khóa</label><input id="key-name" type="text" autocomplete="off" required aria-required="true" aria-describedby="keys-e"></div>
          <div class="k-days"><label for="key-days">Hết hạn sau</label><select id="key-days">${opts(KEY_EXPIRY)}</select></div>
          <button class="btn primary" type="submit" id="key-go">Tạo khóa</button>
        </form>
        <div class="err" id="keys-e" role="alert"></div>
        <div class="key-new" id="key-new" role="status" aria-live="polite"></div>
        <p id="keys-status" role="status"></p>
        <div id="keys-list"><p>Đang tải.</p></div>
      </section>
    </main></div></div>`;
  bindLogout();
  bindEarthEngine();
  bindKeys();
}

const KEY_EXPIRY = [['', 'Không hết hạn'], ['30', '30 ngày'], ['90', '90 ngày'], ['365', '365 ngày']];

// ---------- đổi mật khẩu ----------
function changePasswordPage() {
  app.innerHTML = `<div class="page">${BG}<div class="layout">
    ${sidebar('profile', `<div class="side-body"><h1 class="small">Tài khoản</h1><dl>
      <dt>Đăng nhập</dt><dd>${esc(user.username)}</dd>
      <dt>Tên</dt><dd>${esc(user.display_name)}</dd>
      <dt>Vai trò</dt><dd>${user.role === 'admin' ? 'Quản trị' : 'Người dùng'}</dd>
      <dt>Quyền</dt><dd>${user.role === 'admin' ? 'Xem và xóa mọi việc' : 'Xem mọi việc, xóa việc của mình'}</dd></dl></div>`)}
    <main class="panel keys" aria-labelledby="pwd-t"><h2 id="pwd-t">Đổi mật khẩu</h2>
      <form class="keys-form" id="pwd-f">
        <div class="k-name"><label for="cur-pwd">Mật khẩu hiện tại</label><input id="cur-pwd" type="password" autocomplete="current-password" required aria-required="true" aria-describedby="pwd-e"></div>
        <div class="k-name"><label for="new-pwd">Mật khẩu mới</label><input id="new-pwd" type="password" autocomplete="new-password" required aria-required="true" aria-describedby="pwd-e" minlength="12" placeholder="Tối thiểu 12 ký tự"></div>
        <div class="k-name"><label for="cfm-pwd">Xác nhận mật khẩu mới</label><input id="cfm-pwd" type="password" autocomplete="new-password" required aria-required="true" aria-describedby="pwd-e" placeholder="Nhập lại mật khẩu mới"></div>
        <div class="err" id="pwd-e" role="alert"></div>
        <div class="form-actions">
          <a class="btn" href="#/profile">Quay lại</a>
          <button class="btn primary" type="submit" id="pwd-go">Đổi mật khẩu</button>
        </div>
      </form>
      <p id="pwd-status" role="status"></p>
    </main></div></div>`;
  bindLogout();

  $('#pwd-f').onsubmit = async (e) => {
    e.preventDefault();
    const err = $('#pwd-e');
    const status = $('#pwd-status');
    err.textContent = ''; status.textContent = '';
    const cur = $('#cur-pwd').value;
    const nw = $('#new-pwd').value;
    const cfm = $('#cfm-pwd').value;
    if (nw !== cfm) { err.textContent = 'Mật khẩu xác nhận không khớp.'; return; }
    if (nw.length < 12) { err.textContent = 'Mật khẩu mới phải có ít nhất 12 ký tự.'; return; }
    if (nw === cur) { err.textContent = 'Mật khẩu mới phải khác mật khẩu hiện tại.'; return; }
    const btn = $('#pwd-go');
    btn.disabled = true;
    try {
      await api.changePassword(cur, nw);
      status.textContent = 'Đổi mật khẩu thành công. Đang chuyển về trang đăng nhập...';
      btn.disabled = false;
      // API xóa tất cả session, cần đăng nhập lại
      await new Promise(r => setTimeout(r, 800));
      go('#/login');
    } catch (ex) {
      err.textContent = ex.message;
      btn.disabled = false;
    }
  };
}

function keyRow(k) {
  const expired = k.expires_at && new Date(k.expires_at) < new Date();
  return `<tr><td>${esc(k.name)}</td><td>${esc(k.prefix)}</td><td>${fmtDateTime(k.created_at)}</td>
    <td>${k.expires_at ? fmtDate(k.expires_at) + (expired ? ' (đã hết hạn)' : '') : 'Không hết hạn'}</td>
    <td>${k.last_used_at ? fmtDateTime(k.last_used_at) : 'Chưa dùng'}</td>
    <td><button type="button" class="btn sm-danger" data-revoke="${esc(k.id)}" data-name="${esc(k.name)}" aria-label="Thu hồi khóa ${esc(k.name)}">Thu hồi</button></td></tr>`;
}

function bindKeys() {
  const nameEl = $('#key-name'), daysEl = $('#key-days'), goBtn = $('#key-go');
  const err = $('#keys-e'), fresh = $('#key-new'), status = $('#keys-status'), list = $('#keys-list');
  let items = [];

  const draw = () => {
    list.innerHTML = items.length
      ? `<div class="scroll-x"><table aria-label="Danh sách khóa API"><thead><tr><th scope="col">Tên</th><th scope="col">Tiền tố</th><th scope="col">Tạo lúc</th><th scope="col">Hết hạn</th><th scope="col">Dùng lần cuối</th><th scope="col" aria-label="Thao tác"></th></tr></thead>
        <tbody>${items.map(keyRow).join('')}</tbody></table></div>`
      : '<p>Chưa có khóa nào.</p>';
  };
  const load = async () => {
    try { items = await api.listKeys(); draw(); }
    catch (ex) { list.innerHTML = ''; err.textContent = ex.message; }
  };
  nameEl.oninput = () => nameEl.removeAttribute('aria-invalid');

  $('#keys-f').onsubmit = async (e) => {
    e.preventDefault();
    err.textContent = ''; status.textContent = '';
    const name = nameEl.value.trim();
    if (!name) { err.textContent = 'Nhập tên khóa.'; nameEl.setAttribute('aria-invalid', 'true'); nameEl.focus(); return; }
    goBtn.disabled = true;
    try {
      const { secret } = await api.createKey(name, daysEl.value ? Number(daysEl.value) : null);
      // Khóa chỉ nằm trong DOM của trang này, không lưu ở đâu khác.
      fresh.innerHTML = `<label for="key-secret">Khóa mới "${esc(name)}"</label>
        <div class="copy"><input id="key-secret" type="text" readonly autocomplete="off" spellcheck="false" aria-describedby="key-once"><button type="button" class="btn" id="key-copy">Sao chép</button></div>
        <p id="key-once">Khóa chỉ hiện một lần. Lưu lại trước khi rời trang.</p>`;
      const secretEl = fresh.querySelector('#key-secret');
      secretEl.value = secret;
      secretEl.onfocus = () => secretEl.select();
      fresh.querySelector('#key-copy').onclick = async () => {
        try { await navigator.clipboard.writeText(secretEl.value); status.textContent = 'Đã sao chép khóa.'; }
        catch { secretEl.focus(); secretEl.select(); status.textContent = 'Không sao chép tự động được. Khóa đã được chọn, hãy sao chép bằng Ctrl+C.'; }
      };
      nameEl.value = '';
      goBtn.disabled = false;
      secretEl.focus();
      await load();
    } catch (ex) { err.textContent = ex.message; goBtn.disabled = false; nameEl.focus(); }
  };

  list.onclick = async (e) => {
    const b = e.target.closest('button[data-revoke]');
    if (!b) return;
    const id = b.dataset.revoke, name = b.dataset.name;
    if (!(await confirmDialog('Thu hồi khóa', `Thu hồi khóa "${name}"? Chương trình đang dùng khóa này sẽ bị từ chối. Không thể hoàn tác.`, 'Thu hồi'))) return;
    err.textContent = ''; status.textContent = '';
    const i = Math.max(0, items.findIndex((k) => String(k.id) === id));
    try {
      await api.revokeKey(id);
      items = items.filter((k) => String(k.id) !== id);
      draw();
      status.textContent = `Đã thu hồi khóa "${name}".`;
      const btns = list.querySelectorAll('button[data-revoke]');
      (btns[Math.min(i, btns.length - 1)] || nameEl).focus();
    } catch (ex) { err.textContent = ex.message; }
  };

  load();
}

function bindEarthEngine() {
  const statusEl = $('#ee-status');
  const formEl = $('#ee-form');
  const fileEl = $('#ee-file');
  const fileInfoEl = $('#ee-file-info');
  const errEl = $('#ee-err');
  const msgEl = $('#ee-msg');
  const saveBtn = $('#btn-ee-save');

  let currentSecret = null;

  const renderStatus = () => {
    if (currentSecret && currentSecret.unreadable) {
      statusEl.innerHTML = `<div class="glass-box" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;padding:12px;border-color:var(--danger)">
        <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">
          <span class="chip failed">Khóa không đọc được</span>
          <span style="font-size:12px;color:var(--text)">Khóa Earth Engine đã lưu không còn đọc được. Vui lòng tải lại tệp JSON khóa ở bên dưới.</span>
        </div>
        <button type="button" class="btn small primary" id="btn-ee-reupload">Chọn tệp khóa mới</button>
      </div>`;
      const reupBtn = statusEl.querySelector('#btn-ee-reupload');
      if (reupBtn) reupBtn.onclick = () => { fileEl.focus(); fileEl.click(); };
    } else if (!currentSecret || (!currentSecret.configured && !currentSecret.has_secret)) {
      statusEl.innerHTML = `<div class="glass-box" style="display:flex;align-items:center;gap:10px;padding:12px">
        <span class="chip">Chưa cấu hình</span>
        <span style="font-size:12px;color:var(--muted)">Chưa có khóa riêng. Các tác vụ Sentinel-2 sẽ dùng cấu hình mặc định của hệ thống (nếu có).</span>
      </div>`;
    } else {
      const proj = currentSecret.project || currentSecret.ee_project || '(Chưa rõ)';
      const fp = currentSecret.fingerprint || currentSecret.key_fingerprint || '(Không có)';
      statusEl.innerHTML = `<div class="glass-box" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;padding:12px">
        <div style="display:flex;flex-direction:column;gap:4px;font-size:12px">
          <div style="display:flex;align-items:center;gap:8px">
            <span class="chip done">Đã cấu hình</span>
            <span>Dự án: <strong style="color:var(--text)" class="mono">${esc(proj)}</strong></span>
          </div>
          <div>Dấu vân tay: <code class="mono" style="background:rgba(12,17,26,.6);padding:2px 8px;border-radius:6px;border:1px solid var(--border);color:var(--ok)">${esc(fp)}</code></div>
        </div>
        <button type="button" class="btn sm-danger" id="btn-ee-delete">Xóa khóa</button>
      </div>`;
      const delBtn = statusEl.querySelector('#btn-ee-delete');
      if (delBtn) {
        delBtn.onclick = async () => {
          if (!(await confirmDialog('Xóa khóa Earth Engine', 'Bạn có chắc chắn muốn xóa khóa Earth Engine riêng? Các tác vụ Sentinel-2 tiếp theo sẽ không dùng khóa này nữa.', 'Xóa khóa'))) return;
          errEl.textContent = '';
          msgEl.textContent = '';
          try {
            await api.deleteEarthEngineSecret();
            currentSecret = null;
            renderStatus();
            msgEl.textContent = 'Đã xóa khóa Earth Engine thành công.';
          } catch (ex) {
            errEl.textContent = ex.message;
          }
        };
      }
    }
  };

  const loadStatus = async () => {
    try {
      currentSecret = await api.getEarthEngineSecret();
      renderStatus();
    } catch (ex) {
      statusEl.innerHTML = `<p class="err">Không lấy được trạng thái khóa: ${esc(ex.message)}</p>`;
    }
  };

  let pending = null; // {project, json} đọc từ tệp, chỉ giữ trong bộ nhớ trang

  const readKeyFile = async (file) => {
    if (file.size > 64 * 1024) throw new Error('Tệp quá lớn (tối đa 64 KB), có vẻ không phải khóa service account.');
    let data;
    try { data = JSON.parse(await file.text()); }
    catch { throw new Error('Tệp không phải JSON hợp lệ.'); }
    if (!data || data.type !== 'service_account') throw new Error('Đây không phải tệp khóa service account (thiếu "type": "service_account").');
    const missing = ['project_id', 'client_email', 'private_key'].filter((k) => typeof data[k] !== 'string' || !data[k].trim());
    if (missing.length) throw new Error('Tệp thiếu trường: ' + missing.join(', ') + '.');
    if (!data.private_key.includes('BEGIN PRIVATE KEY')) throw new Error('private_key không hợp lệ (thiếu BEGIN PRIVATE KEY).');
    return { project: data.project_id.trim(), email: data.client_email.trim(), json: JSON.stringify(data) };
  };

  fileEl.onchange = async () => {
    errEl.textContent = '';
    msgEl.textContent = '';
    pending = null;
    saveBtn.disabled = true;
    const file = fileEl.files && fileEl.files[0];
    if (!file) return;
    try {
      const key = await readKeyFile(file);
      pending = key;
      fileInfoEl.textContent = `Đã đọc tệp: dự án ${key.project}, tài khoản ${key.email}. Bấm Lưu để mã hóa và lưu.`;
      saveBtn.disabled = false;
    } catch (ex) {
      fileEl.value = '';
      fileInfoEl.textContent = 'Chọn tệp .json tải từ Google Cloud (Keys, Add key, JSON).';
      errEl.textContent = ex.message;
    }
  };
  saveBtn.disabled = true;

  formEl.onsubmit = async (e) => {
    e.preventDefault();
    errEl.textContent = '';
    msgEl.textContent = '';
    if (!pending) { errEl.textContent = 'Vui lòng chọn tệp khóa JSON.'; return; }
    saveBtn.disabled = true;
    try {
      await api.saveEarthEngineSecret(pending.project, pending.json);
      msgEl.textContent = 'Đã lưu khóa Earth Engine thành công.';
      pending = null;
      fileEl.value = '';
      fileInfoEl.textContent = 'Chọn tệp .json tải từ Google Cloud (Keys, Add key, JSON).';
      await loadStatus();
    } catch (ex) {
      errEl.textContent = ex.message;
      saveBtn.disabled = false;
    }
  };

  loadStatus();
}

// ---------- kết quả ----------
async function jobPage(id) {
  const seq = routeSeq;
  app.innerHTML = `<div class="page">${BG}</div>`;
  const poll = async () => {
    clearTimeout(timer);
    if (seq !== routeSeq) return;
    let job;
    try { job = await api.getJob(id); }
    catch (err) { if (seq === routeSeq) renderJobError(err); return; }
    if (seq !== routeSeq) return;
    renderJob(job);
    if (['submitted', 'queued', 'running'].includes(job.status)) timer = setTimeout(poll, 3000);
  };
  poll();
}

function renderJobError(err) {
  app.innerHTML = `<div class="page">${BG}<div class="layout"><div class="panel" style="padding:24px"><div class="err" role="alert">${esc(err.message)}</div><p><a class="link" href="#/jobs">Về danh sách việc</a></p></div></div></div>`;
}

const S2_VECTOR_FILE = 's2_bien_dong.geojson';
const S2_DOWNLOADS = [
  ['s2_truy_van.json', 'Tệp truy vấn JSON'],
  ['s2_thong_ke.csv', 'Thống kê dự báo CSV'],
  ['s2_vung_bien_dong.csv', 'Vùng biến động dự báo CSV'],
  ['s2_vung_bien_dong.gpkg', 'Vùng biến động dự báo (.gpkg)'],
  ['s2_vung_bien_dong.txt', 'Vùng biến động dự báo TXT'],
  ['s2_vung_bien_dong.shp', 'Vùng biến động dự báo SHP'],
  ['s2_vung_bien_dong.kml', 'Vùng biến động dự báo KML'],
  ['s2_vung_bien_dong.kmz', 'Vùng biến động dự báo KMZ'],
];

function s2ModelOutput(source) {
  const value = source && (source.model_output ?? source.output_label ?? source.modelOutput ?? (source.model && source.model.output));
  return value == null ? 'forest / non-forest binary' : String(value);
}

function s2Area(stats, key) {
  if (!stats || typeof stats !== 'object') return null;
  const value = stats[`${key}_m2`];
  if (value != null) return Number(value);
  const hectares = stats[`${key}_ha`];
  if (hectares != null) return Number(hectares) * 10000;
  return stats.areas && stats.areas[key] != null ? Number(stats.areas[key]) : null;
}

function renderSentinel2Stats(host, stats) {
  host.textContent = '';
  if (!stats || typeof stats !== 'object') {
    host.textContent = 'Chưa có dữ liệu diện tích.';
    return;
  }
  const table = document.createElement('div');
  table.className = 's2-stats-table';
  const heading = document.createElement('div');
  heading.className = 'arow h';
  ['Biến động (dự báo)', 'm²', 'ha'].forEach((value) => {
    const cell = document.createElement('span');
    cell.textContent = value;
    heading.appendChild(cell);
  });
  table.appendChild(heading);
  [
    ['Rừng tăng (dự báo)', 'gain', 'var(--ok)'],
    ['Rừng mất (dự báo)', 'loss', 'var(--danger)'],
    ['Tổng vùng', 'total', 'var(--muted)'],
    ['Pixel hợp lệ', 'valid', 'var(--muted)'],
  ].forEach(([label, key, color]) => {
    const m2 = s2Area(stats, key);
    if (!Number.isFinite(m2)) return;
    const row = document.createElement('div');
    row.className = 'arow';
    const name = document.createElement('span');
    name.className = 'nm';
    const swatch = document.createElement('i');
    swatch.style.background = color;
    name.append(swatch, document.createTextNode(label));
    const square = document.createElement('span');
    square.textContent = fmt(m2, 1);
    const hectares = document.createElement('span');
    hectares.textContent = fmt(m2 / 10000, 3);
    row.append(name, square, hectares);
    table.appendChild(row);
  });
  host.appendChild(table);
  if (stats.invalid_pct != null) {
    const note = document.createElement('div');
    note.style.cssText = 'font-size:11px;color:var(--muted);padding-top:4px';
    note.textContent = `Pixel không hợp lệ/mây: ${fmt(stats.invalid_pct, 1)}%`;
    host.appendChild(note);
  }
  if (stats.confidence_threshold != null || stats.confidence_level) {
    const threshold = stats.confidence_threshold != null ? Number(stats.confidence_threshold) : 0.75;
    const level = stats.confidence_level || 'CAO';
    const note = document.createElement('div');
    note.style.cssText = 'font-size:11px;color:var(--muted);padding-top:4px';
    note.textContent = `Độ tin cậy hiển thị: ${level} (≥ ${fmt(threshold, 2)} cho cả tăng và mất; tệp tải về không lọc độ tin cậy).`;
    host.appendChild(note);
  }
  if (stats.classification) {
    const label = stats.classification === 'retrained_from_teacher_samples'
      ? 'Mô hình huấn luyện lại từ bộ mẫu huấn luyện đi kèm'
      : stats.classification === 'provisional'
        ? 'Phân loại tạm, chờ xác nhận chuyên môn'
        : String(stats.classification);
    const note = document.createElement('div');
    note.style.cssText = 'font-size:11px;color:var(--muted);padding-top:4px';
    note.textContent = `Phân loại: ${label}. ${stats.classification_notice || ''}`;
    host.appendChild(note);
  }
}

async function bindSentinel2Result(id, job) {
  const mapElement = $('#s2-map');
  const statsElement = $('#s2-stats');
  const mapStatus = $('#s2-map-status');
  if (!mapElement || !statsElement) return;
  const leaflet = window.L;
  if (!leaflet) {
    if (mapStatus) mapStatus.textContent = 'Không tải được bản đồ.';
    return;
  }

  const map = leaflet.map(mapElement).setView([20.57, 106.57], 12);
  leaflet.tileLayer(
    'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    { attribution: 'Esri, Maxar, Earthstar Geographics', maxZoom: 20 },
  ).addTo(map);

  const files = Array.isArray(job.files) ? job.files : [];
  const statsRequest = files.includes('s2_thong_ke.json')
    ? api.getJobFileJson(id, 's2_thong_ke.json')
    : Promise.reject(new Error('Không có tệp thống kê.'));
  const vectorRequest = files.includes(S2_VECTOR_FILE)
    ? api.getJobFileJson(id, S2_VECTOR_FILE)
    : Promise.reject(new Error('Không có tệp GeoJSON biến động được máy chủ cho phép.'));
  const [statsResult, vectorResult] = await Promise.allSettled([statsRequest, vectorRequest]);

  if (statsResult.status === 'fulfilled') {
    renderSentinel2Stats(statsElement, statsResult.value);
    const output = $('#s2-model-output');
    if (output) output.textContent = s2ModelOutput(statsResult.value);
  } else {
    statsElement.textContent = `Không tải được thống kê: ${statsResult.reason && statsResult.reason.message ? statsResult.reason.message : 'Lỗi không xác định.'}`;
  }

  if (vectorResult.status === 'rejected') {
    if (mapStatus) {
      mapStatus.className = 'err';
      mapStatus.textContent = vectorResult.reason && vectorResult.reason.message
        ? vectorResult.reason.message
        : 'Không tải được GeoJSON biến động.';
    }
    return;
  }

  const gainColor = getComputedStyle(document.documentElement).getPropertyValue('--ok').trim() || '#7FE0BF';
  const lossColor = getComputedStyle(document.documentElement).getPropertyValue('--danger').trim() || '#FF9C9C';
  const vectorLayer = leaflet.geoJSON(vectorResult.value, {
    style: (feature) => {
      const color = feature && feature.properties && feature.properties.change === 'loss' ? lossColor : gainColor;
      return { color, fillColor: color, fillOpacity: 0.45, weight: 2 };
    },
    onEachFeature: (feature, layer) => {
      const change = feature && feature.properties && feature.properties.change === 'loss'
        ? 'Rừng mất (dự báo)'
        : 'Rừng tăng (dự báo)';
      const area = Number(feature && feature.properties && feature.properties.area_ha);
      const tooltip = document.createElement('span');
      tooltip.textContent = `${change}: ${Number.isFinite(area) ? fmt(area, 4) : '—'} ha`;
      layer.bindTooltip(tooltip, { sticky: true });
    },
  }).addTo(map);
  const bounds = vectorLayer.getBounds();
  if (bounds.isValid()) map.fitBounds(bounds, { padding: [24, 24] });
  else if (job.params && job.params.aoi) {
    const aoiLayer = leaflet.geoJSON(job.params.aoi);
    const aoiBounds = aoiLayer.getBounds();
    if (aoiBounds.isValid()) map.fitBounds(aoiBounds, { padding: [24, 24] });
  }
  if (mapStatus) {
    mapStatus.className = '';
    mapStatus.textContent = vectorResult.value && vectorResult.value.features && vectorResult.value.features.length
      ? ''
      : 'Không có vùng biến động đạt ngưỡng.';
  }
}

function renderJob(job) {
  const id = job.job_id;
  const done = job.status === 'done';
  const m = job.metadata || {};
  const pct = Math.round((job.progress || 0) * 100);

  const header = `<header class="res-head"><a href="#/jobs">Về danh sách việc</a><h1>${esc(job.name || 'Không tên')}</h1>
    <div class="meta"><span class="chip ${chipClass(job.status)}">${esc(job.status_label)}</span>
    <span>${esc(TYPES[job.job_type] || job.job_type)}, tạo ${fmtDate(job.created_at)} bởi ${esc(job.created_by && job.created_by.username)}</span></div></header>`;

  const progressBox = !done && job.status !== 'failed' ? `<div class="res-sec"><div class="bar" role="progressbar" aria-label="Tiến độ" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${pct}"><div><i style="width:${pct}%"></i></div><span>${pct}%</span></div>${job.step ? `<span >${esc(job.step)}</span>` : ''}</div>` : '';
  const failBox = job.status === 'failed' && job.message ? `<span class="err">${esc(job.message)}</span>` : '';

  const fly = job.job_type === 'flycam';
  const s2 = job.job_type === 'sentinel2';
  const saved = job.saved === true;
  const expiresAt = job.expires_at ? fmtDateTime(job.expires_at) : (done ? (saved ? '—' : '7 ngày sau hoàn thành') : '—');
  const info = `<section class="res-sec"><h2>Thông tin việc</h2><dl class="res-info">
    <dt>Khu vực</dt><dd>${esc(m.area_name || (s2 ? 'Thái Thụy, Thái Bình' : ''))}</dd>
    ${fly ? '' : `<dt>Ảnh trước</dt><dd class="mono">${fmtDay(m.captured_before || (job.params && job.params.before_date))}${s2 && job.params && job.params.before_scene_id ? ` <small>(${esc(job.params.before_scene_id)})</small>` : ''}</dd>
    <dt>Ảnh sau</dt><dd class="mono">${fmtDay(m.captured_after || (job.params && job.params.after_date))}${s2 && job.params && job.params.after_scene_id ? ` <small>(${esc(job.params.after_scene_id)})</small>` : ''}</dd>`}
    <dt>Người làm</dt><dd>${esc(m.operator_name || (job.created_by && job.created_by.username))}</dd><dt>Đơn vị</dt><dd>${esc(m.organization || '—')}</dd>
    <dt>Ghi chú</dt><dd${m.note ? '' : ' style="color:inherit"'}>${esc(m.note || 'Không có ghi chú.')}</dd>
    ${done ? `<dt>Hết hạn xóa</dt><dd>${esc(expiresAt)}</dd>` : ''}
    ${saved ? `<dt>Trạng thái lưu</dt><dd><span class="chip done">Đã lưu (giữ 30 ngày)</span></dd>` : done ? `<dt>Trạng thái lưu</dt><dd><span class="chip">Chưa lưu (7 ngày sau hoàn thành)</span></dd>` : ''}
    </dl></section>`;

  const canDelete = job.status !== 'running';
  const saveBtn = done && !job.archived_at
    ? saved
      ? `<button type="button" class="btn small" id="unsave" title="Bỏ lưu (chuyển về 7 ngày)">Bỏ lưu</button>`
      : `<button type="button" class="btn primary small" id="save" title="Lưu (giữ 30 ngày)">Lưu</button>`
    : '';
  const archiveBtn = canDelete ? `<button type="button" class="btn danger" id="del">Xóa</button>` : '';
  const savedBadge = saved ? `<span class="chip done" style="margin-left:8px">Đã lưu</span>` : '';
  const expiresInfo = done ? `<span class="date" style="margin-left:8px" title="Hết hạn xóa">${esc(expiresAt)}</span>` : '';
  const del = `<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">${saveBtn}${archiveBtn}${savedBadge}${expiresInfo}</div>`;

  let extra = '';
  if (done && fly) {
    const r = job.result || {};
    const imgs = (r.images || []).map((it, i) => `<div class="cls"><div class="t">
        ${it.error ? `<span>${esc(it.name)}</span><small class="err">${esc(it.error)}</small>`
          : `<button type="button" class="btn small" data-img="${esc(it.png)}" aria-pressed="${i === 0}">${esc(it.name)}</button>
        <small>Phủ xanh ${fmt(it.green_cover_pct, 1)} %. ${it.source === 'model' ? `Số tán phát hiện: ${fmt(it.crown_count, 0)}` : `Tán vùng gần ống kính: khoảng ${fmt(it.crown_count, 0)}`} (ước lượng, không đổi ra diện tích).</small>
        <small><a class="link" href="${api.fileUrl(id, it.json, true)}" download="${esc(it.json)}">Khung bao (JSON)</a> <a class="link" href="${api.fileUrl(id, it.png, true)}" download="${esc(it.png)}">Ảnh PNG</a></small>`}
      </div></div>`).join('');
    const flyFiles = Array.isArray(job.files) ? job.files : null;
    const flyDownloads = [
      ['thong_ke.json', 'Thống kê JSON', true],
      ['flycam_khung_bao.csv', 'Khung bao CSV', false],
      ['flycam_khung_bao.zip', 'SHP (zip)', false],
      ...(flyFiles && !flyFiles.includes('flycam_khung_bao.zip') && flyFiles.includes('flycam_khung_bao.shp')
        ? [['flycam_khung_bao.shp', 'Khung bao SHP', false]]
        : []),
    ].filter(([name]) => !flyFiles || flyFiles.includes(name));
    const flyLinks = flyDownloads.map(([name, label, primary]) =>
      `<a class="btn dl small${primary ? ' primary' : ''}" href="${api.fileUrl(id, name, true)}" download="${esc(name)}">${label}</a>`
    ).join('');
    extra = `<section class="res-sec"><h2>Ảnh</h2>${imgs}
        <small>${esc(r.note || '')} Ảnh bên trái: vùng xanh (xanh lá), khung bao tán (đỏ), vạch ngang là ranh giới vùng gần ống kính (chỉ có ý nghĩa khi chưa dùng model). Ảnh bên phải: mật độ phủ xanh tương đối.</small></section>
      ${info}
      <section class="res-sec"><h2>Tải về</h2><div class="dl-grid">${flyLinks}</div>${del}</section>`;
  } else if (done && s2) {
    const r = job.result || {};
    const availableDownloads = [
      ['s2_bien_dong.png', 'Biến động dự báo PNG', true],
      ['s2_thong_ke.json', 'Thống kê dự báo JSON', false],
      ...S2_DOWNLOADS.map(([name, label]) => [name, label, false]),
      ['s2_truoc.png', 'Ảnh trước PNG', false],
      ['s2_sau.png', 'Ảnh sau PNG', false],
    ].filter(([name]) => Array.isArray(job.files) && job.files.includes(name));
    const downloadLinks = availableDownloads.map(([name, label, primary]) =>
      `<a class="btn dl small${primary ? ' primary' : ''}" href="${api.fileUrl(id, name, true)}" download="${esc(name)}">${label}</a>`
    ).join('');
    const modelOutput = s2ModelOutput(r);
    const tideWarn = s2TideWarningHtml(job.params && job.params.scene_pair);

    extra = `${tideWarn ? `<section class="res-sec">${tideWarn}</section>` : ''}<section class="res-sec"><h2>Bản đồ biến động (dự báo)</h2><p id="s2-map-status" role="status" aria-live="polite"></p></section>
      <section class="res-sec"><h2>Chú giải (dự báo)</h2>
        <div class="cls"><span class="sw" style="background:var(--ok)"></span><div class="t"><span>Rừng tăng (dự báo)</span></div></div>
        <div class="cls"><span class="sw" style="background:var(--danger)"></span><div class="t"><span>Rừng mất (dự báo)</span></div></div>
        <div class="cls"><div class="t"><span>Đầu ra mô hình: <b id="s2-model-output">${esc(modelOutput)}</b></span><small>Dữ liệu hiển thị lọc mức chắc chắn (độ tin cậy &ge; 0,75).</small></div></div>
      </section>
      <section class="res-sec tight"><h2>Thống kê diện tích (dự báo)</h2><div id="s2-stats" aria-live="polite">Đang tải thống kê...</div><div style="font-size:11px;color:var(--muted);padding-top:6px">Kết quả là dự báo từ ảnh vệ tinh, chưa kiểm chứng thực địa.</div></section>
      <section class="res-sec"><h2>Giới hạn mô hình</h2>
        <div class="cls"><div class="t"><small>Mô hình RF Sentinel-2 được huấn luyện dựa trên mẫu UAV 26/02/2026 tại Thái Thụy (phạm vi mẫu ~5 km² trong vùng nghiên cứu 6.558 ha). Độ chính xác OA 97,9% trên tập mẫu không đại diện cho toàn bộ bản đồ biến động; chênh lệch triều và mùa có thể tạo biến động giả.</small></div></div>
      </section>
      ${info}
      <section class="res-sec"><h2>Tải về</h2><div class="dl-grid">${downloadLinks || '<p>Chưa có tệp tải về.</p>'}</div>${del}</section>`;
  } else if (done) {
    const areas = api.jobAreas(job) || {};
    let total = 0;
    const rows = CLASSES.filter((c) => c.id !== '0' && areas[c.id] != null).map((c) => {
      total += areas[c.id];
      return `<div class="arow"><span class="nm"><i class="c${c.id}"></i>${c.name}</span><span>${fmt(areas[c.id], 1)}</span><span>${fmt(areas[c.id] / 10000, 3)}</span></div>`;
    }).join('');
    const dl = (name, label, primary) => `<a class="btn dl small${primary ? ' primary' : ''}" href="${api.fileUrl(id, name, true)}" download="${esc(name)}">${label}</a>`;
    extra = `<section class="res-sec"><h2>Lớp</h2>
        ${CLASSES.map((c) => `<div class="cls"><span class="sw c${c.id}" ></span><div class="t"><span>${c.name}</span>${c.sub ? `<small>${c.sub}</small>` : ''}</div></div>`).join('')}
        <div class="opacity"><label for="do-mo">Độ mờ lớp</label><input id="do-mo" type="range" min="0" max="100" value="80"><span id="do-mo-v">80%</span></div></section>
      <section class="res-sec tight"><h2>Diện tích</h2>
        <div class="arow h"><span>Lớp</span><span>m²</span><span>ha</span></div>${rows}
        <div class="arow total"><span>Tổng biến động</span><span>${fmt(total, 1)}</span><span>${fmt(total / 10000, 3)}</span></div></section>
      ${info}
      <section class="res-sec"><h2>Tải về</h2><div class="dl-grid">
        ${dl('ket_qua.zip', 'SHP (zip)', true)}${dl('ban_do_bien_dong.png', 'Bản đồ PNG')}${dl('bao_cao.json', 'Báo cáo JSON')}${dl('dien_tich.csv', 'Diện tích CSV')}${Array.isArray(job.files) && job.files.includes('danh_sach_vung.csv') ? dl('danh_sach_vung.csv', 'Danh sách vùng CSV') : ''}</div>${del}</section>`;
  } else {
    const tideWarn = s2 ? s2TideWarningHtml(job.params && job.params.scene_pair) : '';
    extra = `${tideWarn ? `<section class="res-sec">${tideWarn}</section>` : ''}${info}<section class="res-sec">${del}</section>`;
  }

  const side = `<div class="side-body">${header}${progressBox}${failBox}${extra}</div>`;
  const tools = done && fly ? `<div class="tools"><div class="zoom"><button type="button" id="z-in" aria-label="Phóng to">+</button><button type="button" id="z-out" aria-label="Thu nhỏ">−</button></div></div>`
    : done && !s2 ? `<div class="tools"><div class="seg"><button type="button" id="b-truoc" aria-pressed="false">Ảnh trước</button><button type="button" id="b-sau" aria-pressed="true">Ảnh sau</button></div>
      <div class="zoom"><button type="button" id="z-in" aria-label="Phóng to">+</button><button type="button" id="z-out" aria-label="Thu nhỏ">−</button></div></div>` : '';
  const first = fly && done && ((job.result || {}).images || []).find((it) => !it.error);
  const stage = first ? `<div class="stage" id="stage"><div class="zoomer" id="zoomer">
      <img id="base" alt="Kết quả ${esc(first.name)}" src="${api.fileUrl(id, first.png)}" style="object-fit:contain"></div></div>`
    : done && s2 ? '<div class="stage" id="stage"><div id="s2-map" class="s2-map" aria-label="Bản đồ biến động Sentinel-2"></div></div>'
    : done && !fly ? `<div class="stage" id="stage"><div class="zoomer" id="zoomer">
      <img id="base" alt="Ảnh sau" src="${api.fileUrl(id, 'xem_anh_sau.jpg')}">
      <img id="overlay" alt="Lớp biến động" src="${api.fileUrl(id, 'xem_lop_phu.png')}" style="opacity:.8"></div></div>` : '';

  app.innerHTML = `<div class="page">${done ? '' : BG}${stage}<div class="layout${done ? ' click-through' : ''}">${sidebar('jobs', side, true)}${tools}</div></div>`;
  bindLogout();

  $('#del').onclick = async () => {
    if (!(await confirmDialog('Xóa việc', `Xóa việc "${job.name || 'Không tên'}"? Việc bị ẩn khỏi danh sách và xóa hẳn sau 7 ngày.`, 'Xóa'))) return;
    try { await api.deleteJob(id); go('#/jobs'); } catch (err) { alert(err.message); }
  };
  const saveBtnEl = $('#save');
  if (saveBtnEl) {
    saveBtnEl.onclick = async () => {
      try { await api.saveJob(id); go('#/jobs/' + id); } catch (err) { alert(err.message); }
    };
  }
  const unsaveBtnEl = $('#unsave');
  if (unsaveBtnEl) {
    unsaveBtnEl.onclick = async () => {
      try { await api.unsaveJob(id); go('#/jobs/' + id); } catch (err) { alert(err.message); }
    };
  }
  if (done && fly && first) bindViewer(id, fly, false);
  else if (done && s2) bindSentinel2Result(id, job);
  else if (done && !fly && !s2) bindViewer(id, false, false);
}

function bindViewer(id, fly, s2) {
  const stage = $('#stage'), zoomer = $('#zoomer');
  let k = 1, x = 0, y = 0;
  const apply = () => { zoomer.style.transform = `translate(${x}px,${y}px) scale(${k})`; };
  const zoomAt = (mx, my, factor) => {
    const nk = Math.min(20, Math.max(1, k * factor));
    x = mx - (mx - x) * (nk / k);
    y = my - (my - y) * (nk / k);
    k = nk;
    if (k === 1) { x = 0; y = 0; }
    apply();
  };
  stage.addEventListener('wheel', (e) => { e.preventDefault(); zoomAt(e.clientX, e.clientY, e.deltaY < 0 ? 1.15 : 1 / 1.15); }, { passive: false });
  let drag = null;
  stage.onpointerdown = (e) => { drag = { px: e.clientX, py: e.clientY, x, y }; stage.setPointerCapture(e.pointerId); stage.classList.add('drag'); };
  stage.onpointermove = (e) => { if (drag) { x = drag.x + e.clientX - drag.px; y = drag.y + e.clientY - drag.py; apply(); } };
  stage.onpointerup = stage.onpointercancel = () => { drag = null; stage.classList.remove('drag'); };
  $('#z-in').onclick = () => zoomAt(innerWidth / 2, innerHeight / 2, 1.5);
  $('#z-out').onclick = () => zoomAt(innerWidth / 2, innerHeight / 2, 1 / 1.5);

  if (s2) {
    const switchImg = (name) => {
      $('#base').src = api.fileUrl(id, name);
      const isBd = name === 's2_bien_dong.png';
      const isTr = name === 's2_truoc.png';
      const isSa = name === 's2_sau.png';
      if ($('#b-biendong')) $('#b-biendong').setAttribute('aria-pressed', isBd);
      if ($('#b-truoc')) $('#b-truoc').setAttribute('aria-pressed', isTr);
      if ($('#b-sau')) $('#b-sau').setAttribute('aria-pressed', isSa);
      app.querySelectorAll('button[data-s2-img]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.s2Img === name));
    };
    if ($('#b-biendong')) $('#b-biendong').onclick = () => switchImg('s2_bien_dong.png');
    if ($('#b-truoc')) $('#b-truoc').onclick = () => switchImg('s2_truoc.png');
    if ($('#b-sau')) $('#b-sau').onclick = () => switchImg('s2_sau.png');
    app.querySelectorAll('button[data-s2-img]').forEach((b) => {
      b.onclick = () => switchImg(b.dataset.s2Img);
    });
    return;
  }

  if (fly) {
    app.querySelectorAll('button[data-img]').forEach((b) => {
      b.onclick = () => {
        $('#base').src = api.fileUrl(id, b.dataset.img);
        app.querySelectorAll('button[data-img]').forEach((o) => o.setAttribute('aria-pressed', o === b));
      };
    });
    return;
  }
  const show = (after) => {
    $('#base').src = api.fileUrl(id, after ? 'xem_anh_sau.jpg' : 'xem_anh_truoc.jpg');
    $('#overlay').style.display = after ? '' : 'none';
    $('#b-sau').setAttribute('aria-pressed', after);
    $('#b-truoc').setAttribute('aria-pressed', !after);
  };
  $('#b-sau').onclick = () => show(true);
  $('#b-truoc').onclick = () => show(false);
  $('#do-mo').oninput = (e) => { $('#overlay').style.opacity = e.target.value / 100; $('#do-mo-v').textContent = e.target.value + '%'; };
}

// ---------- định tuyến ----------
async function route() {
  routeSeq += 1;
  clearTimeout(timer);
  timer = null;
  tabListeners = {};
  const hash = location.hash || '#/jobs';
  if (user === null && hash !== '#/login') {
    try { user = await api.me(); } catch { go('#/login'); return; }
  }
  if (hash === '#/login') { currentRouteView = 'login'; user = null; loginPage(); return; }
  const m = hash.match(/^#\/jobs\/([^/]+)$/);
  if (m) { currentRouteView = 'job'; jobPage(m[1]); }
  else if (hash === '#/new') { currentRouteView = 'uav'; newPage(); }
  else if (hash === '#/new/flycam') { currentRouteView = 'flycam'; newFlycamPage(); }
  else if (hash === '#/new/sentinel2') { currentRouteView = 'sentinel2'; newSentinel2Page(); }
  else if (hash === '#/profile/password') { currentRouteView = 'password'; changePasswordPage(); }
  else if (hash === '#/profile') { currentRouteView = 'profile'; profilePage(); }
  else { currentRouteView = 'jobs'; jobsPage(); }
  requestAnimationFrame(() => { const h = $('h1'); if (h) { h.tabIndex = -1; h.focus({ preventScroll: true }); } });
}
window.addEventListener('hashchange', route);
route();
