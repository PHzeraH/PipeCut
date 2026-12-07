"""Bootstrap logic: manifest rules, plan, refusal of unverified hashes, safe extraction, licenses."""

from __future__ import annotations

import io
import json
import shutil
import subprocess
import tarfile
import zipfile
from pathlib import Path

import pipecut_bootstrap as bs
import pytest

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "manifest.lock.json"


@pytest.fixture
def project(tmp_path: Path) -> Path:
    shutil.copy(MANIFEST, tmp_path / "manifest.lock.json")
    return tmp_path


def _opts(**kw: object) -> bs.Options:
    base: dict[str, object] = dict(
        components=[],
        mode="full",
        dry_run=True,
        yes=False,
        accept_licenses=False,
        remotion_eligible=False,
        allow_unverified=False,
    )
    base.update(kw)
    return bs.Options(**base)  # type: ignore[arg-type]


def test_manifest_is_valid() -> None:
    data = bs.load_manifest(MANIFEST)
    assert data["components"]["core"]["always"] is True


def test_manifest_every_tool_has_license_source_and_hash_field() -> None:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for tool in data["tools"]:
        assert tool["source"].startswith("https://"), tool["name"]
        assert tool["license"] and tool["license_url"].startswith("https://"), tool["name"]
        has_hash = "sha256" in tool or all("sha256" in p or p.get("url") is None for p in tool["platforms"].values())
        assert has_hash, tool["name"]


def test_manifest_pins_versions_from_the_license_audit() -> None:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    versions = {t["name"]: t["version"] for t in data["tools"]}
    assert versions["remotion"] == "4.0.548"
    assert versions["hyperframes"] == "0.10.17"
    assert versions["gsap"] == "3.15.1"
    assert versions["ffmpeg"] == "9.1"
    assert versions["faster-whisper"] == "1.2.1"
    assert versions["rembg"] == "2.0.89"


def test_rembg_is_pinned_to_isnet() -> None:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    rembg = next(t for t in data["tools"] if t["name"] == "rembg")
    assert rembg["enforced_settings"]["model"] == "isnet-general-use"
    cutout = data["components"]["cutout"]["items"]
    assert "isnet-general-use" in cutout
    assert not any("bria" in item or "rmbg" in item.lower() for item in cutout)


def test_gsap_is_optional() -> None:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert not data["components"]["gsap"].get("always")
    assert "gsap" not in data["components"]["motion"]["items"]


def test_manifest_rejects_disallowed_host() -> None:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    ffmpeg = next(t for t in data["tools"] if t["name"] == "ffmpeg")
    ffmpeg["platforms"]["windows-x86_64"]["url"] = "https://example.invalid/ffmpeg.zip"
    with pytest.raises(bs.BootstrapError, match="not allowed"):
        bs.validate_manifest(data)


def test_is_verified() -> None:
    assert not bs.is_verified("TO_VERIFY")
    assert bs.is_verified("a" * 64)
    assert not bs.is_verified("g" * 64)


def test_unverified_items_are_refused_by_default(project: Path) -> None:
    manifest = bs.load_manifest(project / "manifest.lock.json")
    env = bs.detect(project)
    steps = bs.build_plan(manifest, env, _opts(components=["cutout"]))
    rembg = next(s for s in steps if s.tool["name"] == "rembg")
    assert rembg.action == "refuse"
    assert rembg.run is None
    allowed = bs.build_plan(manifest, env, _opts(components=["cutout"], allow_unverified=True))
    assert next(s for s in allowed if s.tool["name"] == "rembg").action == "install"


def test_hyperframes_only_mode_skips_remotion(project: Path) -> None:
    manifest = bs.load_manifest(project / "manifest.lock.json")
    names = [t["name"] for t in bs.select_tools(manifest, _opts(components=["motion"], mode="hyperframes-only"))]
    assert "hyperframes" in names
    assert not any(n.startswith("remotion") for n in names)


def test_unknown_component(project: Path) -> None:
    manifest = bs.load_manifest(project / "manifest.lock.json")
    with pytest.raises(bs.BootstrapError, match="unknown component"):
        bs.select_tools(manifest, _opts(components=["nope"]))


def test_dry_run_changes_nothing_and_shows_remotion_notice(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    before = sorted(p.name for p in project.iterdir())
    code = bs.main(["--project-dir", str(project), "--dry-run", "--with", "motion"])
    out = capsys.readouterr().out
    assert code == 0
    assert "REMOTION LICENSE NOTICE" in out
    assert "https://www.remotion.dev/license" in out
    assert "hyperframes-only" in out
    assert "Nothing was changed" in out
    assert sorted(p.name for p in project.iterdir()) == before


def test_doctor_is_read_only(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    before = sorted(p.name for p in project.iterdir())
    bs.main(["--project-dir", str(project), "doctor"])
    assert "read-only" in capsys.readouterr().out
    assert sorted(p.name for p in project.iterdir()) == before


def test_install_without_tty_or_yes_is_cancelled(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    code = bs.main(["--project-dir", str(project)])
    assert code == 1
    assert not (project / ".venv").exists()


def test_uninstall_dry_run(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (project / ".pipecut").mkdir()
    assert bs.main(["--project-dir", str(project), "uninstall", "--dry-run"]) == 0
    assert (project / ".pipecut").exists()


def test_license_record_is_idempotent(project: Path) -> None:
    tool = {"name": "x", "version": "1", "license": "MIT", "license_url": "https://example.org"}
    bs.record_license(project, tool, "test")
    bs.record_license(project, tool, "test")
    data = json.loads((project / ".pipecut" / "licenses-accepted.json").read_text(encoding="utf-8"))
    assert len(data["accepted"]) == 1
    assert bs.already_accepted(project, tool)


def test_safe_extract_rejects_traversal_zip(tmp_path: Path) -> None:
    archive = tmp_path / "evil.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("../escape.txt", "x")
    with pytest.raises(bs.BootstrapError, match="escapes"):
        bs.safe_extract(archive, tmp_path / "out")
    assert not (tmp_path / "escape.txt").exists()


def test_safe_extract_rejects_traversal_tar(tmp_path: Path) -> None:
    archive = tmp_path / "evil.tar"
    with tarfile.open(archive, "w") as tf:
        data = b"x"
        info = tarfile.TarInfo("../escape.txt")
        info.size = len(data)
        tf.addfile(info, io.BytesIO(data))
    with pytest.raises(bs.BootstrapError, match="escapes"):
        bs.safe_extract(archive, tmp_path / "out")


def test_safe_extract_ok(tmp_path: Path) -> None:
    archive = tmp_path / "ok.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("tool/bin/readme.txt", "hello")
    bs.safe_extract(archive, tmp_path / "out")
    assert (tmp_path / "out" / "tool" / "bin" / "readme.txt").read_text() == "hello"


def test_download_refuses_other_hosts(tmp_path: Path) -> None:
    with pytest.raises(bs.BootstrapError, match="refused"):
        bs.download("https://example.invalid/x.zip", tmp_path / "x.zip", None, {"github.com"})
    with pytest.raises(bs.BootstrapError, match="refused"):
        bs.download("http://github.com/x.zip", tmp_path / "x.zip", None, {"github.com"})


def test_inside_refuses_outside_paths(tmp_path: Path) -> None:
    with pytest.raises(bs.BootstrapError, match="outside"):
        bs.inside(tmp_path / "project", tmp_path / "elsewhere")


def test_core_items_are_all_pinned() -> None:
    """Every downloadable item of the core component has a real sha256, so a plain install never needs
    --allow-unverified."""
    manifest = bs.load_manifest(MANIFEST)
    core = [t for t in manifest["tools"] if t["component"] == "core"]
    assert core
    for tool in core:
        assert not bs._tool_unverified(tool), tool["name"]


def test_pinned_pip_item_uses_a_requirements_file(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """pip rejects --hash on the command line: the pinned hashes must go into a requirements file."""
    manifest = bs.load_manifest(project / "manifest.lock.json")
    monkeypatch.setattr(bs, "pip_installed_version", lambda _p, _pkg: None)
    steps = bs.build_plan(manifest, bs.detect(project), _opts())
    step = next(s for s in steps if s.tool["name"] == "pyyaml")
    assert step.action == "install" and step.run is not None
    shown = " ".join(step.lines)
    assert "--hash" not in shown.split("write file:")[0]  # never on the pip command line
    assert "--require-hashes" in shown and " -r " in shown
    calls: list[list[str]] = []
    monkeypatch.setattr(subprocess, "run", lambda cmd, check: calls.append(list(cmd)))
    step.run()
    req = project / ".pipecut" / "requirements" / "pyyaml.txt"
    text = req.read_text(encoding="utf-8")
    assert text.startswith("PyYAML==6.0.4")
    hashes = bs._as_list(step.tool["sha256"])
    assert all(f"--hash=sha256:{h}" in text for h in hashes)
    assert calls and not any(a.startswith("--hash") for a in calls[0])
    assert calls[0][-2:] == ["-r", str(req)]
