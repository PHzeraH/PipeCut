# Installing PipeCut

This guide is written so that a person **or an AI agent** can follow it literally.
Every step lists the exact command, what it downloads, which folders it creates,
how to **verify** it and how to **undo** it.

Ground rules for every step:

- Run every command **from the PipeCut folder** (the folder that contains this file).
- Nothing is installed outside that folder. No administrator rights, no `sudo`,
  no change to PATH, to permissions or to the PowerShell execution policy.
- Nothing is sent anywhere except the downloads listed below. No telemetry.
- Nothing is hidden: the bootstrap prints its full plan before it changes anything.
- An agent must show the plan to the person and get a "yes" before running any step that installs.

Where this release was tested is listed in [Tested systems](#tested-systems) at the end of this guide.

---

## Step 0: what you need first (you install these yourself)

| Prerequisite | Needed for | Official source |
|---|---|---|
| Python 3.11 or newer | everything | https://www.python.org/downloads/ |
| Git | to download PipeCut | https://git-scm.com/downloads (or download the ZIP from the GitHub page) |
| FFmpeg (with ffprobe) | quality gate | https://ffmpeg.org/download.html (on Windows the bootstrap can download a pinned build into the project folder) |
| Node.js 20 or newer | only the `motion` skill | https://nodejs.org/en/download |
| Claude Code (optional) | to let an agent run PipeCut | https://docs.anthropic.com/en/docs/claude-code (your own account) |

Get PipeCut and enter its folder:

```sh
git clone https://github.com/PHzeraH/PipeCut.git
cd PipeCut
```

Verify:

```sh
python --version        # Windows: py -3 --version
ffmpeg -version
ffprobe -version
```

Undo: not applicable (these are your own installs; PipeCut never installs or removes them).

---

## Step 1: look at the plan (changes nothing)

```powershell
# Windows (PowerShell)
.\bootstrap.ps1 --dry-run
```
```sh
# macOS / Linux
sh bootstrap.sh --dry-run
```

If PowerShell refuses to run local scripts, allow it **for this one process only** (nothing is saved):

```powershell
powershell -ExecutionPolicy Bypass -File .\bootstrap.ps1 --dry-run
```

- Downloads: none. Creates: nothing.
- Prints: what was detected (Python, Node.js, FFmpeg, GPU, free disk), the Remotion license notice,
  and every step with its command, URL, target folder and license.
- Verify: the last line says `Dry run: ... Nothing was changed.`
- Undo: nothing to undo.

No GPU? The bootstrap warns and continues. PipeCut works without a GPU; transcription and
upscaling (planned) will be slower.

---

## Step 2: check the environment (changes nothing)

```powershell
.\bootstrap.ps1 doctor
```
```sh
sh bootstrap.sh doctor
```

- Downloads: none. Creates: nothing.
- Verify: the last line says `Result: OK`. If it reports FFmpeg missing:
  - **Windows:** expected before Step 3, which downloads the pinned FFmpeg build into the project folder.
  - **macOS / Linux:** install FFmpeg (Step 0), or point PipeCut at it with the `PIPECUT_FFMPEG` and
    `PIPECUT_FFPROBE` environment variables for the current session only.
- Undo: nothing to undo.

---

## Step 3: install the core component

```powershell
.\bootstrap.ps1
```
```sh
sh bootstrap.sh
```

The bootstrap prints the plan again and asks `Install the N item(s) above into this project folder? [y/N]`,
then shows each license and asks you to accept it. Answer `y` only if you agree.

What the `core` component does, item by item:

| Item | Action | Downloads | Creates |
|---|---|---|---|
| project virtual environment | `python -m venv .venv` | nothing | `.venv/` |
| PyYAML 6.0.4 | `.venv` Python runs `pip install --only-binary=:all: PyYAML==6.0.4` (cache in `.pipecut/cache/pip`) | one wheel from https://pypi.org (~0.2 MB) | files inside `.venv/` |
| pipecut-qc 0.1.0 | writes `pipecut-local.pth` into `.venv`'s `site-packages`, pointing at `skills/quality-gate/src` | nothing | one small file |
| FFmpeg 9.1 (Windows only, only if not already on PATH) | downloads the pinned zip, checks sha256, extracts | `https://www.gyan.dev/ffmpeg/builds/packages/ffmpeg-9.1-essentials_build.zip` | `.pipecut/downloads/`, `.pipecut/tools/ffmpeg/` |
| your license acceptances | records each accepted license | nothing | `.pipecut/licenses-accepted.json` |
| install log | records what was installed | nothing | `.pipecut/install-state.json` |

**About hashes.** Every download of the `core` component is pinned in `manifest.lock.json`:
PyYAML 6.0.4 by the sha256 of every file PyPI publishes for that version (pip runs with `--require-hashes`),
and the Windows FFmpeg 9.1 build by the sha256 its publisher lists next to the file. A file whose hash does not
match is deleted and the install stops. Items of planned components are still `TO_VERIFY` and are refused
(only `--allow-unverified` would install them, and it says so on screen; do not use it for `core`).

Non-interactive use (for example by an agent, **after the person said yes to the printed plan and licenses**):

```powershell
.\bootstrap.ps1 --yes --accept-licenses
```
```sh
sh bootstrap.sh --yes --accept-licenses
```

- Verify: the run ends with `Done: N item(s) installed inside the project folder. PATH was not changed.`
  Then run `doctor` (Step 2): it should show `Project venv: present`, `pipecut-qc: importable`, `PyYAML: 6.0.4`.
- Running the bootstrap again is safe: finished steps are skipped (`[SKIP]`).
- Undo: see Step 6.

---

## Step 4 (optional components)

**Available now: `sfx`**, two transition sounds (CC0, pinned by sha256, saved in `.pipecut/models/sfx/`):

```powershell
.\bootstrap.ps1 --with sfx
```
```sh
sh bootstrap.sh --with sfx
```

**The `motion` components** (captions, layout switch, slow replay) have their own pinned install with `npm ci`, inside
`skills/motion`. Read [skills/motion/SKILL.md](skills/motion/SKILL.md) and the Remotion notice below first.

**Planned.** Other components are listed in `manifest.lock.json` and can be previewed now:

```powershell
.\bootstrap.ps1 --dry-run --with motion
.\bootstrap.ps1 --dry-run --with motion --mode hyperframes-only
.\bootstrap.ps1 --dry-run --with transcribe,cutout
```

The skills that use them are **still being built for version 0.2** (see docs/roadmap.md). Notes:

- **Remotion** (in `motion`) is **not open source**: free for individuals and teams of up to 3 people;
  larger companies need a Company License (https://www.remotion.dev/license). The bootstrap shows the
  notice and asks you to confirm eligibility (`--remotion-eligible` for non-interactive use).
  `--mode hyperframes-only` never installs Remotion.
- **GSAP** is optional and only installed with `--with gsap` after you accept its license.
- **rembg** (in `cutout`) is pinned to the `isnet-general-use` model; rembg's default model is never used.
- npm runs with `--ignore-scripts --no-audit --no-fund` and installs into `.pipecut/node/`.

---

## Step 5: run the quality gate

```powershell
.\.venv\Scripts\python -m pipecut_qc path\to\video.mp4 --style style\example.style.yaml --format cut
```
```sh
.venv/bin/python -m pipecut_qc path/to/video.mp4 --style style/example.style.yaml --format cut
```

- Downloads: none. Creates: `<video name>_qc/report.md` and `report.json` next to the video
  (or in `--out <folder>`).
- Verify: the first printed line is `PASS` or `FAIL` followed by the report path. Exit code 0 = PASS,
  1 = FAIL, 2 = error.
- Undo: delete the report folder.

### Step 5b: run the worked example (recommended right after installing)

```powershell
.\.venv\Scripts\python examples\synthetic\run_example.py
```
```sh
.venv/bin/python examples/synthetic/run_example.py
```

- Downloads: none. Creates: `examples/synthetic/outputs/` (synthetic videos, frames and two reports; ignored by git).
- Verify: the last lines say `BEFORE: FAIL (expected FAIL)   AFTER: PASS (expected PASS)` and the exit code is 0.
- Undo: delete `examples/synthetic/outputs/`.
- Details: [examples/README.md](examples/README.md).

---

## Step 6: uninstall

```powershell
.\bootstrap.ps1 uninstall --dry-run   # shows what would be removed
.\bootstrap.ps1 uninstall             # asks, then removes .venv and .pipecut
```
```sh
sh bootstrap.sh uninstall --dry-run
sh bootstrap.sh uninstall
```

Removes only `.venv/` and `.pipecut/` inside the project folder (including the recorded license
acceptances). Your videos, reports, configuration and the repository files are not touched.
Verify: both folders are gone (`doctor` shows `Project venv: missing`).

---

## Troubleshooting

| Message | What to do |
|---|---|
| `Python 3.11 or newer was not found` | Install Python from python.org. On Windows, tick "Add python.exe to PATH" or use the `py` launcher. |
| PowerShell: "running scripts is disabled on this system" | Use `powershell -ExecutionPolicy Bypass -File .\bootstrap.ps1 ...` (this process only; nothing is saved). |
| `ffmpeg and ffprobe not found` (gate) | Windows: run the bootstrap again (it downloads FFmpeg into `.pipecut/tools/ffmpeg`, which the gate finds by itself). macOS/Linux: install FFmpeg, or set `PIPECUT_FFMPEG` and `PIPECUT_FFPROBE` for the session. |
| `sha256 mismatch` | The download was corrupted or changed at the source. Nothing was installed; the file was deleted. Run again later and, if it repeats, open an issue. |
| `REFUSED: hash is TO_VERIFY` | You asked for a planned component. It is not part of this release; see the [roadmap](docs/roadmap.md). |

---

## Tested systems

| System | What was tested | How |
|---|---|---|
| Windows 11 Pro (x64), PowerShell 5.1, Python 3.12 | clean clone into an empty folder, `--dry-run`, `doctor`, real install of `core` (including the pinned FFmpeg download and hash check), re-run (all `SKIP`), worked example (`BEFORE: FAIL`, `AFTER: PASS`), `uninstall` | by hand, following this guide literally |
| Windows (GitHub `windows-latest`) | tests, lint, types, `--dry-run`, real `core` install, worked example | continuous integration on every push |
| Ubuntu (GitHub `ubuntu-latest`), Python 3.11 and 3.12 | same as above (FFmpeg from apt) | continuous integration on every push |
| macOS (GitHub `macos-latest`) | same as above (FFmpeg from Homebrew) | continuous integration on every push |

macOS and Linux were **not** tested by hand on a personal machine; their coverage is the CI runs above
(see the Actions tab of the repository for the latest result).

