"""Optional metadata that lets the gate check more items.

All keys are optional; see ``skills/quality-gate/SKILL.md`` for the schema::

    {
      "cuts": [12.40, 25.03],              # edit points, seconds in the output video
      "words": [{"start": 0.1, "end": 0.4, "text": "hello"}],
      "speech_end": 41.2,                  # overrides the detected end of speech
      "end_card_start": 42.3,              # where the closing card starts (else: video end)
      "title": ["LINE ONE", "LINE TWO"],   # opening title text
      "cover_title": ["LINE ONE", "LINE TWO"],
      "folder_name": "LINE ONE LINE TWO",
      "text_boxes": [{"name": "caption", "x0": 200, "y0": 1510, "x1": 880, "y1": 1650, "t": 3.0}],
      "cover_title_box": {"y0": 1180, "y1": 1320, "image_height": 1920},
      "short_reason": "source has only 70 s of content"
    }
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import MetadataError


@dataclass(frozen=True)
class Word:
    start: float
    end: float
    text: str


@dataclass(frozen=True)
class TextBox:
    name: str
    x0: int
    y0: int
    x1: int
    y1: int
    t: float | None


@dataclass(frozen=True)
class CoverTitleBox:
    y0: float
    y1: float
    image_height: float


@dataclass(frozen=True)
class Metadata:
    cuts: tuple[float, ...] = ()
    words: tuple[Word, ...] = ()
    speech_end: float | None = None
    end_card_start: float | None = None
    title: str | None = None
    cover_title: str | None = None
    folder_name: str | None = None
    text_boxes: tuple[TextBox, ...] = ()
    cover_title_box: CoverTitleBox | None = None
    short_reason: str | None = None


_KEYS = {
    "cuts",
    "words",
    "speech_end",
    "end_card_start",
    "title",
    "cover_title",
    "folder_name",
    "text_boxes",
    "cover_title_box",
    "short_reason",
}


def _number(value: Any, where: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise MetadataError(f"metadata: '{where}' must be a number, got {value!r}")
    return float(value)


def _text(value: Any, where: str) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, list) and all(isinstance(v, str) for v in value):
        return " ".join(value)
    raise MetadataError(f"metadata: '{where}' must be a string or a list of strings")


def metadata_from_dict(data: dict[str, Any]) -> Metadata:
    if not isinstance(data, dict):
        raise MetadataError("metadata: the top level must be a JSON object")
    unknown = sorted(set(data) - _KEYS)
    if unknown:
        raise MetadataError(f"metadata: unknown key(s): {', '.join(unknown)} (allowed: {', '.join(sorted(_KEYS))})")

    cuts_raw = data.get("cuts") or []
    if not isinstance(cuts_raw, list):
        raise MetadataError("metadata: 'cuts' must be a list of seconds")
    cuts = tuple(_number(c, f"cuts[{i}]") for i, c in enumerate(cuts_raw))

    words_raw = data.get("words") or []
    if not isinstance(words_raw, list):
        raise MetadataError("metadata: 'words' must be a list")
    words: list[Word] = []
    for i, w in enumerate(words_raw):
        if not isinstance(w, dict) or "start" not in w or "end" not in w:
            raise MetadataError(f"metadata: 'words[{i}]' needs 'start' and 'end'")
        start, end = _number(w["start"], f"words[{i}].start"), _number(w["end"], f"words[{i}].end")
        if end < start:
            raise MetadataError(f"metadata: 'words[{i}]' ends before it starts")
        words.append(Word(start, end, str(w.get("text", ""))))

    boxes_raw = data.get("text_boxes") or []
    if not isinstance(boxes_raw, list):
        raise MetadataError("metadata: 'text_boxes' must be a list")
    boxes: list[TextBox] = []
    for i, b in enumerate(boxes_raw):
        if not isinstance(b, dict):
            raise MetadataError(f"metadata: 'text_boxes[{i}]' must be an object")
        missing = [k for k in ("x0", "y0", "x1", "y1") if k not in b]
        if missing:
            raise MetadataError(f"metadata: 'text_boxes[{i}]' is missing {', '.join(missing)}")
        x0, y0, x1, y1 = (int(_number(b[k], f"text_boxes[{i}].{k}")) for k in ("x0", "y0", "x1", "y1"))
        if x1 <= x0 or y1 <= y0:
            raise MetadataError(f"metadata: 'text_boxes[{i}]' must have x1 > x0 and y1 > y0")
        t = _number(b["t"], f"text_boxes[{i}].t") if b.get("t") is not None else None
        boxes.append(TextBox(str(b.get("name", f"box {i}")), x0, y0, x1, y1, t))

    cover_box = None
    cb = data.get("cover_title_box")
    if cb is not None:
        if not isinstance(cb, dict) or "y0" not in cb or "y1" not in cb:
            raise MetadataError("metadata: 'cover_title_box' needs 'y0' and 'y1'")
        cover_box = CoverTitleBox(
            _number(cb["y0"], "cover_title_box.y0"),
            _number(cb["y1"], "cover_title_box.y1"),
            _number(cb.get("image_height", 1920), "cover_title_box.image_height"),
        )
        if cover_box.image_height <= 0 or cover_box.y1 <= cover_box.y0:
            raise MetadataError("metadata: 'cover_title_box' must have y1 > y0 and image_height > 0")

    def opt_num(key: str) -> float | None:
        return _number(data[key], key) if data.get(key) is not None else None

    reason = data.get("short_reason")
    if reason is not None and not isinstance(reason, str):
        raise MetadataError("metadata: 'short_reason' must be a string")

    return Metadata(
        cuts=cuts,
        words=tuple(words),
        speech_end=opt_num("speech_end"),
        end_card_start=opt_num("end_card_start"),
        title=_text(data.get("title"), "title"),
        cover_title=_text(data.get("cover_title"), "cover_title"),
        folder_name=_text(data.get("folder_name"), "folder_name"),
        text_boxes=tuple(boxes),
        cover_title_box=cover_box,
        short_reason=reason or None,
    )


def load_metadata(path: Path | None) -> Metadata:
    if path is None:
        return Metadata()
    if not path.is_file():
        raise MetadataError(f"metadata file not found: {path.name}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise MetadataError(f"metadata file {path.name} is not valid JSON (line {exc.lineno}: {exc.msg})") from None
    except UnicodeDecodeError:
        raise MetadataError(f"metadata file {path.name} is not UTF-8 text") from None
    return metadata_from_dict(data)
