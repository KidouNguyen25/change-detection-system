# -*- coding: utf-8 -*-
"""
Lõi tính toán biến động tán cây từ cặp ảnh UAV RGB (ảnh trước, ảnh sau).

Thuật toán "lai" giữ nguyên số học của bản mẫu:
  1. Lưới phân tích chung (~0,25 m, căn theo lưới ảnh trước), mỗi ô tổng hợp các pixel gốc.
  2. Đăng ký hình học bằng tương quan pha: lệch chung, rồi lệch còn lại theo từng vùng 16 m (lệch ghép ảnh).
  3. Chuẩn hoá bức xạ tương đối bằng hồi quy bền, lặp 2 vòng, thêm hệ số sửa sáng theo vùng (bóng mây).
  4. Vector thay đổi 5 chiều (độ xanh, L*, a*, b*, độ nhám), ngưỡng trễ.
  5. Gán loại theo hướng vector và trạng thái tán (mất / đổi trên tán cũ cần có tán ở ảnh trước, tăng cây cần
     có tán ở ảnh sau); bỏ vùng nhỏ hơn ngưỡng diện tích.

Bản mẫu phân 4 loại thay đổi; ở đây gộp về 4 lớp của hệ thống:
  0 Không thay đổi, 1 Tăng cây, 2 Mất cây, 3 Thay đổi trên tán cũ.

Chỉ dùng numpy, scipy, OpenCV, scikit-image, rasterio.
"""

import logging
import math
import os
import warnings

import cv2
import numpy as np
import rasterio
from rasterio.enums import ColorInterp, MaskFlags, Resampling
from rasterio.crs import CRS
from rasterio.errors import RasterioIOError
from rasterio.transform import Affine
from rasterio.vrt import WarpedVRT
from rasterio.warp import calculate_default_transform, reproject, transform_bounds
from rasterio.windows import Window
from scipy import ndimage as ndi
from skimage.filters import apply_hysteresis_threshold

log = logging.getLogger("cds.algorithm")

# Bộ nhớ đệm khối của GDAL mặc định 5 % RAM máy; đọc tuần tự không cần nhiều, đặt thấp để RAM đỉnh ổn định.
os.environ.setdefault("GDAL_CACHEMAX", "128")

PHIEN_BAN = "1.1"

# Mã lớp -> tên, màu (dùng chung cho raster, SHP, bản đồ, lớp phủ web).
LOP = {
    0: dict(ten="Không thay đổi", mau="#f0efec"),
    1: dict(ten="Tăng cây", mau="#1c5cab"),
    2: dict(ten="Mất cây", mau="#c62828"),
    3: dict(ten="Thay đổi trên tán cũ", mau="#e6a817"),
}
NODATA = 255
ST4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool)  # liên thông 4 (khớp đa giác)
ST8 = np.ones((3, 3), bool)

# Mã loại của bản mẫu (1 rất tốt, 2 tốt, 3 suy giảm, 4 mất) -> lớp hệ thống.
GOP_LOP = np.array([0, 1, 3, 3, 2], np.uint8)

THAM_SO_MAC_DINH = dict(
    do_phan_giai_m=0.25,  # kích thước ô phân tích mong muốn
    so_o_toi_da=int(
        os.environ.get("CDS_SO_O_TOI_DA", 16_000_000)
    ),  # quá số ô này thì tự tăng kích thước ô (giới hạn RAM)
    dien_tich_toi_thieu_m2=50.0,  # thay đổi nhỏ hơn -> bỏ qua
    k_thap=1.2,
    k_cao=2.0,  # ngưỡng trễ trên độ lớn vector thay đổi (lần mức nhiễu)
    lam_tron_o=0.7,
    san_xanh=0.8,
    san_a=1.0,
    san_b=1.0,
    san_L=2.0,
    san_nham_ti_le=0.115,
    xanh_toi_thieu=1.0,
    ti_le_thuc_vat=0.3,
    ban_kinh_dong_o=2,
    nguong_cat_vien=0.6,
    ban_kinh_vien_o=2,
    lo_toi_da_m2=5.0,
    ban_kinh_dac_trung_o=3.5,
    nguong_nham_ti_le=0.385,
    nguong_z=0.5,
    bien_xanh=1.0,
    uu_the_vung=1.0,
    ban_kinh_dong_nhat_o=1.5,
    dang_ky=True,
    chuan_hoa=True,
    doi_xanh_lop3=2.5,  # |đổi độ xanh| tối thiểu để thành lớp 3
    sigma_sang_m=10.0,  # độ trơn của hệ số sửa sáng theo vùng
)


class DataError(ValueError):
    """Lỗi dữ liệu đầu vào - thông điệp tiếng Việt để báo cho người dùng."""


# ----------------------------------------------------------------------------
# Đọc ảnh
# ----------------------------------------------------------------------------
def _ve_luoi_chuan(src, ten):
    """Ảnh hệ toạ độ địa lý (độ) hoặc lưới xoay -> ảnh ảo ở hệ phẳng mét, lưới hướng bắc, đọc theo cửa sổ.
    Hệ địa lý đổi sang UTM theo múi của tâm ảnh; lưới xoay giữ nguyên hệ toạ độ và kích thước pixel."""
    t = src.transform
    pts = [t @ (c, r) for c, r in ((0, 0), (src.width, 0), (0, src.height), (src.width, src.height))]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    khung = (min(xs), min(ys), max(xs), max(ys))
    try:
        if src.crs.is_geographic:
            lon, lat = (khung[0] + khung[2]) / 2, (khung[1] + khung[3]) / 2
            dst = CRS.from_epsg((32600 if lat >= 0 else 32700) + int((lon + 180) // 6) % 60 + 1)
            dt, w, h = calculate_default_transform(src.crs, dst, src.width, src.height, *khung)
        else:
            dst, res = src.crs, math.hypot(t.a, t.d)
            dt = Affine(res, 0.0, khung[0], 0.0, -res, khung[3])
            w, h = math.ceil((khung[2] - khung[0]) / res), math.ceil((khung[3] - khung[1]) / res)
        has_alpha = ColorInterp.alpha in src.colorinterp
        return WarpedVRT(
            src, crs=dst, transform=dt, width=w, height=h, resampling=Resampling.bilinear, add_alpha=not has_alpha
        )
    except Exception as e:
        raise DataError(f"Không nắn được ảnh '{ten}' về lưới mét hướng bắc: {e}")


class Anh:
    def __init__(self, path):
        ten = os.path.basename(path)
        try:
            self.ds = rasterio.open(path)
        except RasterioIOError as e:
            raise DataError(f"Không mở được ảnh '{ten}': {e}")
        self.goc = None
        ds = self.ds
        if ds.count < 3:
            raise DataError(f"Ảnh '{ten}' chỉ có {ds.count} kênh; cần ảnh màu R, G, B.")
        t = ds.transform
        if t == Affine.identity():
            raise DataError(f"Ảnh '{ten}' chưa có toạ độ (cần GeoTIFF đã nắn).")
        if ds.crs is None:
            raise DataError(f"Ảnh '{ten}' không có hệ toạ độ.")
        # tìm kênh R, G, B theo colorinterp (mặc định 1,2,3)
        ci = {c: i + 1 for i, c in enumerate(ds.colorinterp)}
        if all(c in ci for c in (ColorInterp.red, ColorInterp.green, ColorInterp.blue)):
            self.bands = [ci[ColorInterp.red], ci[ColorInterp.green], ci[ColorInterp.blue]]
        else:
            self.bands = [1, 2, 3]
        if ds.crs.is_geographic or abs(t.b) > 1e-12 or abs(t.d) > 1e-12:
            self.goc, self.ds = ds, _ve_luoi_chuan(ds, ten)  # hệ độ hoặc lưới xoay: nắn về lưới mét hướng bắc
            ds, t = self.ds, self.ds.transform
        self.crs = ds.crs
        self.x0, self.y0 = t.c, t.f
        self.W, self.H = ds.width, ds.height
        self.res = abs(t.a)
        if abs(abs(t.e) - self.res) > 1e-6 * self.res:
            log.warning("Pixel không vuông (%.5f x %.5f) - dùng kích thước theo trục x", t.a, t.e)
        self.scale = 1.0
        if ds.dtypes[self.bands[0] - 1] != "uint8":
            self.scale = self._uoc_he_so()

    def _uoc_he_so(self):
        """Ảnh 16 bit / số thực: đưa về thang 0-255 theo phân vị 99,8 % (đọc ảnh thu nhỏ)."""
        vals = []
        xs = min(self.W, 2048)
        ys = max(1, int(self.H * xs / self.W))
        for i in self.bands:
            arr = self.ds.read(i, out_shape=(ys, xs), resampling=Resampling.nearest).astype(np.float64)
            arr = arr[np.isfinite(arr) & (arr > 0)]
            if arr.size:
                vals.append(np.percentile(arr, 99.8))
        hi = max(vals) if vals else 255.0
        return 255.0 / hi if hi > 0 else 1.0

    def dong(self):
        self.ds.close()
        if self.goc is not None:
            self.goc.close()

    def khung(self):
        return self.x0, self.y0 - self.H * self.res, self.x0 + self.W * self.res, self.y0  # xmin, ymin, xmax, ymax


def _cung_he(a, b):
    return bool(a.crs == b.crs)


def _bien_doi_khung(khung, src_crs, dst_crs, n=21):
    return transform_bounds(src_crs, dst_crs, *khung, densify_pts=n)


def tao_luoi(a1, a2, P):
    """Lưới phân tích: hệ toạ độ ảnh trước, phần chồng lấp hai ảnh, căn theo pixel ảnh trước."""
    k1 = a1.khung()
    k2 = a2.khung() if _cung_he(a1, a2) else _bien_doi_khung(a2.khung(), a2.crs, a1.crs)
    ix0, iy0 = max(k1[0], k2[0]), max(k1[1], k2[1])
    ix1, iy1 = min(k1[2], k2[2]), min(k1[3], k2[3])
    if ix1 <= ix0 or iy1 <= iy0:
        raise DataError("Hai ảnh không chồng lên nhau (kiểm tra hệ toạ độ và vị trí khu bay).")
    res1 = a1.res
    c0 = max(0, math.ceil((ix0 - a1.x0) / res1 - 1e-6))
    r0 = max(0, math.ceil((a1.y0 - iy1) / res1 - 1e-6))
    c1 = min(a1.W, math.floor((ix1 - a1.x0) / res1 + 1e-6))
    r1 = min(a1.H, math.floor((a1.y0 - iy0) / res1 + 1e-6))
    f = max(1, int(round(P["do_phan_giai_m"] / res1)))
    w, h = (c1 - c0) // f, (r1 - r0) // f
    if w * h > P["so_o_toi_da"]:
        f = int(math.ceil(f * math.sqrt(w * h / P["so_o_toi_da"])))
        w, h = (c1 - c0) // f, (r1 - r0) // f
    if w < 40 or h < 40:
        raise DataError("Phần chồng lấp của hai ảnh quá nhỏ để phân tích.")
    cell = f * res1
    transform = Affine(cell, 0.0, a1.x0 + c0 * res1, 0.0, -cell, a1.y0 - r0 * res1)
    return dict(c0=c0, r0=r0, f=f, w=w, h=h, transform=transform, cell=cell, crs=a1.crs)


def _doc_cua_so(ds, band, x0, y0, w, h, W, H, mask=False):
    out = np.zeros((h, w), np.float32)
    ix0, iy0 = max(x0, 0), max(y0, 0)
    ix1, iy1 = min(x0 + w, W), min(y0 + h, H)
    if ix1 > ix0 and iy1 > iy0:
        win = Window(ix0, iy0, ix1 - ix0, iy1 - iy0)
        data = ds.read_masks(band, window=win) if mask else ds.read(band, window=win)
        out[iy0 - y0 : iy1 - y0, ix0 - x0 : ix1 - x0] = data
    return out


def tong_hop_khoi(a, c0, r0, f, w, h):
    """Tổng hợp khối f x f pixel gốc -> trung bình R, G, B, Y, Y² và tỉ lệ pixel hợp lệ."""
    ds = a.ds
    tat_ca_hop_le = MaskFlags.all_valid in ds.mask_flag_enums[a.bands[0] - 1]
    out = {k: np.zeros((h, w), np.float32) for k in ("R", "G", "B", "Y", "Y2", "v")}
    rows = max(1, int(6e6 // max(1, w * f * f)))
    for i0 in range(0, h, rows):
        hh = min(rows, h - i0)
        y0 = r0 + i0 * f
        R, G, B = [_doc_cua_so(ds, b, c0, y0, w * f, hh * f, a.W, a.H) * a.scale for b in a.bands]
        m = _doc_cua_so(ds, a.bands[0], c0, y0, w * f, hh * f, a.W, a.H, mask=True) > 0
        if tat_ca_hop_le:
            m &= ~((R == 0) & (G == 0) & (B == 0))
        mf = m.astype(np.float32)
        Y = 0.299 * R + 0.587 * G + 0.114 * B
        shp = (hh, f, w, f)
        n = mf.reshape(shp).sum(axis=(1, 3))
        nn = np.maximum(n, 1.0)
        sl = slice(i0, i0 + hh)
        out["R"][sl] = (R * mf).reshape(shp).sum(axis=(1, 3)) / nn
        out["G"][sl] = (G * mf).reshape(shp).sum(axis=(1, 3)) / nn
        out["B"][sl] = (B * mf).reshape(shp).sum(axis=(1, 3)) / nn
        out["Y"][sl] = (Y * mf).reshape(shp).sum(axis=(1, 3)) / nn
        out["Y2"][sl] = (Y * Y * mf).reshape(shp).sum(axis=(1, 3)) / nn
        out["v"][sl] = n / float(f * f)
    return out


def dac_trung_anh_sau(a2, a1, luoi):
    """Đặc trưng ảnh sau trên lưới phân tích: đọc trực tiếp nếu cùng lưới, ngược lại tổng hợp rồi nắn (warp)."""
    t = luoi["transform"]
    if _cung_he(a1, a2) and abs(a2.res - a1.res) < 1e-6 * a1.res:
        cx = (t.c - a2.x0) / a2.res
        cy = (a2.y0 - t.f) / a2.res
        if abs(cx - round(cx)) < 1e-3 and abs(cy - round(cy)) < 1e-3:
            return tong_hop_khoi(a2, int(round(cx)), int(round(cy)), luoi["f"], luoi["w"], luoi["h"])
    # khác lưới / khác hệ toạ độ: tổng hợp trên lưới gốc của ảnh 2 rồi nắn về lưới phân tích
    x0, y1 = t.c, t.f
    x1, y0 = x0 + luoi["w"] * luoi["cell"], y1 - luoi["h"] * luoi["cell"]
    k = (x0, y0, x1, y1) if _cung_he(a1, a2) else _bien_doi_khung((x0, y0, x1, y1), a1.crs, a2.crs)
    f2 = max(1, int(round(luoi["cell"] / a2.res)))
    cell2 = f2 * a2.res
    m = 2 * cell2
    c0 = int(math.floor((k[0] - m - a2.x0) / a2.res))
    r0 = int(math.floor((a2.y0 - (k[3] + m)) / a2.res))
    c1 = int(math.ceil((k[2] + m - a2.x0) / a2.res))
    r1 = int(math.ceil((a2.y0 - (k[1] - m)) / a2.res))
    w2, h2 = max(1, (c1 - c0) // f2), max(1, (r1 - r0) // f2)
    if w2 * h2 > 2.5 * luoi["w"] * luoi["h"] + 1e6:
        raise DataError("Ảnh sau có độ phân giải quá khác ảnh trước, không thể đặt lên cùng lưới.")
    f = tong_hop_khoi(a2, c0, r0, f2, w2, h2)
    keys = ["R", "G", "B", "Y", "Y2", "v"]
    src = np.stack([f[kk] for kk in keys])
    dst = np.zeros((len(keys), luoi["h"], luoi["w"]), np.float32)
    reproject(
        src,
        dst,
        src_transform=Affine(cell2, 0.0, a2.x0 + c0 * a2.res, 0.0, -cell2, a2.y0 - r0 * a2.res),
        src_crs=a2.crs,
        dst_transform=t,
        dst_crs=luoi["crs"],
        resampling=Resampling.bilinear,
        dst_nodata=0,
        init_dest_nodata=True,
    )
    return {kk: dst[i] for i, kk in enumerate(keys)}


# ----------------------------------------------------------------------------
# Tiền xử lý: đăng ký hình học + chuẩn hoá bức xạ
# ----------------------------------------------------------------------------
def _tuong_quan_pha(A, B):
    win = cv2.createHanningWindow((A.shape[1], A.shape[0]), cv2.CV_32F)
    (sx, sy), resp = cv2.phaseCorrelate(A.astype(np.float32), B.astype(np.float32), win)
    return float(sx), float(sy), float(resp)


def dang_ky_hinh_hoc(f1, f2, valid):
    """Ước lượng lệch tịnh tiến của ảnh sau so với ảnh trước (đơn vị ô)."""
    a = f1["Y"].astype(np.float32).copy()
    b = f2["Y"].astype(np.float32).copy()
    if valid.sum() < 1000:
        return dict(dx=0.0, dy=0.0, ap_dung=False)
    a[~valid] = float(a[valid].mean())
    b[~valid] = float(b[valid].mean())
    h, w = a.shape
    c = min(h, w, 2048)
    y0, x0 = (h - c) // 2, (w - c) // 2
    sx, sy, resp = _tuong_quan_pha(a[y0 : y0 + c, x0 : x0 + c], b[y0 : y0 + c, x0 : x0 + c])
    ap_dung = (resp >= 0.05) and (abs(sx) > 0.1 or abs(sy) > 0.1) and abs(sx) < c / 4 and abs(sy) < c / 4
    return dict(dx=sx, dy=sy, ap_dung=ap_dung)


def truong_lech_cuc_bo(f1, f2, valid, dx, dy, khoi=64, buoc=32):
    """Lệch còn lại theo từng vùng sau khi đã bù lệch chung: tương quan pha trên các khối, lọc trung vị
    để bỏ khối bị vùng thay đổi chi phối, nội suy thành trường trơn. Trả về (dx, dy) cỡ ảnh hoặc None."""
    h, w = valid.shape
    if min(h, w) < 2 * khoi or valid.sum() < 1000:
        return None
    a = f1["Y"].astype(np.float32).copy()
    b = cv2.warpAffine(
        f2["Y"].astype(np.float32),
        np.float32([[1, 0, -dx], [0, 1, -dy]]),
        (w, h),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_REFLECT,
    )
    a[~valid] = float(a[valid].mean())
    b[~valid] = float(b[valid].mean())
    y0s = sorted(set(list(range(0, h - khoi + 1, buoc)) + [h - khoi]))
    x0s = sorted(set(list(range(0, w - khoi + 1, buoc)) + [w - khoi]))
    win = cv2.createHanningWindow((khoi, khoi), cv2.CV_32F)
    sx = np.full((len(y0s), len(x0s)), np.nan, np.float32)
    sy = sx.copy()
    for i, y0 in enumerate(y0s):
        for j, x0 in enumerate(x0s):
            if valid[y0 : y0 + khoi, x0 : x0 + khoi].mean() < 0.9:
                continue
            # phaseCorrelate nhân cửa sổ vào chính mảng đầu vào: phải đưa bản sao, khối chồng nhau
            (u, v), resp = cv2.phaseCorrelate(
                a[y0 : y0 + khoi, x0 : x0 + khoi].copy(), b[y0 : y0 + khoi, x0 : x0 + khoi].copy(), win
            )
            if resp >= 0.05 and abs(u) < 3 and abs(v) < 3:
                sx[i, j], sy[i, j] = u, v
    if np.isfinite(sx).mean() < 0.3:
        return None
    for g in (sx, sy):
        pad = np.pad(g, 1, constant_values=np.nan)
        win3 = np.stack([pad[i : i + g.shape[0], j : j + g.shape[1]] for i in range(3) for j in range(3)])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)  # khối không có hàng xóm hợp lệ
            med = np.nanmedian(win3, axis=0)
        g[:] = np.where(np.isfinite(g) & (np.abs(g - med) > 0.5), np.nan, g)  # khối lệch hẳn xung quanh: bỏ
    out = []
    cy = np.array(y0s, np.float32) + khoi / 2.0
    cx = np.array(x0s, np.float32) + khoi / 2.0
    ys = np.clip(np.interp(np.arange(h), cy, np.arange(len(cy))), 0, len(cy) - 1).astype(np.float32)
    xs = np.clip(np.interp(np.arange(w), cx, np.arange(len(cx))), 0, len(cx) - 1).astype(np.float32)
    for g in (sx, sy):
        ok = np.isfinite(g).astype(np.float32)
        num = ndi.gaussian_filter(np.where(ok > 0, g, 0), 1.0, mode="nearest")
        den = ndi.gaussian_filter(ok, 1.0, mode="nearest")
        g = np.where(den > 1e-3, num / np.maximum(den, 1e-3), 0).astype(np.float32)
        out.append(
            cv2.remap(
                g, np.tile(xs, (h, 1)), np.tile(ys[:, None], (1, w)), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
            )
        )
    return out[0], out[1]


def dich_chuyen(f, dx, dy):
    """Dịch ảnh sau: ảnh mới tại (x, y) lấy giá trị tại (x + dx, y + dy). dx, dy là số hoặc mảng cỡ ảnh."""
    out = {}
    if np.isscalar(dx):
        M = np.float32([[1, 0, -dx], [0, 1, -dy]])
        for k, x in f.items():
            out[k] = cv2.warpAffine(
                x.astype(np.float32),
                M,
                (x.shape[1], x.shape[0]),
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_CONSTANT,
                borderValue=0,
            )
        return out
    h, w = dx.shape
    mx = (np.arange(w, dtype=np.float32)[None, :] + dx).astype(np.float32)
    my = (np.arange(h, dtype=np.float32)[:, None] + dy).astype(np.float32)
    for k, x in f.items():
        out[k] = cv2.remap(
            x.astype(np.float32), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0
        )
    return out


def chuan_hoa_buc_xa(f1, f2, valid, loai_tru=None, n=400000, seed=0):
    """Hồi quy tuyến tính bền (lặp, bỏ phần dư lớn) ảnh sau -> ảnh trước, từng kênh."""
    m = valid if loai_tru is None else (valid & ~loai_tru)
    idx = np.flatnonzero(m.ravel())
    if idx.size < 1000:
        return dict(f2)
    rng = np.random.default_rng(seed)
    if idx.size > n:
        idx = rng.choice(idx, n, replace=False)
    out = dict(f2)
    he_so = {}
    for k in ("R", "G", "B", "Y"):
        x = f2[k].ravel()[idx].astype(np.float64)
        y = f1[k].ravel()[idx].astype(np.float64)
        w = np.ones(x.size, bool)
        a, b = 1.0, 0.0
        for _ in range(6):
            if w.sum() < 100:
                break
            a, b = np.polyfit(x[w], y[w], 1)
            r = y - (a * x + b)
            s = 1.4826 * np.median(np.abs(r[w]))
            w = np.abs(r) < 2.5 * max(s, 0.5)
        he_so[k] = (float(a), float(b))
        out[k] = (a * f2[k] + b).astype(np.float32)
    a, b = he_so["Y"]
    out["Y2"] = (a * a * f2["Y2"] + 2 * a * b * f2["Y"] + b * b).astype(np.float32)
    return out


def chuan_hoa_cuc_bo(f1, f2, valid, sigma_o, loai_tru=None):
    """Sửa độ sáng đổi chậm theo vùng (bóng mây, loang sáng) mà hồi quy chung không bắt được.
    Lấy tỉ số sáng ảnh sau / ảnh trước, chỉ trên các ô có tỉ số R, G, B cùng nhau (chỉ sáng tối đổi, màu giữ),
    làm trơn Gauss rồi chia ra. Vùng đổi thật (đổi màu) tự bị loại nên không bị hấp thụ vào hệ số sửa."""
    eps = 2.0
    lr, lg, lb, ly = [np.log((f2[k] + eps) / (f1[k] + eps)) for k in ("R", "G", "B", "Y")]
    w = np.exp(-((np.maximum(np.abs(lr - lg), np.abs(lb - lg)) / 0.06) ** 2)).astype(np.float32) * valid
    if loai_tru is not None:
        w = w * ~loai_tru
    num = cv2.GaussianBlur(ly * w, (0, 0), sigma_o)
    den = cv2.GaussianBlur(w, (0, 0), sigma_o)
    g = np.where(den > 0.02, num / np.maximum(den, 1e-6), 0.0).clip(-0.7, 0.7).astype(np.float32)
    k = np.exp(-g)
    out = dict(f2)
    for key in ("R", "G", "B", "Y"):
        out[key] = (f2[key] * k).astype(np.float32)
    out["Y2"] = (f2["Y2"] * k * k).astype(np.float32)
    return out


def dan_xuat(f):
    """Chỉ số dẫn xuất: L*, a*, b*, độ xanh ExG chuẩn hoá (g), độ nhám 0,8 m (sd)."""
    R, G, B = f["R"], f["G"], f["B"]
    rgb = np.clip(np.dstack([R, G, B]) / 255.0, 0, 1).astype(np.float32)
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2Lab)
    s = R + G + B + 1e-3
    mY = cv2.blur(f["Y"], (3, 3))
    mY2 = cv2.blur(f["Y2"], (3, 3))
    return dict(
        L=lab[..., 0],
        a=lab[..., 1],
        b=lab[..., 2],
        g=(2 * G - R - B) / s * 100.0,
        sd=np.sqrt(np.maximum(mY2 - mY * mY, 0)).astype(np.float32),
    )


# ----------------------------------------------------------------------------
# Tiện ích
# ----------------------------------------------------------------------------
def otsu(x, bins=256):
    x = x[np.isfinite(x)]
    if x.size < 10:
        return float(np.median(x)) if x.size else 0.0
    lo, hi = np.percentile(x, [0.5, 99.5])
    if hi <= lo:
        return float(lo)
    h, e = np.histogram(np.clip(x, lo, hi), bins=bins, range=(lo, hi))
    c = (e[:-1] + e[1:]) / 2
    w = np.cumsum(h).astype(np.float64)
    w2 = w[-1] - w
    m = np.cumsum(h * c)
    mt = m[-1]
    with np.errstate(divide="ignore", invalid="ignore"):
        bc = (mt * w / w[-1] - m) ** 2 / (w * w2)
    bc[~np.isfinite(bc)] = 0
    return float(c[np.argmax(bc)])


def _dia(r):
    r = int(round(r))
    y, x = np.ogrid[-r : r + 1, -r : r + 1]
    return (x * x + y * y <= r * r).astype(np.uint8)


def _tb_trong(x, m, sig):
    """Trung bình x trong mặt nạ m với nhân Gauss sigma (tích chập chuẩn hoá)."""
    mm = m.astype(np.float32)
    num = cv2.GaussianBlur(x * mm, (0, 0), sig)
    den = cv2.GaussianBlur(mm, (0, 0), sig)
    return num / np.maximum(den, 1e-6)


def _sd_ben(x, valid):
    xs = x[valid][::7]
    if xs.size < 10:
        return 0.0
    return 1.4826 * float(np.median(np.abs(xs - np.median(xs))))


def loc_da_so_mem(cls, c, sig):
    best = np.zeros(cls.shape, np.float32)
    out = np.zeros(cls.shape, np.uint8)
    for t in (1, 2, 3, 4):
        s = cv2.GaussianBlur((cls == t).astype(np.float32), (0, 0), sig)
        upd = s > best
        out[upd] = t
        best[upd] = s[upd]
    out[~c] = 0
    out[c & (best <= 0)] = 0
    return out


def loc_dien_tich(cls, nguong_o):
    """Bỏ vùng thay đổi < ngưỡng; mảnh một loại < ngưỡng nằm trong vùng lớn thì gộp vào loại lân cận.
    Dùng liên thông 4 để khớp với đa giác xuất ra (mỗi đa giác >= ngưỡng)."""

    def bo_vung_nho(c):
        chg = c > 0
        lab, n = ndi.label(chg, ST4)
        if n:
            s = ndi.sum(chg, lab, np.arange(1, n + 1))
            keep = np.zeros(n + 1, bool)
            keep[1:] = s >= nguong_o
            c = np.where(keep[lab], c, 0).astype(np.uint8)
        return c

    cls = bo_vung_nho(cls)
    k3 = np.ones((3, 3), np.uint8)
    for _ in range(8):
        moved = 0
        for t in (1, 2, 3, 4):
            m = cls == t
            l2, n2 = ndi.label(m, ST4)
            if not n2:
                continue
            s2 = ndi.sum(m, l2, np.arange(1, n2 + 1))
            sl = ndi.find_objects(l2)
            for i in np.where(s2 < nguong_o)[0]:
                ys, xs = sl[i]
                y0, y1 = max(ys.start - 1, 0), min(ys.stop + 1, cls.shape[0])
                x0, x1 = max(xs.start - 1, 0), min(xs.stop + 1, cls.shape[1])
                sub = l2[y0:y1, x0:x1] == i + 1
                ring = cv2.dilate(sub.astype(np.uint8), k3).astype(bool) & ~sub
                nb = cls[y0:y1, x0:x1][ring]
                nb = nb[(nb > 0) & (nb != t) & (nb != NODATA)]
                cc = cls[y0:y1, x0:x1]
                cc[sub] = np.bincount(nb).argmax() if nb.size else 0
                moved += 1
        if not moved:
            break
    return bo_vung_nho(cls)


# ----------------------------------------------------------------------------
# Phát hiện + gán loại (thuật toán lai)
# ----------------------------------------------------------------------------
def phat_hien(d1, d2, valid, P, cell_m2):
    """Trả về (loại theo mã bản mẫu 0..4, mặt nạ vùng thay đổi)."""
    keys = ["g", "L", "a", "b", "sd"]
    Dr = {k: (d2[k] - d1[k]).astype(np.float32) for k in keys}
    for k in keys:
        Dr[k][~valid] = 0
    fs = P["lam_tron_o"]
    D = {k: cv2.GaussianBlur(v, (0, 0), fs) for k, v in Dr.items()} if fs > 0 else Dr
    tg = otsu(np.concatenate([d1["g"][valid][::5], d2["g"][valid][::5]]))
    tan1 = valid & (d1["g"] >= tg)
    sd_tan = float(np.median(d1["sd"][tan1])) if tan1.sum() > 100 else float(np.median(d1["sd"][valid]))
    san = {"g": P["san_xanh"], "a": P["san_a"], "b": P["san_b"], "L": P["san_L"], "sd": P["san_nham_ti_le"] * sd_tan}
    sig = {k: max(san[k], _sd_ben(D[k], valid)) for k in keys}
    sigr = {k: max(san[k], _sd_ben(Dr[k], valid)) for k in keys}
    M = np.sqrt(sum((D[k] / sig[k]) ** 2 for k in keys) / 5.0)
    M[~valid] = 0
    Mr = np.sqrt(sum((Dr[k] / sigr[k]) ** 2 for k in keys) / 5.0)
    Mr[~valid] = 0
    del Dr  # giải phóng sớm: ảnh 10000 x 10000 đã gần 1 GB
    c = apply_hysteresis_threshold(M, P["k_thap"], P["k_cao"]) & valid
    del M
    if P["ban_kinh_dong_o"] > 0:
        c = cv2.morphologyEx(c.astype(np.uint8), cv2.MORPH_CLOSE, _dia(P["ban_kinh_dong_o"])).astype(bool) & valid
    if P["nguong_cat_vien"] > 0:
        inner = cv2.erode(c.astype(np.uint8), _dia(P["ban_kinh_vien_o"])).astype(bool)
        c = inner | (c & (Mr >= P["nguong_cat_vien"]))
    del Mr
    ts = otsu(np.concatenate([d1["sd"][valid][::5], d2["sd"][valid][::5]]))
    lab, n = ndi.label(c, ST8)
    if n:
        idx = np.arange(1, n + 1)
        veg = ((d1["g"] >= tg) | (d2["g"] >= tg) | (d1["sd"] >= ts) | (d2["sd"] >= ts)).astype(np.float32)
        vf = ndi.mean(veg, lab, idx)
        mg = ndi.mean(np.abs(D["g"]), lab, idx)
        ok = np.zeros(n + 1, bool)
        ok[1:] = (vf >= P["ti_le_thuc_vat"]) & (mg >= P["xanh_toi_thieu"])
        c &= ok[lab]
    holes = ndi.binary_fill_holes(c) & ~c
    lh, nh = ndi.label(holes, ST8)
    if nh:
        sh = ndi.sum(holes, lh, np.arange(1, nh + 1))
        sm = np.zeros(nh + 1, bool)
        sm[1:] = sh * cell_m2 < P["lo_toi_da_m2"]
        c |= sm[lh] & valid
    s = P["ban_kinh_dac_trung_o"]
    Sg = _tb_trong(D["g"], c, s)
    Ss = _tb_trong(D["sd"], c, s)
    Sz = _tb_trong(D["L"] + D["b"], c, s)
    g1s = _tb_trong(d1["g"], c, s)
    g2s = _tb_trong(d2["g"], c, s)
    tau_s = P["nguong_nham_ti_le"] * sd_tan
    giam = c & (Sg < 0)
    tang = c & ~giam
    # Mất / đổi trên tán cũ cần có tán ở ảnh trước; tăng cây cần có tán ở ảnh sau. Đổi tông nền trống
    # (bùn ướt, nước triều) không có tán ở bên nào nên không thành loại nào.
    co_tan_truoc = g1s >= tg - P["bien_xanh"]
    co_tan_sau = g2s >= tg - P["bien_xanh"]
    mat = giam & co_tan_truoc & (g2s < tg + P["bien_xanh"]) & ((Ss < -tau_s) | (Sz < P["nguong_z"]))
    rat_tot = tang & co_tan_sau & (g1s < tg + P["bien_xanh"]) & ((Ss > tau_s) | (Sz > -P["nguong_z"]))
    cls = np.zeros(c.shape, np.uint8)
    doi_xanh = np.abs(Sg) >= P["doi_xanh_lop3"]  # lớp 3 là đổi độ xanh; chỉ tối đi (bóng) thì không tính
    cls[tang & co_tan_truoc & doi_xanh] = 2
    cls[rat_tot] = 1
    cls[giam & co_tan_truoc & doi_xanh] = 3
    cls[mat] = 4
    if P["uu_the_vung"] < 1.0:
        lab, n = ndi.label(c, ST8)
        if n:
            cnt = np.bincount(lab.ravel() * 5 + cls.ravel(), minlength=(n + 1) * 5).reshape(n + 1, 5)[:, 1:]
            tot = cnt.sum(1)
            best = cnt.argmax(1) + 1
            share = np.where(tot > 0, cnt.max(1) / np.maximum(tot, 1), 0)
            lut = np.where(share >= P["uu_the_vung"], best, 0).astype(np.uint8)
            lut[0] = 0
            r = lut[lab]
            upd = (r > 0) & c
            cls[upd] = r[upd]
    cls = loc_da_so_mem(cls, cls > 0, P["ban_kinh_dong_nhat_o"])
    cls = loc_dien_tich(cls, P["dien_tich_toi_thieu_m2"] / cell_m2)
    return cls, c


def lop_3_bat():
    return os.environ.get("CDS_CLASS3_ENABLED", "1").strip().lower() not in ("0", "false")


def tinh_bien_dong(anh_truoc, anh_sau, min_area_m2=50.0, progress=None):
    """Tính biến động. Trả về dict: lop (uint8 0..3, 255 = ngoài vùng), luoi, rgb1, rgb2."""

    def bao(x):
        if progress:
            progress(int(x))

    P = dict(THAM_SO_MAC_DINH, dien_tich_toi_thieu_m2=float(min_area_m2))
    bao(0)
    a1, a2 = Anh(anh_truoc), Anh(anh_sau)
    try:
        luoi = tao_luoi(a1, a2, P)
        cell_m2 = luoi["cell"] ** 2
        log.info("Lưới phân tích %d x %d ô, ô %.3f m (gộp %d px)", luoi["w"], luoi["h"], luoi["cell"], luoi["f"])
        bao(5)
        f1 = tong_hop_khoi(a1, luoi["c0"], luoi["r0"], luoi["f"], luoi["w"], luoi["h"])
        bao(25)
        f2_goc = dac_trung_anh_sau(a2, a1, luoi)
    finally:
        a1.dong()
        a2.dong()
    bao(45)
    valid = (f1["v"] > 0.99) & (f2_goc["v"] > 0.99)
    if valid.sum() < 1000:
        raise DataError("Phần chồng lấp có dữ liệu ở cả hai ảnh quá nhỏ.")
    if P["dang_ky"]:
        dk = dang_ky_hinh_hoc(f1, f2_goc, valid)
        gx, gy = (dk["dx"], dk["dy"]) if dk["ap_dung"] else (0.0, 0.0)
        cb = truong_lech_cuc_bo(f1, f2_goc, valid, gx, gy)
        if cb is not None:
            f2_goc = dich_chuyen(f2_goc, cb[0] + gx, cb[1] + gy)
        elif dk["ap_dung"]:
            f2_goc = dich_chuyen(f2_goc, gx, gy)
        if cb is not None or dk["ap_dung"]:
            valid = (f1["v"] > 0.99) & (f2_goc["v"] > 0.99)
    bao(55)
    d1 = dan_xuat(f1)
    f2 = chuan_hoa_buc_xa(f1, f2_goc, valid) if P["chuan_hoa"] else f2_goc
    if P["chuan_hoa"]:
        f2 = chuan_hoa_cuc_bo(f1, f2, valid, P["sigma_sang_m"] / luoi["cell"])
    d2 = dan_xuat(f2)
    cls, c = phat_hien(d1, d2, valid, P, cell_m2)
    bao(70)
    if P["chuan_hoa"]:
        # vòng 2: chuẩn hoá lại, loại trừ vùng vừa phát hiện thay đổi
        loai_tru = cv2.dilate(c.astype(np.uint8), _dia(3)).astype(bool)
        f2 = chuan_hoa_buc_xa(f1, f2_goc, valid, loai_tru=loai_tru)
        f2 = chuan_hoa_cuc_bo(f1, f2, valid, P["sigma_sang_m"] / luoi["cell"], loai_tru=loai_tru)
        d2 = dan_xuat(f2)
        cls, c = phat_hien(d1, d2, valid, P, cell_m2)
    bao(85)
    lop = GOP_LOP[cls]
    if not lop_3_bat():
        lop[lop == 3] = 0
    lop[~valid] = NODATA
    return dict(
        lop=lop,
        luoi=luoi,
        rgb1=np.dstack([f1["R"], f1["G"], f1["B"]]),
        rgb2=np.dstack([f2_goc["R"], f2_goc["G"], f2_goc["B"]]),  # màu gốc ảnh sau (chưa chuẩn hoá) để xem
        anh_truoc=anh_truoc,
        anh_sau=anh_sau,
    )
