"""Huấn luyện model phát hiện tán cây trên Kaggle (GPU), xuất ONNX cho VPS.

Dữ liệu vào: thư mục có images/ (JPEG, PNG, TIFF) và labels/ (YOLO, một lớp "tree", cùng tên tệp),
do tools/gan_nhan xuất. Tải lên Kaggle thành một dataset riêng tư. Xem docs/flycam-huan-luyen.md.

Chạy trong notebook Kaggle (bật Internet và GPU):
    !pip -q install ultralytics onnxslim
    !python huan_luyen.py --model yolo11m.pt --epochs 150
Kết quả: /kaggle/working/best.pt và best.onnx.
"""
import argparse
import random
import shutil
from pathlib import Path

import cv2
import numpy as np

TILE = 1024
OVERLAP = 0.25
KEEP_EMPTY = 0.3      # tỉ lệ ô không có cây được giữ lại làm mẫu nền (bùn, nước)
MIN_VISIBLE = 0.5     # khung bị cắt còn dưới mức này so với khung gốc thì bỏ
VAL_FRACTION = 0.15
EXTS = (".jpg", ".jpeg", ".png", ".tif", ".tiff")


def starts(n, size, step):
    if n <= size:
        return [0]
    return list(range(0, n - size, step)) + [n - size]


def read_labels(path, w, h):
    """Nhãn YOLO chuẩn hóa thành khung điểm ảnh [x0, y0, x1, y1]."""
    if not path.is_file():
        return np.zeros((0, 4), np.float32)
    rows = [list(map(float, ln.split()[1:5])) for ln in path.read_text().splitlines() if ln.strip()]
    a = np.array(rows, np.float32).reshape(-1, 4)
    return np.stack([(a[:, 0] - a[:, 2] / 2) * w, (a[:, 1] - a[:, 3] / 2) * h,
                     (a[:, 0] + a[:, 2] / 2) * w, (a[:, 1] + a[:, 3] / 2) * h], 1)


def tile_boxes(boxes, x, y, size):
    """Khung nằm trong ô (x, y, size), tính theo ô, theo dạng YOLO chuẩn hóa."""
    out = []
    for x0, y0, x1, y1 in boxes:
        cx0, cy0, cx1, cy1 = max(x0, x), max(y0, y), min(x1, x + size), min(y1, y + size)
        if cx1 - cx0 < 4 or cy1 - cy0 < 4:
            continue
        if (cx1 - cx0) * (cy1 - cy0) < MIN_VISIBLE * (x1 - x0) * (y1 - y0):
            continue
        out.append(f"0 {((cx0 + cx1) / 2 - x) / size:.6f} {((cy0 + cy1) / 2 - y) / size:.6f} "
                   f"{(cx1 - cx0) / size:.6f} {(cy1 - cy0) / size:.6f}")
    return out


def tile_dataset(src, dst, seed=0):
    """Cắt ảnh thành ô chồng lấp, chia train/val theo ảnh.

    Dưới 5 ảnh thì cứ 5 ô lấy 1 ô làm val. Các ô kề nhau chồng lấp nên điểm val bị lạc quan.
    Trả về (số ô train, số ô val)."""
    src, dst = Path(src), Path(dst)
    images = sorted(p for p in (src / "images").iterdir() if p.suffix.lower() in EXTS)
    if not images:
        raise SystemExit(f"Không có ảnh trong {src / 'images'}")
    rng = random.Random(seed)
    by_image = len(images) >= 5
    val_images = set(rng.sample(images, max(1, round(VAL_FRACTION * len(images))))) if by_image else set()
    for sp in ("train", "val"):
        (dst / "images" / sp).mkdir(parents=True, exist_ok=True)
        (dst / "labels" / sp).mkdir(parents=True, exist_ok=True)
    if not by_image:
        print("Cảnh báo: dưới 5 ảnh, điểm val sẽ lạc quan vì các ô chồng lấp nhau. Nên có từ 5 ảnh.")
    count = {"train": 0, "val": 0}
    k = 0
    step = int(TILE * (1 - OVERLAP))
    for img_path in images:
        img = cv2.imread(str(img_path), cv2.IMREAD_COLOR)
        h, w = img.shape[:2]
        boxes = read_labels(src / "labels" / (img_path.stem + ".txt"), w, h)
        for y in starts(h, TILE, step):
            for x in starts(w, TILE, step):
                k += 1
                if by_image:
                    sp = "val" if img_path in val_images else "train"
                else:
                    sp = "val" if k % 5 == 0 else "train"
                lines = tile_boxes(boxes, x, y, TILE)
                if not lines and rng.random() > KEEP_EMPTY:
                    continue
                tile = img[y:y + TILE, x:x + TILE]
                name = f"{img_path.stem}_{x}_{y}"
                cv2.imwrite(str(dst / "images" / sp / f"{name}.jpg"), tile, [cv2.IMWRITE_JPEG_QUALITY, 95])
                (dst / "labels" / sp / f"{name}.txt").write_text("\n".join(lines))
                count[sp] += 1
    (dst / "data.yaml").write_text(f"path: {dst.resolve()}\ntrain: images/train\nval: images/val\nnames:\n  0: tree\n")
    return count["train"], count["val"]


def find_source():
    for p in sorted(Path("/kaggle/input").glob("*")):
        if (p / "images").is_dir() and (p / "labels").is_dir():
            return p
    raise SystemExit("Không thấy dataset có images/ và labels/ trong /kaggle/input. Dùng --data.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", help="thư mục có images/ và labels/ (mặc định: dataset trong /kaggle/input)")
    ap.add_argument("--model", default="yolo11m.pt", help="yolo11n/s/m/l/x.pt, model càng lớn VPS càng chậm")
    ap.add_argument("--epochs", type=int, default=150)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--out", default="/kaggle/working")
    args = ap.parse_args()

    src = Path(args.data) if args.data else find_source()
    work = Path(args.out) / "tiles"
    shutil.rmtree(work, ignore_errors=True)
    n_train, n_val = tile_dataset(src, work)
    print(f"Ô train: {n_train}, ô val: {n_val}")

    from ultralytics import YOLO
    model = YOLO(args.model)
    model.train(data=str(work / "data.yaml"), imgsz=TILE, epochs=args.epochs, batch=args.batch,
                patience=40, project=str(Path(args.out) / "runs"), name="tree", exist_ok=True,
                scale=0.5, fliplr=0.5, flipud=0.0, degrees=0.0, mosaic=1.0, close_mosaic=10, plots=False)
    best = YOLO(str(Path(args.out) / "runs" / "tree" / "weights" / "best.pt"))
    print(best.val(data=str(work / "data.yaml"), imgsz=TILE))
    onnx = best.export(format="onnx", imgsz=TILE, opset=17, simplify=True)
    shutil.copy(onnx, Path(args.out) / "best.onnx")
    shutil.copy(Path(args.out) / "runs" / "tree" / "weights" / "best.pt", Path(args.out) / "best.pt")
    print("Xong: tải best.onnx từ phần Output của notebook.")


if __name__ == "__main__":
    main()
