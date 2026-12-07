"""report.md and report.json writers."""

from __future__ import annotations

import json
from pathlib import Path

from .gate import GateResult


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def to_markdown(r: GateResult) -> str:
    lines = [
        f"# PipeCut quality gate: {_cell(r.video)}",
        "",
        f"**Result: {r.result}** · format `{r.format}` · {r.duration_s:.2f} s · style `{_cell(r.style_name)}`",
        "",
        "| # | Check | Status | Value | Rule | Failures (time in video) and notes |",
        "|---|---|---|---|---|---|",
    ]
    for c in r.checks:
        parts = [f"{f.t:.2f} s: {_cell(f.detail)}" for f in c.failures]
        if c.note:
            parts.append(f"_{_cell(c.note)}_")
        lines.append(
            f"| {c.id} | {c.name} | **{c.status}** | {_cell(c.value)} | {_cell(c.rule)} | {'<br>'.join(parts) or '-'} |"
        )
    if r.notes:
        lines += ["", "Notes:", *[f"- {_cell(n)}" for n in r.notes]]
    lines += [
        "",
        "NOT_APPLICABLE means the item was not measured (missing metadata, rule does not apply to this format, "
        "or it needs human judgment). Review those items by hand.",
    ]
    return "\n".join(lines) + "\n"


def write_reports(r: GateResult, out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    md = out_dir / "report.md"
    js = out_dir / "report.json"
    md.write_text(to_markdown(r), encoding="utf-8")
    js.write_text(json.dumps(r.to_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return md, js
