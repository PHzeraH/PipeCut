"""The motion skill, the style guide and the manifest must agree on the same numbers."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pipecut_bootstrap as bs
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / "skills" / "motion"
SOURCE = (SKILL / "src" / "motion.tsx").read_text(encoding="utf-8")


def _style(section: str) -> dict[str, Any]:
    data = yaml.safe_load((REPO / "style" / "example.style.yaml").read_text(encoding="utf-8"))
    return dict(data[section])


def _manifest() -> dict[str, Any]:
    return bs.load_manifest(REPO / "manifest.lock.json")


def _default(component: str, prop: str) -> str:
    """Default value of a prop in ``export const <component> ... = ({ prop = value, ... })``."""
    signature = SOURCE.split(f"export const {component}:", 1)[1].split("=> {", 1)[0]
    match = re.search(rf"\b{prop} = ([^,\n}}]+)", signature)
    assert match, f"{component}.{prop} has no default"
    return match.group(1).strip().strip('"')


def test_caption_defaults_match_the_style_guide() -> None:
    captions = _style("captions")
    assert float(_default("WordCaptions", "centerY")) == captions["centre_y_px"]
    assert float(_default("WordCaptions", "fontSize")) == captions["font_px"]
    assert float(_default("WordCaptions", "maxWidth")) == captions["max_width_px"]
    assert _default("WordCaptions", "activeColor") == captions["active_word_color"]


def test_motion_defaults_match_the_style_guide() -> None:
    motion = _style("motion")
    assert float(_default("WordCaptions", "duration")) == motion["caption_word_s"]
    assert float(_default("LayoutSwitch", "duration")) == motion["layout_switch_s"]
    for name, key in (("BRAKE", "enter_curve"), ("SMOOTH", "exit_curve")):
        match = re.search(rf"export const {name} = Easing\.bezier\(([^)]*)\)", SOURCE)
        assert match
        assert [float(n) for n in match.group(1).split(",")] == motion[key]


def test_npm_versions_are_exact_and_match_the_manifest() -> None:
    package = json.loads((SKILL / "package.json").read_text(encoding="utf-8"))
    pins = {**package["dependencies"], **package["devDependencies"]}
    assert all(re.fullmatch(r"\d+\.\d+\.\d+", v) for v in pins.values()), pins
    versions = {t.get("package"): t["version"] for t in _manifest()["tools"] if t["kind"] == "npm"}
    assert pins["remotion"] == versions["remotion"]
    assert pins["@remotion/cli"] == versions["@remotion/cli"]


def test_npm_lock_has_a_hash_for_every_download() -> None:
    lock = json.loads((SKILL / "package-lock.json").read_text(encoding="utf-8"))
    for name, entry in lock["packages"].items():
        if "resolved" in entry:
            assert entry["resolved"].startswith("https://registry.npmjs.org/"), name
            assert entry["integrity"].startswith("sha512-"), name


def test_sounds_are_pinned_and_free_to_use() -> None:
    manifest = _manifest()
    sounds = [t for t in manifest["tools"] if t["component"] == "sfx"]
    assert [t["name"] for t in sounds] == manifest["components"]["sfx"]["items"]
    for tool in sounds:
        entry = tool["platforms"]["any"]
        assert tool["license"] == "CC0-1.0"
        assert bs.is_verified(entry["sha256"])
        assert re.search(r"/[0-9a-f]{40}/", entry["url"]), "the URL must name a commit"
        assert entry["dest"] == f"{_style('motion')['sound_files'][tool['name']]}"


@pytest.mark.parametrize("name", ["whoosh-medium-soft", "swish-soft"])
def test_sound_volume_in_the_skill_matches_the_style_guide(name: str) -> None:
    volume = _style("motion")["sound_volume"][name]
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert re.search(rf"`{name}` at (?:volume )?{volume}\b", text)
