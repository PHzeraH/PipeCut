"""Thin wrappers around ffprobe/ffmpeg. Every measurement runs ffmpeg as a separate program."""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
from array import array
from dataclasses import dataclass
from pathlib import Path

from .errors import MediaError, ToolNotFoundError

_TIMEOUT_S = 900
# Detectors run on a downscaled copy of the picture: same result, much less CPU.
_ANALYSIS_WIDTH = 270


@dataclass(frozen=True)
class Tools:
    ffmpeg: str
    ffprobe: str


def project_ffmpeg_dirs() -> list[Path]:
    """Folders where the bootstrap puts its pinned FFmpeg build (``.pipecut/tools/ffmpeg``).

    Looked up next to the PipeCut checkout this package lives in, and in the current folder.
    """
    roots: list[Path] = []
    here = Path(__file__).resolve()
    if len(here.parents) > 3:
        roots.append(here.parents[3])  # <repo>/skills/quality-gate/src/pipecut_qc/media.py
    roots.append(Path.cwd())
    out: list[Path] = []
    for root in roots:
        d = root / ".pipecut" / "tools" / "ffmpeg"
        if d.is_dir() and d not in out:
            out.append(d)
    return out


def _project_tool(name: str) -> str | None:
    exe = f"{name}.exe" if os.name == "nt" else name
    for d in project_ffmpeg_dirs():
        for candidate in sorted(d.rglob(exe)):
            if candidate.is_file():
                return str(candidate)
    return None


def find_tools(ffmpeg: str | None = None, ffprobe: str | None = None) -> Tools:
    """Locate ffmpeg/ffprobe: explicit argument, then PIPECUT_FFMPEG/PIPECUT_FFPROBE, then PATH,
    then the build the bootstrap installed inside the project (``.pipecut/tools/ffmpeg``)."""
    ff = ffmpeg or os.environ.get("PIPECUT_FFMPEG") or shutil.which("ffmpeg") or _project_tool("ffmpeg")
    fp = ffprobe or os.environ.get("PIPECUT_FFPROBE") or shutil.which("ffprobe") or _project_tool("ffprobe")
    missing = [name for name, p in (("ffmpeg", ff), ("ffprobe", fp)) if not p]
    if missing or ff is None or fp is None:
        raise ToolNotFoundError(
            f"{' and '.join(missing)} not found. Install FFmpeg (see INSTALL.md), put it on PATH, "
            "or pass --ffmpeg/--ffprobe (or set PIPECUT_FFMPEG/PIPECUT_FFPROBE)."
        )
    for name, p in (("ffmpeg", ff), ("ffprobe", fp)):
        if (os.sep in p or "/" in p) and not Path(p).is_file():
            raise ToolNotFoundError(f"{name} not found at the given path ({Path(p).name})")
    return Tools(ff, fp)


def _run(cmd: list[str]) -> subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run(cmd, capture_output=True, timeout=_TIMEOUT_S, check=False)
    except (FileNotFoundError, PermissionError, OSError) as exc:
        raise ToolNotFoundError(f"could not start {Path(cmd[0]).name}: {exc.strerror or exc}") from None
    except subprocess.TimeoutExpired:
        raise MediaError(f"{Path(cmd[0]).name} did not finish within {_TIMEOUT_S} s") from None


def _text(data: bytes) -> str:
    return data.decode("utf-8", errors="replace")


def _first_error_line(stderr: bytes) -> str:
    lines = [ln.strip() for ln in _text(stderr).splitlines() if ln.strip()]
    return lines[-1] if lines else "unknown error"


@dataclass(frozen=True)
class ProbeInfo:
    duration: float
    width: int
    height: int
    pix_fmt: str
    color_space: str
    color_primaries: str
    color_transfer: str
    fps: float
    video_start: float
    video_duration: float | None
    has_audio: bool
    audio_start: float | None
    audio_duration: float | None


def _float(value: object, default: float | None = None) -> float | None:
    try:
        return float(str(value))
    except (TypeError, ValueError):
        return default


def _rate(text: str) -> float:
    if "/" in text:
        num, _, den = text.partition("/")
        n, d = _float(num, 0.0) or 0.0, _float(den, 0.0) or 0.0
        return n / d if d else 0.0
    return _float(text, 0.0) or 0.0


def probe(tools: Tools, path: Path) -> ProbeInfo:
    r = _run([tools.ffprobe, "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)])
    if r.returncode != 0:
        raise MediaError(f"could not read {path.name} as a video: {_first_error_line(r.stderr)}")
    try:
        data = json.loads(_text(r.stdout) or "{}")
    except json.JSONDecodeError:
        raise MediaError(f"ffprobe returned unreadable output for {path.name}") from None
    streams = data.get("streams") or []
    video = next(
        (s for s in streams if s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic")),
        None,
    )
    if video is None:
        raise MediaError(f"{path.name} has no video stream")
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fmt = data.get("format") or {}
    duration = _float(fmt.get("duration")) or _float(video.get("duration")) or 0.0
    if duration <= 0:
        raise MediaError(f"{path.name}: could not determine the duration")
    fps = _rate(str(video.get("avg_frame_rate") or "")) or _rate(str(video.get("r_frame_rate") or ""))
    return ProbeInfo(
        duration=duration,
        width=int(video.get("width") or 0),
        height=int(video.get("height") or 0),
        pix_fmt=str(video.get("pix_fmt") or ""),
        color_space=str(video.get("color_space") or ""),
        color_primaries=str(video.get("color_primaries") or ""),
        color_transfer=str(video.get("color_transfer") or ""),
        fps=fps,
        video_start=_float(video.get("start_time"), 0.0) or 0.0,
        video_duration=_float(video.get("duration")),
        has_audio=audio is not None,
        audio_start=_float(audio.get("start_time"), 0.0) if audio else None,
        audio_duration=_float(audio.get("duration")) if audio else None,
    )


def audio_rms_db(tools: Tools, path: Path, sample_rate: int = 16000, window_s: float = 0.01) -> list[float]:
    """RMS level in dBFS for consecutive windows (default 10 ms) of the mono mix."""
    r = _run(
        [tools.ffmpeg, "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(sample_rate), "-f", "s16le", "-"]
    )
    if r.returncode != 0:
        raise MediaError(f"could not decode the audio of {path.name}: {_first_error_line(r.stderr)}")
    samples = array("h")
    samples.frombytes(r.stdout[: len(r.stdout) // 2 * 2])
    if sys.byteorder == "big":
        samples.byteswap()
    n = max(1, int(sample_rate * window_s))
    full_scale = 32768.0**2
    out: list[float] = []
    for i in range(0, len(samples) - n + 1, n):
        chunk = samples[i : i + n]
        mean_square = sum(x * x for x in chunk) / n
        out.append(10.0 * math.log10(mean_square / full_scale + 1e-18))
    return out


@dataclass(frozen=True)
class Loudness:
    integrated_lufs: float | None
    true_peak_dbtp: float | None


_NUM = r"(-?inf|-?\d+(?:\.\d+)?)"


def loudness(tools: Tools, path: Path) -> Loudness:
    """Integrated loudness (EBU R128) and true peak, from ffmpeg's ebur128 filter."""
    r = _run(
        [
            tools.ffmpeg,
            "-hide_banner",
            "-nostats",
            "-i",
            str(path),
            "-vn",
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ]
    )
    if r.returncode != 0:
        raise MediaError(f"could not measure loudness: {_first_error_line(r.stderr)}")
    err = _text(r.stderr)
    summary = err[err.rfind("Summary:") :] if "Summary:" in err else err
    i_match = re.search(rf"I:\s+{_NUM}\s+LUFS", summary)
    p_match = re.search(rf"Peak:\s+{_NUM}\s+dBFS", summary)
    return Loudness(
        integrated_lufs=float(i_match.group(1)) if i_match else None,
        true_peak_dbtp=float(p_match.group(1)) if p_match else None,
    )


def _filter_log(tools: Tools, path: Path, vf: str | None = None, af: str | None = None) -> str:
    cmd = [tools.ffmpeg, "-hide_banner", "-nostats", "-i", str(path)]
    if vf is not None:
        cmd += ["-an", "-vf", vf]
    if af is not None:
        cmd += ["-vn", "-af", af]
    cmd += ["-f", "null", "-"]
    r = _run(cmd)
    if r.returncode != 0:
        raise MediaError(f"ffmpeg analysis failed: {_first_error_line(r.stderr)}")
    return _text(r.stderr)


def black_segments(
    tools: Tools, path: Path, min_duration_s: float, pixel_threshold: float
) -> list[tuple[float, float]]:
    log = _filter_log(
        tools, path, vf=f"scale={_ANALYSIS_WIDTH}:-2,blackdetect=d={min_duration_s}:pix_th={pixel_threshold}"
    )
    return [(float(a), float(b)) for a, b in re.findall(r"black_start:\s*([\d.]+)\s+black_end:\s*([\d.]+)", log)]


def frozen_segments(
    tools: Tools, path: Path, noise: float, min_duration_s: float, duration: float
) -> list[tuple[float, float]]:
    log = _filter_log(tools, path, vf=f"scale={_ANALYSIS_WIDTH}:-2,freezedetect=n={noise}:d={min_duration_s}")
    starts = [float(x) for x in re.findall(r"freeze_start:\s*([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"freeze_end:\s*([\d.]+)", log)]
    return [(s, ends[i] if i < len(ends) else duration) for i, s in enumerate(starts)]


def silent_segments(
    tools: Tools, path: Path, threshold_db: float, min_duration_s: float, duration: float
) -> list[tuple[float, float]]:
    log = _filter_log(tools, path, af=f"silencedetect=n={threshold_db}dB:d={min_duration_s}")
    starts = [float(x) for x in re.findall(r"silence_start:\s*(-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([\d.]+)", log)]
    return [(max(0.0, s), ends[i] if i < len(ends) else duration) for i, s in enumerate(starts)]
