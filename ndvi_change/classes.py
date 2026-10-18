"""NDVI classes, delta labels and colours."""

from bisect import bisect_right

DEFAULT_THRESHOLDS = (0.2, 0.4, 0.6, 0.75)
CLASS_COUNT = 5
NODATA = -99

DELTA_LABELS = {
    4: "Tăng trưởng rất mạnh",
    3: "Tăng trưởng mạnh",
    2: "Tăng trưởng trung bình",
    1: "Tăng trưởng nhẹ",
    0: "Ổn định",
    -1: "Suy giảm nhẹ",
    -2: "Suy giảm trung bình",
    -3: "Suy giảm mạnh",
    -4: "Suy giảm rất mạnh",
}

DELTA_COLORS = {
    -4: (180, 0, 0),
    -3: (220, 60, 60),
    -2: (240, 140, 80),
    -1: (253, 210, 130),
    0: (210, 210, 210),
    1: (180, 230, 160),
    2: (100, 190, 80),
    3: (40, 150, 40),
    4: (0, 100, 20),
}

CLASS_COLORS = {
    0: (176, 144, 104),
    1: (230, 220, 130),
    2: (166, 217, 106),
    3: (82, 170, 60),
    4: (20, 110, 40),
}


def parse_thresholds(text):
    """Parse "0.2,0.4,0.6,0.75" into a strictly increasing tuple of 4 floats."""
    parts = [p.strip() for p in str(text).replace(";", ",").split(",") if p.strip()]
    try:
        values = tuple(float(p) for p in parts)
    except ValueError:
        raise ValueError("Ngưỡng NDVI phải là số, cách nhau bằng dấu phẩy: {!r}".format(text))
    if len(values) != CLASS_COUNT - 1:
        raise ValueError(
            "Cần đúng {} ngưỡng để chia {} lớp, nhận {}.".format(CLASS_COUNT - 1, CLASS_COUNT, len(values))
        )
    if any(not -1.0 <= v <= 1.0 for v in values):
        raise ValueError("Ngưỡng NDVI phải nằm trong [-1, 1].")
    if any(b <= a for a, b in zip(values, values[1:])):
        raise ValueError("Ngưỡng NDVI phải tăng dần.")
    return values


def classify_value(ndvi, thresholds):
    """Class index of one NDVI value. A value equal to a threshold goes to the upper class."""
    return bisect_right(thresholds, ndvi)


def class_labels(thresholds):
    labels = {0: "NDVI < {:g}".format(thresholds[0])}
    for i in range(1, len(thresholds)):
        labels[i] = "{:g} ≤ NDVI < {:g}".format(thresholds[i - 1], thresholds[i])
    labels[len(thresholds)] = "NDVI ≥ {:g}".format(thresholds[-1])
    return labels


def delta_label_expression(field="delta"):
    """QGIS expression that maps a delta field to its Vietnamese label."""
    cases = " ".join(
        "WHEN \"{}\" = {} THEN '{}'".format(field, d, label) for d, label in DELTA_LABELS.items()
    )
    return "CASE {} END".format(cases)
