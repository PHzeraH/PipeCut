"""Style guide and metadata parsing."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pipecut_qc.errors import MetadataError, StyleError
from pipecut_qc.metadata import load_metadata, metadata_from_dict
from pipecut_qc.style import Style, load_style, style_from_dict

REPO = Path(__file__).resolve().parents[3]
EXAMPLE = REPO / "style" / "example.style.yaml"


def test_example_style_loads_with_expected_values() -> None:
    s = load_style(EXAMPLE)
    assert (s.safe_area_px.top, s.safe_area_px.bottom, s.safe_area_px.right) == (220, 250, 140)
    assert s.safe_area_px.right_applies_below_y == 1000
    assert (s.durations_s["cut"].min, s.durations_s["cut"].max) == (90, 175)
    assert s.loudness.integrated_lufs == -14.0
    assert s.loudness.tolerance_lu == 0.5
    assert s.loudness.true_peak_max_dbtp == -1.0
    assert s.silence.max_gap_s == pytest.approx(0.20)
    assert (s.ending_breath_s["cut"].min, s.ending_breath_s["cut"].max) == (0.8, 1.2)
    assert (s.cover.title_band.min, s.cover.title_band.max) == (0.58, 0.72)


def test_example_style_equals_defaults_for_gate_values() -> None:
    s = load_style(EXAMPLE)
    d = Style()
    for name in (
        "frame",
        "durations_s",
        "loudness",
        "silence",
        "cut_points",
        "ending_breath_s",
        "safe_area_px",
        "cover",
        "av_alignment",
        "black_frames",
        "frozen_frames",
    ):
        assert getattr(s, name) == getattr(d, name), name


def test_defaults_without_file() -> None:
    assert load_style(None) == Style()


def test_unknown_key_rejected() -> None:
    with pytest.raises(StyleError, match="unknown key"):
        style_from_dict({"loudness": {"integrated_lufs": -14, "tolerence_lu": 1}})


def test_bad_range_rejected() -> None:
    with pytest.raises(StyleError, match="min > max"):
        style_from_dict({"durations_s": {"cut": [10, 5]}})


def test_unknown_section_is_listed_not_rejected() -> None:
    s = style_from_dict({"captions": {"font_px": 66}})
    assert s.ignored_sections == ("captions",)


def test_invalid_yaml(tmp_path: Path) -> None:
    p = tmp_path / "bad.yaml"
    p.write_text("loudness: [unclosed", encoding="utf-8")
    with pytest.raises(StyleError, match="not valid YAML"):
        load_style(p)


def test_metadata_roundtrip(tmp_path: Path) -> None:
    p = tmp_path / "m.json"
    p.write_text(
        json.dumps(
            {
                "cuts": [1, 2.5],
                "words": [{"start": 0.1, "end": 0.4, "text": "hi"}],
                "title": ["LINE ONE", "LINE TWO"],
                "text_boxes": [{"name": "caption", "x0": 1, "y0": 2, "x1": 3, "y1": 4}],
                "cover_title_box": {"y0": 1100, "y1": 1300},
            }
        ),
        encoding="utf-8",
    )
    m = load_metadata(p)
    assert m.cuts == (1.0, 2.5)
    assert m.title == "LINE ONE LINE TWO"
    assert m.text_boxes[0].t is None
    assert m.cover_title_box is not None and m.cover_title_box.image_height == 1920


@pytest.mark.parametrize(
    "data, message",
    [
        ({"cutz": []}, "unknown key"),
        ({"cuts": "1,2"}, "list of seconds"),
        ({"words": [{"start": 2, "end": 1}]}, "ends before"),
        ({"text_boxes": [{"x0": 5, "y0": 5, "x1": 1, "y1": 9}]}, "x1 > x0"),
        ({"title": 5}, "string"),
    ],
)
def test_metadata_errors(data: dict[str, object], message: str) -> None:
    with pytest.raises(MetadataError, match=message):
        metadata_from_dict(data)


def test_metadata_invalid_json(tmp_path: Path) -> None:
    p = tmp_path / "m.json"
    p.write_text("{not json", encoding="utf-8")
    with pytest.raises(MetadataError, match="not valid JSON"):
        load_metadata(p)
