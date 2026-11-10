"""Phát hiện từng tán cây bằng model ONNX kiểu YOLO (một lớp "cây"), chạy trên CPU.

Ảnh được cắt thành các ô chồng lấp để giữ nguyên độ phân giải. Khung của các ô được gộp
bằng NMS. Model huấn luyện bằng tools/kaggle/huan_luyen.py.
"""

import os

import cv2
import numpy as np

TILE = 1024  # cỡ ô khi model có đầu vào động
OVERLAP = 0.25  # tỉ lệ chồng lấp giữa hai ô
EDGE = 3  # khung chạm mép ô (trừ mép ảnh) bị bỏ, ô kề bên sẽ thấy trọn khung đó


def starts(n, size, step):
    """Vị trí bắt đầu các ô phủ kín đoạn dài n."""
    if n <= size:
        return [0]
    out = list(range(0, n - size, step))
    return out + [n - size]


def decode(out, conf):
    """Đầu ra YOLO (1, 4 + số lớp, N) hoặc (1, N, 4 + số lớp) thành khung xyxy và điểm."""
    a = out[0]
    if a.shape[0] < a.shape[1]:
        a = a.T
    scores = a[:, 4:].max(1)
    keep = scores >= conf
    a, scores = a[keep], scores[keep]
    xy, wh = a[:, :2], a[:, 2:4]
    return np.hstack([xy - wh / 2, xy + wh / 2]).astype(np.float32), scores.astype(np.float32)


def nms(boxes, scores, iou):
    if len(boxes) == 0:
        return np.zeros(0, int)
    xywh = [[float(b[0]), float(b[1]), float(b[2] - b[0]), float(b[3] - b[1])] for b in boxes]
    return np.array(cv2.dnn.NMSBoxes(xywh, [float(s) for s in scores], 0.0, iou)).reshape(-1)


class Detector:
    def __init__(self, path, threads=None, conf=0.25, iou=0.5, scales=(1.0,), flip=False):
        import onnxruntime as ort  # chỉ cần khi có model, cài bằng: uv sync --extra model

        opt = ort.SessionOptions()
        opt.intra_op_num_threads = threads or os.cpu_count() or 1
        self.sess = ort.InferenceSession(str(path), opt, providers=["CPUExecutionProvider"])
        inp = self.sess.get_inputs()[0]
        self.name = inp.name
        h, w = inp.shape[2:4]
        self.size = (h, w) if isinstance(h, int) and isinstance(w, int) else (TILE, TILE)
        self.conf, self.iou, self.scales, self.flip = conf, iou, tuple(scales), flip

    def _run(self, tile):
        h, w = self.size
        pad = np.full((h, w, 3), 114, np.uint8)
        pad[: tile.shape[0], : tile.shape[1]] = tile
        x = pad[..., ::-1].transpose(2, 0, 1)[None].astype(np.float32) / 255
        return decode(self.sess.run(None, {self.name: x})[0], self.conf)

    def detect(self, bgr, progress=None):
        """Trả về mảng (n, 5): x_min, y_min, x_max, y_max, điểm, theo điểm ảnh của ảnh vào."""
        th, tw = self.size
        jobs = []
        for s in self.scales:
            img = bgr if s == 1 else cv2.resize(bgr, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
            ys = starts(img.shape[0], th, int(th * (1 - OVERLAP)))
            xs = starts(img.shape[1], tw, int(tw * (1 - OVERLAP)))
            jobs += [(s, img, y, x) for y in ys for x in xs]
        boxes, scores = [], []
        for i, (s, img, y, x) in enumerate(jobs):
            tile = img[y : y + th, x : x + tw]
            variants = [False, True] if self.flip else [False]
            for flip in variants:
                b, sc = self._run(tile[:, ::-1] if flip else tile)
                if flip:
                    b = np.stack([tile.shape[1] - b[:, 2], b[:, 1], tile.shape[1] - b[:, 0], b[:, 3]], 1)
                ih, iw = tile.shape[:2]
                # bỏ khung chạm mép ô, trừ khi mép đó cũng là mép ảnh
                ok = (
                    ((b[:, 0] > EDGE) | (x == 0))
                    & ((b[:, 1] > EDGE) | (y == 0))
                    & ((b[:, 2] < iw - EDGE) | (x + iw >= img.shape[1]))
                    & ((b[:, 3] < ih - EDGE) | (y + ih >= img.shape[0]))
                )
                b, sc = b[ok], sc[ok]
                boxes.append((b + [x, y, x, y]) / s)
                scores.append(sc)
            if progress:
                progress((i + 1) / len(jobs))
        if not boxes:
            return np.zeros((0, 5), np.float32)
        b, sc = np.concatenate(boxes), np.concatenate(scores)
        keep = nms(b, sc, self.iou)
        h, w = bgr.shape[:2]
        b = np.clip(b[keep], 0, [w - 1, h - 1, w - 1, h - 1])
        return np.hstack([b, sc[keep, None]]).astype(np.float32)


def from_env():
    """Detector theo CDS_FLYCAM_MODEL, hoặc None khi chưa cấu hình model.

    CDS_FLYCAM_CONF (mặc định 0.25), CDS_FLYCAM_SCALES (mặc định "1", ví dụ "1,1.5"),
    CDS_FLYCAM_FLIP (đặt 1 để lật ảnh khi suy luận), CDS_FLYCAM_THREADS.
    """
    path = os.environ.get("CDS_FLYCAM_MODEL")
    if not path:
        return None
    e = os.environ.get
    return Detector(
        path,
        threads=int(e("CDS_FLYCAM_THREADS", 0)) or None,
        conf=float(e("CDS_FLYCAM_CONF", 0.25)),
        scales=[float(v) for v in e("CDS_FLYCAM_SCALES", "1").split(",")],
        flip=e("CDS_FLYCAM_FLIP") == "1",
    )
