"""Nhận diện thực vật và tán cây trên một ảnh flycam, không cần tọa độ.

Phủ xanh và mật độ: chỉ số xanh ExG và ngưỡng Otsu. Tán cây: nếu cấu hình model ONNX
(CDS_FLYCAM_MODEL, xem phat_hien.py) thì phát hiện trên cả ảnh, nếu không thì đỉnh xanh
cục bộ và watershed, chỉ đếm ở vùng gần ống kính (phần dưới ảnh). Kết quả không đổi
ra diện tích và không phải số cây của cả ảnh.
"""

import csv
import json
import re
import unicodedata
import zipfile
from pathlib import Path

import cv2
import numpy as np
import shapefile
from skimage.feature import peak_local_max
from skimage.filters import threshold_otsu
from skimage.measure import regionprops
from skimage.segmentation import watershed

from .phat_hien import from_env

MAX_SIDE = 3000  # cạnh dài tối đa khi xử lý, ảnh lớn hơn bị thu nhỏ
MAX_PIXELS = 100_000_000  # ảnh lớn hơn bị từ chối
EXG_MIN = 0.03  # ngưỡng xanh thấp nhất, tránh gọi ảnh không có cây là có cây
NEAR_FROM = 0.6  # vùng gần ống kính bắt đầu ở 60 % chiều cao ảnh
GRID = 32  # số cột của bản đồ mật độ
NOTE = "Ước lượng cho vùng gần ống kính, không đổi ra diện tích. Không phải số cây của cả ảnh."
MODEL_NOTE = "Số tán do model phát hiện trên cả ảnh, không đổi ra diện tích. Tán xa, nhỏ và dính nhau dễ bị bỏ sót."


class DataError(Exception):
    pass


def _read(path):
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        raise DataError("Không đọc được ảnh. Hãy dùng JPEG, PNG hoặc TIFF.")
    h, w = img.shape[:2]
    if h * w > MAX_PIXELS:
        raise DataError("Ảnh quá lớn.")
    k = min(1.0, MAX_SIDE / max(h, w))
    if k < 1:
        img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    return img, h, w, k


def _green(bgr):
    rgb = bgr[..., ::-1].astype(np.float32)
    s = rgb.sum(2) + 1e-6
    exg = 2 * rgb[..., 1] / s - rgb[..., 0] / s - rgb[..., 2] / s
    valid = rgb.mean(2) > 40  # bỏ góc tối của ống kính mắt cá
    if valid.sum() < 100:
        raise DataError("Ảnh quá tối hoặc không có nội dung.")
    th = max(float(threshold_otsu(exg[valid])), EXG_MIN)
    return exg, valid, th


def _density(green, valid):
    h, w = green.shape
    cols = GRID
    rows = max(1, round(GRID * h / w))
    g = cv2.resize(green.astype(np.float32), (cols, rows), interpolation=cv2.INTER_AREA)
    v = cv2.resize(valid.astype(np.float32), (cols, rows), interpolation=cv2.INTER_AREA)
    return [[round(float(a / b), 3) if b >= 0.5 else None for a, b in zip(ga, vb)] for ga, vb in zip(g, v)]


def _crowns(exg, green, valid, th, min_pixels):
    h, w = exg.shape
    near = np.zeros_like(green)
    near[int(NEAR_FROM * h) :] = True
    near &= green & valid
    smooth = cv2.GaussianBlur(exg, (0, 0), 0.007 * w)
    pk = peak_local_max(
        np.where(near, smooth, 0), min_distance=max(2, round(0.011 * w)), threshold_abs=th, exclude_border=False
    )
    if len(pk) == 0:
        return []
    markers = np.zeros((h, w), np.int32)
    markers[pk[:, 0], pk[:, 1]] = np.arange(1, len(pk) + 1)
    lab = watershed(-smooth, markers, mask=near)
    boxes = []
    for r in regionprops(lab):
        if r.area >= min_pixels:  # khung vuông quanh tâm, cỡ bằng đường kính tương đương của tán
            cy, cx = r.centroid
            half = r.equivalent_diameter_area / 2
            boxes.append(
                (
                    max(0, round(cx - half)),
                    max(0, round(cy - half)),
                    min(w - 1, round(cx + half)),
                    min(h - 1, round(cy + half)),
                )
            )
    return boxes


def _picture(bgr, green, valid, boxes, density, out_png):  # boxes theo cỡ ảnh bgr
    h, w = bgr.shape[:2]
    left = bgr.copy()
    left[green] = (0.5 * left[green] + 0.5 * np.array([0, 255, 0])).astype(np.uint8)
    for x0, y0, x1, y1 in boxes:
        cv2.rectangle(left, (x0, y0), (x1, y1), (0, 0, 255), max(1, w // 1000))
    cv2.line(left, (0, int(NEAR_FROM * h)), (w - 1, int(NEAR_FROM * h)), (255, 255, 0), max(2, w // 700))

    d = np.array([[np.nan if c is None else c for c in row] for row in density], np.float32)
    heat = cv2.applyColorMap((np.nan_to_num(d) * 255).astype(np.uint8), cv2.COLORMAP_VIRIDIS)
    heat = cv2.resize(heat, (w, h), interpolation=cv2.INTER_NEAREST)
    gray = cv2.cvtColor(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    right = cv2.addWeighted(gray, 0.4, heat, 0.6, 0)
    right[~valid] = gray[~valid]

    both = np.hstack([left, right])
    if both.shape[1] > 2400:
        k = 2400 / both.shape[1]
        both = cv2.resize(both, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(out_png), both)


def analyze(image, out_png, out_json, name="", min_pixels=100, progress=None, detector=None):
    """Phân tích một ảnh. Ghi ảnh chồng lớp PNG và JSON khung bao. Trả về thống kê."""
    step = progress or (lambda p, s="": None)
    if isinstance(min_pixels, bool) or not isinstance(min_pixels, (int, float)) or min_pixels < 1:
        raise DataError("Ngưỡng điểm ảnh tối thiểu phải là số dương.")
    step(5, "Đọc ảnh")
    bgr, h0, w0, k = _read(image)
    step(20, "Tách thực vật")
    exg, valid, th = _green(bgr)
    green = (exg > th) & valid
    green = cv2.morphologyEx(green.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(green, connectivity=8)
    keep = np.zeros(n, bool)
    keep[1:] = stats[1:, cv2.CC_STAT_AREA] * k * k >= min_pixels
    green = keep[lab]
    cover = float(green.sum() / valid.sum())
    density = _density(green, valid)
    scores = None
    if detector is None:
        step(50, "Tìm tán cây gần ống kính")
        boxes = _crowns(exg, green, valid, th, min_pixels * k * k)
        boxes_out = [[int(round(v / k)) for v in b] for b in boxes]
    else:
        full = bgr if k == 1 else cv2.imread(str(image), cv2.IMREAD_COLOR)
        det = detector.detect(full, lambda f: step(30 + 55 * f, "Phát hiện tán cây"))
        boxes_out = [[int(round(v)) for v in d[:4]] for d in det]
        scores = [round(float(d[4]), 3) for d in det]
        boxes = [[v * k for v in b] for b in boxes_out]
        full = None
    step(85, "Vẽ kết quả")
    _picture(bgr, green, valid, [[int(v) for v in b] for b in boxes], density, out_png)
    near_y = int(NEAR_FROM * h0)
    near = [b for b in boxes_out if (b[1] + b[3]) / 2 >= near_y]
    result = {
        "name": name,
        "width": w0,
        "height": h0,
        "green_cover_pct": round(100 * cover, 1),
        "exg_threshold": round(th, 4),
        "density_grid": density,
        "near_zone": {"from_y": near_y, "crown_count": len(near), "note": NOTE if detector is None else MODEL_NOTE},
        "source": "model" if detector else "classical",
        "boxes": boxes_out,
        "box_format": "[x_min, y_min, x_max, y_max] theo điểm ảnh của ảnh gốc",
    }
    if scores is not None:
        result["scores"] = scores
        result["total_count"] = len(boxes_out)
    Path(out_json).write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    step(100, "Xong")
    return result


def _slug(name, used):
    text = unicodedata.normalize("NFKD", name).replace("đ", "d").replace("Đ", "D")
    text = re.sub(r"[^A-Za-z0-9_-]+", "_", text.encode("ascii", "ignore").decode()).strip("_") or "anh"
    slug, n = text, 1
    while slug in used:
        n += 1
        slug = f"{text}_{n}"
    used.add(slug)
    return slug


def _write_flycam_exports(items, out_dir: Path) -> None:
    csv_rows = []
    for item in items:
        if item.get("error"):
            continue
        boxes = item.get("boxes") or []
        name = item.get("name") or item.get("file_base") or "anh"
        for order, b in enumerate(boxes, start=1):
            w = int(b[2] - b[0])
            h = int(b[3] - b[1])
            csv_rows.append((name, order, int(b[0]), int(b[1]), int(b[2]), int(b[3]), w, h))

    csv_path = out_dir / "flycam_khung_bao.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["image", "order", "x_min", "y_min", "x_max", "y_max", "width", "height"])
        for r in csv_rows:
            writer.writerow(r)

    shp_base = str(out_dir / "flycam_khung_bao")
    with shapefile.Writer(shp_base, shapeType=shapefile.POLYGON, encoding="utf-8") as writer:
        writer.autoBalance = 1
        writer.field("IMAGE", "C", 80)
        writer.field("ORDER", "N", 8, 0)
        writer.field("X_MIN", "N", 10, 0)
        writer.field("Y_MIN", "N", 10, 0)
        writer.field("X_MAX", "N", 10, 0)
        writer.field("Y_MAX", "N", 10, 0)
        writer.field("WIDTH", "N", 10, 0)
        writer.field("HEIGHT", "N", 10, 0)
        for r in csv_rows:
            x0, y0, x1, y1 = r[2], r[3], r[4], r[5]
            poly = [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]
            writer.poly([poly])
            writer.record(r[0][:80], r[1], r[2], r[3], r[4], r[5], r[6], r[7])

    (out_dir / "flycam_khung_bao.prj").write_text(
        'LOCAL_CS["Non-Earth (Image Pixel Coordinates)", LOCAL_DATUM["Local Datum", 0], UNIT["Pixel", 1.0]]\n',
        encoding="ascii",
    )
    (out_dir / "flycam_khung_bao.cpg").write_text("UTF-8\n", encoding="ascii")
    readme_path = out_dir / "flycam_khung_bao_README.txt"
    readme_path.write_text(
        "Toạ độ khung bao tán cây là toạ độ pixel trên ảnh gốc flycam (gốc 0,0 tại góc trên bên trái ảnh), không phải toạ độ địa lý thực.\n",
        encoding="utf-8",
    )

    with zipfile.ZipFile(out_dir / "flycam_khung_bao.zip", "w", zipfile.ZIP_DEFLATED) as arc:
        for ext in ("shp", "shx", "dbf", "prj", "cpg"):
            p = out_dir / f"flycam_khung_bao.{ext}"
            if p.is_file():
                arc.write(p, p.name)
        if readme_path.is_file():
            arc.write(readme_path, readme_path.name)


def analyze_many(images, out_dir, min_pixels=100, progress=None):
    """Phân tích lần lượt các ảnh [(tên, đường dẫn)]. Mỗi ảnh ra <tên>.png và <tên>.json.

    Ảnh lỗi được ghi lại với "error", ảnh khác vẫn chạy tiếp. Ghi thong_ke.json.
    """
    step = progress or (lambda p, s="": None)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    detector = from_env()
    used, items = set(), []
    for i, (name, path) in enumerate(images):
        slug = _slug(name, used)
        label = f"Ảnh {i + 1}/{len(images)}: {name}"

        def sub(p, s="", i=i, label=label):
            step((i + p / 100) / len(images) * 100, f"{label} - {s}")

        item = {"name": name, "file_base": slug, "png": f"{slug}.png", "json": f"{slug}.json"}
        try:
            r = analyze(path, out / item["png"], out / item["json"], name, min_pixels, sub, detector)
            item.update(
                width=r["width"],
                height=r["height"],
                green_cover_pct=r["green_cover_pct"],
                crown_count=r.get("total_count", r["near_zone"]["crown_count"]),
                source=r["source"],
                boxes=r.get("boxes", []),
                error=None,
            )
        except DataError as e:
            item.update(error=str(e), boxes=[])
        items.append(item)
    _write_flycam_exports(items, out)
    result = {
        "images": [{k: v for k, v in x.items() if k != "boxes"} for x in items],
        "failed": sum(1 for x in items if x["error"]),
        "note": NOTE if detector is None else MODEL_NOTE,
    }
    (out / "thong_ke.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    if result["failed"] == len(items):
        raise DataError(items[0]["error"] if items else "Chưa có ảnh nào.")
    step(100, "Hoàn thành")
    return result
