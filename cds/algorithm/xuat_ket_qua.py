# -*- coding: utf-8 -*-
"""
Xuất kết quả: raster lớp, SHP (pyshp), CSV, JSON, bản đồ PNG, ảnh xem cho web, ZIP.
"""

import csv
import json
import os
import zipfile

import cv2
import numpy as np
import rasterio
import shapefile
from PIL import Image
from rasterio.features import shapes
from rasterio.enums import WktVersion
from rasterio.warp import transform, transform_bounds
from shapely.geometry import shape
from shapely.geometry.polygon import orient

from .thuat_toan import LOP, NODATA, PHIEN_BAN

TEP_ZIP = (
    "bien_dong.shp",
    "bien_dong.shx",
    "bien_dong.dbf",
    "bien_dong.prj",
    "bien_dong.cpg",
    "lop_bien_dong.tif",
    "dien_tich.csv",
    "danh_sach_vung.csv",
    "bao_cao.json",
    "ban_do_bien_dong.png",
)


def _hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def ghi_lop_tif(path, lop, luoi):
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        width=lop.shape[1],
        height=lop.shape[0],
        count=1,
        dtype="uint8",
        crs=luoi["crs"],
        transform=luoi["transform"],
        nodata=NODATA,
        compress="lzw",
        tiled=True,
        blockxsize=256,
        blockysize=256,
    ) as ds:
        ds.write(lop, 1)
        ds.write_colormap(1, {k: _hex_rgb(v["mau"]) + (255,) for k, v in LOP.items()} | {NODATA: (0, 0, 0, 0)})


def ghi_shp(path, lop, luoi):
    """Đa giác hoá từng mảnh liên thông 4 của lớp 1..3 -> một tệp SHP. Trả về danh sách vùng."""
    base = os.path.splitext(path)[0]
    vung = []
    for geom, val in shapes(lop, mask=(lop >= 1) & (lop <= 3), transform=luoi["transform"], connectivity=4):
        poly = orient(shape(geom), sign=-1.0)  # vòng ngoài theo chiều kim đồng hồ (chuẩn SHP)
        vung.append((int(val), poly))
    # theo mã lớp, diện tích giảm dần
    vung.sort(key=lambda r: (r[0], -r[1].area))
    xs = [p.centroid.x for _, p in vung]
    ys = [p.centroid.y for _, p in vung]
    lon, lat = transform(luoi["crs"], "EPSG:4326", xs, ys) if vung else ([], [])
    with shapefile.Writer(base, shapeType=shapefile.POLYGON, encoding="utf-8") as w:
        w.field("CLASS", "N", 1, 0)
        w.field("CLASS_NAME", "C", 60)
        w.field("AREA_M2", "N", 14, 2)
        for t, p in vung:
            rings = [list(p.exterior.coords)] + [list(r.coords) for r in p.interiors]
            w.poly(rings)
            w.record(t, LOP[t]["ten"], round(p.area, 2))
    with open(base + ".prj", "w") as f:
        f.write(luoi["crs"].to_wkt(version=WktVersion.WKT1_ESRI))
    with open(base + ".cpg", "w") as f:
        f.write("UTF-8")
    return [dict(id=i, cls=t, area=p.area, lon=lon[i - 1], lat=lat[i - 1]) for i, (t, p) in enumerate(vung, start=1)]


def _thu_nho(rgb, lop, max_px):
    h, w = lop.shape
    s = min(1.0, max_px / float(max(h, w)))
    W, H = max(1, int(round(w * s))), max(1, int(round(h * s)))
    q = cv2.resize(np.clip(rgb, 0, 255).astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)
    l = cv2.resize(lop, (W, H), interpolation=cv2.INTER_NEAREST)
    return np.clip(q, 0, 255).astype(np.uint8), l


def _lop_phu_rgba(l, alpha_fill=204, vien_px=1):
    h, w = l.shape
    out = np.zeros((h, w, 4), np.uint8)
    k = np.ones((2 * vien_px + 1, 2 * vien_px + 1), np.uint8)
    for t in (1, 2, 3):
        m = l == t
        if not m.any():
            continue
        r, g, b = _hex_rgb(LOP[t]["mau"])
        out[m] = (r, g, b, alpha_fill)
        edge = m & ~cv2.erode(m.astype(np.uint8), k).astype(bool)
        out[edge] = (max(r - 50, 0), max(g - 50, 0), max(b - 50, 0), 255)
    return out


def ghi_anh_xem(thu_muc, rgb1, rgb2, lop, max_px=2000):
    q1, l = _thu_nho(rgb1, lop, max_px)
    q2, _ = _thu_nho(rgb2, lop, max_px)
    nod = l == NODATA
    for q in (q1, q2):
        q[nod] = (255, 255, 255)
    Image.fromarray(q1).save(os.path.join(thu_muc, "xem_anh_truoc.jpg"), quality=88)
    Image.fromarray(q2).save(os.path.join(thu_muc, "xem_anh_sau.jpg"), quality=88)
    Image.fromarray(_lop_phu_rgba(l)).save(os.path.join(thu_muc, "xem_lop_phu.png"))
    return q2, l


def _fmt(x, nd=1):
    s = f"{x:,.{nd}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def ve_ban_do(path_png, q2, l, luoi, areas, tong, meta):
    from matplotlib.figure import Figure
    from matplotlib.patches import Rectangle

    ink, ink2, muted = "#0b0b0b", "#52514e", "#898781"
    fig = Figure(figsize=(11.69, 8.27), dpi=150, facecolor="#fcfcfb")
    ax = fig.add_axes([0.04, 0.07, 0.60, 0.86])
    t = luoi["transform"]
    x0, y1 = t.c, t.f
    x1, y0 = x0 + luoi["w"] * luoi["cell"], y1 - luoi["h"] * luoi["cell"]
    base = (q2.astype(np.float32) * 0.80 + 255 * 0.20) / 255.0  # làm nhạt nền để lớp màu nổi
    ov = _lop_phu_rgba(l).astype(np.float32) / 255.0
    a = ov[..., 3:4]
    ax.imshow(base * (1 - a) + ov[..., :3] * a, extent=(x0, x1, y0, y1), interpolation="nearest")
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.tick_params(labelsize=6.5, colors=muted)
    for s in ax.spines.values():
        s.set_color("#c3c2b7")
        s.set_linewidth(0.6)
    ax.ticklabel_format(useOffset=False, style="plain")
    # thước tỉ lệ
    span = x1 - x0
    L = min([10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 5000], key=lambda v: abs(v - span / 5))
    bx, by = x0 + span * 0.04, y0 + (y1 - y0) * 0.04
    ax.add_patch(Rectangle((bx, by), L, (y1 - y0) * 0.008, color=ink, zorder=5))
    ax.add_patch(Rectangle((bx + L / 2, by), L / 2, (y1 - y0) * 0.008, color="white", ec=ink, lw=0.6, zorder=6))
    ax.text(bx + L / 2, by + (y1 - y0) * 0.018, f"{L} m", ha="center", va="bottom", fontsize=7, color=ink, zorder=6)
    # mũi tên bắc
    nx, ny = x1 - span * 0.05, y1 - (y1 - y0) * 0.09
    ax.annotate(
        "", xy=(nx, ny + (y1 - y0) * 0.05), xytext=(nx, ny), arrowprops=dict(arrowstyle="-|>", color=ink, lw=1.2)
    )
    ax.text(nx, ny + (y1 - y0) * 0.055, "B", ha="center", va="bottom", fontsize=8, color=ink, weight="bold")

    fig.text(0.67, 0.93, "BẢN ĐỒ BIẾN ĐỘNG TÁN CÂY", fontsize=14, weight="bold", color=ink)
    fig.text(0.67, 0.885, f"Ảnh trước: {meta['ten_anh_truoc']}", fontsize=7.5, color=ink2)
    fig.text(0.67, 0.863, f"Ảnh sau:   {meta['ten_anh_sau']}", fontsize=7.5, color=ink2)
    yy = 0.81
    fig.text(0.67, yy, "Chú giải", fontsize=10, weight="bold", color=ink)
    fig.text(0.885, yy, "Diện tích (m²)", fontsize=7.5, color=muted, ha="right")
    fig.text(0.96, yy, "% vùng", fontsize=7.5, color=muted, ha="right")
    yy -= 0.045
    for r in (areas[1], areas[2], areas[3], areas[0]):
        cr, cg, cb = _hex_rgb(LOP[r["class"]]["mau"])
        fig.patches.append(
            Rectangle(
                (0.67, yy - 0.006),
                0.022,
                0.026,
                transform=fig.transFigure,
                facecolor=(cr / 255, cg / 255, cb / 255),
                edgecolor="#898781",
                lw=0.5,
            )
        )
        fig.text(0.70, yy, r["class_name"], fontsize=8.5, color=ink, va="bottom")
        fig.text(0.885, yy, _fmt(r["area_m2"], 1), fontsize=8.5, color=ink, ha="right", va="bottom")
        fig.text(
            0.96,
            yy,
            _fmt(100 * r["area_m2"] / tong if tong else 0, 2),
            fontsize=8.5,
            color=ink,
            ha="right",
            va="bottom",
        )
        yy -= 0.045
    yy -= 0.01
    fig.text(
        0.67, yy, f"Vùng phân tích: {_fmt(tong / 1e4, 2)} ha  ·  ô {_fmt(luoi['cell'], 3)} m", fontsize=7.5, color=ink2
    )
    yy -= 0.025
    fig.text(0.67, yy, f"Bỏ qua thay đổi nhỏ hơn {_fmt(meta['min_area_m2'], 0)} m²", fontsize=7.5, color=ink2)
    yy -= 0.045
    for s in (
        "Tăng cây: tăng xanh trên nền trống, bùn, lỗ tán.",
        "Mất cây: không còn tán xanh, mất kết cấu hoặc tối đi.",
        "Thay đổi trên tán cũ: còn cây ở cả hai thời điểm, xanh lên hoặc giảm xanh.",
    ):
        fig.text(0.67, yy, s, fontsize=6.8, color=ink2)
        yy -= 0.022
    yy -= 0.01
    fig.text(0.67, yy, f"Hệ toạ độ: {meta['he_toa_do']}", fontsize=6.8, color=muted)
    yy -= 0.02
    fig.text(0.67, yy, f"Thuật toán v{PHIEN_BAN}", fontsize=6.8, color=muted)
    fig.savefig(path_png, dpi=150, facecolor=fig.get_facecolor())


def xuat_tat_ca(kq, thu_muc, min_area_m2):
    """Ghi mọi đầu ra vào thu_muc. Trả về dict giống bao_cao.json."""
    os.makedirs(thu_muc, exist_ok=True)
    luoi, lop = kq["luoi"], kq["lop"]
    cell = luoi["cell"]
    p = lambda ten: os.path.join(thu_muc, ten)

    ghi_lop_tif(p("lop_bien_dong.tif"), lop, luoi)
    vung = ghi_shp(p("bien_dong.shp"), lop, luoi)

    dem = np.bincount(lop[lop != NODATA].ravel(), minlength=4)[:4]
    areas = [
        dict(
            zip(
                ("class", "class_name", "area_m2", "area_ha"),
                (t, LOP[t]["ten"], round(float(dem[t]) * cell * cell, 2), round(float(dem[t]) * cell * cell / 1e4, 4)),
            )
        )
        for t in range(4)
    ]
    tong = float(dem.sum()) * cell * cell

    with open(p("dien_tich.csv"), "w", newline="", encoding="utf-8-sig") as f:
        wr = csv.writer(f)
        wr.writerow(["class", "class_name", "area_m2", "area_ha"])
        for a in areas:
            wr.writerow([a["class"], a["class_name"], a["area_m2"], a["area_ha"]])
    with open(p("danh_sach_vung.csv"), "w", newline="", encoding="utf-8-sig") as f:
        wr = csv.writer(f)
        wr.writerow(["id", "class", "area_m2", "centroid_lon", "centroid_lat"])
        for v in vung:
            wr.writerow([v["id"], v["cls"], round(v["area"], 2), round(v["lon"], 7), round(v["lat"], 7)])

    t = luoi["transform"]
    bounds = transform_bounds(luoi["crs"], "EPSG:4326", t.c, t.f - luoi["h"] * cell, t.c + luoi["w"] * cell, t.f)
    bc = dict(
        algorithm_version=PHIEN_BAN,
        width=int(luoi["w"]),
        height=int(luoi["h"]),
        pixel_m=float(cell),
        bounds=[float(x) for x in bounds],
        areas=areas,
        total_area_m2=round(tong, 2),
        polygon_count=len(vung),
    )
    with open(p("bao_cao.json"), "w", encoding="utf-8") as f:
        json.dump(bc, f, ensure_ascii=False, indent=1)

    q2, l = ghi_anh_xem(thu_muc, kq["rgb1"], kq["rgb2"], lop)
    code = luoi["crs"].to_epsg()
    meta = dict(
        ten_anh_truoc=os.path.basename(kq["anh_truoc"]),
        ten_anh_sau=os.path.basename(kq["anh_sau"]),
        min_area_m2=min_area_m2,
        he_toa_do=f"EPSG:{code}" if code else luoi["crs"].to_string(),
    )
    ve_ban_do(p("ban_do_bien_dong.png"), q2, l, luoi, areas, tong, meta)

    with zipfile.ZipFile(p("ket_qua.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for ten in TEP_ZIP:
            z.write(p(ten), ten)
    return bc
