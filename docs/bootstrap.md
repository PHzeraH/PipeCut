# Bootstrap design

`bootstrap.ps1` and `bootstrap.sh` only find Python 3.11+ and start
`bootstrap/pipecut_bootstrap.py` (standard library only), so the logic is the same on every system
and is covered by tests.

## Flow
1. **Detect**: platform, Python, Node.js/npm, FFmpeg (project folder first, then PATH), GPU
   (`nvidia-smi`, or Apple Silicon), free disk space, admin/root (warning only).
2. **Plan**: the `core` component plus any `--with` components, minus Remotion in
   `--mode hyperframes-only`. Each item becomes one step: `SKIP` (already done), `INSTALL`,
   `REFUSE` (hash `TO_VERIFY` without `--allow-unverified`), `MANUAL` (instructions only),
   `EXTERNAL` (installed by you or by another tool) or `PREREQUISITE` (detected, never installed).
3. **Show** the Remotion notice, every command, URL, folder and license. `--dry-run` stops here.
4. **Confirm** the plan, then each license (Remotion asks for eligibility). Acceptances go to
   `.pipecut/licenses-accepted.json` and are not asked again for the same version.
5. **Install**, step by step. Each step checks its own result first, so re-running is safe.

## Where things go
| What | Where |
|---|---|
| Python packages | `.venv/` (pip cache in `.pipecut/cache/pip`) |
| PipeCut's own packages | linked with a `.pth` file in `.venv` (no download, no build) |
| npm packages | `.pipecut/node/node_modules` (npm cache in `.pipecut/cache/npm`, `--ignore-scripts`) |
| Archives and models | `.pipecut/downloads/`, `.pipecut/tools/`, `.pipecut/models/` |
| Records | `.pipecut/licenses-accepted.json`, `.pipecut/install-state.json` |

## Hash policy
`manifest.lock.json` lists the sha256 of every downloadable file. For pip items it is the list of
every file PyPI publishes for the pinned version, and pip runs with `--require-hashes --no-deps`.
All `core` and `sfx` items are pinned. Items of planned components stay `TO_VERIFY` until their skill ships,
and the bootstrap refuses them unless `--allow-unverified` is given.
Downloads are only allowed from `allowed_download_hosts`, over HTTPS, and are verified before
extraction. Archives are extracted with path checks.
