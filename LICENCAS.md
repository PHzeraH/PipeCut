# Licenses (LICENCAS)

> Third-party license overview for the tools PipeCut's bootstrap can install.
> Researched on 2026-12-07 from official sources only (project sites, LICENSE files,
> PyPI, npm, Hugging Face model cards). **This is not legal advice.** Check each license
> yourself before relying on it.

## Verified for this release (0.1.0)

The items that version 0.1.0 actually installs or uses were re-checked at their official sources on
**2026-12-07**:

| Item | License | Checked at |
|---|---|---|
| PipeCut (`LICENSE`) | PolyForm Noncommercial 1.0.0, text identical to the official one | https://polyformproject.org/licenses/noncommercial/1.0.0 and the project's official text repository |
| Python (prerequisite, you install it) | PSF License Version 2 | https://docs.python.org/3/license.html |
| PyYAML 6.0.4 | MIT | https://pypi.org/project/PyYAML/ and https://github.com/yaml/pyyaml/blob/main/LICENSE |
| FFmpeg 9.1 essentials build (Windows download) | GPLv3 build of FFmpeg (FFmpeg itself is LGPL-2.1-or-later) | https://www.gyan.dev/ffmpeg/builds/ and https://ffmpeg.org/legal.html |
| SFX Kit, two sounds (component `sfx`, checked on 2026-12-27) | CC0 1.0 | https://github.com/wyzowl/sfx-kit/blob/main/LICENSE |

The `motion` skill also installs React and the packages Remotion depends on, from npm, with the exact versions and
hashes in `skills/motion/package-lock.json`. Each one keeps its own license.

The other entries below describe tools of the components planned for 0.2; they will be checked again when
those components ship.

## How PipeCut deals with third-party software

- PipeCut's own code is licensed under **PolyForm Noncommercial 1.0.0** ([LICENSE](LICENSE)).
- This repository contains **no third-party code, models or binaries**.
- The bootstrap downloads each tool **from its official source, on your machine**. You obtain
  the copy directly from its author, under its author's license. PipeCut does not redistribute anything.
- PipeCut calls the tools as **separate programs** (command line / subprocess) or **imports them
  at run time** (Python/npm packages that you install). It does not copy or modify their code.
- Before installing, the bootstrap shows each tool's license and records your acceptance in
  `.pipecut/licenses-accepted.json`.

## Items that need your attention

Legend: **(a)** restricts commercial use · **(b)** restricts redistribution · **(c)** needs an
account or API key · **(d)** copyleft that could reach PipeCut's code.

| Item | Flags | What PipeCut does |
|---|---|---|
| **Claude Code** | (b) (c) | Proprietary ("© Anthropic PBC. All rights reserved. Use is subject to Anthropic's Commercial Terms of Service"). Every user needs their own Anthropic account. PipeCut never installs or bundles it; INSTALL.md points to the official instructions. |
| **Remotion** | (a) partial, (b) | **Source-available, not open source.** Free only for an individual, a for-profit organization with up to 3 employees, a non-profit, or while evaluating without commercial use. Larger companies need a paid **Company License** (https://www.remotion.dev/license). Copying or modifying Remotion to sell or relicense a derivative is not allowed. Remotion 5.0 (not released at the time of writing) will count contractors towards team size. PipeCut pins 4.0.551, shows a notice, asks for confirmation, and offers `--mode hyperframes-only`. |
| **GSAP** (Webflow) | (b) unclear; prohibited uses | Free of charge, commercial use allowed, but proprietary and revocable, with prohibited uses (for example tools that let users build visual animations without code in competition with Webflow). PipeCut treats it as **optional** (`--with gsap`); nothing depends on it. |
| **rembg default model** | (a) | rembg's default model is now **RMBG-2.0 (bria-rmbg)**, which "requires a paid agreement for commercial use". PipeCut **always** uses `isnet-general-use` (Apache-2.0) and never the default. |
| **FFmpeg (GPL builds)** | none for users; obligations only for redistributors | The Windows/macOS builds linked from ffmpeg.org are GPL (they include libx264). PipeCut never ships an FFmpeg binary and only runs `ffmpeg` as a separate program, so the GPL does not reach PipeCut's code. If a binary is ever bundled, the GPL text, the corresponding source and the configure line must come with it. |
| **Practical-RIFE weights** | operational | MIT, but the weights are only on file-sharing links without a stable URL or checksum. PipeCut does not download them; it is a manual, optional step. |
| **HyperFrames HeyGen features** | (c) extras only | The core is Apache-2.0 and runs locally. HeyGen media features (avatar, voice) need a HeyGen account and are not used by default. |

No flags: faster-whisper, CTranslate2, Whisper large-v3 weights, SAM 2 (code and checkpoints),
Real-ESRGAN (code and weights), OpenCV, Python, Node.js, NumPy, PyTorch, Chrome Headless Shell,
Playwright, PyYAML and the fonts Anton, Figtree and JetBrains Mono (OFL-1.1).

## Per-tool table

Versions match `manifest.lock.json`: the latest stable releases on 2026-12-07; Remotion, CTranslate2, rembg and
Node.js were updated on 2026-12-27.

| Tool | Official source | Pinned version | License (SPDX) | Your obligations as a user |
|---|---|---|---|---|
| Claude Code | https://github.com/anthropics/claude-code · terms: https://www.anthropic.com/legal/commercial-terms | 2.1.337 | `LicenseRef-Anthropic-Proprietary` | Accept Anthropic's terms with your own account |
| Remotion | https://www.remotion.dev · https://github.com/remotion-dev/remotion/blob/main/LICENSE.md | 4.0.551 (`remotion`, `@remotion/cli`) | `LicenseRef-Remotion` (source-available) | Free License only if eligible; otherwise a paid Company License |
| GSAP (optional) | https://gsap.com · https://gsap.com/standard-license | 3.15.1 | `LicenseRef-GSAP-Standard-No-Charge` | Keep notices; respect the prohibited uses |
| HyperFrames | https://github.com/heygen-com/hyperframes | 0.10.17 | `Apache-2.0` | Keep LICENSE/NOTICE if you redistribute |
| FFmpeg | https://ffmpeg.org/download.html (Windows build: https://www.gyan.dev/ffmpeg/builds/) | 9.1 | `LGPL-2.1-or-later`; the GPL builds: `GPL-3.0-or-later` | None for use; source + notice only if you redistribute |
| faster-whisper | https://github.com/SYSTRAN/faster-whisper | 1.2.1 | `MIT` | Keep the copyright notice if you redistribute |
| CTranslate2 | https://github.com/OpenNMT/CTranslate2 | 4.9.5 | `MIT` | Same |
| Whisper large-v3 (weights) | https://huggingface.co/Systran/faster-whisper-large-v3 · https://github.com/openai/whisper | large-v3 (revision to be pinned) | `MIT` (OpenAI repository); the HF model card says `apache-2.0` | Copyright notice; both are permissive |
| rembg | https://github.com/danielgatis/rembg | 2.0.98 | `MIT` | Copyright notice |
| isnet-general-use (weights) | https://github.com/xuebinqin/DIS (mirrored by rembg) | isnet-general-use.onnx | `Apache-2.0` | Keep LICENSE/NOTICE if you redistribute |
| RMBG-2.0 (rembg default) | https://huggingface.co/briaai/RMBG-2.0 | **not used** | `CC-BY-NC-4.0` + commercial agreement | Not used by PipeCut |
| SAM 2 / 2.1 | https://github.com/facebookresearch/sam2 | sam2.1_hiera_large (commit to be pinned) | `Apache-2.0` | Keep LICENSE/NOTICE if you redistribute |
| Real-ESRGAN | https://github.com/xinntao/Real-ESRGAN | 0.3.0 | `BSD-3-Clause` | Copyright notice; no endorsement by the authors |
| Practical-RIFE (optional, manual) | https://github.com/hzwer/Practical-RIFE | model 4.26 | `MIT` | Copyright notice |
| OpenCV | https://opencv.org | 5.1.0.95 (`opencv-python`) | `Apache-2.0` | NOTICE if you redistribute; wheels bundle an LGPL FFmpeg |
| Python | https://www.python.org/downloads/ | 3.13.18 (3.11+ works) | `PSF-2.0` | None for use |
| Node.js | https://nodejs.org/en/download | 26.15.1 LTS (20+ works) | `MIT` | None for use |
| NumPy | https://numpy.org | 2.5.5 | `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0` | Copyright notice |
| PyTorch | https://pytorch.org/get-started/locally/ | 2.15.0 | `BSD-3-Clause` | Copyright notice; CUDA wheels include NVIDIA libraries under NVIDIA's license |
| PyYAML | https://pypi.org/project/PyYAML/ | 6.0.4 | `MIT` | Copyright notice |
| Chrome Headless Shell | downloaded by the renderer itself: https://www.remotion.dev/docs/miscellaneous/chrome-headless-shell | pinned by the renderer | `BSD-3-Clause` + third-party components | None for use |
| Playwright | https://playwright.dev | not installed (not needed) | `Apache-2.0` | - |
| SFX Kit (Wyzowl), two sounds | https://github.com/wyzowl/sfx-kit | 1.0.0, commit 92780e7 | `CC0-1.0` | None; credit is optional |
| Anton (font) | https://github.com/googlefonts/AntonFont | google/fonts (to be pinned) | `OFL-1.1` | If you redistribute the font: include the OFL and copyright; using it in videos is free |
| Figtree (font) | https://github.com/erikdkennedy/figtree | same | `OFL-1.1` | Same |
| JetBrains Mono (font) | https://github.com/JetBrains/JetBrainsMono | latest release (to be pinned) | `OFL-1.1` | Same |

## Notes

### FFmpeg and the GPL
From https://ffmpeg.org/legal.html: "FFmpeg is licensed under the GNU Lesser General Public
License (LGPL) version 2.1 or later. However, FFmpeg incorporates several optional parts and
optimizations that are covered by the GNU General Public License (GPL) version 2 or later. If
those parts get used the GPL applies to all of FFmpeg." PipeCut (1) does not distribute the
binary and (2) runs `ffmpeg` as a separate process. The obligation to provide source code
falls on whoever distributes the binary (the build providers already do).

### Remotion
"Remotion is free to use for individuals and companies up to three people"
(https://www.remotion.dev/license). PipeCut only uses Remotion's API, which you install
from npm; Remotion's license is not copyleft and imposes nothing on PipeCut's code. The only
interaction is that you must be eligible for Remotion yourself.

### Models
- Whisper large-v3: MIT per OpenAI's README, `apache-2.0` on the HF model card; both permissive.
- u2net / isnet: Apache-2.0 in their source repositories; rembg only mirrors the `.onnx` files.
- SAM 2.1: checkpoints under Apache-2.0, downloadable without login from Meta's CDN.
- Real-ESRGAN: weights published in the BSD-3-Clause repository's releases.

### Fonts (OFL-1.1)
Rendering videos with these fonts creates no obligation. The bootstrap downloads them from
their official repositories, never from this repository.

See also [CREDITOS.md](CREDITOS.md) (credits) and [COMMERCIAL.md](COMMERCIAL.md).
