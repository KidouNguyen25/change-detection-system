import json

import cv2
import numpy as np
import pytest

from cds.flycam import DataError, analyze, analyze_many


def _scene(path, trees=True, w=800, h=600):
    """Nền đất nâu, nhiều tán xanh tròn ở nửa dưới ảnh."""
    rng = np.random.default_rng(3)
    img = np.empty((h, w, 3), np.float32)
    img[...] = (110, 130, 150)  # BGR, đất nâu
    n = 0
    if trees:
        for cy in range(390, 580, 36):  # tán cỡ 3 % bề ngang ảnh, như ảnh flycam thật
            for cx in range(40, 780, 36):
                cv2.circle(img, (cx, cy), 12, (70, 150, 70), -1)
                n += 1
    img += rng.normal(0, 4, img.shape)
    cv2.imwrite(str(path), np.clip(img, 0, 255).astype(np.uint8))
    return n


def test_analyze_tree_scene(tmp_path):
    n = _scene(tmp_path / "a.png")
    r = analyze(tmp_path / "a.png", tmp_path / "a_out.png", tmp_path / "a_out.json", name="a")
    assert 5 < r["green_cover_pct"] < 30
    assert r["near_zone"]["crown_count"] == len(r["boxes"])
    assert 0.6 * n <= len(r["boxes"]) <= 1.4 * n  # ảnh tổng hợp rõ ràng, đếm gần đúng
    assert all(0 <= x0 < x1 < 800 and 360 <= y0 < y1 < 600 for x0, y0, x1, y1 in r["boxes"])
    assert "không đổi ra diện tích" in r["near_zone"]["note"]
    saved = json.loads((tmp_path / "a_out.json").read_text(encoding="utf-8"))
    assert saved["boxes"] == r["boxes"]
    assert cv2.imread(str(tmp_path / "a_out.png")) is not None


def test_analyze_without_trees(tmp_path):
    _scene(tmp_path / "b.png", trees=False)
    r = analyze(tmp_path / "b.png", tmp_path / "o.png", tmp_path / "o.json")
    assert r["green_cover_pct"] < 1
    assert r["boxes"] == []


def test_analyze_bad_input(tmp_path):
    (tmp_path / "x.png").write_bytes(b"khong phai anh")
    with pytest.raises(DataError):
        analyze(tmp_path / "x.png", tmp_path / "o.png", tmp_path / "o.json")
    _scene(tmp_path / "a.png")
    with pytest.raises(DataError):
        analyze(tmp_path / "a.png", tmp_path / "o.png", tmp_path / "o.json", min_pixels=0)


def test_analyze_many_names_and_errors(tmp_path):
    _scene(tmp_path / "a.png")
    (tmp_path / "bad.png").write_bytes(b"hong")
    steps = []
    res = analyze_many(
        [("Rừng đước", tmp_path / "a.png"), ("Rừng đước", tmp_path / "a.png"), ("hỏng", tmp_path / "bad.png")],
        tmp_path / "out",
        100,
        lambda p, s="": steps.append(p),
    )
    names = [i["json"] for i in res["images"]]
    assert names == ["Rung_duoc.json", "Rung_duoc_2.json", "hong.json"]
    assert res["failed"] == 1 and res["images"][2]["error"]
    assert (tmp_path / "out" / "Rung_duoc.png").is_file()
    assert (tmp_path / "out" / "Rung_duoc_2.json").is_file()
    assert (tmp_path / "out" / "thong_ke.json").is_file()
    assert (tmp_path / "out" / "flycam_khung_bao.csv").is_file()
    assert (tmp_path / "out" / "flycam_khung_bao.shp").is_file()
    assert (tmp_path / "out" / "flycam_khung_bao.zip").is_file()
    assert json.loads((tmp_path / "out" / "thong_ke.json").read_text(encoding="utf-8"))["failed"] == 1
    assert steps == sorted(steps) and steps[-1] == 100


def test_analyze_many_all_failed(tmp_path):
    (tmp_path / "bad.png").write_bytes(b"hong")
    with pytest.raises(DataError):
        analyze_many([("x", tmp_path / "bad.png")], tmp_path / "out")


def test_tiles_cover_image():
    from cds.flycam.phat_hien import starts

    assert starts(500, 1024, 768) == [0]
    for n in (1024, 1500, 2000, 4000):
        s = starts(n, 1024, 768)
        assert s[0] == 0 and s[-1] + 1024 == max(n, 1024) and all(b - a <= 768 for a, b in zip(s, s[1:]))


def test_decode_and_nms():
    from cds.flycam.phat_hien import decode, nms

    # (1, 4 + 1 lớp, N): hai khung gần trùng, còn lại điểm thấp
    out = np.zeros((1, 5, 20), np.float32)
    out[0, :, 0], out[0, :, 1] = [50, 50, 20, 20, 0.9], [52, 50, 20, 20, 0.8]
    out[0, 4, 2:] = 0.1
    boxes, scores = decode(out, 0.25)
    assert boxes.shape == (2, 4) and list(boxes[0]) == [40, 40, 60, 60]
    assert list(nms(boxes, scores, 0.5)) == [0]


class FakeDetector:
    def detect(self, bgr, progress=None):
        progress and progress(1.0)
        return np.array([[10, 20, 50, 60, 0.9], [100, 450, 140, 490, 0.8]], np.float32)


def test_analyze_with_detector(tmp_path):
    _scene(tmp_path / "a.png")
    r = analyze(tmp_path / "a.png", tmp_path / "o.png", tmp_path / "o.json", detector=FakeDetector())
    assert r["source"] == "model" and r["total_count"] == 2 and r["boxes"][1] == [100, 450, 140, 490]
    assert r["near_zone"]["crown_count"] == 1 and r["scores"] == [0.9, 0.8]
