# PipeCut

**An agent-driven toolkit for vertical (9:16) video. Install it safely, then check every video before it goes out.**

[![CI](https://github.com/PHzeraH/PipeCut/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/PHzeraH/PipeCut/actions/workflows/ci.yml)
· Version **0.1.0** · [Português](README.pt-BR.md)

> **Source-available, not open source.** PipeCut is licensed under the
> [PolyForm Noncommercial License 1.0.0](LICENSE). Personal, hobby, research, educational and other
> noncommercial use is free. Commercial use needs written permission: see [COMMERCIAL.md](COMMERCIAL.md).

## What PipeCut is

PipeCut is a set of rules, an installer and tools that an AI agent (for example Claude Code) or a person
follows to turn long recordings into vertical short videos, one video at a time, and to **measure** each
video against a written style guide before it is delivered.

Version 0.1 ships the pieces everything else builds on:

| Part | What it does |
|---|---|
| **Bootstrap** (`bootstrap.ps1`, `bootstrap.sh`) | Installs PipeCut's tools **inside the project folder** only. It shows the full plan and every license first, asks before changing anything, downloads only pinned versions from official sources and checks each sha256. `--dry-run`, `doctor` and `uninstall` included. |
| **Quality gate** (`skills/quality-gate`, `pipecut_qc`) | Checks any finished vertical video and writes `report.md` + `report.json`: 12 measured checks (format, duration, audio/video alignment, edit points, pauses, ending breath, title = cover = folder text, safe area, cover title band, loudness, black frames, frozen frames) and 4 items flagged for a human look. Every failure has a timestamp. |
| **Worked example** (`examples/synthetic`) | From a raw recording to a checked vertical video, with a *before* (naive crop, fails) and an *after* (done right, passes). Synthetic media generated on your machine. |
| **Agent rules** (`CLAUDE.md`) | What an agent may and may not do on your machine: consent, files, privacy, one video at a time. |

What comes next (transcription, cutting, captions, motion titles, moment selection, a local dashboard)
is listed in the [roadmap](docs/roadmap.md). Nothing in this repository is half-built: if it is here, it works and is tested.

## Quick start

Full, step-by-step guide (each step says what it downloads, what it creates, how to verify and how to undo):
**[INSTALL.md](INSTALL.md)**.

You need **Python 3.11+** and **Git**. FFmpeg is needed too: on Windows the bootstrap can download a pinned
build into the project folder; on macOS and Linux install it yourself (`brew install ffmpeg`, `sudo apt install ffmpeg`).

**Windows (PowerShell)**

```powershell
git clone https://github.com/PHzeraH/PipeCut.git
cd PipeCut
.\bootstrap.ps1 --dry-run        # shows the plan; changes nothing
.\bootstrap.ps1                  # asks before installing anything
.\.venv\Scripts\python examples\synthetic\run_example.py
.\.venv\Scripts\python -m pipecut_qc path\to\your_video.mp4 --style style\example.style.yaml
```

**macOS / Linux**

```sh
git clone https://github.com/PHzeraH/PipeCut.git
cd PipeCut
sh bootstrap.sh --dry-run
sh bootstrap.sh
.venv/bin/python examples/synthetic/run_example.py
.venv/bin/python -m pipecut_qc path/to/your_video.mp4 --style style/example.style.yaml
```

The gate prints `PASS` or `FAIL` and the report path. Exit code `0` = PASS, `1` = FAIL, `2` = error.

### With an AI agent

Open the folder in Claude Code (or another agent) and ask it to *"follow INSTALL.md"*. The agent reads
[`CLAUDE.md`](CLAUDE.md): it must show you the plan and the licenses and wait for your "yes" before installing,
and it never uses administrator rights, never changes PATH and never sends your files anywhere.

## Example report

```
FAIL  examples/synthetic/outputs/before_qc/report.md
 1 format         FAIL  608x1080 yuv444p untagged     expected 1080x1920, yuv420p, bt709
 6 ending_breath  FAIL  0.00 s                        expected 0.8–1.2 s after the last word
10 loudness       FAIL  -29.4 LUFS                    expected -14 ±0.5 LUFS, peak ≤ -1 dBTP
PASS  examples/synthetic/outputs/after_qc/report.md
```

All numbers come from the style guide ([`style/example.style.yaml`](style/example.style.yaml)): copy it and change them.

## Promises

- **Project folder only.** Everything goes into `.venv/` and `.pipecut/` inside the PipeCut folder.
  No administrator rights, no `sudo`, no change to PATH, shell profiles or global settings.
- **Pinned and verified.** Downloads only from the official hosts listed in `manifest.lock.json`, at pinned versions,
  checked against their sha256 before use. Unverified items are refused unless you explicitly pass `--allow-unverified`.
- **You see everything first.** The plan, every command, URL, folder and license is printed before anything changes.
- **Private.** No telemetry, no uploads, no analytics. No remote script is ever downloaded and executed.
- **Easy to remove.** `uninstall` deletes `.venv/` and `.pipecut/` and nothing else.

## Third-party software

This repository contains **no third-party code, models or binaries**. The bootstrap downloads each tool from its
author, on your machine, under its author's license, and records your acceptance. See [LICENCAS.md](LICENCAS.md)
(licenses, with the points that need attention) and [CREDITOS.md](CREDITOS.md) (credits).

## Documentation

| Topic | Where |
|---|---|
| Install, verify, undo | [INSTALL.md](INSTALL.md) |
| Quality gate: checks, options, metadata | [skills/quality-gate/SKILL.md](skills/quality-gate/SKILL.md) |
| Worked example | [examples/README.md](examples/README.md) |
| Style guide format | [style/example.style.yaml](style/example.style.yaml) |
| How the bootstrap works | [docs/bootstrap.md](docs/bootstrap.md) |
| Rules for AI agents | [CLAUDE.md](CLAUDE.md) |
| Roadmap | [docs/roadmap.md](docs/roadmap.md) |
| Contributing, security, conduct | [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) |
| Changes per version | [CHANGELOG.md](CHANGELOG.md) |

## License

[PolyForm Noncommercial 1.0.0](LICENSE). For commercial use, see [COMMERCIAL.md](COMMERCIAL.md).
