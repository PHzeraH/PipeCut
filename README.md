# PipeCut

**An agent-driven toolkit for vertical (9:16) video. Install it safely, then check every video before it goes out.**

[![CI](https://github.com/PHzeraH/PipeCut/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/PHzeraH/PipeCut/actions/workflows/ci.yml)
· Version **0.1.0** · [Português](README.pt-BR.md)

> **Source-available, not open source.** PipeCut is licensed under the
> [PolyForm Noncommercial License 1.0.0](LICENSE). Personal, hobby, research, educational and other
> noncommercial use is free. Commercial use needs written permission: see [COMMERCIAL.md](COMMERCIAL.md).

**On this page:**
[What it is](#what-pipecut-is) ·
[Where the project stands](#where-the-project-stands) ·
[How it works](#how-it-works) ·
[Step by step](#step-by-step) ·
[What the gate checks](#what-the-quality-gate-checks) ·
[Style guide](#your-own-style-guide) ·
[With an AI agent](#using-it-with-an-ai-agent) ·
[Troubleshooting](#troubleshooting) ·
[Promises](#promises)

---

## What PipeCut is

Anyone who turns streams, podcasts or long recordings into short vertical videos (Reels, Shorts, TikTok)
keeps hitting the same mistakes: wrong size, low volume, an edit in the middle of a word, an abrupt ending,
text on top of the app's buttons, a black or frozen picture in the middle.

PipeCut turns those rules into **measured numbers**. It is a set of:

- **written rules**: a YAML style guide and the rules an AI agent follows;
- **a safe installer** that puts everything inside the project folder only;
- **tools** that an AI agent (for example Claude Code) or a person uses to produce short vertical videos,
  **one video at a time**, and to **check every video** before it is delivered.

The core idea: **no video goes out without passing the quality gate.** The gate measures the finished video,
says `PASS` or `FAIL` and points to the exact second of each problem.

## Where the project stands

**Version 0.1.0: the foundation.** Only what works and is tested goes into the repository.

| Part | Status | What it does |
|---|---|---|
| **Installer** (`bootstrap.ps1`, `bootstrap.sh`) | ✅ done | Installs the tools **inside the project folder** only. Shows the plan and every license first, asks before changing anything, downloads only pinned versions from official sources and checks every file's sha256. Includes `--dry-run`, `doctor` and `uninstall`. |
| **Quality gate** (`pipecut_qc`) | ✅ done | Checks a finished vertical video: 12 measured checks and 4 items for a human look. Writes `report.md` and `report.json`. |
| **Worked example** (`examples/synthetic`) | ✅ done | Generates a synthetic "raw recording", makes a **wrong** cut (fails) and a **right** one (passes) and runs the gate on both. |
| **Agent rules** (`CLAUDE.md`) | ✅ done | What an AI agent may and may not do on your machine. |
| **Tests and CI** | ✅ done | Tests with synthetic media; CI on Windows, macOS and Linux, including an install from scratch. |
| **Motion** (`skills/motion`) | 🧩 components ready, in development for 0.2 | Word-by-word captions, split-screen/full-camera switch with sound, slow replay and the [clip-reaction layout](docs/layouts/clip-reaction.md), as Remotion components. |
| Source check, transcription, moment selection, cutting, motion titles, dashboard | 🔜 version 0.2 | Planned in the [roadmap](docs/roadmap.md). |

In short: **today PipeCut installs its tools and checks finished videos**, made in any editor
(Premiere, CapCut, DaVinci, ffmpeg...). The movement components are ready for people who render with code.
Automatic editing is the next step.

## How it works

```
  long recording ──► [0.2: check source → transcribe → pick a moment → cut → caption]
                                                                              │
  finished vertical video (from any editor) ◄─────────────────────────────────┘
          │
          ▼
  ┌─────────────────────────┐     reads the numbers in the style guide (style/*.style.yaml)
  │  quality gate           │◄─── and, if given, the video's metadata (edits, words, titles)
  │  (pipecut_qc)           │
  └───────────┬─────────────┘
              ▼
   report.md + report.json   ──►  PASS: ready to deliver
                                  FAIL: fix what the report points to and run it again
```

1. **The installer** (`bootstrap`) creates `.venv/` (Python) and `.pipecut/` (tools, such as FFmpeg on
   Windows). It touches nothing outside the project folder.
2. **The style guide** (`style/example.style.yaml`) holds the rules as numbers: 1080x1920, −14 LUFS,
   0.8–1.2 s of picture after the last word, cover title between 58% and 72% of the height...
3. **The gate** (`pipecut_qc`) uses FFmpeg to measure the video and compares each value with the guide.
   It **never changes the video**: it only reads it and writes the report.
4. **The report** gives the result of every item, with the measured value, the rule and the exact second of every failure.

### Repository layout

| Folder / file | What is in it |
|---|---|
| `bootstrap.ps1`, `bootstrap.sh`, `bootstrap/` | The installer (Windows and macOS/Linux; the same logic, in Python) |
| `manifest.lock.json` | What can be installed: version, official address, license and sha256 |
| `skills/quality-gate/` | The quality gate (`pipecut_qc`), its documentation (`SKILL.md`) and tests |
| `skills/motion/` | Captions, transitions, slow replay and footer (Remotion), with an example |
| `style/example.style.yaml` | Example style guide: copy it and change the numbers |
| `templates/metadata.example.json` | Template for a video's optional metadata |
| `examples/synthetic/` | Worked example, before and after |
| `CLAUDE.md` | Rules for AI agents |
| `docs/` | How the installer works, layouts and the roadmap |
| `tests/`, `.github/` | Repository tests and CI |

## Step by step

The detailed install guide (what each step downloads, what it creates, how to verify it and how to undo it) is
**[INSTALL.md](INSTALL.md)**. Here is the short path, from nothing to checking your own video.

### 1. Install what PipeCut needs

- **Python 3.11 or newer** ([python.org](https://www.python.org/downloads/)). On Windows, tick "Add python.exe to PATH".
- **Git** ([git-scm.com](https://git-scm.com/downloads)).
- **FFmpeg**:
  - Windows: nothing to do, the installer downloads a pinned build into the project folder;
  - macOS: `brew install ffmpeg`;
  - Linux: `sudo apt install ffmpeg` (or your distribution's package manager).

### 2. Get the project

```sh
git clone https://github.com/PHzeraH/PipeCut.git
cd PipeCut
```

### 3. Look at the plan before installing (changes nothing)

```powershell
.\bootstrap.ps1 --dry-run          # Windows (PowerShell)
```
```sh
sh bootstrap.sh --dry-run          # macOS / Linux
```

You see everything it would do: every download with its address and license, every command and every folder.

### 4. Install

```powershell
.\bootstrap.ps1                    # Windows
```
```sh
sh bootstrap.sh                    # macOS / Linux
```

It asks before installing and asks you to accept each license. Running it again is safe: what is already
installed shows as `SKIP`.

### 5. Check that everything is in place

```powershell
.\bootstrap.ps1 doctor             # Windows
```
```sh
sh bootstrap.sh doctor             # macOS / Linux
```

You should see `Project venv: present`, `pipecut-qc: importable` and `PyYAML: 6.0.4`.

### 6. Run the example (recommended: 1–3 minutes, downloads nothing)

```powershell
.\.venv\Scripts\python examples\synthetic\run_example.py       # Windows
```
```sh
.venv/bin/python examples/synthetic/run_example.py             # macOS / Linux
```

Expected result:

```
BEFORE: FAIL (expected FAIL)   AFTER: PASS (expected PASS)
```

The *before* fails on format (608x1080, no colour tags), ending breath (the sound runs to the last frame) and
loudness (about −29 LUFS). The *after* passes every measured check. Videos and reports are in
`examples/synthetic/outputs/`.

### 7. Check your own video

```powershell
.\.venv\Scripts\python -m pipecut_qc path\to\your_video.mp4 --style style\example.style.yaml --format cut
```
```sh
.venv/bin/python -m pipecut_qc path/to/your_video.mp4 --style style/example.style.yaml --format cut
```

- `--format cut`: a highlight cut from a longer recording (default: 90–175 s).
- `--format news`: a presenter video, such as news or a tutorial (up to 90 s, pauses of at most 0.2 s).

The gate prints `PASS` or `FAIL` and the report path. Exit code: `0` = PASS, `1` = FAIL, `2` = error.

### 8. Read the report

The report goes into a `<video name>_qc` folder next to the video (or wherever `--out` says):

```
FAIL  before_qc/report.md
 1 format         FAIL  608x1080 yuv444p untagged     expected 1080x1920, yuv420p, bt709
 6 ending_breath  FAIL  0.00 s                        expected 0.8–1.2 s after the last word
10 loudness       FAIL  -29.4 LUFS                    expected -14 ±0.5 LUFS, peak ≤ -1 dBTP
```

Each line has the measured value, the rule and, on failure, the exact second in the video. Fix it in your editor,
export again and run the gate again. `NOT_APPLICABLE` means the item was not measured: information is missing or
the item needs a human look. The reason is always in the report.

### 9. (Optional) Give it more information to check more items

Some checks need to know where the edits, the words and the text are. Pass a JSON file with `--meta`
(template in [`templates/metadata.example.json`](templates/metadata.example.json)):

```json
{
  "cuts": [12.40, 25.03],
  "words": [{"start": 0.10, "end": 0.42, "text": "hello"}],
  "title": ["LINE ONE", "LINE TWO"],
  "cover_title": ["LINE ONE", "LINE TWO"],
  "folder_name": "LINE ONE LINE TWO",
  "text_boxes": [{"name": "caption", "x0": 200, "y0": 1510, "x1": 880, "y1": 1650, "t": 3.0}],
  "cover_title_box": {"y0": 1180, "y1": 1320, "image_height": 1920}
}
```

```sh
.venv/bin/python -m pipecut_qc video.mp4 --style style/example.style.yaml --meta video.meta.json
```

Every key is optional. Times are seconds in the finished video.

### 10. To remove it

```powershell
.\bootstrap.ps1 uninstall --dry-run   # shows what would be removed
.\bootstrap.ps1 uninstall             # asks, then removes .venv and .pipecut
```
```sh
sh bootstrap.sh uninstall --dry-run
sh bootstrap.sh uninstall
```

Only `.venv/` and `.pipecut/` are removed. Your videos and reports stay.

## What the quality gate checks

| # | Item | Needs | Rule (from the style guide) |
|---|---|---|---|
| 1 | format | - | 1080x1920, yuv420p, BT.709 colour |
| 2 | duration | - | range per format (cut: 90–175 s; presenter: up to 90 s) |
| 3 | av_alignment | - | audio and video start together (±1 frame) and last the same (±0.15 s) |
| 4 | cut_points | `cuts` (+ `words` for cuts) | edit in silence / no word crosses an edit |
| 5 | silences | - | presenter: no pause longer than 0.2 s, except the trailing one |
| 6 | ending_breath | - (`words` makes it exact) | 0.8–1.2 s of picture after the last word |
| 7 | text_equality | two of `title`, `cover_title`, `folder_name` | same text |
| 8 | safe_area | `text_boxes` | text away from the edges and the app's buttons |
| 9 | cover_title_band | `cover_title_box` | cover title centre between 58% and 72% of the height |
| 10 | loudness | - | −14 ±0.5 LUFS, true peak ≤ −1 dBTP |
| 11 | black_frames | - | no black picture of 0.05 s or more (the end is allowed) |
| 12 | frozen_frames | - | no frozen picture of 0.35 s or more (the end is allowed) |
| 13 | story_and_moments | human | every reaction is shown with the moment that caused it |
| 14 | text_over_face | human | nothing over the eyes or mouth |
| 15 | caption_accuracy | human | captions match what is said |
| 16 | ending_expression | human | mouth closed and gesture settled in the last frame |

Items 13 to 16 always come out as `NOT_APPLICABLE`, with the reason, and **never count as passed**:
review them by hand. Details and every option: [skills/quality-gate/SKILL.md](skills/quality-gate/SKILL.md).

## Your own style guide

Copy `style/example.style.yaml`, change the numbers and pass the file with `--style`:

```yaml
loudness:
  integrated_lufs: -14.0       # loudness target
  tolerance_lu: 0.5
  true_peak_max_dbtp: -1.0
durations_s:
  cut: [90, 175]               # accepted length for cuts
  news: [0, 90]                # accepted length for presenter videos
safe_area_px:
  top: 220
  bottom: 250
  right: 140                   # keeps text off the app's buttons in the lower half
```

Missing keys use the example's values. A typo inside a gate section is an error, so no rule is ever switched
off by accident.

## Using it with an AI agent

Open the folder in Claude Code (or another agent) and ask, for example:

> "Follow INSTALL.md and install PipeCut."
>
> "Run the quality gate on `my_video.mp4` and tell me what to fix."

The agent reads [`CLAUDE.md`](CLAUDE.md) and must:

- show you the plan and the licenses and **wait for your "yes"** before installing;
- never use administrator rights or change PATH;
- never send your files anywhere;
- work on **one video at a time** and run the gate before any delivery (a `FAIL` blocks the export);
- never edit a report to make it pass: fix the cause and run it again.

## Troubleshooting

| Message | What to do |
|---|---|
| `Python 3.11 or newer was not found` | Install Python from python.org. On Windows, tick "Add python.exe to PATH" or use the `py` launcher. |
| PowerShell: "running scripts is disabled on this system" | Use `powershell -ExecutionPolicy Bypass -File .\bootstrap.ps1` (this process only; nothing is saved). |
| `ffmpeg and ffprobe not found` | Windows: run the installer again. macOS/Linux: install FFmpeg, or point to it with `PIPECUT_FFMPEG` and `PIPECUT_FFPROBE`. |
| `HTTP Error 503` while downloading FFmpeg | The site that distributes FFmpeg is down. Wait a few minutes and run the installer again: finished steps are skipped. |
| `sha256 mismatch` | The download was corrupted or changed at the source. Nothing was installed and the file was deleted. Try later; if it repeats, open an issue. |
| `REFUSED: hash is TO_VERIFY` | You asked for a planned component that is not part of this release yet. See the [roadmap](docs/roadmap.md). |

## Promises

- **Project folder only.** Everything goes into `.venv/` and `.pipecut/` inside the PipeCut folder.
  No administrator rights, no `sudo`, no change to PATH, shell profiles or global settings.
- **Pinned and verified.** Downloads only from the official hosts listed in `manifest.lock.json`, at pinned versions,
  checked against their sha256 before use. Unverified items are refused unless you explicitly pass `--allow-unverified`.
- **You see everything first.** The plan, every command, URL, folder and license is printed before anything changes.
- **Private.** No telemetry, no uploads, no analytics. No remote script is ever downloaded and executed.
- **Easy to remove.** `uninstall` deletes `.venv/` and `.pipecut/` and nothing else.

## Third-party software

This repository contains **no third-party code, models or binaries**. The installer downloads each tool from its
author, on your machine, under its author's license, and records your acceptance. See [LICENCAS.md](LICENCAS.md)
(licenses, with the points that need attention) and [CREDITOS.md](CREDITOS.md) (credits).

## Documentation

| Topic | Where |
|---|---|
| Install, verify, undo | [INSTALL.md](INSTALL.md) |
| Quality gate: checks, options, metadata | [skills/quality-gate/SKILL.md](skills/quality-gate/SKILL.md) |
| Motion: captions, transitions, replay, sounds | [skills/motion/SKILL.md](skills/motion/SKILL.md) |
| Clip-reaction layout | [docs/layouts/clip-reaction.md](docs/layouts/clip-reaction.md) |
| Worked example | [examples/README.md](examples/README.md) |
| Style guide format | [style/example.style.yaml](style/example.style.yaml) |
| How the installer works | [docs/bootstrap.md](docs/bootstrap.md) |
| Rules for AI agents | [CLAUDE.md](CLAUDE.md) |
| Roadmap (what comes in 0.2) | [docs/roadmap.md](docs/roadmap.md) |
| Contributing, security, conduct | [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) |
| Changes per version | [CHANGELOG.md](CHANGELOG.md) |

## License

[PolyForm Noncommercial 1.0.0](LICENSE). For commercial use, see [COMMERCIAL.md](COMMERCIAL.md).
