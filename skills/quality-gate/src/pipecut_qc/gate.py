"""Runs all checks on one video and collects the results."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from . import __version__, media
from .checks import ALL_CHECKS, CHECK_NAMES, FAIL, CheckResult, Context, Failure
from .errors import MediaError, PipeCutError
from .metadata import Metadata
from .style import FORMATS, Style


@dataclass
class GateResult:
    video: str
    format: str
    style_name: str
    duration_s: float
    checks: list[CheckResult]
    notes: list[str] = field(default_factory=list)

    @property
    def result(self) -> str:
        return "FAIL" if any(c.status == FAIL for c in self.checks) else "PASS"

    def get(self, name: str) -> CheckResult:
        for c in self.checks:
            if c.name == name:
                return c
        raise KeyError(name)

    def to_dict(self) -> dict[str, object]:
        return {
            "tool": "pipecut-qc",
            "version": __version__,
            "video": self.video,
            "format": self.format,
            "style": self.style_name,
            "duration_s": round(self.duration_s, 3),
            "result": self.result,
            "checks": [c.to_dict() for c in self.checks],
            "notes": self.notes,
        }


def run_gate(
    video: Path,
    *,
    fmt: str = "cut",
    style: Style | None = None,
    meta: Metadata | None = None,
    tools: media.Tools | None = None,
    only: Iterable[str] | None = None,
) -> GateResult:
    """Run the quality gate. ``only`` restricts the run to the named checks (by name)."""
    if fmt not in FORMATS:
        raise PipeCutError(f"unknown format '{fmt}' (use one of: {', '.join(FORMATS)})")
    if not video.is_file():
        raise MediaError(f"video not found: {video.name}")
    style = style or Style()
    meta = meta or Metadata()
    tools = tools or media.find_tools()
    selected = set(only) if only is not None else None
    if selected is not None:
        unknown = selected - set(CHECK_NAMES)
        if unknown:
            raise PipeCutError(f"unknown check(s): {', '.join(sorted(unknown))}")
    info = media.probe(tools, video)
    ctx = Context(video=video, fmt=fmt, style=style, meta=meta, tools=tools, info=info)
    results: list[CheckResult] = []
    for idx, (name, check) in enumerate(zip(CHECK_NAMES, ALL_CHECKS, strict=True), start=1):
        if selected is not None and name not in selected:
            continue
        try:
            results.append(check(ctx))
        except PipeCutError as exc:
            results.append(
                CheckResult(idx, name, FAIL, "measurement", "", (Failure(0.0, f"could not measure: {exc}"),))
            )
    notes = list(ctx.notes)
    if style.ignored_sections:
        notes.append("style sections not used by the quality gate: " + ", ".join(style.ignored_sections))
    return GateResult(video.name, fmt, style.name, info.duration, results, notes)
