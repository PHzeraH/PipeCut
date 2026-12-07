"""The repository must not contain personal paths, e-mail addresses, secrets or media files."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TEXT_SUFFIXES = {".md", ".py", ".ps1", ".sh", ".json", ".yaml", ".yml", ".toml", ".txt", ""}
SKIP_DIRS = {
    ".git",
    ".venv",
    ".pipecut",
    "node_modules",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "__pycache__",
    "docs-draft",
}
MEDIA = {
    ".mp4",
    ".mov",
    ".mkv",
    ".webm",
    ".wav",
    ".mp3",
    ".m4a",
    ".png",
    ".jpg",
    ".jpeg",
    ".onnx",
    ".pt",
    ".bin",
    ".exe",
    ".dll",
    ".zip",
}

PATTERNS = {
    "absolute Windows path": re.compile(r"\b[A-Z]:(?:\\\\|\\|/)[A-Za-z0-9 ._-]{2,}"),
    "home folder path": re.compile(r"(?:\\|/)(?:Users|home)(?:\\|/)[A-Za-z0-9._-]+(?:\\|/)", re.IGNORECASE),
    "e-mail address": re.compile(r"[A-Za-z0-9._%+-]+@(?!localhost\b)[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "API key": re.compile(r"\b(?:sk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|hf_[A-Za-z0-9]{30,})"),
}
ALLOWED: dict[str, set[str]] = {}


def _files() -> list[Path]:
    try:
        out = subprocess.run(
            ["git", "ls-files", "-co", "--exclude-standard"], cwd=REPO, capture_output=True, text=True, check=True
        ).stdout
        files = [REPO / line for line in out.splitlines() if line]
    except (OSError, subprocess.CalledProcessError):
        files = [p for p in REPO.rglob("*") if p.is_file()]
    return [p for p in files if p.exists() and not (set(p.relative_to(REPO).parts) & SKIP_DIRS)]


def test_no_personal_paths_emails_or_keys() -> None:
    hits = []
    for path in _files():
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for label, pattern in PATTERNS.items():
            for m in pattern.finditer(text):
                if m.group(0) in ALLOWED.get(label, set()):
                    continue
                hits.append(f"{path.relative_to(REPO)}: {label}: {m.group(0)!r}")
    assert not hits, "\n".join(hits)


def test_no_media_models_or_binaries() -> None:
    found = [str(p.relative_to(REPO)) for p in _files() if p.suffix.lower() in MEDIA]
    assert not found, found
