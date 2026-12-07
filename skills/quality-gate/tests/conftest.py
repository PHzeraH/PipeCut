"""Fixtures for the quality-gate tests (synthetic media only, see qc_media.py)."""

from __future__ import annotations

import pytest
from pipecut_qc import media
from pipecut_qc.style import Style, style_from_dict
from qc_media import FFMPEG, FFPROBE, TEST_STYLE_DICT, Maker


@pytest.fixture(scope="session")
def tools() -> media.Tools:
    if FFMPEG is None or FFPROBE is None:
        pytest.skip("ffmpeg/ffprobe not installed")
    return media.Tools(FFMPEG, FFPROBE)


@pytest.fixture(scope="session")
def maker(tmp_path_factory: pytest.TempPathFactory, tools: media.Tools) -> Maker:
    return Maker(tmp_path_factory.mktemp("media"), tools)


@pytest.fixture(scope="session")
def style() -> Style:
    return style_from_dict(dict(TEST_STYLE_DICT))
