"""Checks driven by metadata (titles, text boxes, cover) and the human-judgment items."""

from __future__ import annotations

from pathlib import Path

import pytest
from pipecut_qc import media, run_gate
from pipecut_qc.checks import CheckResult, normalize_text
from pipecut_qc.metadata import CoverTitleBox, Metadata, TextBox, Word
from pipecut_qc.style import Style
from qc_media import Maker


@pytest.fixture(scope="module")
def video(maker: Maker) -> Path:
    return maker.clip("base.mp4")


def one(video: Path, name: str, style: Style, tools: media.Tools, meta: Metadata | None = None) -> CheckResult:
    return run_gate(video, style=style, meta=meta, tools=tools, only=[name]).get(name)


# ---------------------------------------------------------------- text equality


def test_titles_equal(video: Path, style: Style, tools: media.Tools) -> None:
    meta = Metadata(title="Did He Dive?", cover_title="DID HE  DIVE?", folder_name="DID HE DIVE_v2")
    assert one(video, "text_equality", style, tools, meta).status == "PASS"


def test_titles_differ(video: Path, style: Style, tools: media.Tools) -> None:
    meta = Metadata(title="DID HE DIVE?", cover_title="DID HE CRASH?")
    r = one(video, "text_equality", style, tools, meta)
    assert r.status == "FAIL"
    assert "compared only" in r.note


def test_titles_not_enough(video: Path, style: Style, tools: media.Tools) -> None:
    assert one(video, "text_equality", style, tools, Metadata(title="X")).status == "NOT_APPLICABLE"


def test_normalize_text() -> None:
    assert normalize_text("did  he: dive?") == "DID HE DIVE"
    assert normalize_text("DID HE DIVE_v3", folder=True) == "DID HE DIVE"


# ---------------------------------------------------------------- safe area


def _box(x0: int, y0: int, x1: int, y1: int) -> TextBox:
    return TextBox("caption", x0, y0, x1, y1, 1.0)


def test_safe_area_inside(video: Path, style: Style, tools: media.Tools) -> None:
    meta = Metadata(text_boxes=(_box(200, 1510, 880, 1650), _box(100, 300, 1000, 500)))
    assert one(video, "safe_area", style, tools, meta).status == "PASS"


def test_safe_area_top(video: Path, style: Style, tools: media.Tools) -> None:
    r = one(video, "safe_area", style, tools, Metadata(text_boxes=(_box(200, 100, 880, 300),)))
    assert r.status == "FAIL"
    assert "top" in r.failures[0].detail


def test_safe_area_bottom(video: Path, style: Style, tools: media.Tools) -> None:
    r = one(video, "safe_area", style, tools, Metadata(text_boxes=(_box(200, 1600, 880, 1700),)))
    assert r.status == "FAIL"
    assert "bottom" in r.failures[0].detail


def test_safe_area_right_below_line(video: Path, style: Style, tools: media.Tools) -> None:
    r = one(video, "safe_area", style, tools, Metadata(text_boxes=(_box(500, 1200, 1000, 1300),)))
    assert r.status == "FAIL"
    assert "right" in r.failures[0].detail


def test_safe_area_right_above_line_allowed(video: Path, style: Style, tools: media.Tools) -> None:
    assert one(video, "safe_area", style, tools, Metadata(text_boxes=(_box(500, 400, 1000, 600),))).status == "PASS"


def test_safe_area_without_boxes(video: Path, style: Style, tools: media.Tools) -> None:
    assert one(video, "safe_area", style, tools).status == "NOT_APPLICABLE"


# ---------------------------------------------------------------- cover title band


def test_cover_band_pass(video: Path, style: Style, tools: media.Tools) -> None:
    meta = Metadata(cover_title_box=CoverTitleBox(1180, 1320, 1920))
    assert one(video, "cover_title_band", style, tools, meta).status == "PASS"


def test_cover_band_fail(video: Path, style: Style, tools: media.Tools) -> None:
    meta = Metadata(cover_title_box=CoverTitleBox(800, 1000, 1920))
    assert one(video, "cover_title_band", style, tools, meta).status == "FAIL"


def test_cover_band_without_box(video: Path, style: Style, tools: media.Tools) -> None:
    assert one(video, "cover_title_band", style, tools).status == "NOT_APPLICABLE"


# ---------------------------------------------------------------- cut points with word timings


def test_word_crossing_cut_fails(video: Path, style: Style, tools: media.Tools) -> None:
    meta = Metadata(cuts=(1.5,), words=(Word(1.2, 1.8, "crossing"),))
    r = one(video, "cut_points", style, tools, meta)
    assert r.status == "FAIL"
    assert "crossing" in r.failures[0].detail


def test_words_clear_of_cut_pass(video: Path, style: Style, tools: media.Tools) -> None:
    meta = Metadata(cuts=(1.5,), words=(Word(1.0, 1.45, "before"), Word(1.55, 2.0, "after")))
    assert one(video, "cut_points", style, tools, meta).status == "PASS"


def test_ending_breath_from_words(video: Path, style: Style, tools: media.Tools) -> None:
    # video is 4.0 s; last word ends at 3.0 s -> 1.0 s breath
    meta = Metadata(words=(Word(2.5, 3.0, "end"),))
    r = one(video, "ending_breath", style, tools, meta)
    assert r.status == "PASS"
    assert "word timings" in r.note


# ---------------------------------------------------------------- human judgment


@pytest.mark.parametrize("name", ["story_and_moments", "text_over_face", "caption_accuracy", "ending_expression"])
def test_human_items_not_applicable(video: Path, style: Style, tools: media.Tools, name: str) -> None:
    r = one(video, name, style, tools)
    assert r.status == "NOT_APPLICABLE"
    assert r.note


def test_full_run_lists_all_items(video: Path, style: Style, tools: media.Tools) -> None:
    result = run_gate(video, style=style, tools=tools)
    assert [c.id for c in result.checks] == list(range(1, 17))
    assert result.result in ("PASS", "FAIL")
