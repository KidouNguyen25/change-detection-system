import pytest

from ndvi_change.classes import (
    DEFAULT_THRESHOLDS,
    DELTA_COLORS,
    DELTA_LABELS,
    class_labels,
    classify_value,
    delta_label_expression,
    parse_thresholds,
)


def test_parse_default():
    assert parse_thresholds("0.2,0.4,0.6,0.75") == DEFAULT_THRESHOLDS
    assert parse_thresholds(" 0.2 ; 0.4;0.6 , 0.75 ") == DEFAULT_THRESHOLDS


@pytest.mark.parametrize("text", ["0.2,0.4,0.6", "0.2,0.4,0.6,0.75,0.9", "0.2,0.6,0.4,0.75",
                                  "0.2,0.2,0.6,0.75", "a,b,c,d", "0.2,0.4,0.6,1.5"])
def test_parse_invalid(text):
    with pytest.raises(ValueError):
        parse_thresholds(text)


@pytest.mark.parametrize("ndvi,expected", [(-0.3, 0), (0.19, 0), (0.2, 1), (0.39, 1), (0.4, 2),
                                           (0.6, 3), (0.749, 3), (0.75, 4), (0.95, 4)])
def test_classify_value(ndvi, expected):
    assert classify_value(ndvi, DEFAULT_THRESHOLDS) == expected


def test_delta_range_covers_all_class_differences():
    possible = {b - a for a in range(5) for b in range(5)}
    assert possible == set(DELTA_LABELS) == set(DELTA_COLORS)


def test_class_labels():
    labels = class_labels(DEFAULT_THRESHOLDS)
    assert labels[0] == "NDVI < 0.2"
    assert labels[3] == "0.6 ≤ NDVI < 0.75"
    assert labels[4] == "NDVI ≥ 0.75"


def test_label_expression():
    expr = delta_label_expression()
    assert expr.startswith("CASE ") and expr.endswith(" END")
    assert "WHEN \"delta\" = -4 THEN 'Suy giảm rất mạnh'" in expr
