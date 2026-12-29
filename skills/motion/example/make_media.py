"""Generate the synthetic media of the motion example (ffmpeg only; nothing is downloaded).

Writes ``public/base.mp4`` (split screen, full camera, split screen, with hard cuts at 4 s and 7 s) and
``public/slow.mp4`` (a "replay" that is already slowed down) next to this skill's ``package.json``.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

PUBLIC = Path(__file__).resolve().parents[1] / "public"
SPLIT_Y = 768  # where the lower panel starts
CLIP_HEIGHT = 602  # a whole 16:9 clip at full width; the rest of the panel is the footer
ENCODE = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-an"]


def split_graph(camera: str, clip: str, seconds: float, label: str) -> str:
    return (
        f"{camera}=s=1080x{SPLIT_Y}:r=30:d={seconds},format=yuv420p,setsar=1[{label}cam];"
        f"{clip}=s=1080x{CLIP_HEIGHT}:r=30:d={seconds},format=yuv420p,setsar=1,"
        f"pad=1080:{1920 - SPLIT_Y}:0:0:black[{label}clip];"
        f"[{label}cam][{label}clip]vstack[{label}]"
    )


def base_graph() -> str:
    return ";".join(
        [
            split_graph("testsrc2", "testsrc", 4, "a"),
            "testsrc2=s=1080x1920:r=30:d=3,format=yuv420p,setsar=1,hue=h=90[b]",
            split_graph("testsrc2", "testsrc", 2, "c"),
            "[a][b][c]concat=n=3:v=1[v]",
        ]
    )


def slow_graph() -> str:
    # In a real edit: setpts=2*PTS on a 60 fps recording. Here a pattern in the lower panel stands in for it.
    return (
        f"testsrc=s=1080x{CLIP_HEIGHT}:r=60:d=1,setpts=2*PTS,fps=30,format=yuv420p,setsar=1,"
        f"negate,pad=1080:1920:0:{SPLIT_Y}:black[v]"
    )


def main() -> int:
    ffmpeg = os.environ.get("PIPECUT_FFMPEG") or shutil.which("ffmpeg")
    if not ffmpeg:
        print("ffmpeg not found (install it or set PIPECUT_FFMPEG)", file=sys.stderr)
        return 2
    PUBLIC.mkdir(exist_ok=True)
    for name, graph in (("base.mp4", base_graph()), ("slow.mp4", slow_graph())):
        cmd = [ffmpeg, "-y", "-v", "error", "-filter_complex", graph, "-map", "[v]", *ENCODE, str(PUBLIC / name)]
        subprocess.run(cmd, check=True)
        print(f"wrote public/{name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
