import * as api from './api.js';

const app = document.getElementById('app');
const BG = '<img class="bg" alt="" src="assets/nen-toi.jpg">';
const TYPES = { uav: 'UAV', flycam: 'Flycam', sentinel2: 'Sentinel-2' };
const CLASSES = [
  { id: '1', name: 'Tăng cây', sub: 'Xanh lên trên nền trống, bùn, lỗ tán' },
  { id: '2', name: 'Mất cây', sub: 'Không còn tán xanh' },
  { id: '3', name: 'Thay đổi trên tán cũ', sub: 'Còn cây, tán xanh lên hoặc giảm xanh' },
  { id: '0', name: 'Không thay đổi', sub: '' },
];

let user = null;
let timer = null; // bộ hẹn giờ thăm dò của trang chi tiết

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
  const item = (key, href, label) =>
    `<a href="${href}"${key === active ? ' aria-current="page"' : ''}><svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">${ICONS[key]}</svg>${label}</a>`;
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

  let jobs = [];
  const draw = () => {
    const q = $('#tim').value.trim().toLowerCase();
    const shown = jobs.filter((j) => (j.name || '').toLowerCase().includes(q));
    $('#rows').innerHTML = shown.length ? shown.map(jobRow).join('') : '<div class="empty">Không có việc nào.</div>';
  };
  const load = async () => {
    try {
      jobs = await api.listJobs({ status: $('#tt').value, jobType: $('#loai').value, mine: $('#nguoi').value === 'me' });
      draw();
    } catch (err) { $('#rows').innerHTML = `<div class="empty err">${esc(err.message)}</div>`; }
  };
  ['#tt', '#loai', '#nguoi'].forEach((s) => ($(s).onchange = load));
  $('#tim').oninput = draw;
  $('#rows').onclick = async (e) => {
    const btn = e.target.closest('button[data-del]');
    if (!btn) return;
    const id = btn.dataset.del;
    if (!(await confirmDialog('Xóa việc', `Xóa việc "${btn.dataset.name}" và các tệp kết quả? Không thể hoàn tác.`, 'Xóa việc'))) return;
    try { await api.deleteJob(id); jobs = jobs.filter((j) => j.job_id !== id); draw(); }
    catch (err) { alert(err.message); }
  };
  load();
}

function jobRow(j) {
  const running = j.status === 'running';
  const pct = Math.round((j.progress || 0) * 100);
  return `<div class="row">
    <a class="name" href="#/jobs/${j.job_id}">${esc(j.name || 'Không tên')}</a>
    <span>${esc(TYPES[j.job_type] || j.job_type)}</span>
    <div class="stat"><span class="chip ${chipClass(j.status)}">${esc(j.status_label)}</span>
      ${running ? `<div class="bar" role="progressbar" aria-label="Tiến độ" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${pct}"><div><i style="width:${pct}%"></i></div><span>${pct}%</span></div>` : ''}
      ${j.status === 'failed' && j.message ? `<span class="err">${esc(j.message)}</span>` : ''}</div>
    <span>${esc((j.metadata && j.metadata.area_name) || '')}</span>
    <span class="date">${fmtDate(j.created_at)}</span>
    <span>${esc(j.created_by && j.created_by.username)}</span>
    <button type="button" class="sm-danger" data-del="${j.job_id}" data-name="${esc(j.name)}"${running ? ' disabled' : ''}>Xóa</button>
  </div>`;
}

// ---------- phân tích mới (UAV) ----------
function newPage() {
  const files = { before: null, after: null };
  const uploaded = {}; // role -> {width,height,band_count}
  const progress = {}; // role -> 0..1
  let created = null; // job đã tạo nếu lần gửi trước lỗi giữa chừng
  let busy = false;

  const field = (id, label, type = 'text', extra = '') => `<div><label for="${id}">${label}</label><input id="${id}" type="${type}" ${extra}></div>`;
  app.innerHTML = `<div class="page">${BG}<div class="layout">
    ${sidebar('new', `<div class="side-body"><h2>Kiểm tra</h2><ul class="check" id="check" aria-live="polite"></ul></div>`)}
    <main class="panel new"><form id="f" novalidate>
      <div class="new-head"><h1>Phân tích mới</h1><nav class="tabs" aria-label="Loại phân tích"><span aria-current="page">UAV, có tọa độ</span><a href="#/new/flycam">Flycam, không tọa độ</a><a href="#/new/sentinel2">Sentinel-2 (Vệ tinh)</a></nav></div>
      <div class="drops" id="drops"></div>
      <div class="info"><h2>Thông tin việc</h2>
        <div class="full"><label for="ten">Tên việc</label><input id="ten" type="text"></div>
        <div class="full"><label for="khu">Khu vực</label><input id="khu" type="text"></div>
        <div><label for="tinh">Tỉnh</label><select id="tinh"><option value="">Chọn tỉnh</option></select></div>
        <div><label for="huyen">Huyện</label><select id="huyen"><option value="">Chọn huyện</option></select></div>
        ${field('ngay-truoc', 'Ngày chụp ảnh trước', 'date')}${field('ngay-sau', 'Ngày chụp ảnh sau', 'date')}
        ${field('nguoi', 'Người thực hiện', 'text', `value="${esc(user.display_name || '')}"`)}${field('donvi', 'Đơn vị')}
        <div class="full"><label for="ghichu">Ghi chú</label><textarea id="ghichu" rows="2" placeholder="Không bắt buộc"></textarea></div>
        ${field('min', 'Diện tích tối thiểu (m²)', 'number', 'value="50" min="0" style="font-variant-numeric:tabular-nums"')}
      </div>
      <div class="new-foot"><span class="err" id="e" role="alert"></span><a class="link" href="#/jobs">Hủy</a><button class="btn primary" type="submit" id="go">Gửi tính toán</button></div>
    </form></main></div></div>`;
  bindLogout();

  const drops = $('#drops');
  const check = () => {
    const st = (role) => (files[role] ? '<span class="ok">Hợp lệ</span>' : '<span class="no">Còn thiếu</span>');
    $('#check').innerHTML = `<li><span>Ảnh trước</span>${st('before')}</li><li><span>Ảnh sau</span>${st('after')}</li>
      <li><span>Hai ảnh chồng lấp</span><span>Chưa kiểm tra</span></li>
      <li><span>Thông tin việc</span>${$('#ten').value.trim() ? '<span class="ok">Đã nhập</span>' : '<span>Chưa nhập</span>'}</li>`;
  };
  const drawDrop = (role) => {
    const label = role === 'before' ? 'Ảnh trước' : 'Ảnh sau';
    const el = drops.querySelector(`[data-role=${role}]`);
    const f = files[role];
    if (f) {
      const info = uploaded[role] ? `${fmt(uploaded[role].width, 0)} × ${fmt(uploaded[role].height, 0)} px, ${uploaded[role].band_count} kênh` : '';
      el.className = 'drop';
      el.innerHTML = `<div class="top"><span class="title">${label}</span><span class="chip done">Hợp lệ</span></div>
        <span class="fname">${esc(f.name)}</span><span>${fmtSize(f.size)}</span>
        ${role in progress ? `<div class="bar" role="progressbar" aria-label="Tiến độ tải ${label}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.round(progress[role] * 100)}"><div><i style="width:${Math.round(progress[role] * 100)}%"></i></div><span>${Math.round(progress[role] * 100)}%</span></div>` : ''}
        ${info ? `<span>${info}</span>` : ''}
        <button type="button" class="btn small" data-pick${busy ? ' disabled' : ''}>Đổi ảnh</button>`;
    } else {
      el.className = 'drop empty-drop';
      el.innerHTML = `<svg aria-hidden="true" width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="var(--text)" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12M7 10l5 5 5-5M4 21h16"></path></svg>
        <span class="title">${label}</span><span>Kéo thả tệp vào đây, hoặc</span>
        <button type="button" class="btn primary small" data-pick>Chọn tệp</button>`;
    }
    check();
  };
  const setFile = (role, f) => {
    if (!f || busy) return;
    if (!/\.tiff?$/i.test(f.name)) { $('#e').textContent = 'Chỉ nhận tệp GeoTIFF (.tif, .tiff).'; return; }
    $('#e').textContent = '';
    files[role] = f;
    delete uploaded[role]; delete progress[role];
    if (created) created = null; // đổi ảnh thì tạo việc mới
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
  $('#ten').oninput = check;

  // tỉnh, huyện
  api.provinces().then((list) => {
    $('#tinh').innerHTML = '<option value="">Chọn tỉnh</option>' + list.map((p) => `<option value="${p.id}">${esc(p.name)}</option>`).join('');
  }).catch(() => {});
  $('#tinh').onchange = async () => {
    const id = $('#tinh').value;
    $('#huyen').innerHTML = '<option value="">Chọn huyện</option>';
    if (!id) return;
    try { $('#huyen').innerHTML += (await api.districts(id)).map((d) => `<option value="${d.id}">${esc(d.name)}</option>`).join(''); } catch { /* bỏ qua */ }
  };

  $('#f').onsubmit = async (e) => {
    e.preventDefault();
    if (busy) return;
    const err = $('#e');
    err.textContent = '';
    if (!files.before || !files.after) { err.textContent = 'Cần chọn đủ ảnh trước và ảnh sau.'; return; }
    busy = true; $('#go').disabled = true;
    const v = (id) => $(id).value.trim();
    try {
      if (!created) {
        created = await api.createJob({
          job_type: 'uav',
          name: v('#ten') || undefined,
          params: { min_area_m2: Number($('#min').value) || 50 },
          metadata: {
            area_name: v('#khu'), province_id: $('#tinh').value || null, district_id: $('#huyen').value || null,
            captured_before: $('#ngay-truoc').value || null, captured_after: $('#ngay-sau').value || null,
            operator_name: v('#nguoi'), organization: v('#donvi'), note: v('#ghichu'),
          },
        });
      }
      for (const role of ['before', 'after']) {
        if (uploaded[role]) continue;
        progress[role] = 0; drawDrop(role);
        uploaded[role] = await api.uploadFile(created.upload_urls[role], files[role], (p) => { progress[role] = p; drawDrop(role); });
        drawDrop(role);
      }
      await api.submitJob(created.submit_url);
      go('#/jobs/' + created.job.job_id);
    } catch (ex) {
      err.textContent = ex.message;
      busy = false; $('#go').disabled = false;
      ['before', 'after'].forEach(drawDrop);
    }
  };
}

// ---------- phân tích mới (flycam) ----------
function newFlycamPage() {
  const items = []; // {file, name, progress, done}
  let created = null;
  let busy = false;
  app.innerHTML = `<div class="page">${BG}<div class="layout">
    ${sidebar('new', '')}
    <main class="panel new"><form id="f" novalidate>
      <div class="new-head"><h1>Phân tích mới</h1><nav class="tabs" aria-label="Loại phân tích"><a href="#/new">UAV, có tọa độ</a><span aria-current="page">Flycam, không tọa độ</span><a href="#/new/sentinel2">Sentinel-2 (Vệ tinh)</a></nav></div>
      <div class="drops"><div class="drop empty-drop" id="drop">
        <span class="title">Ảnh flycam</span><span>Kéo thả nhiều ảnh vào đây, hoặc</span>
        <button type="button" class="btn primary small" id="pick">Chọn ảnh</button>
        <input id="files" type="file" accept=".jpg,.jpeg,.png,.tif,.tiff" multiple hidden></div></div>
      <div class="fly-list" id="list" aria-live="polite"></div>
      <div class="info"><h2>Thông tin việc</h2>
        <div class="full"><label for="ten">Tên việc</label><input id="ten" type="text"></div>
        <div class="full"><label for="khu">Khu vực</label><input id="khu" type="text"></div>
        <div class="full"><label for="ghichu">Ghi chú</label><textarea id="ghichu" rows="2" placeholder="Không bắt buộc"></textarea></div>
        <div><label for="min">Vùng tối thiểu (điểm ảnh)</label><input id="min" type="number" value="100" min="1"></div>
      </div>
      <div class="new-foot"><span class="err" id="e" role="alert"></span><a class="link" href="#/jobs">Hủy</a><button class="btn primary" type="submit" id="go">Gửi tính toán</button></div>
    </form></main></div></div>`;
  bindLogout();

  const stem = (n) => n.replace(/\.[^.]+$/, '');
  const draw = () => {
    $('#list').innerHTML = items.map((it, i) => `<div class="fly-item">
      <span class="fname">${esc(it.file.name)} (${fmtSize(it.file.size)})</span>
      <input type="text" data-name="${i}" value="${esc(it.name)}" placeholder="${esc(stem(it.file.name))}" aria-label="Tên ảnh ${esc(it.file.name)}"${busy ? ' disabled' : ''}>
      <span>${it.done ? 'Đã tải' : it.progress != null ? Math.round(it.progress * 100) + '%' : `<button type="button" class="btn small" data-rm="${i}"${busy ? ' disabled' : ''}>Bỏ</button>`}</span></div>`).join('');
  };
  const add = (list) => {
    if (busy) return;
    const ok = [...list].filter((f) => /\.(jpe?g|png|tiff?)$/i.test(f.name));
    $('#e').textContent = ok.length < list.length ? 'Chỉ nhận ảnh JPEG, PNG hoặc TIFF.' : '';
    created = null; // đổi danh sách ảnh thì tạo việc mới
    ok.forEach((f) => items.push({ file: f, name: '' }));
    items.forEach((it) => { delete it.done; delete it.progress; });
    draw();
  };
  $('#pick').onclick = () => $('#files').click();
  $('#files').onchange = (e) => { add(e.target.files); e.target.value = ''; };
  const drop = $('#drop');
  drop.ondragover = (e) => { e.preventDefault(); drop.classList.add('over'); };
  drop.ondragleave = () => drop.classList.remove('over');
  drop.ondrop = (e) => { e.preventDefault(); drop.classList.remove('over'); add(e.dataTransfer.files); };
  $('#list').oninput = (e) => { if (e.target.dataset.name) items[e.target.dataset.name].name = e.target.value; };
  $('#list').onclick = (e) => {
    const b = e.target.closest('button[data-rm]');
    if (!b || busy) return;
    items.splice(Number(b.dataset.rm), 1);
    created = null;
    items.forEach((it) => { delete it.done; delete it.progress; });
    draw();
  };

  $('#f').onsubmit = async (e) => {
    e.preventDefault();
    if (busy) return;
    const err = $('#e');
    err.textContent = '';
    if (!items.length) { err.textContent = 'Cần chọn ít nhất một ảnh.'; return; }
    busy = true; $('#go').disabled = true; draw();
    const v = (id) => $(id).value.trim();
    try {
      if (!created) {
        created = await api.createJob({
          job_type: 'flycam', name: v('#ten') || undefined,
          params: { min_pixels: Number($('#min').value) || 100 },
          metadata: { area_name: v('#khu'), operator_name: user.display_name || '', note: v('#ghichu') },
        });
      }
      for (const [i, it] of items.entries()) {
        if (it.done) continue;
        it.progress = 0; draw();
        await api.uploadFile(`/api/jobs/${created.job.job_id}/images/${i + 1}`, it.file,
          (p) => { it.progress = p; draw(); }, it.name.trim() || undefined);
        it.done = true; draw();
      }
      await api.submitJob(created.submit_url);
      go('#/jobs/' + created.job.job_id);
    } catch (ex) {
      err.textContent = ex.message;
      busy = false; $('#go').disabled = false;
      items.forEach((it) => { if (!it.done) delete it.progress; });
      draw();
    }
  };
  draw();
}

// ---------- phân tích mới (sentinel-2) ----------
const DEFAULT_S2_AOI = JSON.stringify({
  type: "Polygon",
  coordinates: [
    [
      [106.52, 20.53],
      [106.62, 20.53],
      [106.62, 20.60],
      [106.52, 20.60],
      [106.52, 20.53]
    ]
  ]
}, null, 2);

function newSentinel2Page() {
  let created = null;
  let busy = false;
  let scenesBefore = [];
  let scenesAfter = [];

  const field = (id, label, type = 'text', extra = '') => `<div><label for="${id}">${label}</label><input id="${id}" type="${type}" ${extra}></div>`;

  app.innerHTML = `<div class="page">${BG}<div class="layout">
    ${sidebar('new', `<div class="side-body"><h2>Lưu ý mô hình</h2><p style="font-size:12px;line-height:1.5;margin:0">Mô hình RF Sentinel-2 được huấn luyện dựa trên mẫu UAV 26/02/2026 tại Thái Thụy (phạm vi ~5 km² trong vùng 6.558 ha). Độ chính xác OA 97,9% trên tập mẫu không đại diện cho toàn bộ bản đồ. Cần chọn cảnh ít mây và cùng pha triều.</p></div>`)}
    <main class="panel new"><form id="f" novalidate>
      <div class="new-head"><h1>Phân tích mới</h1><nav class="tabs" aria-label="Loại phân tích"><a href="#/new">UAV, có tọa độ</a><a href="#/new/flycam">Flycam, không tọa độ</a><span aria-current="page">Sentinel-2 (Vệ tinh)</span></nav></div>
      <div class="info"><h2>Thông tin & Vùng nghiên cứu</h2>
        <div class="full"><label for="ten">Tên việc</label><input id="ten" type="text" value="Phân tích biến động Sentinel-2 Thái Thụy"></div>
        <div class="full"><label for="khu">Khu vực</label><input id="khu" type="text" value="Thái Thụy, Thái Bình"></div>
        <div class="full"><label for="aoi">Vùng nghiên cứu AOI (GeoJSON Polygon, tọa độ WGS84 Thái Thụy: Kinh độ 106–107, Vĩ độ 20–21)</label><textarea id="aoi" rows="6" spellcheck="false" class="mono">${esc(DEFAULT_S2_AOI)}</textarea></div>
        <div>
          <label for="ngay-truoc">Ngày chụp trước</label>
          <div style="display:flex;gap:8px"><input id="ngay-truoc" type="date"><button type="button" class="btn small" id="btn-find-before">Tìm cảnh</button></div>
          <div id="scenes-before-box" style="margin-top:8px"></div>
        </div>
        <div>
          <label for="ngay-sau">Ngày chụp sau</label>
          <div style="display:flex;gap:8px"><input id="ngay-sau" type="date"><button type="button" class="btn small" id="btn-find-after">Tìm cảnh</button></div>
          <div id="scenes-after-box" style="margin-top:8px"></div>
        </div>
        ${field('nguoi', 'Người thực hiện', 'text', `value="${esc(user.display_name || '')}"`)}${field('donvi', 'Đơn vị')}
        <div class="full"><label for="ghichu">Ghi chú</label><textarea id="ghichu" rows="2" placeholder="Không bắt buộc"></textarea></div>
      </div>
      <div class="new-foot"><span class="err" id="e" role="alert"></span><a class="link" href="#/jobs">Hủy</a><button class="btn primary" type="submit" id="go">Gửi tính toán</button></div>
    </form></main></div></div>`;
  bindLogout();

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

  const renderScenes = (containerId, role, list) => {
    const box = $(containerId);
    if (!list || !list.length) {
      box.innerHTML = '<span style="font-size:12px;color:var(--muted)">Chưa có cảnh nào. Chọn ngày và nhấn Tìm cảnh.</span>';
      return;
    }
    box.innerHTML = `<div style="max-height:160px;overflow-y:auto;border:1px solid var(--border);border-radius:2px;padding:6px;display:flex;flex-direction:column;gap:4px">
      ${list.map((it, idx) => `
        <label style="display:flex;align-items:flex-start;gap:6px;font-size:12px;color:var(--text);cursor:pointer;padding:3px 4px;border-radius:2px;background:${idx === 0 ? 'var(--card)' : 'transparent'}">
          <input type="radio" name="scene-${role}" value="${esc(it.scene_id)}" ${idx === 0 ? 'checked' : ''} style="margin-top:2px;width:auto;height:auto">
          <div>
            <b>${esc(it.scene_id)}</b><br>
            <span style="font-size:11px;color:var(--muted)">Ngày ${esc(it.date)}${it.cloud_pct != null ? ` · Mây ${it.cloud_pct}%` : ''}${it.clear_aoi_pct != null ? ` · Sạch AOI ${it.clear_aoi_pct}%` : ''}</span>
          </div>
        </label>
      `).join('')}
    </div>`;
  };

  renderScenes('#scenes-before-box', 'before', scenesBefore);
  renderScenes('#scenes-after-box', 'after', scenesAfter);

  const fetchScenes = async (role) => {
    const isBefore = role === 'before';
    const dateInput = isBefore ? $('#ngay-truoc') : $('#ngay-sau');
    const box = isBefore ? $('#scenes-before-box') : $('#scenes-after-box');
    const dateVal = dateInput.value;
    if (!dateVal) {
      box.innerHTML = `<span class="err">Vui lòng chọn ngày chụp ${isBefore ? 'trước' : 'sau'}.</span>`;
      return;
    }
    let aoi;
    try {
      aoi = parseAoi();
    } catch (err) {
      box.innerHTML = `<span class="err">${esc(err.message)}</span>`;
      return;
    }
    box.innerHTML = '<span style="font-size:12px;color:var(--muted)">Đang tìm cảnh Sentinel-2...</span>';
    try {
      const items = await api.getSentinel2Scenes(dateVal, aoi);
      if (isBefore) scenesBefore = items; else scenesAfter = items;
      renderScenes(isBefore ? '#scenes-before-box' : '#scenes-after-box', role, items);
      if (!items.length) {
        box.innerHTML = `<span style="font-size:12px;color:var(--danger)">Không tìm thấy cảnh nào gần ngày ${esc(dateVal)}.</span>`;
      }
    } catch (err) {
      box.innerHTML = `<span class="err">${esc(err.message)}</span>`;
    }
  };

  $('#btn-find-before').onclick = () => fetchScenes('before');
  $('#btn-find-after').onclick = () => fetchScenes('after');
  $('#ngay-truoc').onchange = () => { if ($('#ngay-truoc').value) fetchScenes('before'); };
  $('#ngay-sau').onchange = () => { if ($('#ngay-sau').value) fetchScenes('after'); };

  $('#f').onsubmit = async (e) => {
    e.preventDefault();
    if (busy) return;
    const err = $('#e');
    err.textContent = '';
    const v = (id) => $(id).value.trim();

    const name = v('#ten');
    if (!name) { err.textContent = 'Vui lòng nhập tên việc.'; return; }

    const beforeDate = $('#ngay-truoc').value;
    const afterDate = $('#ngay-sau').value;
    if (!beforeDate || !afterDate) { err.textContent = 'Vui lòng chọn cả ngày chụp trước và ngày chụp sau.'; return; }
    if (afterDate <= beforeDate) { err.textContent = 'Ngày sau phải lớn hơn ngày trước.'; return; }

    let aoi;
    try {
      aoi = parseAoi();
    } catch (ex) {
      err.textContent = ex.message;
      return;
    }

    const selBefore = document.querySelector('input[name="scene-before"]:checked');
    const selAfter = document.querySelector('input[name="scene-after"]:checked');
    if (!selBefore || !selBefore.value) { err.textContent = 'Vui lòng tìm và chọn một cảnh Sentinel-2 trước.'; return; }
    if (!selAfter || !selAfter.value) { err.textContent = 'Vui lòng tìm và chọn một cảnh Sentinel-2 sau.'; return; }

    busy = true; $('#go').disabled = true;
    try {
      if (!created) {
        created = await api.createJob({
          job_type: 'sentinel2',
          name,
          params: {
            before_date: beforeDate,
            after_date: afterDate,
            before_scene_id: selBefore.value,
            after_scene_id: selAfter.value,
            aoi,
          },
          metadata: {
            area_name: v('#khu') || 'Thái Thụy, Thái Bình',
            captured_before: beforeDate,
            captured_after: afterDate,
            operator_name: v('#nguoi'),
            organization: v('#donvi'),
            note: v('#ghichu'),
          },
        });
      }
      await api.submitJob(created.submit_url);
      go('#/jobs/' + created.job.job_id);
    } catch (ex) {
      err.textContent = ex.message;
      busy = false; $('#go').disabled = false;
    }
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
            <label for="ee-project">Google Cloud Project ID</label>
            <input id="ee-project" type="text" autocomplete="off" spellcheck="false" placeholder="vd: ee-my-project" required aria-required="true">
          </div>
          <div class="k-json">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
              <label for="ee-json" style="margin-bottom:0">Service Account JSON (Khóa dịch vụ)</label>
              <div>
                <input type="file" id="ee-file" accept=".json,application/json" style="display:none">
                <button type="button" class="btn small" id="btn-ee-file">Chọn tệp .json</button>
              </div>
            </div>
            <textarea id="ee-json" rows="4" placeholder="Dán nội dung JSON của Service Account vào đây hoặc bấm 'Chọn tệp .json'..." spellcheck="false" style="font-family:monospace;font-size:12px"></textarea>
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
  const projectEl = $('#ee-project');
  const jsonEl = $('#ee-json');
  const fileEl = $('#ee-file');
  const btnFile = $('#btn-ee-file');
  const errEl = $('#ee-err');
  const msgEl = $('#ee-msg');
  const saveBtn = $('#btn-ee-save');

  let currentSecret = null;

  const renderStatus = () => {
    if (!currentSecret || (!currentSecret.configured && !currentSecret.has_secret)) {
      statusEl.innerHTML = `<div style="display:flex;align-items:center;gap:10px;padding:12px;background:var(--card);border-radius:2px">
        <span class="chip">Chưa cấu hình</span>
        <span style="font-size:12px;color:var(--muted)">Chưa có khóa riêng. Các tác vụ Sentinel-2 sẽ dùng cấu hình mặc định của hệ thống (nếu có).</span>
      </div>`;
    } else {
      const proj = currentSecret.project || currentSecret.ee_project || '(Chưa rõ)';
      const fp = currentSecret.key_fingerprint || '(Không có)';
      statusEl.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;padding:12px;background:var(--card);border-radius:2px">
        <div style="display:flex;flex-direction:column;gap:4px;font-size:12px">
          <div style="display:flex;align-items:center;gap:8px">
            <span class="chip done">Đã cấu hình</span>
            <span>Dự án: <strong style="color:var(--text)" class="mono">${esc(proj)}</strong></span>
          </div>
          <div>Dấu vân tay: <code class="mono" style="background:var(--panel);padding:2px 6px;border-radius:2px;color:var(--ok)">${esc(fp)}</code></div>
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

  btnFile.onclick = () => fileEl.click();
  fileEl.onchange = () => {
    const file = fileEl.files && fileEl.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const content = String(reader.result || '');
      jsonEl.value = content;
      try {
        const parsed = JSON.parse(content);
        if (parsed.project_id && !projectEl.value) {
          projectEl.value = parsed.project_id;
        }
      } catch { /* bỏ qua */ }
    };
    reader.readAsText(file);
  };

  jsonEl.oninput = () => {
    errEl.textContent = '';
    const val = jsonEl.value.trim();
    if (val.startsWith('{') && val.endsWith('}')) {
      try {
        const parsed = JSON.parse(val);
        if (parsed.project_id && !projectEl.value) {
          projectEl.value = parsed.project_id;
        }
      } catch { /* bỏ qua */ }
    }
  };

  formEl.onsubmit = async (e) => {
    e.preventDefault();
    errEl.textContent = '';
    msgEl.textContent = '';
    const project = projectEl.value.trim();
    const jsonStr = jsonEl.value.trim();
    if (!project) {
      errEl.textContent = 'Vui lòng nhập Google Cloud Project ID.';
      projectEl.focus();
      return;
    }
    if (!jsonStr) {
      errEl.textContent = 'Vui lòng dán hoặc chọn tệp Service Account JSON.';
      jsonEl.focus();
      return;
    }
    try {
      const parsed = JSON.parse(jsonStr);
      if (parsed.type !== 'service_account') {
        errEl.textContent = 'Tệp JSON phải có type là "service_account".';
        return;
      }
      if (!parsed.private_key || !parsed.private_key.includes('BEGIN PRIVATE KEY')) {
        errEl.textContent = 'Tệp JSON thiếu trường private_key hợp lệ.';
        return;
      }
      if (parsed.project_id && parsed.project_id !== project) {
        errEl.textContent = `project_id trong JSON ("${parsed.project_id}") không khớp với Project ID nhập ở trên ("${project}").`;
        return;
      }
    } catch {
      errEl.textContent = 'Nội dung JSON không hợp lệ. Vui lòng kiểm tra lại.';
      return;
    }

    saveBtn.disabled = true;
    try {
      await api.saveEarthEngineSecret(project, jsonStr);
      msgEl.textContent = 'Đã lưu khóa Earth Engine thành công.';
      jsonEl.value = '';
      fileEl.value = '';
      await loadStatus();
    } catch (ex) {
      errEl.textContent = ex.message;
    } finally {
      saveBtn.disabled = false;
    }
  };

  loadStatus();
}

// ---------- kết quả ----------
async function jobPage(id) {
  app.innerHTML = `<div class="page">${BG}</div>`;
  const poll = async () => {
    let job;
    try { job = await api.getJob(id); }
    catch (err) { renderJobError(err); return; }
    renderJob(job);
    if (['submitted', 'queued', 'running'].includes(job.status)) timer = setTimeout(poll, 3000);
  };
  poll();
}

function renderJobError(err) {
  app.innerHTML = `<div class="page">${BG}<div class="layout"><div class="panel" style="padding:24px"><div class="err" role="alert">${esc(err.message)}</div><p><a class="link" href="#/jobs">Về danh sách việc</a></p></div></div></div>`;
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
  const info = `<section class="res-sec"><h2>Thông tin việc</h2><dl class="res-info">
    <dt>Khu vực</dt><dd>${esc(m.area_name || (s2 ? 'Thái Thụy, Thái Bình' : ''))}</dd>
    ${fly ? '' : `<dt>Ảnh trước</dt><dd class="mono">${fmtDay(m.captured_before || (job.params && job.params.before_date))}${s2 && job.params && job.params.before_scene_id ? ` <small>(${esc(job.params.before_scene_id)})</small>` : ''}</dd>
    <dt>Ảnh sau</dt><dd class="mono">${fmtDay(m.captured_after || (job.params && job.params.after_date))}${s2 && job.params && job.params.after_scene_id ? ` <small>(${esc(job.params.after_scene_id)})</small>` : ''}</dd>`}
    <dt>Người làm</dt><dd>${esc(m.operator_name || (job.created_by && job.created_by.username))}</dd><dt>Đơn vị</dt><dd>${esc(m.organization || '—')}</dd>
    <dt>Ghi chú</dt><dd${m.note ? '' : ' style="color:inherit"'}>${esc(m.note || 'Không có ghi chú.')}</dd></dl></section>`;

  const canDelete = job.status !== 'running';
  const del = `<button type="button" class="btn danger" id="del" ${canDelete ? '' : ' disabled'}>Xóa việc</button>`;

  let extra = '';
  if (done && fly) {
    const r = job.result || {};
    const imgs = (r.images || []).map((it, i) => `<div class="cls"><div class="t">
        ${it.error ? `<span>${esc(it.name)}</span><small class="err">${esc(it.error)}</small>`
          : `<button type="button" class="btn small" data-img="${esc(it.png)}" aria-pressed="${i === 0}">${esc(it.name)}</button>
        <small>Phủ xanh ${fmt(it.green_cover_pct, 1)} %. ${it.source === 'model' ? `Số tán phát hiện: ${fmt(it.crown_count, 0)}` : `Tán vùng gần ống kính: khoảng ${fmt(it.crown_count, 0)}`} (ước lượng, không đổi ra diện tích).</small>
        <small><a class="link" href="${api.fileUrl(id, it.json, true)}">Khung bao (JSON)</a> <a class="link" href="${api.fileUrl(id, it.png, true)}">Ảnh PNG</a></small>`}
      </div></div>`).join('');
    extra = `<section class="res-sec"><h2>Ảnh</h2>${imgs}
        <small>${esc(r.note || '')} Ảnh bên trái: vùng xanh (xanh lá), khung bao tán (đỏ), vạch ngang là ranh giới vùng gần ống kính (chỉ có ý nghĩa khi chưa dùng model). Ảnh bên phải: mật độ phủ xanh tương đối.</small></section>
      ${info}
      <section class="res-sec"><h2>Tải về</h2><div class="dl-grid"><a class="btn dl small primary" href="${api.fileUrl(id, 'thong_ke.json', true)}">Thống kê JSON</a></div>${del}</section>`;
  } else if (done && s2) {
    const r = job.result || {};
    const areas = r.areas || r;
    const gain_m2 = r.gain_m2 ?? (r.gain_ha != null ? r.gain_ha * 10000 : (areas.gain ?? (r.tang_m2 ?? (r.tang_ha ? r.tang_ha * 10000 : null))));
    const loss_m2 = r.loss_m2 ?? (r.loss_ha != null ? r.loss_ha * 10000 : (areas.loss ?? (r.mat_m2 ?? (r.mat_ha ? r.mat_ha * 10000 : null))));
    const stable_m2 = r.stable_m2 ?? (r.stable_ha != null ? r.stable_ha * 10000 : (areas.stable ?? (r.on_dinh_m2 ?? (r.on_dinh_ha ? r.on_dinh_ha * 10000 : null))));

    const s2Rows = [
      { name: 'Rừng tăng (Gain)', m2: gain_m2, color: 'var(--ok)' },
      { name: 'Rừng mất (Loss)', m2: loss_m2, color: 'var(--danger)' },
      { name: 'Rừng ổn định (Stable)', m2: stable_m2, color: 'var(--accent)' },
    ].filter(it => it.m2 != null).map(it => `
      <div class="arow">
        <span class="nm"><i style="background:${it.color}"></i>${it.name}</span>
        <span>${fmt(it.m2, 1)}</span>
        <span>${fmt(it.m2 / 10000, 3)}</span>
      </div>
    `).join('');

    const dl = (name, label, primary) => `<a class="btn dl small${primary ? ' primary' : ''}" href="${api.fileUrl(id, name, true)}">${label}</a>`;

    extra = `<section class="res-sec"><h2>Bản đồ xem trước</h2>
        <div class="cls" style="display:flex;flex-direction:column;gap:6px">
          <div style="display:flex;gap:6px">
            <button type="button" class="btn small" data-s2-img="s2_bien_dong.png" aria-pressed="true">Biến động</button>
            <button type="button" class="btn small" data-s2-img="s2_truoc.png" aria-pressed="false">Ảnh trước</button>
            <button type="button" class="btn small" data-s2-img="s2_sau.png" aria-pressed="false">Ảnh sau</button>
          </div>
          <small>Chuyển đổi giữa bản đồ biến động và phân loại phổ của hai thời điểm.</small>
        </div></section>
      <section class="res-sec tight"><h2>Thống kê diện tích</h2>
        <div class="arow h"><span>Biến động</span><span>m²</span><span>ha</span></div>
        ${s2Rows || '<p style="font-size:12px;color:var(--muted)">Chưa có dữ liệu diện tích.</p>'}
        ${r.invalid_pct != null ? `<div style="font-size:11px;color:var(--muted);padding-top:4px">Pixel không hợp lệ/mây: ${fmt(r.invalid_pct, 1)}%</div>` : ''}
      </section>
      <section class="res-sec"><h2>Giới hạn mô hình</h2>
        <div class="cls"><div class="t"><small>Mô hình RF Sentinel-2 được huấn luyện dựa trên mẫu UAV 26/02/2026 tại Thái Thụy (phạm vi mẫu ~5 km² trong vùng nghiên cứu 6.558 ha). Độ chính xác OA 97,9% trên tập mẫu không đại diện cho toàn bộ bản đồ biến động; chênh lệch triều và mùa có thể tạo biến động giả.</small></div></div>
      </section>
      ${info}
      <section class="res-sec"><h2>Tải về</h2><div class="dl-grid">
        ${dl('s2_bien_dong.png', 'Biến động PNG', true)}
        ${dl('s2_thong_ke.json', 'Thống kê JSON')}
        ${dl('s2_thong_ke.csv', 'Thống kê CSV')}
        ${dl('s2_truoc.png', 'Ảnh trước PNG')}
        ${dl('s2_sau.png', 'Ảnh sau PNG')}
      </div>${del}</section>`;
  } else if (done) {
    const areas = api.jobAreas(job) || {};
    let total = 0;
    const rows = CLASSES.filter((c) => c.id !== '0' && areas[c.id] != null).map((c) => {
      total += areas[c.id];
      return `<div class="arow"><span class="nm"><i class="c${c.id}"></i>${c.name}</span><span>${fmt(areas[c.id], 1)}</span><span>${fmt(areas[c.id] / 10000, 3)}</span></div>`;
    }).join('');
    const dl = (name, label, primary) => `<a class="btn dl small${primary ? ' primary' : ''}" href="${api.fileUrl(id, name, true)}">${label}</a>`;
    extra = `<section class="res-sec"><h2>Lớp</h2>
        ${CLASSES.map((c) => `<div class="cls"><span class="sw c${c.id}" ></span><div class="t"><span>${c.name}</span>${c.sub ? `<small>${c.sub}</small>` : ''}</div></div>`).join('')}
        <div class="opacity"><label for="do-mo">Độ mờ lớp</label><input id="do-mo" type="range" min="0" max="100" value="80"><span id="do-mo-v">80%</span></div></section>
      <section class="res-sec tight"><h2>Diện tích</h2>
        <div class="arow h"><span>Lớp</span><span>m²</span><span>ha</span></div>${rows}
        <div class="arow total"><span>Tổng biến động</span><span>${fmt(total, 1)}</span><span>${fmt(total / 10000, 3)}</span></div></section>
      ${info}
      <section class="res-sec"><h2>Tải về</h2><div class="dl-grid">
        ${dl('ket_qua.zip', 'SHP (zip)', true)}${dl('ban_do_bien_dong.png', 'Bản đồ PNG')}${dl('bao_cao.json', 'Báo cáo JSON')}${dl('dien_tich.csv', 'Diện tích CSV')}</div>${del}</section>`;
  } else {
    extra = `${info}<section class="res-sec">${del}</section>`;
  }

  const side = `<div class="side-body">${header}${progressBox}${failBox}${extra}</div>`;
  const tools = done && fly ? `<div class="tools"><div class="zoom"><button type="button" id="z-in" aria-label="Phóng to">+</button><button type="button" id="z-out" aria-label="Thu nhỏ">−</button></div></div>`
    : done && s2 ? `<div class="tools"><div class="seg"><button type="button" id="b-biendong" aria-pressed="true">Biến động</button><button type="button" id="b-truoc" aria-pressed="false">Ảnh trước</button><button type="button" id="b-sau" aria-pressed="false">Ảnh sau</button></div>
      <div class="zoom"><button type="button" id="z-in" aria-label="Phóng to">+</button><button type="button" id="z-out" aria-label="Thu nhỏ">−</button></div></div>`
    : done ? `<div class="tools"><div class="seg"><button type="button" id="b-truoc" aria-pressed="false">Ảnh trước</button><button type="button" id="b-sau" aria-pressed="true">Ảnh sau</button></div>
      <div class="zoom"><button type="button" id="z-in" aria-label="Phóng to">+</button><button type="button" id="z-out" aria-label="Thu nhỏ">−</button></div></div>` : '';
  const first = fly && done && ((job.result || {}).images || []).find((it) => !it.error);
  const stage = first ? `<div class="stage" id="stage"><div class="zoomer" id="zoomer">
      <img id="base" alt="Kết quả ${esc(first.name)}" src="${api.fileUrl(id, first.png)}" style="object-fit:contain"></div></div>`
    : done && s2 ? `<div class="stage" id="stage"><div class="zoomer" id="zoomer">
      <img id="base" alt="Bản đồ biến động Sentinel-2" src="${api.fileUrl(id, 's2_bien_dong.png')}" style="object-fit:contain"></div></div>`
    : done && !fly ? `<div class="stage" id="stage"><div class="zoomer" id="zoomer">
      <img id="base" alt="Ảnh sau" src="${api.fileUrl(id, 'xem_anh_sau.jpg')}">
      <img id="overlay" alt="Lớp biến động" src="${api.fileUrl(id, 'xem_lop_phu.png')}" style="opacity:.8"></div></div>` : '';

  app.innerHTML = `<div class="page">${done ? '' : BG}${stage}<div class="layout${done ? ' click-through' : ''}">${sidebar('jobs', side, true)}${tools}</div></div>`;
  bindLogout();

  $('#del').onclick = async () => {
    if (!(await confirmDialog('Xóa việc', `Xóa việc "${job.name || 'Không tên'}" và các tệp kết quả? Không thể hoàn tác.`, 'Xóa việc'))) return;
    try { await api.deleteJob(id); go('#/jobs'); } catch (err) { alert(err.message); }
  };
  if (done && (!fly || first || s2)) bindViewer(id, fly, s2);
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
  clearTimeout(timer);
  const hash = location.hash || '#/jobs';
  if (user === null && hash !== '#/login') {
    try { user = await api.me(); } catch { go('#/login'); return; }
  }
  if (hash === '#/login') { user = null; loginPage(); return; }
  const m = hash.match(/^#\/jobs\/([^/]+)$/);
  if (m) jobPage(m[1]);
  else if (hash === '#/new') newPage();
  else if (hash === '#/new/flycam') newFlycamPage();
  else if (hash === '#/new/sentinel2') newSentinel2Page();
  else if (hash === '#/profile/password') changePasswordPage();
  else if (hash === '#/profile') profilePage();
  else jobsPage();
  requestAnimationFrame(() => { const h = $('h1'); if (h) { h.tabIndex = -1; h.focus({ preventScroll: true }); } });
}
window.addEventListener('hashchange', route);
route();
