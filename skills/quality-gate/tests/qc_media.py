"""Synthetic media for the quality-gate tests.

Every clip is generated with ffmpeg at test time (test pattern + sine tones), short and small
to keep the CPU light. Nothing from real recordings is used.
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
from collections.abc import Sequence
from pathlib import Path

from pipecut_qc import media

FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")

# The real defaults ask for 90–175 s; the tests use short clips, so durations are relaxed here.
TEST_STYLE_DICT: dict[str, object] = {
    "name": "test",
    "durations_s": {"cut": [2, 6], "news": [0, 6]},
}

TONE = "0.3*sin(2*PI*440*t)"


def _ffmpeg(args: Sequence[str]) -> None:
    assert FFMPEG is not None
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


class Maker:
    """Builds synthetic clips in a temporary folder."""

    def __init__(self, folder: Path, tools: media.Tools) -> None:
        self.folder = folder
        self.tools = tools

    def clip(
        self,
        name: str,
        *,
        dur: float = 4.0,
        size: tuple[int, int] = (216, 384),
        audio: str | None = TONE,
        audio_dur: float | None = None,
        audio_offset: float = 0.0,
        vf: str | None = None,
        pix_fmt: str = "yuv420p",
        bt709: bool = True,
        gain_db: float = 0.0,
    ) -> Path:
        key = repr((dur, size, audio, audio_dur, audio_offset, vf, pix_fmt, bt709, gain_db))
        stem, _, ext = name.rpartition(".")
        out = self.folder / f"{stem}_{hashlib.sha256(key.encode()).hexdigest()[:8]}.{ext}"
        if out.exists():
            return out
        w, h = size
        args = ["-f", "lavfi", "-i", f"testsrc2=size={w}x{h}:rate=30:duration={dur}"]
        if audio is not None:
            if audio_offset:
                args += ["-itsoffset", str(audio_offset)]
            args += ["-f", "lavfi", "-i", f"aevalsrc=exprs='{audio}':sample_rate=48000:duration={audio_dur or dur}"]
        args += ["-map", "0:v"]
        if audio is not None:
            args += ["-map", "1:a", "-c:a", "aac", "-b:a", "128k", "-ac", "2"]
            if gain_db:
                args += ["-af", f"volume={gain_db}dB"]
        if vf:
            args += ["-vf", vf]
        args += ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "35", "-g", "30", "-pix_fmt", pix_fmt]
        if bt709:
            args += ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
        args.append(str(out))
        _ffmpeg(args)
        return out

    def at_loudness(self, src: Path, name: str, target_lufs: float) -> Path:
        """Copy ``src`` with the audio gain adjusted so it measures ``target_lufs``."""
        out = self.folder / name
        if out.exists():
            return out
        current = src
        for i in range(2):  # AAC changes the level slightly; a second pass settles it
            measured = media.loudness(self.tools, current).integrated_lufs
            assert measured is not None
            step = self.folder / f"{name}.pass{i}.mp4"
            _ffmpeg(
                [
                    "-i",
                    str(current),
                    "-c:v",
                    "copy",
                    "-af",
                    f"volume={target_lufs - measured:.3f}dB",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "192k",
                    str(step),
                ]
            )
            current = step
        current.replace(out)
        return out
