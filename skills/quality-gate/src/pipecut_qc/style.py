"""Style guide loading.

A style guide is a YAML file whose values drive the quality-gate thresholds.
Every key is optional: missing keys fall back to the defaults below, which
match ``style/example.style.yaml``. Unknown keys inside a known section are
rejected so that typos do not silently disable a rule. Unknown top-level
sections are allowed (other skills read them) and are listed in the report.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .errors import StyleError

FORMATS: tuple[str, ...] = ("cut", "news")


@dataclass(frozen=True)
class Range:
    min: float
    max: float

    def contains(self, value: float) -> bool:
        return self.min <= value <= self.max

    def __str__(self) -> str:
        return f"{self.min:g}–{self.max:g}"


@dataclass(frozen=True)
class FrameRules:
    width: int = 1080
    height: int = 1920
    pix_fmt: str = "yuv420p"
    color: str = "bt709"


@dataclass(frozen=True)
class LoudnessRules:
    integrated_lufs: float = -14.0
    tolerance_lu: float = 0.5
    true_peak_max_dbtp: float = -1.0


@dataclass(frozen=True)
class SilenceRules:
    max_gap_s: float = 0.20
    threshold_db: float = -32.0
    formats: tuple[str, ...] = ("news",)


@dataclass(frozen=True)
class CutPointRules:
    silence_db: float = -40.0
    search_window_s: float = 0.06
    word_margin_s: float = 0.06
    energy_check_formats: tuple[str, ...] = ("news",)


@dataclass(frozen=True)
class SafeAreaRules:
    top: int = 220
    bottom: int = 250
    left: int = 0
    right: int = 140
    right_applies_below_y: int = 1000


@dataclass(frozen=True)
class CoverRules:
    title_band: Range = field(default_factory=lambda: Range(0.58, 0.72))


@dataclass(frozen=True)
class AVRules:
    start_tolerance_frames: float = 1.0
    duration_tolerance_s: float = 0.15


@dataclass(frozen=True)
class BlackRules:
    min_duration_s: float = 0.05
    pixel_threshold: float = 0.08
    ignore_last_s: float = 1.5


@dataclass(frozen=True)
class FreezeRules:
    noise: float = 0.0005
    min_duration_s: float = 0.35
    ignore_last_s: float = 2.5


def _default_durations() -> dict[str, Range]:
    return {"cut": Range(90.0, 175.0), "news": Range(0.0, 90.0)}


def _default_breath() -> dict[str, Range]:
    return {"cut": Range(0.8, 1.2), "news": Range(0.6, 2.0)}


@dataclass(frozen=True)
class Style:
    name: str = "default"
    frame: FrameRules = field(default_factory=FrameRules)
    durations_s: dict[str, Range] = field(default_factory=_default_durations)
    loudness: LoudnessRules = field(default_factory=LoudnessRules)
    silence: SilenceRules = field(default_factory=SilenceRules)
    cut_points: CutPointRules = field(default_factory=CutPointRules)
    ending_breath_s: dict[str, Range] = field(default_factory=_default_breath)
    speech_threshold_db: float = -35.0
    safe_area_px: SafeAreaRules = field(default_factory=SafeAreaRules)
    cover: CoverRules = field(default_factory=CoverRules)
    av_alignment: AVRules = field(default_factory=AVRules)
    black_frames: BlackRules = field(default_factory=BlackRules)
    frozen_frames: FreezeRules = field(default_factory=FreezeRules)
    ignored_sections: tuple[str, ...] = ()


# ----------------------------------------------------------------- parsing helpers


def _section(data: dict[str, Any], key: str) -> dict[str, Any]:
    value = data.get(key, {})
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise StyleError(f"style: '{key}' must be a mapping")
    return value


def _check_keys(section: dict[str, Any], allowed: set[str], where: str) -> None:
    unknown = sorted(set(section) - allowed)
    if unknown:
        raise StyleError(
            f"style: unknown key(s) in '{where}': {', '.join(unknown)} (allowed: {', '.join(sorted(allowed))})"
        )


def _num(section: dict[str, Any], key: str, default: float, where: str) -> float:
    if key not in section:
        return default
    value = section[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise StyleError(f"style: '{where}.{key}' must be a number, got {value!r}")
    return float(value)


def _int(section: dict[str, Any], key: str, default: int, where: str) -> int:
    value = _num(section, key, float(default), where)
    if value != int(value):
        raise StyleError(f"style: '{where}.{key}' must be a whole number, got {value!r}")
    return int(value)


def _str(section: dict[str, Any], key: str, default: str, where: str) -> str:
    if key not in section:
        return default
    value = section[key]
    if not isinstance(value, str) or not value:
        raise StyleError(f"style: '{where}.{key}' must be a non-empty string")
    return value


def _formats(section: dict[str, Any], key: str, default: tuple[str, ...], where: str) -> tuple[str, ...]:
    if key not in section:
        return default
    value = section[key]
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise StyleError(f"style: '{where}.{key}' must be a list of format names")
    bad = [v for v in value if v not in FORMATS]
    if bad:
        raise StyleError(f"style: '{where}.{key}' has unknown format(s): {', '.join(bad)}")
    return tuple(value)


def _range(value: Any, where: str) -> Range:
    if (
        not isinstance(value, list)
        or len(value) != 2
        or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in value)
    ):
        raise StyleError(f"style: '{where}' must be a list of two numbers [min, max]")
    lo, hi = float(value[0]), float(value[1])
    if lo > hi:
        raise StyleError(f"style: '{where}' has min > max ({lo} > {hi})")
    return Range(lo, hi)


def _ranges(data: dict[str, Any], key: str, default: dict[str, Range]) -> dict[str, Range]:
    section = _section(data, key)
    _check_keys(section, set(FORMATS), key)
    out = dict(default)
    for fmt, value in section.items():
        out[fmt] = _range(value, f"{key}.{fmt}")
    return out


_KNOWN = {
    "name",
    "frame",
    "durations_s",
    "loudness",
    "silence",
    "cut_points",
    "ending_breath_s",
    "speech_threshold_db",
    "safe_area_px",
    "cover",
    "av_alignment",
    "black_frames",
    "frozen_frames",
}


def style_from_dict(data: dict[str, Any] | None) -> Style:
    """Build a :class:`Style` from a parsed YAML mapping (``None`` = defaults)."""
    data = data or {}
    if not isinstance(data, dict):
        raise StyleError("style: the top level must be a mapping")
    d = Style()

    fr = _section(data, "frame")
    _check_keys(fr, {"width", "height", "pix_fmt", "color"}, "frame")
    frame = FrameRules(
        width=_int(fr, "width", d.frame.width, "frame"),
        height=_int(fr, "height", d.frame.height, "frame"),
        pix_fmt=_str(fr, "pix_fmt", d.frame.pix_fmt, "frame"),
        color=_str(fr, "color", d.frame.color, "frame"),
    )

    lo = _section(data, "loudness")
    _check_keys(lo, {"integrated_lufs", "tolerance_lu", "true_peak_max_dbtp"}, "loudness")
    loudness = LoudnessRules(
        integrated_lufs=_num(lo, "integrated_lufs", d.loudness.integrated_lufs, "loudness"),
        tolerance_lu=_num(lo, "tolerance_lu", d.loudness.tolerance_lu, "loudness"),
        true_peak_max_dbtp=_num(lo, "true_peak_max_dbtp", d.loudness.true_peak_max_dbtp, "loudness"),
    )

    si = _section(data, "silence")
    _check_keys(si, {"max_gap_s", "threshold_db", "formats"}, "silence")
    silence = SilenceRules(
        max_gap_s=_num(si, "max_gap_s", d.silence.max_gap_s, "silence"),
        threshold_db=_num(si, "threshold_db", d.silence.threshold_db, "silence"),
        formats=_formats(si, "formats", d.silence.formats, "silence"),
    )

    cp = _section(data, "cut_points")
    _check_keys(cp, {"silence_db", "search_window_s", "word_margin_s", "energy_check_formats"}, "cut_points")
    cut_points = CutPointRules(
        silence_db=_num(cp, "silence_db", d.cut_points.silence_db, "cut_points"),
        search_window_s=_num(cp, "search_window_s", d.cut_points.search_window_s, "cut_points"),
        word_margin_s=_num(cp, "word_margin_s", d.cut_points.word_margin_s, "cut_points"),
        energy_check_formats=_formats(cp, "energy_check_formats", d.cut_points.energy_check_formats, "cut_points"),
    )

    sa = _section(data, "safe_area_px")
    _check_keys(sa, {"top", "bottom", "left", "right", "right_applies_below_y"}, "safe_area_px")
    safe = SafeAreaRules(
        top=_int(sa, "top", d.safe_area_px.top, "safe_area_px"),
        bottom=_int(sa, "bottom", d.safe_area_px.bottom, "safe_area_px"),
        left=_int(sa, "left", d.safe_area_px.left, "safe_area_px"),
        right=_int(sa, "right", d.safe_area_px.right, "safe_area_px"),
        right_applies_below_y=_int(sa, "right_applies_below_y", d.safe_area_px.right_applies_below_y, "safe_area_px"),
    )

    co = _section(data, "cover")
    _check_keys(co, {"title_band"}, "cover")
    cover = CoverRules(
        title_band=_range(co["title_band"], "cover.title_band") if "title_band" in co else d.cover.title_band
    )
    if not (cover.title_band.min >= 0.0 and cover.title_band.max <= 1.0):
        raise StyleError("style: 'cover.title_band' values are fractions of the height (0–1)")

    av = _section(data, "av_alignment")
    _check_keys(av, {"start_tolerance_frames", "duration_tolerance_s"}, "av_alignment")
    av_rules = AVRules(
        start_tolerance_frames=_num(
            av, "start_tolerance_frames", d.av_alignment.start_tolerance_frames, "av_alignment"
        ),
        duration_tolerance_s=_num(av, "duration_tolerance_s", d.av_alignment.duration_tolerance_s, "av_alignment"),
    )

    bl = _section(data, "black_frames")
    _check_keys(bl, {"min_duration_s", "pixel_threshold", "ignore_last_s"}, "black_frames")
    black = BlackRules(
        min_duration_s=_num(bl, "min_duration_s", d.black_frames.min_duration_s, "black_frames"),
        pixel_threshold=_num(bl, "pixel_threshold", d.black_frames.pixel_threshold, "black_frames"),
        ignore_last_s=_num(bl, "ignore_last_s", d.black_frames.ignore_last_s, "black_frames"),
    )

    fz = _section(data, "frozen_frames")
    _check_keys(fz, {"noise", "min_duration_s", "ignore_last_s"}, "frozen_frames")
    freeze = FreezeRules(
        noise=_num(fz, "noise", d.frozen_frames.noise, "frozen_frames"),
        min_duration_s=_num(fz, "min_duration_s", d.frozen_frames.min_duration_s, "frozen_frames"),
        ignore_last_s=_num(fz, "ignore_last_s", d.frozen_frames.ignore_last_s, "frozen_frames"),
    )

    speech = d.speech_threshold_db
    if "speech_threshold_db" in data:
        speech = _num(data, "speech_threshold_db", d.speech_threshold_db, "(top level)")

    name = d.name
    if "name" in data:
        name = _str(data, "name", d.name, "(top level)")

    return Style(
        name=name,
        frame=frame,
        durations_s=_ranges(data, "durations_s", d.durations_s),
        loudness=loudness,
        silence=silence,
        cut_points=cut_points,
        ending_breath_s=_ranges(data, "ending_breath_s", d.ending_breath_s),
        speech_threshold_db=speech,
        safe_area_px=safe,
        cover=cover,
        av_alignment=av_rules,
        black_frames=black,
        frozen_frames=freeze,
        ignored_sections=tuple(sorted(set(data) - _KNOWN)),
    )


def load_style(path: Path | None) -> Style:
    """Load a style YAML file; ``None`` returns the built-in defaults."""
    if path is None:
        return Style()
    try:
        import yaml
    except ImportError:  # pragma: no cover - dependency is declared
        raise StyleError("PyYAML is required to read style files (pip install pyyaml)") from None
    if not path.is_file():
        raise StyleError(f"style file not found: {path.name}")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise StyleError(f"style file {path.name} is not valid YAML: {exc}") from None
    except UnicodeDecodeError:
        raise StyleError(f"style file {path.name} is not UTF-8 text") from None
    if data is not None and not isinstance(data, dict):
        raise StyleError(f"style file {path.name}: the top level must be a mapping")
    return style_from_dict(data)
