import importlib.util
from pathlib import Path

import cv2
import numpy as np

spec = importlib.util.spec_from_file_location(
    "huan_luyen", Path(__file__).resolve().parent.parent / "tools" / "kaggle" / "huan_luyen.py"
)
hl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hl)


def _dataset(root, n_images):
    (root / "images").mkdir(parents=True)
    (root / "labels").mkdir()
    for i in range(n_images):
        cv2.imwrite(str(root / "images" / f"a{i}.png"), np.full((1500, 2000, 3), 120, np.uint8))
        # một cây 100 x 100 ở (1900, 700) và một cây 60 x 60 ở (300, 300), toạ độ điểm ảnh
        (root / "labels" / f"a{i}.txt").write_text(
            f"0 {1900 / 2000} {700 / 1500} {100 / 2000} {100 / 1500}\n0 {300 / 2000} {300 / 1500} {60 / 2000} {60 / 1500}\n"
        )


def test_tile_boxes_clip_and_normalise():
    boxes = np.array([[100, 100, 200, 200], [1000, 100, 1100, 200]], np.float32)
    lines = hl.tile_boxes(boxes, 0, 0, 1024)
    assert lines == ["0 0.146484 0.146484 0.097656 0.097656"]  # khung 2 chỉ còn 24 px trong ô, nên bỏ
    assert hl.tile_boxes(boxes, 1024, 0, 1024) == ["0 0.037109 0.146484 0.074219 0.097656"]  # còn 76 px, giữ


def test_tile_dataset_split_by_image(tmp_path):
    _dataset(tmp_path / "src", 6)
    train, val = hl.tile_dataset(tmp_path / "src", tmp_path / "out", seed=1)
    assert train > 0 and val > 0
    names = lambda sp: {p.name.rsplit("_", 2)[0] for p in (tmp_path / "out" / "images" / sp).iterdir()}
    assert not names("train") & names("val")  # một ảnh chỉ ở một tập
    assert (tmp_path / "out" / "data.yaml").is_file()


def test_tile_dataset_few_images(tmp_path):
    _dataset(tmp_path / "src", 3)
    train, val = hl.tile_dataset(tmp_path / "src", tmp_path / "out", seed=1)
    assert train > 0 and val > 0
