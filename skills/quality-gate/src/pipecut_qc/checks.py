"""The individual checks. Each returns a :class:`CheckResult` with PASS, FAIL or NOT_APPLICABLE."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import Literal

from . import media
from .metadata import Metadata
from .style import Style

Status = Literal["PASS", "FAIL", "NOT_APPLICABLE"]
PASS: Status = "PASS"  # noqa: S105 - a status, not a password
FAIL: Status = "FAIL"
NA: Status = "NOT_APPLICABLE"

_WINDOW_S = 0.01  # RMS window


@dataclass(frozen=True)
class Failure:
    t: float
    detail: str

    def to_dict(self) -> dict[str, object]:
        return {"t": round(self.t, 3), "detail": self.detail}


@dataclass(frozen=True)
class CheckResult:
    id: int
    name: str
    status: Status
    rule: str
    value: str = ""
    failures: tuple[Failure, ...] = ()
    note: str = ""

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status,
            "rule": self.rule,
            "value": self.value,
            "failures": [f.to_dict() for f in self.failures],
            "note": self.note,
        }


@dataclass
class Context:
    video: Path
    fmt: str
    style: Style
    meta: Metadata
    tools: media.Tools
    info: media.ProbeInfo
    notes: list[str] = field(default_factory=list)

    @cached_property
    def rms(self) -> list[float]:
        return media.audio_rms_db(self.tools, self.video) if self.info.has_audio else []

    def rms_index(self, t: float) -> int:
        return int(t / _WINDOW_S)


def _status(failures: list[Failure]) -> Status:
    return FAIL if failures else PASS


# ------------------------------------------------------------------ 1 format


def check_format(ctx: Context) -> CheckResult:
    rules, i = ctx.style.frame, ctx.info
    fails: list[Failure] = []
    if (i.width, i.height) != (rules.width, rules.height):
        fails.append(Failure(0.0, f"resolution {i.width}x{i.height}, expected {rules.width}x{rules.height}"))
    if i.pix_fmt != rules.pix_fmt:
        fails.append(Failure(0.0, f"pixel format {i.pix_fmt or 'unknown'}, expected {rules.pix_fmt}"))
    wanted = rules.color.lower()
    tagged = [x.lower() for x in (i.color_primaries, i.color_transfer) if x and x.lower() != "unknown"]
    if wanted not in i.color_space.lower() or any(wanted not in x for x in tagged):
        fails.append(
            Failure(
                0.0,
                f"color tags {i.color_space or 'untagged'}/{i.color_primaries or '-'}/{i.color_transfer or '-'},"
                f" expected {wanted}",
            )
        )
    value = (
        f"{i.width}x{i.height} {i.pix_fmt} {i.color_space or 'untagged'}/{i.color_primaries or '-'}/"
        f"{i.color_transfer or '-'} {i.fps:.2f} fps"
    )
    return CheckResult(
        1,
        "format",
        _status(fails),
        f"{rules.width}x{rules.height}, {rules.pix_fmt}, {rules.color}",
        value,
        tuple(fails),
    )


# ------------------------------------------------------------------ 2 duration


def check_duration(ctx: Context) -> CheckResult:
    rng = ctx.style.durations_s[ctx.fmt]
    d = ctx.info.duration
    rule = f"{rng} s for format '{ctx.fmt}'"
    if d > rng.max:
        return CheckResult(
            2, "duration", FAIL, rule, f"{d:.2f} s", (Failure(d, f"{d - rng.max:.2f} s over the maximum"),)
        )
    if d < rng.min:
        if ctx.meta.short_reason:
            return CheckResult(
                2, "duration", PASS, rule, f"{d:.2f} s", note=f"below minimum, accepted: {ctx.meta.short_reason}"
            )
        return CheckResult(
            2,
            "duration",
            FAIL,
            rule,
            f"{d:.2f} s",
            (Failure(d, f"{rng.min - d:.2f} s under the minimum (no 'short_reason' in metadata)"),),
        )
    return CheckResult(2, "duration", PASS, rule, f"{d:.2f} s")


# ------------------------------------------------------------------ 3 A/V alignment


def check_av_alignment(ctx: Context) -> CheckResult:
    i, rules = ctx.info, ctx.style.av_alignment
    fps = i.fps if i.fps > 0 else 30.0
    start_tol = rules.start_tolerance_frames / fps
    rule = (
        f"audio and video start together (±{rules.start_tolerance_frames:g} frame) "
        f"and last the same (±{rules.duration_tolerance_s:g} s)"
    )
    if not i.has_audio or i.audio_start is None:
        return CheckResult(
            3, "av_alignment", FAIL, rule, "no audio track", (Failure(0.0, "the video has no audio track"),)
        )
    fails: list[Failure] = []
    d_start = abs(i.video_start - i.audio_start)
    if d_start > start_tol:
        fails.append(Failure(0.0, f"streams start {d_start * 1000:.0f} ms apart"))
    note = "indirect measurement (stream start and length), not lip sync"
    value = f"start diff {d_start * 1000:.0f} ms"
    if i.video_duration is not None and i.audio_duration is not None:
        d_len = abs(i.video_duration - i.audio_duration)
        value += f", length diff {d_len * 1000:.0f} ms"
        if d_len > rules.duration_tolerance_s:
            fails.append(
                Failure(min(i.video_duration, i.audio_duration), f"stream lengths differ by {d_len * 1000:.0f} ms")
            )
    else:
        note += "; the container does not report per-stream lengths, only start times were compared"
    return CheckResult(3, "av_alignment", _status(fails), rule, value, tuple(fails), note)


# ------------------------------------------------------------------ 4 cut points


def check_cut_points(ctx: Context) -> CheckResult:
    rules = ctx.style.cut_points
    cuts = ctx.meta.cuts
    rule = "every edit point falls in silence / no word crosses an edit point"
    if not cuts:
        return CheckResult(4, "cut_points", NA, rule, note="no edit list given (metadata key 'cuts')")
    energy = ctx.fmt in rules.energy_check_formats
    words = ctx.meta.words
    if not energy and not words:
        return CheckResult(
            4,
            "cut_points",
            NA,
            rule,
            note=f"format '{ctx.fmt}' may carry background audio under speech, so energy alone cannot tell; "
            "add 'words' (word timings) to the metadata",
        )
    if energy and not ctx.info.has_audio:
        return CheckResult(4, "cut_points", FAIL, rule, "no audio", (Failure(0.0, "no audio track to measure"),))
    fails: list[Failure] = []
    rms = ctx.rms
    for t in cuts:
        if energy and rms:
            lo = max(0, ctx.rms_index(t - rules.search_window_s))
            hi = min(len(rms), ctx.rms_index(t + rules.search_window_s) + 1)
            window = rms[lo:hi]
            if window and min(window) > rules.silence_db:
                fails.append(
                    Failure(
                        t,
                        f"no silence at the edit (quietest point {min(window):.0f} dB within "
                        f"±{rules.search_window_s * 1000:.0f} ms, need < {rules.silence_db:g} dB)",
                    )
                )
                continue
        if words:
            m = rules.word_margin_s
            crossing = next((w for w in words if w.start < t - m and w.end > t + m), None)
            if crossing is not None:
                fails.append(Failure(t, f"the word '{crossing.text.strip()}' crosses the edit"))
    how = []
    if energy:
        how.append(f"energy < {rules.silence_db:g} dB within ±{rules.search_window_s * 1000:.0f} ms")
    if words:
        how.append("word timings")
    return CheckResult(
        4, "cut_points", _status(fails), rule, f"{len(cuts)} edits", tuple(fails), "checked by " + " and ".join(how)
    )


# ------------------------------------------------------------------ 5 silences


def check_silences(ctx: Context) -> CheckResult:
    rules = ctx.style.silence
    rule = f"no silence longer than {rules.max_gap_s:g} s (threshold {rules.threshold_db:g} dB), except at the very end"
    if ctx.fmt not in rules.formats:
        return CheckResult(
            5, "silences", NA, rule, note=f"rule applies to format(s): {', '.join(rules.formats) or 'none'}"
        )
    if not ctx.info.has_audio:
        return CheckResult(5, "silences", FAIL, rule, "no audio", (Failure(0.0, "no audio track"),))
    dur = ctx.info.duration
    segs = media.silent_segments(ctx.tools, ctx.video, rules.threshold_db, rules.max_gap_s, dur)
    fails = [Failure(s, f"silence of {e - s:.2f} s") for s, e in segs if e < dur - 0.05 and e - s > rules.max_gap_s]
    return CheckResult(5, "silences", _status(fails), rule, f"{len(fails)} too long", tuple(fails))


# ------------------------------------------------------------------ 6 ending breath


def check_ending_breath(ctx: Context) -> CheckResult:
    rng = ctx.style.ending_breath_s[ctx.fmt]
    rule = f"{rng} s of picture after the last spoken word, before the end card / end"
    end_pt = ctx.info.duration
    where_end = "end of video"
    if ctx.meta.end_card_start is not None:
        if not 0 < ctx.meta.end_card_start <= ctx.info.duration:
            return CheckResult(
                6,
                "ending_breath",
                FAIL,
                rule,
                "",
                (Failure(ctx.info.duration, "'end_card_start' is outside the video"),),
            )
        end_pt, where_end = ctx.meta.end_card_start, "end card"
    if ctx.meta.speech_end is not None:
        speech_end, source = ctx.meta.speech_end, "metadata 'speech_end'"
    elif ctx.meta.words:
        before = [w.end for w in ctx.meta.words if w.end <= end_pt + 0.05]
        if not before:
            return CheckResult(6, "ending_breath", NA, rule, note="no word ends before the end point")
        speech_end, source = max(before), "metadata word timings (±0.2 s)"
    else:
        if not ctx.info.has_audio:
            return CheckResult(6, "ending_breath", NA, rule, note="no audio and no word timings")
        rms, thr = ctx.rms, ctx.style.speech_threshold_db
        k = min(len(rms), ctx.rms_index(end_pt)) - 1
        while k >= 0 and rms[k] <= thr:
            k -= 1
        if k < 0:
            return CheckResult(6, "ending_breath", NA, rule, note="no speech detected in the audio")
        speech_end = (k + 1) * _WINDOW_S
        source = (
            f"audio energy > {thr:g} dB (music or game audio after the speech counts as speech; "
            "pass 'words' or 'speech_end' for an exact value)"
        )
    breath = end_pt - speech_end
    fails: list[Failure] = []
    if not rng.contains(breath):
        kind = "abrupt ending" if breath < rng.min else "too long"
        fails.append(Failure(speech_end, f"{breath:.2f} s between the last word and the {where_end} ({kind})"))
    note = f"last speech from {source}; mouth closed / gesture settled needs a human look"
    return CheckResult(6, "ending_breath", _status(fails), rule, f"{breath:.2f} s", tuple(fails), note)


# ------------------------------------------------------------------ 7 text equality

_FORBIDDEN = re.compile(r'[<>:"/\\|?*]')
_VERSION = re.compile(r"[\s_-]+v\d+$", re.IGNORECASE)


def normalize_text(text: str, *, folder: bool = False) -> str:
    s = unicodedata.normalize("NFC", text).upper()
    s = _FORBIDDEN.sub("", s)
    s = re.sub(r"\s+", " ", s).strip()
    if folder:
        s = _VERSION.sub("", s)
    return s


def check_text_equality(ctx: Context) -> CheckResult:
    rule = (
        "opening title = cover title = folder name (case, spacing and characters not allowed in folder names ignored)"
    )
    raw = {"title": ctx.meta.title, "cover_title": ctx.meta.cover_title, "folder_name": ctx.meta.folder_name}
    present = {k: normalize_text(v, folder=k == "folder_name") for k, v in raw.items() if v}
    if len(present) < 2:
        return CheckResult(
            7, "text_equality", NA, rule, note="needs at least two of title, cover_title, folder_name in metadata"
        )
    ok = len(set(present.values())) == 1
    value = " | ".join(f"{k}: {v}" for k, v in present.items())
    fails = [] if ok else [Failure(0.0, "texts differ")]
    note = "" if len(present) == 3 else "compared only: " + ", ".join(present)
    return CheckResult(7, "text_equality", _status(fails), rule, value, tuple(fails), note)


# ------------------------------------------------------------------ 8 safe area


def check_safe_area(ctx: Context) -> CheckResult:
    sa, fr = ctx.style.safe_area_px, ctx.style.frame
    rule = (
        f"text ≥ {sa.top} px from top, ≥ {sa.bottom} px from bottom, ≥ {sa.left} px from left, "
        f"≥ {sa.right} px from right below y {sa.right_applies_below_y}"
    )
    boxes = ctx.meta.text_boxes
    if not boxes:
        return CheckResult(8, "safe_area", NA, rule, note="no text boxes given (metadata key 'text_boxes')")
    fails: list[Failure] = []
    for b in boxes:
        problems = []
        if b.y0 < sa.top:
            problems.append(f"top at y {b.y0}")
        if b.y1 > fr.height - sa.bottom:
            problems.append(f"bottom at y {b.y1}")
        if b.x0 < sa.left:
            problems.append(f"left at x {b.x0}")
        if b.x1 > fr.width - sa.right and b.y1 > sa.right_applies_below_y:
            problems.append(f"right at x {b.x1} (below y {sa.right_applies_below_y})")
        if b.x1 > fr.width or b.x0 < 0 or b.y0 < 0 or b.y1 > fr.height:
            problems.append("outside the frame")
        if problems:
            fails.append(Failure(b.t if b.t is not None else 0.0, f"{b.name}: " + ", ".join(problems)))
    return CheckResult(8, "safe_area", _status(fails), rule, f"{len(boxes)} boxes", tuple(fails))


# ------------------------------------------------------------------ 9 cover title band


def check_cover_title_band(ctx: Context) -> CheckResult:
    band = ctx.style.cover.title_band
    rule = f"cover title centre between {band.min * 100:.0f}% and {band.max * 100:.0f}% of the height"
    box = ctx.meta.cover_title_box
    if box is None:
        return CheckResult(
            9, "cover_title_band", NA, rule, note="no cover title box given (metadata key 'cover_title_box')"
        )
    centre = (box.y0 + box.y1) / 2 / box.image_height
    fails = [] if band.contains(centre) else [Failure(0.0, f"title centre at {centre * 100:.1f}% of the height")]
    return CheckResult(9, "cover_title_band", _status(fails), rule, f"{centre * 100:.1f}%", tuple(fails))


# ------------------------------------------------------------------ 10 loudness


def check_loudness(ctx: Context) -> CheckResult:
    r = ctx.style.loudness
    rule = f"{r.integrated_lufs:g} ±{r.tolerance_lu:g} LUFS integrated; true peak ≤ {r.true_peak_max_dbtp:g} dBTP"
    if not ctx.info.has_audio:
        return CheckResult(10, "loudness", FAIL, rule, "no audio", (Failure(0.0, "no audio track"),))
    m = media.loudness(ctx.tools, ctx.video)
    fails: list[Failure] = []
    if m.integrated_lufs is None or abs(m.integrated_lufs - r.integrated_lufs) > r.tolerance_lu:
        fails.append(Failure(0.0, f"integrated loudness {m.integrated_lufs} LUFS"))
    if m.true_peak_dbtp is None or m.true_peak_dbtp > r.true_peak_max_dbtp:
        fails.append(Failure(0.0, f"true peak {m.true_peak_dbtp} dBTP"))
    return CheckResult(
        10, "loudness", _status(fails), rule, f"{m.integrated_lufs} LUFS, peak {m.true_peak_dbtp} dBTP", tuple(fails)
    )


# ------------------------------------------------------------------ 11 black frames


def check_black_frames(ctx: Context) -> CheckResult:
    r = ctx.style.black_frames
    rule = f"no black picture ≥ {r.min_duration_s:g} s (except the last {r.ignore_last_s:g} s)"
    dur = ctx.info.duration
    segs = media.black_segments(ctx.tools, ctx.video, r.min_duration_s, r.pixel_threshold)
    fails = [Failure(s, f"black picture until {e:.2f} s") for s, e in segs if s < dur - r.ignore_last_s]
    return CheckResult(11, "black_frames", _status(fails), rule, f"{len(fails)} found", tuple(fails[:50]))


# ------------------------------------------------------------------ 12 frozen frames


def check_frozen_frames(ctx: Context) -> CheckResult:
    r = ctx.style.frozen_frames
    rule = f"no frozen picture ≥ {r.min_duration_s:g} s (except the last {r.ignore_last_s:g} s)"
    dur = ctx.info.duration
    segs = media.frozen_segments(ctx.tools, ctx.video, r.noise, r.min_duration_s, dur)
    fails = [Failure(s, f"frozen picture until {e:.2f} s") for s, e in segs if s < dur - r.ignore_last_s]
    return CheckResult(12, "frozen_frames", _status(fails), rule, f"{len(fails)} found", tuple(fails[:50]))


# ------------------------------------------------------------------ 13–16 human judgment


def _human(cid: int, name: str, rule: str, reason: str) -> Callable[[Context], CheckResult]:
    def check(_ctx: Context) -> CheckResult:
        return CheckResult(cid, name, NA, rule, note=reason)

    check.__name__ = f"check_{name}"
    return check


check_story = _human(
    13,
    "story_and_moments",
    "every reaction is shown with the moment that caused it; announced demonstrations run to the end",
    "needs human (or independent reviewer) judgment of the content",
)
check_text_over_face = _human(
    14,
    "text_over_face",
    "no text over eyes or mouth",
    "needs a face detector and a human look; not measured in this version",
)
check_caption_accuracy = _human(
    15,
    "caption_accuracy",
    "captions match what is said",
    "needs a transcript comparison and a human read",
)
check_ending_expression = _human(
    16,
    "ending_expression",
    "last frame before the end: mouth closed, gesture settled",
    "needs a human look at the last frames",
)

ALL_CHECKS: tuple[Callable[[Context], CheckResult], ...] = (
    check_format,
    check_duration,
    check_av_alignment,
    check_cut_points,
    check_silences,
    check_ending_breath,
    check_text_equality,
    check_safe_area,
    check_cover_title_band,
    check_loudness,
    check_black_frames,
    check_frozen_frames,
    check_story,
    check_text_over_face,
    check_caption_accuracy,
    check_ending_expression,
)

CHECK_NAMES: tuple[str, ...] = tuple(c.__name__.removeprefix("check_") for c in ALL_CHECKS)
