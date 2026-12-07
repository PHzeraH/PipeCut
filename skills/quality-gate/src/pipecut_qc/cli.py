"""Command line: pipecut-qc <video> [--style S] [--format cut|news] [--meta M] [--out DIR]."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__, media
from .errors import PipeCutError
from .gate import run_gate
from .metadata import load_metadata
from .report import write_reports
from .style import FORMATS, load_style

EXIT_PASS, EXIT_FAIL, EXIT_ERROR = 0, 1, 2


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="pipecut-qc",
        description="Measurable quality checks for a finished vertical video. "
        "Writes report.md and report.json. Exit code: 0 PASS, 1 FAIL, 2 error.",
    )
    p.add_argument("video", type=Path, help="video file to check")
    p.add_argument("--style", type=Path, help="style guide YAML (default: built-in values)")
    p.add_argument("--format", dest="fmt", choices=FORMATS, default="cut", help="video format (default: cut)")
    p.add_argument("--meta", type=Path, help="metadata JSON (edit points, words, titles, text boxes)")
    p.add_argument("--out", type=Path, help="report folder (default: <video name>_qc next to the video)")
    p.add_argument("--ffmpeg", help="path to ffmpeg (default: PIPECUT_FFMPEG or PATH)")
    p.add_argument("--ffprobe", help="path to ffprobe (default: PIPECUT_FFPROBE or PATH)")
    p.add_argument("--quiet", action="store_true", help="print only the result line")
    p.add_argument("--debug", action="store_true", help="show the full traceback on unexpected errors")
    p.add_argument("--version", action="version", version=f"pipecut-qc {__version__}")
    return p


def _safe_console() -> None:
    """Never crash on consoles that cannot print some characters (for example cp1252)."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(errors="replace")


def main(argv: list[str] | None = None) -> int:
    _safe_console()
    args = build_parser().parse_args(argv)
    try:
        style = load_style(args.style)
        meta = load_metadata(args.meta)
        tools = media.find_tools(args.ffmpeg, args.ffprobe)
        result = run_gate(args.video, fmt=args.fmt, style=style, meta=meta, tools=tools)
        out = args.out or args.video.with_name(args.video.stem + "_qc")
        md, _ = write_reports(result, out)
    except PipeCutError as exc:
        print(f"pipecut-qc: error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    except KeyboardInterrupt:
        print("pipecut-qc: interrupted", file=sys.stderr)
        return EXIT_ERROR
    except Exception as exc:
        if args.debug:
            raise
        print(
            f"pipecut-qc: unexpected error ({type(exc).__name__}: {exc}). Re-run with --debug and report it.",
            file=sys.stderr,
        )
        return EXIT_ERROR
    print(f"{result.result}  {md}")
    if not args.quiet:
        for c in result.checks:
            first = f"  <- {c.failures[0].t:.2f} s {c.failures[0].detail}" if c.failures else ""
            print(f"{c.id:>2} {c.name:<18} {c.status:<15} {c.value}{first}")
    return EXIT_PASS if result.result == "PASS" else EXIT_FAIL


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
