from __future__ import annotations

import copy
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from echoes_core.content import ContentError, load_city_pack, parse_echoes, parse_locations, validate_pack
from echoes_core.session import GameSession

ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = ROOT / "tools" / "validate_content.py"


def base_pack() -> dict:
    loc_a = {"id": "loc_a", "name": "Square A", "lat": 47.6, "lng": -122.3, "radius_m": 40}
    loc_b = {"id": "loc_b", "name": "Bridge B", "lat": 47.61, "lng": -122.31, "radius_m": 50}
    return {
        "locations": [loc_a, loc_b],
        "echoes": [_make_echo("echo_1", 1, "loc_a"), _make_echo("echo_2", 2, "loc_b")],
    }


def _make_echo(eid: str, day: int, lid: str) -> dict:
    return {
        "id": eid,
        "day_index": day,
        "act": 1,
        "district": "Old Quarter",
        "location_id": lid,
        "title": f"Title {eid}",
        "preview": "Preview text",
        "full_memory": "Full memory text",
        "standard_memory": "Standard memory text",
        "choices": [
            {"id": f"{eid}_comfort", "tone": "comfort", "text": "I am here.", "flags": ["soft"]},
            {"id": f"{eid}_confront", "tone": "confront", "text": "Tell me the truth."},
            {"id": f"{eid}_silence", "tone": "silence", "text": "..."},
        ],
    }


def write_pack(directory: Path, pack: dict) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "echoes.json").write_text(json.dumps(pack["echoes"]), encoding="utf-8")
    (directory / "locations.json").write_text(json.dumps(pack["locations"]), encoding="utf-8")
    return directory


def run_validator(pack_dir: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(VALIDATOR), str(pack_dir)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


def test_valid_base_pack_passes_and_matches_schemas():
    pack = base_pack()
    assert validate_pack(pack) == []
    locations = parse_locations(pack["locations"])
    echoes = parse_echoes(pack["echoes"])
    assert set(locations) == {"loc_a", "loc_b"}
    assert [e.id for e in echoes] == ["echo_1", "echo_2"]

    echo_schema = json.loads((ROOT / "content/schemas/echo.schema.json").read_text(encoding="utf-8"))
    loc_schema = json.loads((ROOT / "content/schemas/location.schema.json").read_text(encoding="utf-8"))
    for loc in pack["locations"]:
        assert set(loc_schema["required"]).issubset(loc)
    for echo in pack["echoes"]:
        assert set(echo_schema["required"]).issubset(echo)
        assert len(echo["choices"]) == echo_schema["properties"]["choices"]["maxItems"]


def test_load_city_pack_without_arg_resolves_default_pack():
    pack = load_city_pack()
    assert validate_pack(pack) == []


@pytest.mark.parametrize("bad_root", [None, [], "pack", 42])
def test_non_dict_pack_root_is_reported(bad_root):
    errors = validate_pack(bad_root)  # type: ignore[arg-type]
    assert errors and "Pack root must be a JSON object" in errors[0]


@pytest.mark.parametrize(
    ("key", "bad_value", "fragment"),
    [
        ("locations", "loc_a", "'locations' must be a JSON array"),
        ("echoes", None, "'echoes' must be a JSON array"),
        ("locations", [], "at least one location"),
        ("echoes", [], "at least one echo"),
    ],
)
def test_container_shape_errors(key, bad_value, fragment):
    pack = base_pack()
    pack[key] = bad_value
    errors = validate_pack(pack)
    assert any(fragment in e for e in errors), errors


@pytest.mark.parametrize(
    ("mutate", "fragment"),
    [
        (lambda p: p["locations"][1].update(id="loc_a"), "Duplicate location id: loc_a"),
        (lambda p: p["locations"][0].update(id=""), "non-empty string id"),
        (lambda p: p["locations"][0].update(id=["loc_a"]), "non-empty string id"),
        (lambda p: p["locations"][0].pop("id"), "non-empty string id"),
        (lambda p: p["locations"][0].update(name="   "), "Missing or empty name for location loc_a"),
        (lambda p: p["locations"][0].update(lat=91), "Invalid lat for location loc_a"),
        (lambda p: p["locations"][0].update(lat=-90.5), "Invalid lat for location loc_a"),
        (lambda p: p["locations"][0].update(lat="47.6"), "Invalid lat for location loc_a"),
        (lambda p: p["locations"][0].update(lat=float("nan")), "Invalid lat for location loc_a"),
        (lambda p: p["locations"][0].update(lat=float("inf")), "Invalid lat for location loc_a"),
        (lambda p: p["locations"][0].update(lat=True), "Invalid lat for location loc_a"),
        (lambda p: p["locations"][0].update(lat=10**400), "Invalid lat for location loc_a"),
        (lambda p: p["locations"][0].update(lng=180.1), "Invalid lng for location loc_a"),
        (lambda p: p["locations"][0].update(lng=None), "Invalid lng for location loc_a"),
        (lambda p: p["locations"][0].update(radius_m=0), "Invalid radius_m for location loc_a"),
        (lambda p: p["locations"][0].update(radius_m=-12), "Invalid radius_m for location loc_a"),
        (lambda p: p["locations"][0].update(radius_m=float("nan")), "Invalid radius_m for location loc_a"),
        (lambda p: p["locations"].append("not a dict"), "locations[2] must be a JSON object"),
        (lambda p: p["locations"][0].pop("radius_m"), None),  # radius_m defaults to 40 when omitted
    ],
)
def test_location_rules(mutate, fragment):
    pack = copy.deepcopy(base_pack())
    mutate(pack)
    errors = validate_pack(pack)
    if fragment is None:
        assert errors == [], errors
    else:
        assert any(fragment in e for e in errors), errors


def test_omitted_radius_m_uses_default_40():
    pack = base_pack()
    del pack["locations"][0]["radius_m"]
    assert validate_pack(pack) == []
    assert parse_locations(pack["locations"])["loc_a"].radius_m == 40.0


@pytest.mark.parametrize(
    ("mutate", "fragment"),
    [
        (lambda p: p["echoes"][1].update(id="echo_1"), "Duplicate echo id: echo_1"),
        (lambda p: p["echoes"][0].update(id=None), "non-empty string id"),
        (lambda p: p["echoes"][1].update(day_index=1), "Duplicate day_index: 1"),
        (lambda p: p["echoes"][0].update(day_index=0), "Invalid day_index for echo echo_1"),
        (lambda p: p["echoes"][0].update(day_index=True), "Invalid day_index for echo echo_1"),
        (lambda p: p["echoes"][0].update(day_index=1.5), "Invalid day_index for echo echo_1"),
        (lambda p: p["echoes"][0].update(day_index="1"), "Invalid day_index for echo echo_1"),
        (lambda p: p["echoes"][0].update(act=0), "Invalid act for echo echo_1"),
        (lambda p: p["echoes"][0].update(act=False), "Invalid act for echo echo_1"),
        (lambda p: p["echoes"][0].update(location_id="loc_missing"), "references unknown location loc_missing"),
        (lambda p: p["echoes"][0].update(location_id=["loc_a"]), "non-empty string location_id"),
        (lambda p: p["echoes"][0].update(title=""), "non-empty string title"),
        (lambda p: p["echoes"][0].pop("district"), "non-empty string district"),
        (lambda p: p["echoes"][0].update(preview=None), "non-empty string preview"),
        (lambda p: p["echoes"][0].update(full_memory=" "), "non-empty string full_memory"),
        (lambda p: p["echoes"][0].pop("standard_memory"), "non-empty string standard_memory"),
        (lambda p: p["echoes"].append(123), "echoes[2] must be a JSON object"),
    ],
)
def test_echo_rules(mutate, fragment):
    pack = copy.deepcopy(base_pack())
    mutate(pack)
    errors = validate_pack(pack)
    assert any(fragment in e for e in errors), errors


@pytest.mark.parametrize(
    ("mutate", "fragment"),
    [
        (lambda c: c[1].update(id=c[0]["id"]), "duplicate choice id: echo_1_comfort"),
        (lambda c: c.pop(), "must have comfort/confront/silence choices; missing silence"),
        (lambda c: c[1].update(tone="angry"), "invalid tone: 'angry'"),
        (lambda c: c[1].update(tone="comfort"), "2 choices with tone 'comfort'"),
        (lambda c: c[1].update(tone=["comfort"]), "invalid tone"),
        (lambda c: c[1].update(tone=None), "invalid tone"),
        (lambda c: c[0].update(text=""), "must have non-empty text"),
        (lambda c: c[0].update(id=""), "non-empty string id"),
        (lambda c: c[0].update(flags="soft"), "flags must be an array of strings"),
        (lambda c: c[0].update(flags=[1, 2]), "flags must be an array of strings"),
        (lambda c: c.append(copy.deepcopy(c[0])), "choices with tone 'comfort'"),
    ],
)
def test_choice_rules(mutate, fragment):
    pack = copy.deepcopy(base_pack())
    mutate(pack["echoes"][0]["choices"])
    errors = validate_pack(pack)
    assert any(fragment in e for e in errors), errors


def test_choices_non_array_is_reported():
    pack = base_pack()
    pack["echoes"][0]["choices"] = {"tone": "comfort"}
    assert any("choices must be a JSON array" in e for e in validate_pack(pack))


def test_validate_pack_never_raises_on_unhashable_or_mixed_values():
    pack = base_pack()
    pack["locations"][0]["id"] = {"nested": 1}
    pack["echoes"][0]["location_id"] = {"nested": 1}
    pack["echoes"][0]["choices"][0]["tone"] = {"tone": "comfort"}
    pack["echoes"][1]["day_index"] = [2]
    errors = validate_pack(pack)
    assert len(errors) >= 4


def test_schedule_requires_day_one_start():
    pack = base_pack()
    pack["echoes"][0]["day_index"] = 2
    pack["echoes"][1]["day_index"] = 3
    errors = validate_pack(pack)
    assert any("no echo has day_index 1" in e for e in errors), errors


def test_schedule_gap_is_flagged_and_matches_runtime_lock():
    pack = base_pack()
    pack["echoes"].append(_make_echo("echo_3", 4, "loc_a"))  # days 1, 2, 4 (missing day 3)
    errors = validate_pack(pack)
    assert any("non-contiguous day_index values" in e and "3" in e for e in errors), errors

    # Prove the rule reflects real GameSession progression: completing day 2 advances
    # current_day_index to 3, leaving day 4 permanently locked_time.
    session = GameSession(pack)
    now = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    for day, eid in ((1, "echo_1"), (2, "echo_2")):
        session.unlock_deduction(eid)
        session.respond(eid, "comfort", now + timedelta(days=day - 1))
    views = {v.echo.id: v.status for v in session.list_echo_views(now + timedelta(days=10))}
    assert session.state.current_day_index == 3
    assert views["echo_3"] == "locked_time"


def test_multiple_echoes_can_share_a_location_and_pack_can_exceed_15_days():
    pack = base_pack()
    for day in range(3, 17):
        pack["echoes"].append(_make_echo(f"echo_{day}", day, "loc_a"))
    assert validate_pack(pack) == []


def test_validator_cli_passes_real_packs():
    for rel in ("content/city-packs/pilot-city", "examples/custom-pack"):
        proc = run_validator(ROOT / rel)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert proc.stdout.startswith(f"OK: {ROOT / rel}")
        assert "Traceback" not in proc.stderr


def test_validator_cli_reports_rule_errors_cleanly(tmp_path):
    pack = base_pack()
    pack["echoes"][0]["location_id"] = "nowhere"
    proc = run_validator(write_pack(tmp_path / "bad-rules", pack))
    assert proc.returncode == 1
    assert f"INVALID: {tmp_path / 'bad-rules'}" in proc.stdout
    assert "- Echo echo_1 references unknown location nowhere" in proc.stdout
    assert proc.stderr == "" and "Traceback" not in proc.stdout


def test_validator_cli_reports_missing_files_without_traceback(tmp_path):
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    proc = run_validator(empty_dir)
    assert proc.returncode == 1
    assert "INVALID:" in proc.stdout
    assert "Missing required file:" in proc.stdout
    assert "Traceback" not in proc.stdout and proc.stderr == ""


def test_validator_cli_reports_malformed_json_without_traceback(tmp_path):
    bad = write_pack(tmp_path / "bad-json", base_pack())
    (bad / "echoes.json").write_text('{"broken": ', encoding="utf-8")
    proc = run_validator(bad)
    assert proc.returncode == 1
    assert "Invalid JSON in" in proc.stdout and "echoes.json" in proc.stdout
    assert "line 1" in proc.stdout
    assert "Traceback" not in proc.stdout and proc.stderr == ""


def test_cli_session_exits_cleanly_on_invalid_json(tmp_path):
    from echoes_cli.app import main

    bad = write_pack(tmp_path / "cli-bad-json", base_pack())
    (bad / "locations.json").write_text("[{", encoding="utf-8")
    with pytest.raises(SystemExit) as excinfo:
        main(["--pack", str(bad), "--save", str(tmp_path / "save.json"), "list"])
    assert "Content invalid:" in str(excinfo.value)
    assert "locations.json" in str(excinfo.value)


def test_load_city_pack_wraps_missing_files_in_content_error(tmp_path):
    with pytest.raises(ContentError, match="Missing required file"):
        load_city_pack(tmp_path)
