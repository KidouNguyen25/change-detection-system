# -*- coding: utf-8 -*-
"""
Khung đo chất lượng thuật toán so sánh UAV (cds.algorithm.compute).

Lấy một cửa sổ của ảnh UAV thật làm "ảnh trước", cấy biến động biết trước vào bản sao để làm "ảnh sau"
(mất cây: tán -> bùn; tăng cây: bùn -> tán; thay đổi trên tán cũ: vàng đi / xanh lên), có thể thêm nhiễu
như chụp ngày khác (ánh sáng, lệch, mờ, nhiễu, JPEG, bóng, pha triều, lệch ghép ảnh). Chạy compute rồi
chấm theo diện tích từng lớp. Mỗi kịch bản có thêm bản "đối chứng" không cấy gì, mọi vùng tìm ra là dương tính giả.

    uv run python tools/danh_gia_uav.py --anh TRUOC.tif --tam THU_MUC_TAM
    uv run python tools/danh_gia_uav.py --anh TRUOC.tif --tam T --kich-ban chuan,bong --md ket_qua.md
    uv run python tools/danh_gia_uav.py --tai-nguyen TRUOC.tif SAU.tif      # RAM đỉnh + thời gian ảnh đầy đủ

Dữ liệu cấy luôn lấy từ chính ảnh (kết cấu thật), cùng hạt giống thì cùng cảnh. Kết quả không thay được
giải đoán mù ngoài thực địa; chỉ cho biết thuật toán tìm lại đúng cái đã cấy và nhiễu nào gây dương tính giả.
"""
import argparse
import json
import os
import subprocess
import sys
import time

import cv2
import numpy as np
import rasterio
from rasterio.enums import ColorInterp
from rasterio.transform import Affine
from rasterio.windows import Window
from scipy import ndimage as ndi

ST4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool)
TEN_LOP = {1: "Tăng cây", 2: "Mất cây", 3: "Thay đổi trên tán cũ"}

# Nhiễu "ngày khác" của từng kịch bản. lech: lệch tịnh tiến (pixel gốc, x, y); mỗi khoá bật một loại nhiễu.
KICH_BAN = {
    "chuan": dict(),
    "ngay_khac": dict(quang=True, lech=(3, -2)),
    "bong": dict(quang=True, lech=(3, -2), bong=True),
    "trieu": dict(quang=True, lech=(3, -2), trieu=True),
    "ghep": dict(quang=True, lech=(3, -2), ghep=3.0),
    "tong_hop": dict(quang=True, lech=(8, -5), bong=True, trieu=True, ghep=3.0),
}


# ----------------------------------------------------------------------------
# Đo tài nguyên (chạy compute trong tiến trình con để RAM đỉnh không lẫn với khâu tạo cảnh)
# ----------------------------------------------------------------------------
def ram_dinh_mb():
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        class PMC(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        k32.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
        pmc = PMC(); pmc.cb = ctypes.sizeof(pmc)
        k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
        return pmc.PeakWorkingSetSize / 2 ** 20
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def chay_mot(truoc, sau, out):
    """Chạy compute một lần, in JSON {giay, ram_mb} ra dòng cuối."""
    from cds.algorithm import compute
    t = time.time()
    compute(truoc, sau, out)
    print("KQ_DO " + json.dumps(dict(giay=round(time.time() - t, 1), ram_mb=round(ram_dinh_mb()))))


def chay_tien_trinh(truoc, sau, out):
    r = subprocess.run([sys.executable, os.path.abspath(__file__), "--chay-mot", truoc, sau, out],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(r.stderr[-2000:])
    for dong in reversed(r.stdout.splitlines()):
        if dong.startswith("KQ_DO "):
            return json.loads(dong[6:])
    raise RuntimeError("compute không báo kết quả đo")


# ----------------------------------------------------------------------------
# Dựng cảnh: ảnh trước = cửa sổ ảnh thật, ảnh sau = ảnh trước + biến động cấy
# ----------------------------------------------------------------------------
def doc_cua_so(path, cs):
    with rasterio.open(path) as ds:
        win = Window(*cs)
        rgb = ds.read([1, 2, 3], window=win)
        alpha = ds.read(4, window=win) if ds.count >= 4 else np.full(rgb.shape[1:], 255, np.uint8)
        t = ds.transform * Affine.translation(cs[0], cs[1])
        return rgb, alpha, t, ds.crs


def ghi_anh(path, rgb, alpha, transform, crs):
    with rasterio.open(path, "w", driver="GTiff", width=rgb.shape[2], height=rgb.shape[1], count=4, dtype="uint8",
                       crs=crs, transform=transform, compress="lzw", tiled=True, blockxsize=256, blockysize=256,
                       photometric="RGB", alpha="YES") as ds:
        ds.colorinterp = [ColorInterp.red, ColorInterp.green, ColorInterp.blue, ColorInterp.alpha]
        ds.write(rgb, [1, 2, 3])
        ds.write(alpha, 4)


def luoi_tho(rgb, f=5):
    """Chỉ số xanh g của từng ô f x f pixel -> (g, ô tán, ô trống)."""
    c, h, w = rgb.shape
    h, w = h // f * f, w // f * f
    m = rgb[:, :h, :w].reshape(c, h // f, f, w // f, f).mean(axis=(2, 4), dtype=np.float32)
    g = (2 * m[1] - m[0] - m[2]) / (m.sum(0) + 1e-3) * 100.0
    y = 0.299 * m[0] + 0.587 * m[1] + 0.114 * m[2]
    return g, g > 6.0, (g <= 3.0) & (y >= 140.0)       # tán xanh; nền trống sáng (bùn, cát; không tính bóng tối)


def bang_tich(m):
    return np.pad(m.astype(np.int64).cumsum(0).cumsum(1), ((1, 0), (1, 0)))


def ti_le(sat, y0, x0, y1, x1):
    return (sat[y1, x1] - sat[y0, x1] - sat[y1, x0] + sat[y0, x0]) / max(1, (y1 - y0) * (x1 - x0))


def hinh_dam(rng, dien_tich_px, dai_rong=1.0):
    """Mảng hình giọt nước (bool) có diện tích gần dien_tich_px: elip lệch bởi nhiễu trơn."""
    r = np.sqrt(dien_tich_px / np.pi)
    a, b = r * np.sqrt(dai_rong), r / np.sqrt(dai_rong)
    n = int(2.6 * max(a, b))
    yy, xx = np.mgrid[:n, :n] - n / 2.0
    th = rng.uniform(0, np.pi)
    u, v = xx * np.cos(th) + yy * np.sin(th), -xx * np.sin(th) + yy * np.cos(th)
    d = np.sqrt((u / a) ** 2 + (v / b) ** 2)
    nz = ndi.gaussian_filter(rng.normal(size=(n, n)), n / 9.0)
    s = -d + 0.5 * nz / (nz.std() + 1e-9)
    nguong = np.sort(s.ravel())[-int(dien_tich_px)]
    m = s >= nguong
    lab, k = ndi.label(m)
    if k > 1:
        m = lab == np.argmax(np.bincount(lab.ravel())[1:]) + 1
    m = ndi.binary_fill_holes(m)
    ys, xs = np.where(m)
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def tao_canh(rgb, rng, f=5, so_luong=None, kich_thuoc_m2=(60, 90, 140, 220, 350, 550, 900)):
    """Cấy biến động. Trả về (ảnh sau uint8, truth uint8 0..3, nho bool) cùng khung với rgb."""
    so_luong = so_luong or dict(mat=8, tang=10, vang=4, xanh=4)
    c, H, W = rgb.shape
    px_m2 = 1.0 / (0.05 * 0.05)
    g, tan, trong = luoi_tho(rgb, f)
    sat_t, sat_b = bang_tich(tan), bang_tich(trong)
    gh, gw = g.shape
    cung = max(1, int(round(10.0 / (0.05 * f))))          # khe cách 10 m giữa các mảng
    sau = rgb.copy()
    truth = np.zeros((H, W), np.uint8)
    nho = np.zeros((H, W), bool)
    dung = np.zeros((gh, gw), bool)
    tan_px = np.kron(tan, np.ones((f, f), bool)); trong_px = np.kron(trong, np.ones((f, f), bool))
    tan_px = np.pad(tan_px, ((0, H - tan_px.shape[0]), (0, W - tan_px.shape[1])))
    trong_px = np.pad(trong_px, ((0, H - trong_px.shape[0]), (0, W - trong_px.shape[1])))

    def mieng(loai):
        """Một mảnh kết cấu thật 12 m x 12 m của tán / trống để lát lên mảng."""
        s = int(round(12.0 / (0.05 * f)))
        sat = sat_t if loai == "tan" else sat_b
        for _ in range(400):
            y, x = rng.integers(0, gh - s), rng.integers(0, gw - s)
            if ti_le(sat, y, x, y + s, x + s) >= 0.93:
                return rgb[:, y * f:(y + s) * f, x * f:(x + s) * f]
        return None

    def dat(mask_shape, loai_nen, tile_ca_mang=True):
        sat = sat_t if loai_nen == "tan" else sat_b
        hh, ww = mask_shape
        gy, gx = int(np.ceil(hh / f)) + 1, int(np.ceil(ww / f)) + 1
        for _ in range(600):
            y, x = rng.integers(cung, gh - gy - cung), rng.integers(cung, gw - gx - cung)
            if dung[y - cung:y + gy + cung, x - cung:x + gx + cung].any():
                continue
            if ti_le(sat, y, x, y + gy, x + gx) >= (0.85 if loai_nen == "tan" else 0.6):
                return y * f, x * f, y, x, gy, gx
        return None

    cac = ([("mat", m2) for m2 in rng.choice(kich_thuoc_m2, so_luong["mat"])] +
           [("tang", m2) for m2 in rng.choice(kich_thuoc_m2[:5], so_luong["tang"])] +
           [("vang", m2) for m2 in rng.choice(kich_thuoc_m2, so_luong["vang"])] +
           [("xanh", m2) for m2 in rng.choice(kich_thuoc_m2, so_luong["xanh"])] +
           [("nho_mat", m2) for m2 in rng.choice((15, 25, 35), 3)] +
           [("nho_tang", m2) for m2 in rng.choice((15, 25, 35), 3)])
    cac.sort(key=lambda r: -r[1])                         # đặt mảng lớn trước
    log = []
    for loai, m2 in cac:
        mask = hinh_dam(rng, m2 * px_m2, dai_rong=rng.uniform(1.0, 2.2))
        hh, ww = mask.shape
        nen = "tan" if loai in ("mat", "vang", "xanh", "nho_mat") else "trong"
        vt = dat(mask.shape, nen)
        if vt is None:
            log.append((loai, m2, "không đặt được"))
            continue
        y0, x0, cy, cx, gy, gx = vt
        dung[cy:cy + gy, cx:cx + gx] = True
        y1, x1 = y0 + hh, x0 + ww
        if loai in ("tang", "nho_tang"):   # tăng cây chỉ phủ lên ô nền trống; ô khác giữ nguyên
            foot = mask & trong_px[y0:y1, x0:x1]
        else:                              # mất / đổi màu tán: ô nền trống sẵn có giữ nguyên
            foot = mask & ~trong_px[y0:y1, x0:x1]
        alpha = ndi.gaussian_filter(foot.astype(np.float32), 1.0)
        sl = (slice(y0, y1), slice(x0, x1))
        vung = sau[(slice(None),) + sl].astype(np.float32)
        if loai in ("mat", "tang", "nho_mat", "nho_tang"):
            mi = mieng("trong" if loai in ("mat", "nho_mat") else "tan")
            if mi is None:
                log.append((loai, m2, "không có kết cấu nguồn"))
                continue
            py, px = hh // mi.shape[1] + 1, ww // mi.shape[2] + 1
            lat = np.pad(mi, ((0, 0), (0, mi.shape[1] * py), (0, mi.shape[2] * px)), mode="symmetric")[:, :hh, :ww]
            nguon = lat.astype(np.float32)
            if loai in ("mat", "nho_mat"):
                nguon *= rng.uniform(0.55, 1.0)       # bùn sau chặt: từ sáng đến ướt tối
        else:
            nguon = vung.copy()
            if loai == "vang":      # suy giảm: tán ngả vàng / nâu
                nguon[0] = vung[0] * 1.22 + 10; nguon[1] = vung[1] * 0.93; nguon[2] = vung[2] * 0.85
            else:                   # xanh lên, dày hơn
                nguon[0] = vung[0] * 0.88; nguon[1] = vung[1] * 1.08; nguon[2] = vung[2] * 0.88
        sau[(slice(None),) + sl] = np.clip(alpha * nguon + (1 - alpha) * vung, 0, 255).astype(np.uint8)
        # sự thật: chỉ tính phần thật sự đổi (mất / vàng / xanh trên tán; tăng trên nền trống)
        if loai in ("nho_mat", "nho_tang"):
            nho[sl] |= mask
        else:
            ma = {"mat": 2, "tang": 1, "vang": 3, "xanh": 3}[loai]
            truth[sl][foot] = ma
            nho[sl] |= mask & ~foot                            # trong viền mảng nhưng không đổi: không chấm
        log.append((loai, m2, "ok"))
    return sau, truth, nho, log


# ----------------------------------------------------------------------------
# Nhiễu "ngày khác" (chỉ áp lên ảnh sau, theo dải hàng để tiết kiệm RAM)
# ----------------------------------------------------------------------------
def truong_tron(rng, shape, sigma):
    x = ndi.gaussian_filter(rng.normal(size=shape).astype(np.float32), sigma, mode="wrap")
    return x / (x.std() + 1e-9)


def tao_truong(rgb, kb, rng, f=5):
    """Các trường nhiễu ở lưới thô (0,25 m): độ sáng, bóng, ướt (pha triều), lệch ghép ảnh."""
    g, tan, trong = luoi_tho(rgb, f)
    gh, gw = g.shape
    t = {}
    yy, xx = np.mgrid[:gh, :gw].astype(np.float32)
    t["sang"] = 1.0 + 0.06 * np.sin(2.1 * xx / gw + 0.7) * np.cos(1.7 * yy / gh + 0.3)
    bong = np.ones((gh, gw), np.float32)
    if kb.get("bong"):
        for _ in range(3):                                   # bóng mây mềm 15-25 m
            cy, cx, s = rng.uniform(0, gh), rng.uniform(0, gw), rng.uniform(15, 25) / (0.05 * f)
            bong *= 1 - 0.28 * np.exp(-((yy - cy) ** 2 + (xx - cx) ** 2) / (2 * s * s))
        for _ in range(4):                                   # bóng đổ cạnh rõ: dải 3 m x 50 m
            cy, cx, th = rng.uniform(0, gh), rng.uniform(0, gw), rng.uniform(0, np.pi)
            u = (xx - cx) * np.cos(th) + (yy - cy) * np.sin(th)
            v = -(xx - cx) * np.sin(th) + (yy - cy) * np.cos(th)
            dai = (np.abs(u) < 25 / (0.05 * f)) & (np.abs(v) < 1.5 / (0.05 * f))
            bong *= 1 - 0.3 * cv2.GaussianBlur(dai.astype(np.float32), (0, 0), 1.0)
    t["bong"] = bong
    uot = np.zeros((gh, gw), np.float32)
    if kb.get("trieu"):
        nen = cv2.GaussianBlur(trong.astype(np.float32), (0, 0), 2.0)
        nz = truong_tron(rng, (gh, gw), 6)
        uot = np.clip(nen * (0.6 + 0.4 * nz), 0, 1)
        lan = cv2.dilate(trong.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~trong & (nz > 0.3)
        uot = np.maximum(uot, 0.5 * cv2.GaussianBlur(lan.astype(np.float32), (0, 0), 1.0))
    t["uot"] = uot
    if kb.get("ghep"):
        t["wx"] = kb["ghep"] * truong_tron(rng, (gh, gw), 16 / (0.05 * f))     # độ lệch cục bộ, độ lệch chuẩn kb["ghep"] pixel
        t["wy"] = kb["ghep"] * truong_tron(rng, (gh, gw), 16 / (0.05 * f))
    return t


def ap_nhieu(sau, kb, rng, f=5, giu=0):
    """Trả về ảnh sau uint8 sau khi áp nhiễu theo kịch bản kb."""
    if not kb:
        return sau
    c, H, W = sau.shape
    t = tao_truong(sau, kb, rng, f)
    ra = np.zeros_like(sau)
    dx0, dy0 = kb.get("lech", (0, 0))
    M = 24
    B = 480                                                    # bội số 16 cho khối JPEG
    gain = np.array([1.08, 1.02, 0.95], np.float32)[:, None, None]
    off = np.array([-5.0, 3.0, 6.0], np.float32)[:, None, None]
    mau_uot = np.array([62, 76, 80], np.float32)[:, None, None]
    for y0 in range(0, H, B):
        y1 = min(H, y0 + B)
        r0, r1 = max(0, y0 - M), min(H, y1 + M)
        gy = np.arange(r1 - r0, dtype=np.float32)[:, None]; gx = np.arange(W, dtype=np.float32)[None, :]

        def len_len(a):                                        # trường thô -> dải pixel gốc [r0, r1)
            c0, c1 = r0 // f, min(a.shape[0], -(-r1 // f) + 1)
            up = cv2.resize(a[c0:c1], (W, (c1 - c0) * f), interpolation=cv2.INTER_LINEAR)
            return up[r0 - c0 * f:r0 - c0 * f + (r1 - r0)]
        src = sau[:, r0:r1, :].astype(np.float32)
        if "lech" in kb or "wx" in t:
            mx = np.broadcast_to(gx + dx0 + (len_len(t["wx"]) if "wx" in t else 0), (r1 - r0, W))
            my = np.broadcast_to(gy + dy0 + (len_len(t["wy"]) if "wy" in t else 0), (r1 - r0, W))
            src = np.stack([cv2.remap(src[i], mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR,
                                      borderMode=cv2.BORDER_REFLECT) for i in range(3)])
        if kb.get("quang"):
            src = np.stack([cv2.GaussianBlur(s, (0, 0), 0.7) for s in src])
            src = 255.0 * (np.clip(src, 0, 255) / 255.0) ** 0.92
            src = src * gain * len_len(t["sang"])[None] + off
        if kb.get("bong"):
            src = src * len_len(t["bong"])[None]
        if kb.get("trieu"):
            w = len_len(t["uot"])[None] * 0.5
            src = src * (1 - 0.15 * w * 2) * (1 - w) + mau_uot * w
        if kb.get("quang"):
            src = src + rng.normal(0, 2.5, src.shape).astype(np.float32)
        o = np.clip(np.round(src), 0, 255).astype(np.uint8)[:, y0 - r0:y1 - r0]
        if kb.get("quang"):                                    # nén JPEG 90 như ảnh trực giao xuất ra
            ok, buf = cv2.imencode(".jpg", np.ascontiguousarray(np.moveaxis(o[::-1], 0, -1)),
                                   [cv2.IMWRITE_JPEG_QUALITY, 90])
            o = np.moveaxis(cv2.imdecode(buf, cv2.IMREAD_COLOR), -1, 0)[::-1]
        ra[:, y0:y1] = o
    return ra


# ----------------------------------------------------------------------------
# Chấm điểm
# ----------------------------------------------------------------------------
def luoi_sau(truth, lop_tif):
    with rasterio.open(lop_tif) as ds:
        lop = ds.read(1)
        t = ds.transform
    return lop, t


def cham(lop, t_lop, t_anh, truth, nho, dung_sai_o=1, mmu_m2=50.0, res=0.05):
    """Chấm lop theo diện tích. truth/nho ở pixel gốc (cùng khung ảnh); t_anh là transform của ảnh."""
    h, w = lop.shape
    cell = abs(t_lop.a)
    f = int(round(cell / res))
    c0 = int(round((t_lop.c - t_anh.c) / res)); r0 = int(round((t_anh.f - t_lop.f) / res))
    cs = truth[r0:r0 + h * f, c0:c0 + w * f]
    ns = nho[r0:r0 + h * f, c0:c0 + w * f]
    fr = {k: (cs == k).reshape(h, f, w, f).mean(axis=(1, 3)) for k in (1, 2, 3)}
    fn = ns.reshape(h, f, w, f).mean(axis=(1, 3))
    tot = fr[1] + fr[2] + fr[3]
    stack = np.stack([fr[1], fr[2], fr[3]])
    chuan = np.zeros((h, w), np.uint8)
    chg = tot >= 0.5
    chuan[chg] = stack.argmax(0)[chg] + 1
    bo = (tot > 0.02) & ~chg                                   # mảng đổi một phần, viền mờ
    bo |= chg & (stack.max(0) < 0.8 * tot)                     # ô lẫn hai loại
    bo |= fn > 0.02                                            # mảng nhỏ hơn ngưỡng: không chấm
    bo |= lop == 255
    n_o = mmu_m2 / cell ** 2
    for k in (1, 2, 3):                                        # mảnh chuẩn dưới ngưỡng diện tích: không chấm
        lab, n = ndi.label(chuan == k, ST4)
        if n:
            s = ndi.sum(chuan == k, lab, np.arange(1, n + 1))
            nh = np.zeros(n + 1, bool); nh[1:] = s < n_o
            bo |= nh[lab]
            chuan[nh[lab]] = 0
    if dung_sai_o > 0:                                         # dải dung sai quanh biên chuẩn
        se = np.ones((2 * dung_sai_o + 1,) * 2, np.uint8)
        m = (chuan > 0).astype(np.uint8)
        bo |= (cv2.dilate(m, se) > 0) & (cv2.erode(m, se, borderValue=1) == 0)
        for k in (1, 2, 3):
            mk = (chuan == k).astype(np.uint8)
            bo |= (cv2.dilate(mk, se) > 0) & (cv2.erode(mk, se, borderValue=1) == 0)
    ok = ~bo
    p, r = lop[ok].astype(np.int64), chuan[ok].astype(np.int64)
    cm = np.bincount(r * 4 + p, minlength=16).reshape(4, 4)
    c2 = cell ** 2
    res_l = {}
    for k in (1, 2, 3):
        Ar, Ap, tp = cm[k].sum() * c2, cm[:, k].sum() * c2, cm[k, k] * c2
        res_l[k] = dict(chuan_m2=round(Ar, 1), tim_m2=round(Ap, 1),
                        sai_so_dt=round((Ap - Ar) / Ar * 100, 2) if Ar else None,
                        bo_sot=round(100 * (1 - tp / Ar), 2) if Ar else None,
                        nham=round(100 * (1 - tp / Ap), 2) if Ap else None,
                        f1=round(2 * tp / (Ar + Ap), 4) if Ar + Ap else None)
    Ar, Ap, tp = cm[1:].sum() * c2, cm[:, 1:].sum() * c2, cm[1:, 1:].sum() * c2       # gộp: có đổi / không đổi
    res_l["tong"] = dict(chuan_m2=round(Ar, 1), tim_m2=round(Ap, 1),
                         bo_sot=round(100 * (1 - tp / Ar), 2) if Ar else None,
                         nham=round(100 * (1 - tp / Ap), 2) if Ap else None)
    res_l["cm"] = (cm * c2).round(0).tolist()
    res_l["te_nhat"] = max([max(abs(d["sai_so_dt"]), d["bo_sot"], d["nham"] or 0)
                            for k, d in res_l.items() if k in (1, 2, 3) and d["chuan_m2"] > 0] or [0])
    return res_l


def doi_chung(lop, t_lop):
    """Không cấy gì: mọi vùng đổi là dương tính giả."""
    c2 = abs(t_lop.a) ** 2
    ok = lop != 255
    dem = np.bincount(lop[ok].ravel(), minlength=4)[:4]
    ha = ok.sum() * c2 / 1e4
    return dict(vung_ha=round(float(ha), 2), **{f"lop{k}_m2": round(float(dem[k] * c2), 1) for k in (1, 2, 3)},
                dt_ha=round(float(dem[1:].sum() * c2 / ha), 1) if ha else 0.0)


# ----------------------------------------------------------------------------
# Đối chứng: so sánh sau phân loại (tán / không tán từng ngày, ngưỡng Otsu riêng, không chuẩn hoá chéo)
# ----------------------------------------------------------------------------
def sau_phan_loai(p_truoc, p_sau, out_tif):
    from cds.algorithm import thuat_toan as T
    from cds.algorithm.xuat_ket_qua import ghi_lop_tif
    P = T.THAM_SO_MAC_DINH
    a1, a2 = T.Anh(p_truoc), T.Anh(p_sau)
    try:
        luoi = T.tao_luoi(a1, a2, P)
        f1 = T.tong_hop_khoi(a1, luoi["c0"], luoi["r0"], luoi["f"], luoi["w"], luoi["h"])
        f2 = T.dac_trung_anh_sau(a2, a1, luoi)
    finally:
        a1.dong(); a2.dong()
    valid = (f1["v"] > 0.99) & (f2["v"] > 0.99)
    tan = []
    for f in (f1, f2):
        g = cv2.GaussianBlur(T.dan_xuat(f)["g"], (0, 0), 1.5)
        tan.append(g >= T.otsu(g[valid][::5]))
    lop = np.zeros(valid.shape, np.uint8)
    lop[~tan[0] & tan[1]] = 1
    lop[tan[0] & ~tan[1]] = 2
    lop = T.loc_dien_tich(lop, 50.0 / luoi["cell"] ** 2)
    lop[~valid] = 255
    ghi_lop_tif(out_tif, lop, luoi)


# ----------------------------------------------------------------------------
def chay(args):
    os.makedirs(args.tam, exist_ok=True)
    cs = [int(x) for x in args.cua_so.split(",")]
    rng = np.random.default_rng(args.hat)
    rgb, alpha, t_anh, crs = doc_cua_so(args.anh, cs)
    p_truoc = os.path.join(args.tam, "truoc.tif")
    ghi_anh(p_truoc, rgb, alpha, t_anh, crs)
    sau_goc, truth, nho, log = tao_canh(rgb, rng)
    np.savez_compressed(os.path.join(args.tam, "truth.npz"), truth=truth, nho=nho)
    n = {k: int((truth == k).sum() * 0.0025) for k in (1, 2, 3)}
    print(f"Cảnh: {rgb.shape[2]}x{rgb.shape[1]} px; biến động cấy (m²): tăng {n[1]}, mất {n[2]}, thay đổi trên tán cũ {n[3]}",
          flush=True)
    for loai, m2, tt in log:
        if tt != "ok":
            print(f"  bỏ mảng {loai} {m2} m²: {tt}")
    ket = {}
    for ten in args.kich_ban.split(","):
        kb = KICH_BAN[ten]
        ket[ten] = {}
        for che_do in ("co_bd", "doi_chung"):
            base = sau_goc if che_do == "co_bd" else rgb
            sau = ap_nhieu(base, kb, np.random.default_rng(args.hat + 1))
            p_sau = os.path.join(args.tam, f"sau_{ten}_{che_do}.tif")
            ghi_anh(p_sau, sau, alpha, t_anh, crs)
            out = os.path.join(args.tam, f"out_{ten}_{che_do}")
            do = chay_tien_trinh(p_truoc, p_sau, out)
            lop, t_lop = luoi_sau(truth, os.path.join(out, "lop_bien_dong.tif"))
            if che_do == "co_bd":
                ket[ten]["nghiem"] = cham(lop, t_lop, t_anh, truth, nho, dung_sai_o=0)
                ket[ten]["dung_sai"] = cham(lop, t_lop, t_anh, truth, nho, dung_sai_o=1)
                ket[ten]["do"] = do
            else:
                ket[ten]["doi_chung"] = doi_chung(lop, t_lop)
            print(f"  {ten} / {che_do}: {do['giay']} s, RAM đỉnh {do['ram_mb']} MB", flush=True)
            if args.doi_chung_sau_phan_loai:
                tif = os.path.join(args.tam, f"spl_{ten}_{che_do}.tif")
                sau_phan_loai(p_truoc, p_sau, tif)
                lop, t_lop = luoi_sau(truth, tif)
                if che_do == "co_bd":
                    ket[ten]["spl"] = cham(lop, t_lop, t_anh, truth, nho, dung_sai_o=1)
                else:
                    ket[ten]["spl_doi_chung"] = doi_chung(lop, t_lop)
            del sau
    return ket


def in_bang(ket, f=sys.stdout):
    def w(s=""):
        print(s, file=f)
    for che_do, nhan in (("dung_sai", "Chuẩn có dải dung sai 1 ô (0,25 m) quanh biên mảng"),
                         ("nghiem", "Chuẩn nghiêm, không dung sai biên")):
        w(f"\n### {nhan}\n")
        w("| Kịch bản | Lớp | Chuẩn m² | Tìm m² | Sai số DT % | Bỏ sót % | Nhầm % | F1 |")
        w("|---|---|---:|---:|---:|---:|---:|---:|")
        for ten, r in ket.items():
            d = r[che_do]
            for k in (1, 2, 3):
                x = d[k]
                if x["chuan_m2"] == 0 and x["tim_m2"] == 0:
                    continue
                w(f"| {ten} | {TEN_LOP[k]} | {x['chuan_m2']:.0f} | {x['tim_m2']:.0f} | {x['sai_so_dt']} | {x['bo_sot']} | {x['nham']} | {x['f1']} |")
            x = d["tong"]
            w(f"| {ten} | **Có đổi (gộp)** | {x['chuan_m2']:.0f} | {x['tim_m2']:.0f} | | {x['bo_sot']} | {x['nham']} | |")
            w(f"| {ten} | **Sai số lớn nhất** | | | {d['te_nhat']:.2f} | | | |")
    w("\n### Đối chứng: ảnh sau không cấy gì, chỉ có nhiễu (mọi vùng tìm ra là dương tính giả)\n")
    w("| Kịch bản | Vùng ha | Tăng cây m² | Mất cây m² | Trên tán cũ m² | Dương tính giả m²/ha |")
    w("|---|---:|---:|---:|---:|---:|")
    for ten, r in ket.items():
        d = r["doi_chung"]
        w(f"| {ten} | {d['vung_ha']} | {d['lop1_m2']} | {d['lop2_m2']} | {d['lop3_m2']} | {d['dt_ha']} |")
    if any("spl" in r for r in ket.values()):
        w("\n### Đối chứng so sánh sau phân loại (dải dung sai 1 ô; lớp 3 không thể có theo cách này)\n")
        w("| Kịch bản | Lớp | Chuẩn m² | Tìm m² | Sai số DT % | Bỏ sót % | Nhầm % | Dương tính giả m²/ha (đối chứng) |")
        w("|---|---|---:|---:|---:|---:|---:|---:|")
        for ten, r in ket.items():
            for k in (1, 2, 3):
                x = r["spl"][k]
                w(f"| {ten} | {TEN_LOP[k]} | {x['chuan_m2']:.0f} | {x['tim_m2']:.0f} | {x['sai_so_dt']} | {x['bo_sot']} | {x['nham']} | {r['spl_doi_chung']['dt_ha'] if k == 1 else ''} |")
    w("\n### Tài nguyên (ảnh có cấy, tiến trình riêng)\n")
    w("| Kịch bản | Giây | RAM đỉnh MB |")
    w("|---|---:|---:|")
    for ten, r in ket.items():
        w(f"| {ten} | {r['do']['giay']} | {r['do']['ram_mb']} |")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--anh", help="ảnh UAV thật làm ảnh trước (GeoTIFF, 3 kênh + alpha tuỳ chọn)")
    ap.add_argument("--tam", help="thư mục tạm ghi ảnh dựng và kết quả")
    ap.add_argument("--cua-so", default="2500,2500,5000,5000", help="cột,hàng,rộng,cao (pixel gốc) của vùng cắt")
    ap.add_argument("--kich-ban", default=",".join(KICH_BAN), help="danh sách, cách nhau dấu phẩy")
    ap.add_argument("--hat", type=int, default=7)
    ap.add_argument("--doi-chung-sau-phan-loai", action="store_true", help="chạy thêm bản so sánh sau phân loại để đối chứng")
    ap.add_argument("--json", help="ghi kết quả JSON")
    ap.add_argument("--md", help="ghi bảng Markdown")
    ap.add_argument("--chay-mot", nargs=3, metavar=("TRUOC", "SAU", "OUT"), help="(nội bộ) chạy compute một lần")
    ap.add_argument("--tai-nguyen", nargs=2, metavar=("TRUOC", "SAU"), help="đo thời gian + RAM đỉnh trên cặp ảnh đã có")
    sys.stdout.reconfigure(encoding="utf-8")
    a = ap.parse_args()
    if a.chay_mot:
        return chay_mot(*a.chay_mot)
    if a.tai_nguyen:
        out = a.tam or os.path.join(os.path.dirname(os.path.abspath(a.tai_nguyen[0])), "do_tai_nguyen")
        r = chay_tien_trinh(a.tai_nguyen[0], a.tai_nguyen[1], out)
        print(f"Thời gian {r['giay']} s; RAM đỉnh {r['ram_mb']} MB")
        return
    if not a.anh or not a.tam:
        ap.error("cần --anh và --tam")
    ket = chay(a)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(ket, f, ensure_ascii=False, indent=1)
    in_bang(ket)
    if a.md:
        with open(a.md, "w", encoding="utf-8") as f:
            in_bang(ket, f)


if __name__ == "__main__":
    main()
