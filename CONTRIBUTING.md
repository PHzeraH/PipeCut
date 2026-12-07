# Contributing

Thanks for your interest in PipeCut.

## Before you start
- PipeCut is **source-available under PolyForm Noncommercial 1.0.0**, not open source. By
  contributing you agree that your contribution is licensed under the same terms and that the
  maintainer may also offer it under a commercial license (see [COMMERCIAL.md](COMMERCIAL.md)).
- Open an issue first for anything larger than a small fix, so we can agree on the approach.

## Ground rules
- **No media, models or binaries in the repository.** Tests generate synthetic media with ffmpeg
  at test time. No recordings of real people.
- **No personal data**: no names, e-mail addresses, absolute paths, user names, keys or tokens.
  `tests/test_repo_hygiene.py` checks for the common cases.
- **No third-party code** copied into the repository. New tools go into `manifest.lock.json`
  with their official source, pinned version, license and sha256 (or `TO_VERIFY`), and into
  `LICENCAS.md` / `CREDITOS.md`.
- Keep the bootstrap promises (README): project-folder only, no sudo, no telemetry, no remote scripts.

## Development setup

```sh
python -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt     # Windows: .venv\Scripts\python
.venv/bin/python -m ruff check .
.venv/bin/python -m ruff format --check .
.venv/bin/python -m mypy
.venv/bin/python -m pytest
```

FFmpeg (with ffprobe) must be on PATH for the quality-gate tests; without it they are skipped.
Keep test clips short (5 s or less) and small.

## Pull requests
- One topic per pull request; describe what changed and how you tested it.
- Lint, type check and tests must pass on the CI matrix (Windows, macOS, Linux).
- Update `CHANGELOG.md` under "Unreleased".
