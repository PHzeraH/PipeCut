"""Checks measured from the picture and sound of synthetic clips."""

from __future__ import annotations

from pathlib import Path

from pipecut_qc import media, run_gate
from pipecut_qc.checks import CheckResult
from pipecut_qc.metadata import Metadata
from pipecut_qc.style import Style
from qc_media import TONE, Maker


def one(
    video: Path, name: str, style: Style, tools: media.Tools, fmt: str = "cut", meta: Metadata | None = None
) -> CheckResult:
    return run_gate(video, fmt=fmt, style=style, meta=meta, tools=tools, only=[name]).get(name)


# ---------------------------------------------------------------- format


def test_format_pass(maker: Maker, style: Style, tools: media.Tools) -> None:
    v = maker.clip("fmt_ok.mp4", dur=1.0, size=(1080, 1920), audio=None)
    assert one(v, "format", style, tools).status == "PASS"


def test_format_wrong_size(maker: Maker, style: Style, tools: media.Tools) -> None:
    v = maker.clip("fmt_720.mp4", dur=1.0, size=(720, 1280), audio=None)
    r = one(v, "format", style, tools)
    assert r.status == "FAIL"
    assert "720x1280" in r.failures[0].detail


def test_format_wrong_pixel_format(maker: Maker, style: Style, tools: media.Tools) -> None:
    v = maker.clip("fmt_444.mp4", dur=1.0, size=(1080, 1920), audio=None, pix_fmt="yuv444p")
    r = one(v, "format", style, tools)
    assert r.status == "FAIL"
    assert any("yuv444p" in f.detail for f in r.failures)


def test_format_untagged_color(maker: Maker, style: Style, tools: media.Tools) -> None:
    v = maker.clip("fmt_untagged.mp4", dur=1.0, size=(1080, 1920), audio=None, bt709=False)
    r = one(v, "format", style, tools)
    assert r.status == "FAIL"
    assert any("color" in f.detail for f in r.failures)


# ---------------------------------------------------------------- duration


def test_duration_inside_range(maker: Maker, style: Style, tools: media.Tools) -> None:
    assert one(maker.clip("base.mp4"), "duration", style, tools).status == "PASS"


def test_duration_too_long(maker: Maker, style: Style, tools: media.Tools) -> None:
    r = one(maker.clip("long.mp4", dur=7.0), "duration", style, tools)
    assert r.status == "FAIL"
    assert "over the maximum" in r.failures[0].detail


def test_duration_too_short(maker: Maker, style: Style, tools: media.Tools) -> None:
    assert one(maker.clip("short.mp4", dur=1.5), "duration", style, tools).status == "FAIL"


def test_duration_short_with_reason(maker: Maker, style: Style, tools: media.Tools) -> None:
    meta = Metadata(short_reason="source has no more content")
    r = one(maker.clip("short.mp4", dur=1.5), "duration", style, tools, meta=meta)
    assert r.status == "PASS"
    assert "source has no more content" in r.note


def test_duration_news_limit(maker: Maker, style: Style, tools: media.Tools) -> None:
    assert one(maker.clip("long.mp4", dur=7.0), "duration", style, tools, fmt="news").status == "FAIL"


# ---------------------------------------------------------------- A/V alignment


def test_av_aligned(maker: Maker, style: Style, tools: media.Tools) -> None:
    assert one(maker.clip("base.mp4"), "av_alignment", style, tools).status == "PASS"


def test_av_audio_shorter(maker: Maker, style: Style, tools: media.Tools) -> None:
    v = maker.clip("av_short_audio.mp4", audio_dur=3.4)
    r = one(v, "av_alignment", style, tools)
    assert r.status == "FAIL"
    assert "lengths differ" in r.failures[0].detail


def test_av_audio_offset(maker: Maker, style: Style, tools: media.Tools) -> None:
    v = maker.clip("av_offset.mp4", audio_offset=0.3, audio_dur=3.7)
    r = one(v, "av_alignment", style, tools)
    assert r.status == "FAIL"
    assert any("start" in f.detail for f in r.failures)


def test_av_no_audio(maker: Maker, style: Style, tools: media.Tools) -> None:
    v = maker.clip("silent_video.mp4", audio=None)
    assert one(v, "av_alignment", style, tools).status == "FAIL"


# ---------------------------------------------------------------- silences (news)

GAP = f"{TONE}*not(between(t,2.0,2.5))*lt(t,3.2)"


def test_silence_gap_fails_in_news(maker: Maker, style: Style, tools: media.Tools) -> None:
    r = one(maker.clip("gap.mp4", audio=GAP), "silences", style, tools, fmt="news")
    assert r.status == "FAIL"
    assert abs(r.failures[0].t - 2.0) < 0.1


def test_silence_continuous_passes_in_news(maker: Maker, style: Style, tools: media.Tools) -> None:
    # the tone stops at 3.0 s: the trailing silence runs to the end and is ignored
    r = one(maker.clip("base.mp4", audio=f"{TONE}*lt(t,3.0)"), "silences", style, tools, fmt="news")
    assert r.status == "PASS"


def test_silence_rule_not_applicable_to_cut(maker: Maker, style: Style, tools: media.Tools) -> None:
    assert one(maker.clip("gap.mp4", audio=GAP), "silences", style, tools).status == "NOT_APPLICABLE"


# ---------------------------------------------------------------- cut points


def test_cut_point_in_silence_passes(maker: Maker, style: Style, tools: media.Tools) -> None:
    r = one(maker.clip("gap.mp4", audio=GAP), "cut_points", style, tools, fmt="news", meta=Metadata(cuts=(2.25,)))
    assert r.status == "PASS"


def test_cut_point_in_sound_fails(maker: Maker, style: Style, tools: media.Tools) -> None:
    r = one(maker.clip("gap.mp4", audio=GAP), "cut_points", style, tools, fmt="news", meta=Metadata(cuts=(2.25, 1.0)))
    assert r.status == "FAIL"
    assert [f.t for f in r.failures] == [1.0]


def test_cut_points_without_list_not_applicable(maker: Maker, style: Style, tools: media.Tools) -> None:
    assert one(maker.clip("gap.mp4", audio=GAP), "cut_points", style, tools, fmt="news").status == "NOT_APPLICABLE"


def test_cut_points_cut_format_needs_words(maker: Maker, style: Style, tools: media.Tools) -> None:
    r = one(maker.clip("base.mp4"), "cut_points", style, tools, meta=Metadata(cuts=(1.0,)))
    assert r.status == "NOT_APPLICABLE"
    assert "words" in r.note


# ---------------------------------------------------------------- ending breath

ENDS_AT_3 = f"{TONE}*lt(t,3.0)"


def test_ending_breath_pass(maker: Maker, style: Style, tools: media.Tools) -> None:
    r = one(maker.clip("base.mp4", audio=ENDS_AT_3), "ending_breath", style, tools)
    assert r.status == "PASS"
    assert r.value.startswith("1.0")


def test_ending_breath_abrupt(maker: Maker, style: Style, tools: media.Tools) -> None:
    r = one(maker.clip("abrupt.mp4", audio=f"{TONE}*lt(t,3.8)"), "ending_breath", style, tools)
    assert r.status == "FAIL"
    assert "abrupt" in r.failures[0].detail


def test_ending_breath_too_long(maker: Maker, style: Style, tools: media.Tools) -> None:
    r = one(maker.clip("long_tail.mp4", audio=f"{TONE}*lt(t,2.0)"), "ending_breath", style, tools)
    assert r.status == "FAIL"
    assert "too long" in r.failures[0].detail


def test_ending_breath_with_end_card(maker: Maker, style: Style, tools: media.Tools) -> None:
    # speech to 2.0 s, end card from 3.0 s: 1.0 s of breath
    meta = Metadata(end_card_start=3.0)
    r = one(maker.clip("long_tail.mp4", audio=f"{TONE}*lt(t,2.0)"), "ending_breath", style, tools, meta=meta)
    assert r.status == "PASS"


def test_ending_breath_no_audio(maker: Maker, style: Style, tools: media.Tools) -> None:
    r = one(maker.clip("silent_video.mp4", audio=None), "ending_breath", style, tools)
    assert r.status == "NOT_APPLICABLE"


# ---------------------------------------------------------------- loudness


def test_loudness_on_target(maker: Maker, style: Style, tools: media.Tools) -> None:
    v = maker.at_loudness(maker.clip("base.mp4"), "lufs14.mp4", -14.0)
    assert one(v, "loudness", style, tools).status == "PASS"


def test_loudness_too_loud(maker: Maker, style: Style, tools: media.Tools) -> None:
    v = maker.at_loudness(maker.clip("base.mp4"), "lufs11.mp4", -11.0)
    r = one(v, "loudness", style, tools)
    assert r.status == "FAIL"
    assert "integrated" in r.failures[0].detail


def test_loudness_too_quiet(maker: Maker, style: Style, tools: media.Tools) -> None:
    v = maker.at_loudness(maker.clip("base.mp4"), "lufs20.mp4", -20.0)
    assert one(v, "loudness", style, tools).status == "FAIL"


def test_true_peak_too_high(maker: Maker, style: Style, tools: media.Tools) -> None:
    # quiet tone with short loud clicks: on-target loudness but peaks near full scale
    clicks = "0.05*sin(2*PI*440*t)+0.9*lt(mod(t,0.5),0.002)"
    v = maker.at_loudness(maker.clip("clicks.mp4", audio=clicks), "clicks14.mp4", -14.0)
    r = one(v, "loudness", style, tools)
    assert r.status == "FAIL"
    assert any("true peak" in f.detail for f in r.failures)


def test_loudness_no_audio(maker: Maker, style: Style, tools: media.Tools) -> None:
    assert one(maker.clip("silent_video.mp4", audio=None), "loudness", style, tools).status == "FAIL"


# ---------------------------------------------------------------- black and frozen frames

BLACK_MID = "drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable='between(t,1.5,2.0)'"
BLACK_TAIL = "drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable='gte(t,3.2)'"
FREEZE_MID = "split[a][b];[a][b]freezeframes=first=30:last=60:replace=30"


def test_no_black_frames(maker: Maker, style: Style, tools: media.Tools) -> None:
    assert one(maker.clip("base.mp4"), "black_frames", style, tools).status == "PASS"


def test_black_frames_in_the_middle(maker: Maker, style: Style, tools: media.Tools) -> None:
    r = one(maker.clip("black_mid.mp4", vf=BLACK_MID), "black_frames", style, tools)
    assert r.status == "FAIL"
    assert abs(r.failures[0].t - 1.5) < 0.1


def test_black_frames_at_the_end_are_ignored(maker: Maker, style: Style, tools: media.Tools) -> None:
    assert one(maker.clip("black_tail.mp4", vf=BLACK_TAIL), "black_frames", style, tools).status == "PASS"


def test_no_frozen_frames(maker: Maker, style: Style, tools: media.Tools) -> None:
    assert one(maker.clip("base.mp4"), "frozen_frames", style, tools).status == "PASS"


def test_frozen_frames_in_the_middle(maker: Maker, style: Style, tools: media.Tools) -> None:
    r = one(maker.clip("freeze_mid.mp4", vf=FREEZE_MID), "frozen_frames", style, tools)
    assert r.status == "FAIL"
    # lossy encoding refines the frozen picture for a few frames, so detection may start a little late
    assert 0.95 <= r.failures[0].t <= 1.5
