"""Command line behaviour: exit codes, report files, clean errors."""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

import pytest
from pipecut_qc import media
from pipecut_qc.cli import main
from qc_media import TEST_STYLE_DICT, Maker


@pytest.fixture(scope="module")
def style_file(tmp_path_factory: pytest.TempPathFactory) -> Path:
    import yaml

    p = tmp_path_factory.mktemp("style") / "test.style.yaml"
    p.write_text(yaml.safe_dump(TEST_STYLE_DICT), encoding="utf-8")
    return p


def _run(args: list[str], tools: media.Tools) -> int:
    return main([*args, "--ffmpeg", tools.ffmpeg, "--ffprobe", tools.ffprobe])


def test_cli_pass_writes_reports(maker: Maker, tools: media.Tools, style_file: Path, tmp_path: Path) -> None:
    video = maker.at_loudness(
        maker.clip("cli_src.mp4", size=(1080, 1920), audio="0.3*sin(2*PI*440*t)*lt(t,3.0)"), "cli_ok.mp4", -14.0
    )
    out = tmp_path / "rep"
    code = _run([str(video), "--style", str(style_file), "--out", str(out), "--quiet"], tools)
    report = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert code == 0, report
    assert report["result"] == "PASS"
    assert report["video"] == "cli_ok.mp4"  # file name only, never a full path
    assert {c["status"] for c in report["checks"]} <= {"PASS", "FAIL", "NOT_APPLICABLE"}
    md = (out / "report.md").read_text(encoding="utf-8")
    assert "Result: PASS" in md


def test_cli_fail_exit_code(maker: Maker, tools: media.Tools, style_file: Path, tmp_path: Path) -> None:
    video = maker.clip("long.mp4", dur=7.0)
    out = tmp_path / "rep"
    assert _run([str(video), "--style", str(style_file), "--out", str(out), "--quiet"], tools) == 1
    report = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert report["result"] == "FAIL"
    failing = [c for c in report["checks"] if c["status"] == "FAIL"]
    assert all(c["failures"] and "t" in c["failures"][0] for c in failing)


def test_cli_missing_video(tools: media.Tools, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run([str(tmp_path / "nope.mp4")], tools) == 2
    err = capsys.readouterr().err
    assert "video not found" in err
    assert "Traceback" not in err


def test_cli_not_a_video(tools: media.Tools, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    junk = tmp_path / "junk.mp4"
    junk.write_bytes(b"this is not a video")
    assert _run([str(junk)], tools) == 2
    err = capsys.readouterr().err
    assert "could not read" in err
    assert "Traceback" not in err


def test_cli_bad_style(maker: Maker, tools: media.Tools, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text("loudness:\n  integrated: -14\n", encoding="utf-8")
    assert _run([str(maker.clip("base.mp4")), "--style", str(bad)], tools) == 2
    assert "unknown key" in capsys.readouterr().err


def test_cli_bad_meta(maker: Maker, tools: media.Tools, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    bad = tmp_path / "meta.json"
    bad.write_text("[1, 2]", encoding="utf-8")
    assert _run([str(maker.clip("base.mp4")), "--meta", str(bad)], tools) == 2
    assert "JSON object" in capsys.readouterr().err


def test_cli_missing_ffmpeg(maker: Maker, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code = main(
        [
            str(maker.clip("base.mp4")),
            "--ffmpeg",
            str(tmp_path / "no" / "ffmpeg"),
            "--ffprobe",
            str(tmp_path / "no" / "ffprobe"),
        ]
    )
    assert code == 2
    err = capsys.readouterr().err
    assert "not found" in err
    assert "Traceback" not in err


def test_find_tools_uses_bootstrap_ffmpeg(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """With nothing on PATH and no env vars, the FFmpeg the bootstrap put in .pipecut/tools is found."""
    exe = ".exe" if os.name == "nt" else ""
    bin_dir = tmp_path / ".pipecut" / "tools" / "ffmpeg" / "ffmpeg-9.1-essentials_build" / "bin"
    bin_dir.mkdir(parents=True)
    for name in ("ffmpeg", "ffprobe"):
        (bin_dir / f"{name}{exe}").write_bytes(b"")
    monkeypatch.delenv("PIPECUT_FFMPEG", raising=False)
    monkeypatch.delenv("PIPECUT_FFPROBE", raising=False)
    monkeypatch.setattr(shutil, "which", lambda _name: None)
    monkeypatch.chdir(tmp_path)
    found = media.find_tools()
    assert Path(found.ffmpeg) == bin_dir / f"ffmpeg{exe}"
    assert Path(found.ffprobe) == bin_dir / f"ffprobe{exe}"
