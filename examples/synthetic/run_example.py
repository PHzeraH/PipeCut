"""PipeCut worked example: from a raw recording to a checked vertical video.

Everything is synthetic and generated on your machine with FFmpeg (a moving test pattern and a
tone that stands in for speech), so the example needs no download and contains no real person.

Steps:
  1. "Raw recording": 150 s, landscape 1920x1080, quiet audio (like a capture straight from a stream).
  2. BEFORE: a naive vertical cut (crop only). It keeps the wrong size, no colour tags, the
     original loudness and an ending with no breath after the last sound.
  3. AFTER: the same 100 s cut done right: 1080x1920, yuv420p, BT.709 tags, two-pass loudness
     normalisation to -14 LUFS (peak <= -1 dBTP) and ~1 s of picture after the last sound.
  4. Both go through the quality gate (pipecut_qc). Expected: BEFORE = FAIL, AFTER = PASS.

Run (after the bootstrap):
  Windows:      .venv\\Scripts\\python examples\\synthetic\\run_example.py
  macOS/Linux:  .venv/bin/python examples/synthetic/run_example.py

Outputs go to examples/synthetic/outputs/ (ignored by git). Takes about 1-3 minutes on a laptop CPU.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

from pipecut_qc import media
from pipecut_qc.cli import main as gate

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
STYLE = REPO / "style" / "example.style.yaml"

RAW_S = 150.0  # length of the raw recording
CUT_IN = 20.0  # the "moment" chosen in the raw recording
CUT_S = 100.0  # length of the vertical cut (the example style accepts 90-175 s for cuts)
BREATH_S = 1.0  # picture kept after the last sound, before the end
# A tone with a slow tremolo stands in for continuous speech (always above the -35 dB speech threshold).
VOICE = "0.08*sin(2*PI*220*t)*(0.6+0.4*sin(2*PI*3*t))"


def run(tools: media.Tools, args: list[str]) -> str:
    r = subprocess.run([tools.ffmpeg, "-hide_banner", "-y", *args], capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        sys.exit(f"ffmpeg failed: {r.stderr.strip().splitlines()[-1] if r.stderr.strip() else r.returncode}")
    return r.stderr


def make_raw(tools: media.Tools, out: Path) -> None:
    run(tools, [
        "-f", "lavfi", "-i", f"testsrc2=size=1920x1080:rate=30:duration={RAW_S}",
        "-f", "lavfi", "-i", f"aevalsrc=exprs='{VOICE}':sample_rate=48000:duration={RAW_S}",
        "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "30",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-ac", "2", str(out),
    ])  # fmt: skip


def make_before(tools: media.Tools, raw: Path, out: Path) -> None:
    """The naive cut: crop the centre to 9:16 and stop. No scaling, no tags, no loudness, no breath."""
    run(tools, [
        "-ss", str(CUT_IN), "-t", str(CUT_S), "-i", str(raw),
        "-vf", "crop=608:1080", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "30",
        "-pix_fmt", "yuv444p", "-c:a", "aac", "-b:a", "128k", str(out),
    ])  # fmt: skip


def make_after(tools: media.Tools, raw: Path, out: Path) -> None:
    """The right cut: full-size vertical frame, colour tags, loudness to -14 LUFS, breath at the end."""
    sound_end = CUT_S - BREATH_S
    # The last sound ends BREATH_S before the end of the picture: the final stretch is muted. Do not trim and pad it
    # back (atrim + apad): with video in the same command, FFmpeg 8.0.1 on Linux then never finishes.
    af_cut = f"volume=0:enable='gte(t,{sound_end})'"
    vf = "crop=608:1080,scale=1080:1920:flags=lanczos,setsar=1,format=yuv420p"
    base = ["-ss", str(CUT_IN), "-t", str(CUT_S), "-i", str(raw)]
    # pass 1: measure loudness of the cut sound
    log = run(
        tools, [*base, "-vn", "-af", f"{af_cut},loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"]
    )
    m = json.loads(log[log.rindex("{") : log.rindex("}") + 1])
    # pass 2: linear normalisation with the measured values (no dynamic compression)
    ln = (
        f"loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
        f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}"
    )
    run(tools, [
        *base, "-vf", vf, "-af", f"{af_cut},{ln},aresample=48000",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-g", "60",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-t", str(CUT_S), str(out),
    ])  # fmt: skip


def frame(tools: media.Tools, video: Path, out: Path) -> None:
    run(tools, ["-ss", "5", "-i", str(video), "-frames:v", "1", "-vf", "scale=-2:640", str(out)])


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument(
        "--out", type=Path, default=HERE / "outputs", help="output folder (default: examples/synthetic/outputs)"
    )
    a = p.parse_args(argv)
    tools = media.find_tools()
    a.out.mkdir(parents=True, exist_ok=True)
    raw, before, after = a.out / "raw_recording.mp4", a.out / "before_naive_cut.mp4", a.out / "after_pipecut.mp4"
    t0 = time.monotonic()
    for label, fn, args in (
        ("1/4 raw recording (synthetic, 150 s landscape)", make_raw, (raw,)),
        ("2/4 BEFORE: naive crop", make_before, (raw, before)),
        ("3/4 AFTER: vertical cut done right", make_after, (raw, after)),
    ):
        t = time.monotonic()
        print(f"[{label}] ...", flush=True)
        fn(tools, *args)  # type: ignore[operator]
        print(f"    done in {time.monotonic() - t:.0f} s", flush=True)
    frame(tools, before, a.out / "before_frame.png")
    frame(tools, after, a.out / "after_frame.png")
    print("[4/4 quality gate]")
    results = {}
    for name, video in (("before", before), ("after", after)):
        code = gate([str(video), "--style", str(STYLE), "--format", "cut", "--out", str(a.out / f"{name}_qc"),
                     "--ffmpeg", tools.ffmpeg, "--ffprobe", tools.ffprobe])  # fmt: skip
        results[name] = {0: "PASS", 1: "FAIL"}.get(code, "ERROR")
    print(f"\nBEFORE: {results['before']} (expected FAIL)   AFTER: {results['after']} (expected PASS)")
    print(f"Reports: {a.out / 'before_qc' / 'report.md'} and {a.out / 'after_qc' / 'report.md'}")
    print(f"Total time: {time.monotonic() - t0:.0f} s")
    ok = results == {"before": "FAIL", "after": "PASS"}
    if not ok:
        print("Unexpected result: see the reports above.", file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
