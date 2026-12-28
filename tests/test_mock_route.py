from __future__ import annotations

import json
import subprocess
import sys
import threading
import xml.etree.ElementTree as ET
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import mock_route  # noqa: E402
from echoes_core.content import load_city_pack, parse_echoes, parse_locations  # noqa: E402
from echoes_core.models import Location, UnlockMode  # noqa: E402
from echoes_core.progress import haversine_m  # noqa: E402
from echoes_core.save import load_state  # noqa: E402
from echoes_cli.server import build_handler  # noqa: E402


@pytest.fixture()
def live_server(tmp_path):
    save_path = tmp_path / "mock-save.json"
    handler = build_handler("content/city-packs/pilot-city", str(save_path))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}", save_path
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def pilot_echo_and_location():
    pack = load_city_pack(str(ROOT / "content" / "city-packs" / "pilot-city"))
    echo = parse_echoes(pack["echoes"])[0]
    locations = parse_locations(pack["locations"])
    return echo, locations[echo.location_id]


def test_route_has_both_in_and_out_points_with_exact_engine_distances():
    echo, loc = pilot_echo_and_location()
    waypoints = mock_route.build_route(echo, loc)
    assert len(waypoints) == 8
    assert sum(wp["expected_in_radius"] for wp in waypoints) == 3
    for wp in waypoints:
        actual_dist = haversine_m(loc.lat, loc.lng, wp["lat"], wp["lng"])
        assert abs(actual_dist - wp["distance_m"]) < 0.05  # matches haversine to within 5 cm
        assert wp["expected_in_radius"] == (actual_dist <= loc.radius_m)


def test_route_adapts_to_large_and_small_radii():
    echo, loc = pilot_echo_and_location()
    for radius in (5.0, 15.0, 40.0, 200.0):
        custom_loc = Location(id=loc.id, name=loc.name, lat=loc.lat, lng=loc.lng, radius_m=radius)
        waypoints = mock_route.build_route(echo, custom_loc)
        inner = next(wp for wp in waypoints if wp["name"] == "just_inside")
        outer = next(wp for wp in waypoints if wp["name"] == "just_outside")
        assert inner["expected_in_radius"] and 0 < inner["distance_m"] < radius
        assert not outer["expected_in_radius"] and outer["distance_m"] > radius


def test_waypoint_times_advance_at_walking_speed():
    echo, loc = pilot_echo_and_location()
    waypoints = mock_route.build_route(echo, loc)
    offsets = [wp["offset_s"] for wp in waypoints]
    assert offsets == sorted(offsets) and offsets[0] == 0 and offsets[-1] > offsets[0]
    parsed = [wp["time"] for wp in waypoints]
    assert all(t.endswith("Z") and t.startswith("2026-01-01T12:") for t in parsed)


def test_gpx_output_is_valid_gpx_11_route(tmp_path):
    echo, loc = pilot_echo_and_location()
    payload = mock_route.route_payload(echo, loc, mock_route.build_route(echo, loc))
    text = mock_route.format_gpx(payload)
    root = ET.fromstring(text)
    ns = {"g": mock_route.GPX_NS}
    assert root.tag == f"{{{mock_route.GPX_NS}}}gpx"
    assert root.attrib["version"] == "1.1"
    rtepts = root.findall("g:rte/g:rtept", ns)
    assert len(rtepts) == 8
    for pt in rtepts:
        assert float(pt.attrib["lat"]) and float(pt.attrib["lon"])
        assert pt.find("g:name", ns).text
        assert pt.find("g:time", ns).text.endswith("Z")


def test_replay_verifies_both_in_radius_and_out_of_radius(live_server):
    base_url, save_path = live_server
    echo, loc = pilot_echo_and_location()
    waypoints = mock_route.build_route(echo, loc)
    ok, results = mock_route.replay_route(base_url, echo.id, waypoints)
    assert ok is True, results
    assert len(results) == 8 and all(r["passed"] for r in results)

    # Replay walks through the target then leaves: echo is unlocked by visit, and
    # the final out-of-radius points were still rejected (not bypassed by state).
    state = load_state(save_path)
    assert state.unlocked_echoes[echo.id] == UnlockMode.VISIT
    assert echo.id not in state.completed_echoes


def test_replay_flags_mismatched_expectation(live_server):
    base_url, _ = live_server
    echo, loc = pilot_echo_and_location()
    waypoints = mock_route.build_route(echo, loc)
    tampered = [dict(waypoints[0], expected_in_radius=True)] + waypoints[1:]
    ok, results = mock_route.replay_route(base_url, echo.id, tampered)
    assert ok is False
    assert results[0]["passed"] is False and results[1]["passed"] is True


def test_replay_unreachable_server_fails_cleanly():
    echo, loc = pilot_echo_and_location()
    waypoints = mock_route.build_route(echo, loc)[:1]
    ok, results = mock_route.replay_route("http://127.0.0.1:1", echo.id, waypoints)
    assert ok is False
    assert results[0]["passed"] is False and "server" in results[0]["detail"]


def test_cli_formats_and_exit_codes(tmp_path, capsys):
    out_gpx = tmp_path / "route.gpx"
    rc = mock_route.main(["--format", "gpx", "--out", str(out_gpx)])
    assert rc == 0
    assert out_gpx.read_text(encoding="utf-8").lstrip().startswith("<gpx")

    capsys.readouterr()
    rc = mock_route.main(["content/city-packs/pilot-city", "--format", "json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["echo_id"] == "echo_001" and len(payload["waypoints"]) == 8

    with pytest.raises(SystemExit) as exc:
        mock_route.main(["--echo", "missing_echo"])
    assert "Unknown echo id" in str(exc.value)


def test_cli_subprocess_table_and_replay_exit(live_server):
    base_url, _ = live_server
    proc = subprocess.run(
        [sys.executable, "tools/mock_route.py", "content/city-packs/pilot-city"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0 and "expected" in proc.stdout and "in (200)" in proc.stdout and "out (400)" in proc.stdout

    proc_replay = subprocess.run(
        [sys.executable, "tools/mock_route.py", "examples/custom-pack", "--replay", base_url],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    # Example pack echo belongs to another pack, so the pilot server returns 404 per point
    # and replay correctly fails instead of reporting a false pass.
    assert proc_replay.returncode == 1
    assert "REPLAY FAILED" in proc_replay.stdout

    proc_ok = subprocess.run(
        [sys.executable, "tools/mock_route.py", "content/city-packs/pilot-city", "--replay", base_url],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc_ok.returncode == 0, proc_ok.stdout + proc_ok.stderr
    assert "REPLAY OK" in proc_ok.stdout
