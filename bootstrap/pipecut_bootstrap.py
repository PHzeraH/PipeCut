#!/usr/bin/env python3
"""PipeCut bootstrap: installs PipeCut's tools into the project folder.

Standard library only. Started by bootstrap.ps1 (Windows) or bootstrap.sh (macOS/Linux).

Promises (see INSTALL.md):
- everything goes inside the project folder (.venv, .pipecut/); nothing system-wide;
- nothing runs with sudo or admin rights; PATH and permissions are never changed;
- downloads only from the official URLs pinned in manifest.lock.json, checked against
  their sha256; items whose hash is still "TO_VERIFY" are refused unless
  --allow-unverified is given;
- no remote script is ever downloaded and executed; npm runs with --ignore-scripts;
- no telemetry: nothing is sent anywhere except the download requests themselves;
- each tool's license is shown before installing and the acceptance is recorded in
  .pipecut/licenses-accepted.json;
- the full plan is printed and confirmed before anything changes; --dry-run stops there.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import urllib.parse
import urllib.request
import zipfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

MIN_PYTHON = (3, 11)
UNVERIFIED = "TO_VERIFY"
STATE_DIR = ".pipecut"
LICENSES_FILE = "licenses-accepted.json"
STATE_FILE = "install-state.json"
MODES = ("full", "hyperframes-only")

REMOTION_NOTICE = """\
+------------------------------------------------------------------------------+
| REMOTION LICENSE NOTICE                                                      |
| Remotion is NOT open source. It is free only for individuals, for-profit     |
| organizations with up to 3 people, non-profits, and for evaluation.          |
| Larger companies need a paid Company License:                                |
|   https://www.remotion.dev/license                                           |
| Checking your eligibility is your responsibility, not PipeCut's.             |
| Not eligible or not sure? Use --mode hyperframes-only (no Remotion).         |
+------------------------------------------------------------------------------+"""


class BootstrapError(Exception):
    """Clear, user-facing error."""


# ------------------------------------------------------------------------- output


def say(text: str = "") -> None:
    print(text, flush=True)


def warn(text: str) -> None:
    print(f"WARNING: {text}", flush=True)


# ------------------------------------------------------------------------- manifest


def platform_key() -> str:
    system = {"Windows": "windows", "Darwin": "macos", "Linux": "linux"}.get(
        platform.system(), platform.system().lower()
    )
    machine = platform.machine().lower()
    arch = {"amd64": "x86_64", "x64": "x86_64", "aarch64": "arm64"}.get(machine, machine)
    return f"{system}-{arch}"


REQUIRED_TOOL_FIELDS = ("name", "kind", "version", "source", "license", "license_url", "component")
KINDS = ("prerequisite", "external", "manual", "local", "pip", "npm", "archive", "file")


def load_manifest(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise BootstrapError(f"{path.name} not found next to the bootstrap") from None
    except json.JSONDecodeError as exc:
        raise BootstrapError(f"{path.name} is not valid JSON (line {exc.lineno}: {exc.msg})") from None
    validate_manifest(data)
    return data  # type: ignore[no-any-return]


def validate_manifest(data: Any) -> None:
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("tools"), list)
        or not isinstance(data.get("components"), dict)
    ):
        raise BootstrapError("manifest: needs 'tools' (list) and 'components' (object)")
    hosts = set(data.get("allowed_download_hosts") or [])
    names: set[str] = set()
    for tool in data["tools"]:
        missing = [f for f in REQUIRED_TOOL_FIELDS if not tool.get(f)]
        if missing:
            raise BootstrapError(f"manifest: tool {tool.get('name', '?')} is missing {', '.join(missing)}")
        if tool["kind"] not in KINDS:
            raise BootstrapError(f"manifest: tool {tool['name']} has unknown kind {tool['kind']}")
        if tool["component"] not in data["components"]:
            raise BootstrapError(f"manifest: tool {tool['name']} uses unknown component {tool['component']}")
        if tool["name"] in names:
            raise BootstrapError(f"manifest: duplicate tool {tool['name']}")
        names.add(tool["name"])
        for url in [tool["source"], tool["license_url"]]:
            if not url.startswith("https://"):
                raise BootstrapError(f"manifest: {tool['name']} has a non-https URL")
        if tool["kind"] in ("pip", "npm", "archive", "file") and "sha256" not in tool and "platforms" not in tool:
            raise BootstrapError(f"manifest: {tool['name']} needs a sha256 (or 'TO_VERIFY')")
        for plat in (tool.get("platforms") or {}).values():
            url = plat.get("url")
            if url is None:
                continue
            parsed = urllib.parse.urlparse(url)
            if parsed.scheme != "https" or parsed.hostname not in hosts:
                raise BootstrapError(f"manifest: {tool['name']} downloads from a host that is not allowed: {url}")
            if "sha256" not in plat:
                raise BootstrapError(f"manifest: {tool['name']} platform entry needs sha256")
    for cname, comp in data["components"].items():
        for item in comp.get("items", []):
            if item not in names:
                raise BootstrapError(f"manifest: component {cname} lists unknown tool {item}")


def is_verified(sha: Any) -> bool:
    if isinstance(sha, list):
        return bool(sha) and all(isinstance(s, str) and len(s) == 64 for s in sha)
    return isinstance(sha, str) and len(sha) == 64 and all(c in "0123456789abcdef" for c in sha.lower())


# ------------------------------------------------------------------------- detection


def run_quiet(cmd: Sequence[str], timeout: float = 30) -> tuple[int, str]:
    try:
        r = subprocess.run(list(cmd), capture_output=True, text=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return 127, ""
    return r.returncode, (r.stdout or r.stderr or "").strip()


def first_line(text: str) -> str:
    return text.splitlines()[0] if text else ""


@dataclass
class Environment:
    project: Path
    platform: str
    python: str
    python_ok: bool
    node: str | None
    npm: str | None
    ffmpeg: str | None
    ffmpeg_source: str
    gpu: str | None
    free_gb: float
    is_admin: bool


def local_ffmpeg(project: Path) -> Path | None:
    exe = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
    root = project / STATE_DIR / "tools" / "ffmpeg"
    if not root.is_dir():
        return None
    for candidate in root.rglob(exe):
        if candidate.is_file():
            return candidate
    return None


def detect_gpu() -> str | None:
    if shutil.which("nvidia-smi"):
        code, out = run_quiet(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"])
        if code == 0 and out:
            return "NVIDIA " + first_line(out).removeprefix("NVIDIA ").strip()
    if platform.system() == "Darwin" and platform.machine() == "arm64":
        return "Apple Silicon (Metal)"
    return None


def running_as_admin() -> bool:
    if os.name == "nt":
        try:
            import ctypes

            windll = getattr(ctypes, "windll", None)
            return bool(windll.shell32.IsUserAnAdmin()) if windll else False
        except (AttributeError, OSError):
            return False
    geteuid = getattr(os, "geteuid", None)
    return bool(geteuid and geteuid() == 0)


def detect(project: Path) -> Environment:
    node = shutil.which("node")
    npm = shutil.which("npm")
    node_v = first_line(run_quiet([node, "--version"])[1]) if node else None
    npm_v = first_line(run_quiet([npm, "--version"])[1]) if npm else None
    ff_local = local_ffmpeg(project)
    ff = str(ff_local) if ff_local else shutil.which("ffmpeg")
    ff_v = None
    if ff:
        ff_v = (first_line(run_quiet([ff, "-version"])[1]).replace("ffmpeg version ", "").split(" ") or [""])[0] or None
    return Environment(
        project=project,
        platform=platform_key(),
        python=platform.python_version(),
        python_ok=sys.version_info[:2] >= MIN_PYTHON,
        node=node_v,
        npm=npm_v,
        ffmpeg=ff_v,
        ffmpeg_source="project folder" if ff_local else ("PATH" if ff else ""),
        gpu=detect_gpu(),
        free_gb=shutil.disk_usage(project).free / 1e9,
        is_admin=running_as_admin(),
    )


# ------------------------------------------------------------------------- paths inside the project


def venv_python(project: Path) -> Path:
    return project / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def inside(project: Path, path: Path) -> Path:
    """Return ``path`` resolved, refusing anything outside the project folder."""
    resolved = path.resolve()
    if resolved != project.resolve() and project.resolve() not in resolved.parents:
        raise BootstrapError(f"refusing to touch a path outside the project folder: {path}")
    return resolved


def rel(project: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(project.resolve()).as_posix()
    except ValueError:
        return path.name


# ------------------------------------------------------------------------- downloads


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url: str, dest: Path, expected_sha: str | None, allowed_hosts: set[str]) -> None:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in allowed_hosts:
        raise BootstrapError(f"download refused (not an allowed https host): {url}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and expected_sha and sha256_of(dest) == expected_sha:
        say(f"  already downloaded: {dest.name} (hash OK)")
        return
    tmp = dest.with_suffix(dest.suffix + ".part")
    say(f"  downloading {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "pipecut-bootstrap"})  # noqa: S310 - https only, checked above
    with urllib.request.urlopen(req, timeout=60) as resp, tmp.open("wb") as out:  # noqa: S310
        final = urllib.parse.urlparse(resp.geturl())
        if final.scheme != "https":
            raise BootstrapError(f"download redirected to a non-https URL: {final.geturl()}")
        shutil.copyfileobj(resp, out, 1 << 20)
    actual = sha256_of(tmp)
    if expected_sha and actual != expected_sha:
        tmp.unlink(missing_ok=True)
        raise BootstrapError(
            f"hash mismatch for {dest.name}: expected {expected_sha}, got {actual}. Nothing installed."
        )
    if not expected_sha:
        warn(f"{dest.name} was not hash-checked (unverified; sha256 = {actual}).")
    tmp.replace(dest)


def safe_extract(archive: Path, target: Path) -> None:
    """Extract zip/tar archives, refusing absolute paths, '..' and links that leave ``target``."""
    target.mkdir(parents=True, exist_ok=True)
    root = target.resolve()

    def check(name: str) -> None:
        p = (root / name).resolve()
        if p != root and root not in p.parents:
            raise BootstrapError(f"archive entry escapes the target folder: {name}")

    if zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as zf:
            for info in zf.infolist():
                check(info.filename)
            zf.extractall(root)  # noqa: S202 - every member checked above
        return
    if tarfile.is_tarfile(archive):
        with tarfile.open(archive) as tf:
            for member in tf.getmembers():
                check(member.name)
                if member.issym() or member.islnk():
                    check(str(Path(member.name).parent / member.linkname))
            tf.extractall(root, filter="data")
        return
    raise BootstrapError(f"unknown archive format: {archive.name}")


# ------------------------------------------------------------------------- licenses


def licenses_path(project: Path) -> Path:
    return project / STATE_DIR / LICENSES_FILE


def read_licenses(project: Path) -> list[dict[str, Any]]:
    p = licenses_path(project)
    if not p.is_file():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    return [x for x in data.get("accepted", []) if isinstance(x, dict)]


def already_accepted(project: Path, tool: dict[str, Any]) -> bool:
    return any(
        x.get("tool") == tool["name"] and x.get("version") == tool["version"] and x.get("license") == tool["license"]
        for x in read_licenses(project)
    )


def record_license(project: Path, tool: dict[str, Any], how: str) -> None:
    if already_accepted(project, tool):
        return
    entries = read_licenses(project)
    entries.append(
        {
            "tool": tool["name"],
            "version": tool["version"],
            "license": tool["license"],
            "license_url": tool["license_url"],
            "accepted_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
            "how": how,
        }
    )
    p = licenses_path(project)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps({"accepted": entries}, indent=2) + "\n", encoding="utf-8")
    tmp.replace(p)


# ------------------------------------------------------------------------- plan


@dataclass
class Step:
    tool: dict[str, Any]
    action: str  # install | skip | refuse | manual | external | prerequisite
    lines: list[str] = field(default_factory=list)
    run: Callable[[], None] | None = None

    @property
    def installs(self) -> bool:
        return self.action == "install"


@dataclass
class Options:
    components: list[str]
    mode: str
    dry_run: bool
    yes: bool
    accept_licenses: bool
    remotion_eligible: bool
    allow_unverified: bool


def select_tools(manifest: dict[str, Any], opts: Options) -> list[dict[str, Any]]:
    comps = manifest["components"]
    chosen = [c for c, v in comps.items() if v.get("always")]
    for c in opts.components:
        if c not in comps:
            raise BootstrapError(f"unknown component '{c}' (available: {', '.join(comps)})")
        if c not in chosen:
            chosen.append(c)
    by_name = {t["name"]: t for t in manifest["tools"]}
    tools: list[dict[str, Any]] = []
    for c in chosen:
        for name in comps[c].get("items", []):
            t = by_name[name]
            if opts.mode in t.get("skip_in_modes", []):
                continue
            if t not in tools:
                tools.append(t)
    return tools


def platform_entry(tool: dict[str, Any], plat: str) -> dict[str, Any] | None:
    plats = tool.get("platforms") or {}
    if plat in plats:
        return dict(plats[plat])
    os_name = plat.split("-")[0]
    for key, value in plats.items():
        if key in (os_name, f"{os_name}-*"):
            return dict(value)
    if "any" in plats:
        return dict(plats["any"])
    return None


def pip_installed_version(project: Path, package: str) -> str | None:
    py = venv_python(project)
    if not py.is_file():
        return None
    code, out = run_quiet([str(py), "-c", f"import importlib.metadata as m; print(m.version({package!r}))"], timeout=60)
    return out.strip() if code == 0 else None


def npm_installed_version(project: Path, package: str) -> str | None:
    pj = project / STATE_DIR / "node" / "node_modules" / package / "package.json"
    try:
        return str(json.loads(pj.read_text(encoding="utf-8")).get("version"))
    except (OSError, json.JSONDecodeError):
        return None


def build_plan(manifest: dict[str, Any], env: Environment, opts: Options) -> list[Step]:
    project = env.project
    hosts = set(manifest.get("allowed_download_hosts") or [])
    steps: list[Step] = []
    py = venv_python(project)
    node_dir = project / STATE_DIR / "node"

    # The virtual environment is always the first step.
    venv_tool = {
        "name": "project virtual environment",
        "version": env.python,
        "license": "-",
        "license_url": "https://docs.python.org/3/library/venv.html",
    }
    if py.is_file():
        steps.append(Step(venv_tool, "skip", ["already exists: .venv"]))
    else:
        cmd = [sys.executable, "-m", "venv", str(project / ".venv")]
        steps.append(
            Step(
                venv_tool,
                "install",
                ["create folder: .venv", "run: python -m venv .venv"],
                _command(cmd),
            )
        )

    for tool in select_tools(manifest, opts):
        kind = tool["kind"]
        name, version = tool["name"], tool["version"]
        if kind == "prerequisite":
            have = {"python": env.python, "node": env.node}.get(name)
            lines = [f"found: {have}" if have else f"NOT FOUND - install it yourself from {tool['source']}"]
            if tool.get("min_version"):
                lines.append(f"minimum version: {tool['min_version']} (latest stable when pinned: {version})")
            steps.append(Step(tool, "prerequisite", lines))
            continue
        if kind == "external":
            steps.append(Step(tool, "external", [tool.get("instructions", f"install from {tool['source']}")]))
            continue
        if kind == "manual":
            steps.append(Step(tool, "manual", [tool.get("instructions", f"see {tool['source']}")]))
            continue
        if kind == "local":
            pth = tool.get("path", "")
            site = venv_site_packages(project)
            marker = site / "pipecut-local.pth" if site else None
            if marker and marker.is_file() and _pth_points_to(marker, project / pth):
                steps.append(Step(tool, "skip", [f"already linked: {pth}"]))
            else:
                steps.append(
                    Step(
                        tool,
                        "install",
                        [f"write file: .venv/.../site-packages/pipecut-local.pth -> {pth} (no download)"],
                        _call(write_pth, project, pth),
                    )
                )
            continue
        sha = tool.get("sha256")
        if kind == "pip":
            pkg = tool.get("package", name)
            if pip_installed_version(project, pkg) == version:
                steps.append(Step(tool, "skip", [f"already installed: {pkg}=={version}"]))
                continue
            spec = f"{pkg}{tool.get('extras', '')}=={version}"
            cmd = [
                str(py),
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "--no-input",
                "--only-binary=:all:",
                "--cache-dir",
                str(project / STATE_DIR / "cache" / "pip"),
            ]
            lines = []
            if is_verified(sha):
                # pip only accepts --hash inside a requirements file, so the pinned hashes go into one
                req = project / STATE_DIR / "requirements" / f"{name}.txt"
                hashes = _as_list(sha)
                cmd += ["--require-hashes", "--no-deps", "-r", str(req)]
                lines.append(f"write file: {rel(project, req)} ({spec} with {len(hashes)} pinned sha256 hash(es))")
                lines.append("run: " + " ".join(_show(project, cmd)))
                run = _pip_with_hashes(req, spec, hashes, cmd)
            else:
                cmd.append(spec)
                lines.append("run: " + " ".join(_show(project, cmd)))
                run = _command(cmd)
            lines.append("from: https://pypi.org")
            step = Step(tool, "install", lines, run)
            steps.append(_gate_unverified(step, sha, opts))
            continue
        if kind == "npm":
            pkg = tool.get("package", name)
            if npm_installed_version(project, pkg) == version:
                steps.append(Step(tool, "skip", [f"already installed: {pkg}@{version}"]))
                continue
            if not env.npm:
                steps.append(Step(tool, "manual", ["npm not found: install Node.js first (see INSTALL.md)"]))
                continue
            npm = shutil.which("npm") or "npm"
            cmd = [
                npm,
                "install",
                "--prefix",
                str(node_dir),
                "--cache",
                str(project / STATE_DIR / "cache" / "npm"),
                "--save-exact",
                "--ignore-scripts",
                "--no-audit",
                "--no-fund",
                f"{pkg}@{version}",
            ]
            step = Step(
                tool,
                "install",
                [
                    "create folder: .pipecut/node",
                    "run: " + " ".join(_show(project, cmd)),
                    "from: https://registry.npmjs.org",
                ],
                _call(_npm_install, node_dir, cmd),
            )
            steps.append(_gate_unverified(step, sha, opts))
            continue
        # archive / file downloads
        entry = platform_entry(tool, env.platform)
        if entry is None or entry.get("url") is None:
            msg = (entry or {}).get("instructions") or f"no download for {env.platform}; see {tool['source']}"
            steps.append(Step(tool, "manual", [msg]))
            continue
        if kind == "archive" and name == "ffmpeg" and env.ffmpeg and env.ffmpeg_source == "PATH":
            steps.append(Step(tool, "skip", [f"already on PATH: ffmpeg {env.ffmpeg} (not downloading a second copy)"]))
            continue
        url, esha = entry["url"], entry.get("sha256")
        dl = project / STATE_DIR / "downloads" / Path(urllib.parse.urlparse(url).path).name
        if kind == "archive":
            target = project / STATE_DIR / "tools" / name
            marker = target / ".installed.json"
            if marker.is_file() and json.loads(marker.read_text(encoding="utf-8")).get("version") == version:
                steps.append(Step(tool, "skip", [f"already extracted: {rel(project, target)}"]))
                continue

            def run_archive(u: str = url, s: Any = esha, d: Path = dl, t: Path = target, v: str = version) -> None:
                download(u, d, s if is_verified(s) else None, hosts)
                safe_extract(d, inside(project, t))
                (t / ".installed.json").write_text(json.dumps({"version": v, "url": u}) + "\n", encoding="utf-8")

            lines = [
                f"download: {url}",
                f"check sha256: {esha}",
                f"save to: {rel(project, dl)}",
                f"extract to: {rel(project, target)}",
            ]
            steps.append(_gate_unverified(Step(tool, "install", lines, run_archive), esha, opts))
        else:
            dest = project / STATE_DIR / "models" / entry.get("dest", dl.name)
            if dest.is_file() and is_verified(esha) and sha256_of(dest) == esha:
                steps.append(Step(tool, "skip", [f"already downloaded: {rel(project, dest)}"]))
                continue

            def run_file(u: str = url, s: Any = esha, d: Path = dest) -> None:
                download(u, inside(project, d), s if is_verified(s) else None, hosts)

            lines = [f"download: {url}", f"check sha256: {esha}", f"save to: {rel(project, dest)}"]
            steps.append(_gate_unverified(Step(tool, "install", lines, run_file), esha, opts))
    comps = manifest["components"]
    for s in steps:
        status = comps.get(s.tool.get("component", ""), {}).get("status", "available")
        if status != "available":
            s.lines.append(f"component '{s.tool['component']}': {status}")
    return steps


def _command(cmd: list[str]) -> Callable[[], None]:
    def run() -> None:
        subprocess.run(cmd, check=True)

    return run


def requirements_text(spec: str, hashes: Sequence[str]) -> str:
    """One pinned requirement with every allowed sha256, in pip's requirements-file syntax."""
    return spec + "".join(f" \\\n    --hash=sha256:{h}" for h in hashes) + "\n"


def _pip_with_hashes(req: Path, spec: str, hashes: Sequence[str], cmd: list[str]) -> Callable[[], None]:
    def run() -> None:
        req.parent.mkdir(parents=True, exist_ok=True)
        req.write_text(requirements_text(spec, hashes), encoding="utf-8")
        subprocess.run(cmd, check=True)

    return run


def _call(func: Callable[..., None], *args: Any) -> Callable[[], None]:
    def run() -> None:
        func(*args)

    return run


def _as_list(sha: Any) -> list[str]:
    return list(sha) if isinstance(sha, list) else [str(sha)]


def _show(project: Path, cmd: Sequence[str]) -> list[str]:
    """Command for display, with project paths shown relative."""
    out = []
    for part in cmd:
        p = Path(part)
        out.append(rel(project, p) if p.is_absolute() and str(project.resolve()) in str(p.resolve()) else part)
    if out and Path(out[0]).is_absolute():
        out[0] = Path(out[0]).name
    return out


def _gate_unverified(step: Step, sha: Any, opts: Options) -> Step:
    if is_verified(sha):
        return step
    if opts.allow_unverified:
        step.lines.append("hash is TO_VERIFY: installing WITHOUT hash check because --allow-unverified was given")
        return step
    step.action = "refuse"
    step.run = None
    step.lines.append("REFUSED: hash is TO_VERIFY in manifest.lock.json (pass --allow-unverified to accept the risk)")
    return step


def venv_site_packages(project: Path) -> Path | None:
    py = venv_python(project)
    if not py.is_file():
        return None
    code, out = run_quiet([str(py), "-c", "import sysconfig; print(sysconfig.get_paths()['purelib'])"])
    return Path(out.strip()) if code == 0 and out.strip() else None


def _pth_points_to(marker: Path, target: Path) -> bool:
    try:
        lines = [ln.strip() for ln in marker.read_text(encoding="utf-8").splitlines() if ln.strip()]
    except OSError:
        return False
    return any(Path(ln).resolve() == target.resolve() for ln in lines)


def write_pth(project: Path, relative: str) -> None:
    site = venv_site_packages(project)
    if site is None:
        raise BootstrapError("the virtual environment is missing; cannot link the PipeCut packages")
    site = inside(project, site)
    target = inside(project, project / relative)
    (site / "pipecut-local.pth").write_text(str(target) + "\n", encoding="utf-8")


def _npm_install(node_dir: Path, cmd: list[str]) -> None:
    node_dir.mkdir(parents=True, exist_ok=True)
    pkg = node_dir / "package.json"
    if not pkg.exists():
        pkg.write_text(json.dumps({"name": "pipecut-local-node", "private": True}, indent=2) + "\n", encoding="utf-8")
    subprocess.run(cmd, check=True)


# ------------------------------------------------------------------------- printing


def print_environment(env: Environment) -> None:
    say(f"Project folder : {env.project.name} (everything is installed inside it)")
    say(f"Platform       : {env.platform}")
    say(f"Python         : {env.python} {'OK' if env.python_ok else 'TOO OLD (need 3.11+)'}")
    say(f"Node.js / npm  : {env.node or 'not found'} / {env.npm or 'not found'}")
    say(f"FFmpeg         : {env.ffmpeg or 'not found'}{f' ({env.ffmpeg_source})' if env.ffmpeg else ''}")
    say(f"GPU            : {env.gpu or 'none detected'}")
    say(f"Free disk      : {env.free_gb:.1f} GB")
    if env.gpu is None:
        warn("no GPU detected. PipeCut works without one, but transcription and upscaling will be slow.")
    if env.is_admin:
        warn("running with administrator/root rights is not needed and not recommended.")


def print_plan(steps: list[Step]) -> None:
    say("")
    say("Plan (nothing has been changed yet):")
    for i, s in enumerate(steps, 1):
        t = s.tool
        say(f"{i:>2}. [{s.action.upper()}] {t['name']} {t.get('version', '')}".rstrip())
        for line in s.lines:
            say(f"      {line}")
        if s.installs and t.get("license", "-") != "-":
            say(f"      license: {t['license']}  {t['license_url']}")
            if t.get("license_note"):
                say(f"      note: {t['license_note']}")


# ------------------------------------------------------------------------- prompts


def ask(question: str, assume_yes: bool) -> bool:
    if assume_yes:
        say(f"{question} [y/N] y (from command-line flag)")
        return True
    if not sys.stdin.isatty():
        say(f"{question} [y/N] -> no answer possible (not an interactive terminal); treated as NO")
        return False
    try:
        answer = input(f"{question} [y/N] ").strip().lower()
    except EOFError:
        return False
    return answer in ("y", "yes")


# ------------------------------------------------------------------------- commands


def cmd_install(project: Path, manifest: dict[str, Any], opts: Options) -> int:
    env = detect(project)
    print_environment(env)
    if not env.python_ok:
        raise BootstrapError("Python 3.11 or newer is required. Install it from https://www.python.org/downloads/")
    say("")
    say(REMOTION_NOTICE)
    steps = build_plan(manifest, env, opts)
    print_plan(steps)
    todo = [s for s in steps if s.installs]
    refused = [s for s in steps if s.action == "refuse"]
    if refused:
        say("")
        warn(f"{len(refused)} item(s) refused because their hash is not pinned yet (TO_VERIFY).")
    if opts.dry_run:
        say("")
        say(f"Dry run: {len(todo)} item(s) would be installed. Nothing was changed.")
        return 0
    if not todo:
        say("")
        say("Nothing to install. Everything selected is already in place.")
        return 0
    say("")
    if not ask(f"Install the {len(todo)} item(s) above into this project folder?", opts.yes):
        say("Cancelled. Nothing was changed.")
        return 1
    # licenses first: the user accepts each one before anything is installed
    for s in todo:
        t = s.tool
        if t.get("license", "-") == "-" or already_accepted(project, t):
            continue
        if t["name"].startswith("remotion") or t.get("requires_remotion_notice"):
            say(REMOTION_NOTICE)
            ok = ask(
                f"Do you confirm you are eligible for the Remotion Free License or hold a Company License "
                f"({t['name']} {t['version']})?",
                opts.remotion_eligible,
            )
            if not ok:
                say("Remotion not confirmed. Re-run with --mode hyperframes-only to skip Remotion. Nothing installed.")
                return 1
            record_license(project, t, "flag --remotion-eligible" if opts.remotion_eligible else "interactive")
            continue
        say(f"\n{t['name']} {t['version']}: {t['license']} - {t['license_url']}")
        if t.get("license_note"):
            say(f"  {t['license_note']}")
        if not ask(f"Accept the license of {t['name']}?", opts.accept_licenses):
            say("License not accepted. Nothing installed.")
            return 1
        record_license(project, t, "flag --accept-licenses" if opts.accept_licenses else "interactive")
    done: list[str] = []
    for s in todo:
        say(f"\n-> {s.tool['name']} {s.tool.get('version', '')}")
        if s.run is None:  # pragma: no cover - install steps always have a runner
            continue
        try:
            s.run()
        except subprocess.CalledProcessError as exc:
            raise BootstrapError(f"{s.tool['name']}: command failed with exit code {exc.returncode}") from None
        except OSError as exc:
            raise BootstrapError(f"{s.tool['name']}: {exc}") from None
        done.append(s.tool["name"])
    write_state(project, done)
    say("")
    say(f"Done: {len(done)} item(s) installed inside the project folder. PATH was not changed.")
    say("Check the result with:  bootstrap doctor")
    return 0


def write_state(project: Path, done: list[str]) -> None:
    p = project / STATE_DIR / STATE_FILE
    p.parent.mkdir(parents=True, exist_ok=True)
    old: dict[str, Any] = {}
    if p.is_file():
        try:
            old = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            old = {}
    runs = old.get("runs", [])
    runs.append({"at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"), "installed": done})
    p.write_text(json.dumps({"runs": runs}, indent=2) + "\n", encoding="utf-8")


def cmd_doctor(project: Path, manifest: dict[str, Any]) -> int:
    env = detect(project)
    say("PipeCut doctor (read-only: nothing is changed)")
    say("")
    print_environment(env)
    problems = 0
    say("")
    py = venv_python(project)
    say(f"Project venv   : {'present' if py.is_file() else 'missing (run the bootstrap)'}")
    if py.is_file():
        code, _ = run_quiet([str(py), "-c", "import pipecut_qc"])
        say(f"pipecut-qc     : {'importable' if code == 0 else 'not importable (run the bootstrap)'}")
        yaml_v = pip_installed_version(project, "PyYAML")
        say(f"PyYAML         : {yaml_v or 'missing'}")
    if not env.ffmpeg:
        problems += 1
        say("FFmpeg         : MISSING - the quality gate needs ffmpeg and ffprobe (see INSTALL.md)")
    else:
        want = next((t["version"] for t in manifest["tools"] if t["name"] == "ffmpeg"), "")
        if want and not env.ffmpeg.startswith(want):
            say(f"FFmpeg version : {env.ffmpeg} (pinned: {want}; other versions usually work)")
    if not env.python_ok:
        problems += 1
    accepted = read_licenses(project)
    say(f"Licenses       : {len(accepted)} accepted ({rel(project, licenses_path(project))})")
    say(
        f"Remotion       : {'installed' if npm_installed_version(project, 'remotion') else 'not installed'}"
        " - license: https://www.remotion.dev/license"
    )
    unverified = [t["name"] for t in manifest["tools"] if _tool_unverified(t)]
    if unverified:
        say(f"Manifest       : {len(unverified)} item(s) with sha256 TO_VERIFY: {', '.join(unverified)}")
    say("")
    say("Result: OK" if problems == 0 else f"Result: {problems} problem(s) found")
    return 0 if problems == 0 else 1


def _tool_unverified(tool: dict[str, Any]) -> bool:
    if tool["kind"] in ("pip", "npm", "file"):
        if "platforms" in tool:
            return any(not is_verified(p.get("sha256")) for p in tool["platforms"].values() if p.get("url"))
        return not is_verified(tool.get("sha256"))
    if tool["kind"] == "archive":
        return any(not is_verified(p.get("sha256")) for p in (tool.get("platforms") or {}).values() if p.get("url"))
    return False


def cmd_uninstall(project: Path, dry_run: bool, yes: bool) -> int:
    targets = [project / ".venv", project / STATE_DIR]
    present = [t for t in targets if t.exists()]
    say("Uninstall removes only what the bootstrap created inside the project folder:")
    for t in targets:
        say(f"  {rel(project, t)}  ({'present' if t.exists() else 'not present'})")
    say("Your videos, outputs, config and the repository files are not touched.")
    if not present:
        say("Nothing to remove.")
        return 0
    if dry_run:
        say("Dry run: nothing was removed.")
        return 0
    if not ask("Remove the folders listed above?", yes):
        say("Cancelled.")
        return 1
    for t in present:
        shutil.rmtree(inside(project, t))
        say(f"removed {rel(project, t)}")
    return 0


# ------------------------------------------------------------------------- entry point


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="bootstrap",
        description="Install PipeCut's tools into this project folder (no system changes, no telemetry).",
    )
    sub = p.add_subparsers(dest="command")
    inst = sub.add_parser("install", help="show the plan and install (default)")
    for sp in (p, inst):
        sp.add_argument("--dry-run", action="store_true", help="only show what would be done")
        sp.add_argument(
            "--with", dest="components", default="", help="extra components, comma separated (see manifest.lock.json)"
        )
        sp.add_argument("--mode", choices=MODES, default="full", help="hyperframes-only skips Remotion entirely")
        sp.add_argument("--yes", action="store_true", help="confirm the install plan without asking")
        sp.add_argument(
            "--accept-licenses",
            action="store_true",
            help="accept the licenses shown in the plan without asking (recorded with 'flag')",
        )
        sp.add_argument(
            "--remotion-eligible",
            action="store_true",
            help="confirm you are eligible for Remotion's free license or hold a company license",
        )
        sp.add_argument(
            "--allow-unverified",
            action="store_true",
            help="install items whose sha256 is still TO_VERIFY (not recommended)",
        )
    sub.add_parser("doctor", help="check the environment; changes nothing")
    un = sub.add_parser("uninstall", help="remove .venv and .pipecut from the project folder")
    un.add_argument("--dry-run", action="store_true")
    un.add_argument("--yes", action="store_true")
    p.add_argument("--project-dir", type=Path, default=Path(__file__).resolve().parent.parent, help=argparse.SUPPRESS)
    return p


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(errors="replace")
    args = build_parser().parse_args(argv)
    project: Path = args.project_dir.resolve()
    try:
        manifest = load_manifest(project / "manifest.lock.json")
        if args.command == "doctor":
            return cmd_doctor(project, manifest)
        if args.command == "uninstall":
            return cmd_uninstall(project, args.dry_run, args.yes)
        opts = Options(
            components=[c.strip() for c in args.components.split(",") if c.strip()],
            mode=args.mode,
            dry_run=args.dry_run,
            yes=args.yes,
            accept_licenses=args.accept_licenses,
            remotion_eligible=args.remotion_eligible,
            allow_unverified=args.allow_unverified,
        )
        return cmd_install(project, manifest, opts)
    except BootstrapError as exc:
        print(f"bootstrap: error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("bootstrap: interrupted; run it again to continue (it is idempotent)", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
