// Mọi truy cập backend và tên trường JSON nằm ở đây.

export class ApiError extends Error {
  constructor(message, status, serverReason = false) {
    super(message);
    this.status = status;
    this.serverReason = serverReason;
  }
}

let onUnauthorized = () => {};
export function setUnauthorizedHandler(fn) { onUnauthorized = fn; }

async function request(method, url, body) {
  const opts = { method, credentials: 'same-origin', headers: {} };
  if (body !== undefined) {
    opts.headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(body);
  }
  let res;
  try { res = await fetch(url, opts); }
  catch { throw new ApiError('Không kết nối được máy chủ.', 0); }
  if (res.status === 204) return null;
  let data = null;
  try { data = await res.json(); } catch { /* không có JSON */ }
  if (!res.ok) {
    const isPwMismatch = url.endsWith('/auth/password/change') && data?.error === 'Mật khẩu hiện tại không đúng.';
    if (res.status === 401 && !url.endsWith('/auth/login') && !isPwMismatch) onUnauthorized();
    const reason = data && (data.error || data.detail);
    throw new ApiError(reason || 'Lỗi không xác định.', res.status, Boolean(reason));
  }
  return data;
}

export async function getSentinel2SceneImage({ sceneId, sceneDate, aoi, kind }) {
  const body = {
    scene_id: sceneId,
    scene_date: sceneDate,
    kind,
  };
  if (aoi != null) body.aoi = typeof aoi === 'string' ? JSON.parse(aoi) : aoi;
  let res;
  try {
    res = await fetch('/api/sentinel2/scene-image', {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
  } catch { throw new ApiError('Không kết nối được máy chủ.', 0); }
  if (!res.ok) {
    let data = null;
    try { data = await res.json(); } catch { /* không có JSON */ }
    if (res.status === 401) onUnauthorized();
    const reason = data && (data.error || data.detail);
    throw new ApiError(reason || 'Lỗi không xác định.', res.status, Boolean(reason));
  }
  return await res.blob();
}

export async function uploadAoiFile(file) {
  let res;
  try {
    res = await fetch('/api/sentinel2/aoi', {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'x-file-name': encodeURIComponent(file.name) },
      body: file,
    });
  } catch { throw new ApiError('Không kết nối được máy chủ.', 0); }
  let data = null;
  try { data = await res.json(); } catch { /* không có JSON */ }
  if (!res.ok) {
    if (res.status === 401) onUnauthorized();
    const reason = data && (data.error || data.detail);
    throw new ApiError(reason || 'Lỗi không xác định.', res.status, Boolean(reason));
  }
  return data;
}

export const login = (username, password) => request('POST', '/api/auth/login', { username, password });
export const logout = () => request('POST', '/api/auth/logout');
export const me = () => request('GET', '/api/auth/me');

export async function listJobs({ status, jobType, mine } = {}) {
  const q = new URLSearchParams({ limit: '200' });
  if (status) q.set('status', status);
  if (jobType) q.set('job_type', jobType);
  if (mine) q.set('created_by', 'me');
  return (await request('GET', '/api/jobs?' + q)).items;
}
export const getJob = (id) => request('GET', `/api/jobs/${id}`);
export const deleteJob = (id) => request('DELETE', `/api/jobs/${id}`);
export const saveJob = (id) => request('POST', `/api/jobs/${encodeURIComponent(id)}/save`);
export const unsaveJob = (id) => request('DELETE', `/api/jobs/${encodeURIComponent(id)}/save`);
export const createJob = (payload) => request('POST', '/api/jobs', payload);
export const submitJob = (submitUrl) => request('POST', submitUrl);

// Khóa API. Giá trị khóa (secret) chỉ có trong phản hồi của createKey.
export const listKeys = async () => (await request('GET', '/api/keys')).items;
export const createKey = (name, expiresInDays) => request('POST', '/api/keys', { name, expires_in_days: expiresInDays });
export const revokeKey = (id) => request('DELETE', `/api/keys/${encodeURIComponent(id)}`);

export const changePassword = (current_password, new_password) =>
  request('POST', '/api/auth/password/change', { current_password, new_password });

// Khóa Earth Engine người dùng (lưu mã hóa ở máy chủ, dùng cho Sentinel-2).
export const getEarthEngineSecret = () => request('GET', '/api/profile/earth-engine');

export const saveEarthEngineSecret = (project, serviceAccountJson) =>
  request('PUT', '/api/profile/earth-engine', {
    project,
    service_account_json: typeof serviceAccountJson === 'string' ? serviceAccountJson : JSON.stringify(serviceAccountJson),
  });

export const deleteEarthEngineSecret = () => request('DELETE', '/api/profile/earth-engine');

export async function getSentinel2Scenes(date, aoi, limit = 20, cloudThreshold) {
  const q = new URLSearchParams({
    date,
    aoi: typeof aoi === 'string' ? aoi : JSON.stringify(aoi),
    limit: String(limit),
  });
  if (cloudThreshold !== undefined) q.set('cloud_threshold', String(cloudThreshold));
  return (await request('GET', '/api/sentinel2/scenes?' + q)).items;
}

export async function getSentinel2Pair(date, cloudThreshold, compareDate, aoi) {
  const q = new URLSearchParams({ date });
  if (cloudThreshold !== undefined) q.set('cloud_threshold', String(cloudThreshold));
  if (compareDate) q.set('compare_date', compareDate);
  if (aoi != null) q.set('aoi', typeof aoi === 'string' ? aoi : JSON.stringify(aoi));
  return await request('GET', '/api/sentinel2/pair?' + q);
}

export const getSentinel2Boundary = () => request('GET', '/api/sentinel2/boundary');

export const getJobFileJson = (id, name) => request('GET', fileUrl(id, name));

const asList = (d) => (Array.isArray(d) ? d : d.items);
export const provinces = async () => asList(await request('GET', '/api/regions/provinces'));
export const districts = async (provinceCode) =>
  asList(await request('GET', `/api/regions/provinces/${encodeURIComponent(provinceCode)}/districts`));

// PUT tệp thô, có tiến độ. onProgress nhận số từ 0 đến 1.
export function uploadFile(url, file, onProgress, imageName) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open('PUT', url);
    xhr.withCredentials = true;
    xhr.setRequestHeader('X-File-Name', encodeURIComponent(file.name));
    if (imageName) xhr.setRequestHeader('X-Image-Name', encodeURIComponent(imageName));
    xhr.upload.onprogress = (e) => { if (e.lengthComputable) onProgress(e.loaded / e.total); };
    xhr.onerror = () => reject(new ApiError('Không kết nối được máy chủ.', 0));
    xhr.onload = () => {
      let data = null;
      try { data = JSON.parse(xhr.responseText); } catch { /* bỏ qua */ }
      if (xhr.status === 401) onUnauthorized();
      if (xhr.status >= 200 && xhr.status < 300) resolve(data);
      else reject(new ApiError((data && data.error) || 'Tải tệp lên thất bại.', xhr.status));
    };
    xhr.send(file);
  });
}

export const fileUrl = (id, name, download = false) =>
  `/api/jobs/${id}/files/${name}` + (download ? '?download=1' : '');

// Diện tích theo mã lớp {"1": m2, ...}, đổi từ mảng job.areas của API.
export const jobAreas = (job) => {
  const list = job.areas || (job.result && job.result.areas);
  if (!Array.isArray(list)) return list || null;
  return Object.fromEntries(list.map((a) => [String(a.class), a.area_m2]));
};
