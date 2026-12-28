"""Generate and replay mock GPS routes for repeatable proximity testing.

Zero-dependency harness for #20 (and M1 phone playtests):

1. ``--format table`` (default): prints waypoint lat/lng and expected in/out result,
   handy for Chrome DevTools -> Sensors -> Location overrides on a USB-connected phone.
2. ``--format json --out route.json``: machine-readable waypoints with distances and
   expected unlock outcome, computed with the engine's own ``haversine_m``.
3. ``--format gpx --out route.gpx``: GPX 1.1 route with timing at walking speed (~1.4 m/s)
   for Android mock-location apps on a physical phone.
4. ``--replay http://127.0.0.1:8765``: POSTs every waypoint to ``/api/unlock/visit``
   and verifies out-of-radius points are rejected and in-radius points unlock.
   Pass a disposable ``--save`` path to ``serve.py`` when replaying so your real
   playtest save is not modified.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Allow running from repo root without installation.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from echoes_core.content import ContentError, load_city_pack, parse_echoes, parse_locations, validate_pack  # noqa: E402
from echoes_core.models import Echo, Location  # noqa: E402
from echoes_core.progress import haversine_m  # noqa: E402

EARTH_RADIUS_M = 6371000.0  # matches echoes_core.progress.haversine_m
WALK_SPEED_MPS = 1.4
GPX_NS = "http://www.topografix.com/GPX/1/1"


def destination_point(lat: float, lng: float, bearing_deg: float, distance_m: float) -> tuple[float, float]:
    """Spherical destination point (bearing 0 = north, 90 = east)."""
    brng = math.radians(bearing_deg)
    d_over_r = distance_m / EARTH_RADIUS_M
    lat1 = math.radians(lat)
    lng1 = math.radians(lng)

    lat2 = math.asin(math.sin(lat1) * math.cos(d_over_r) + math.cos(lat1) * math.sin(d_over_r) * math.cos(brng))
    lng2 = lng1 + math.atan2(
        math.sin(brng) * math.sin(d_over_r) * math.cos(lat1),
        math.cos(d_over_r) - math.sin(lat1) * math.sin(lat2),
    )
    return math.degrees(lat2), ((math.degrees(lng2) + 180.0) % 360.0) - 180.0


def build_route(echo: Echo, location: Location) -> list[dict]:
    """Build a straight north-to-south walk through ``location`` with both in/out checks."""
    r = location.radius_m
    inner_offset = max(r - 10.0, r * 0.5)
    far_offset = max(250.0, r * 4.0)
    mid_offset = max(120.0, r * 2.5)
    # (label, signed offset north of target in meters; negative = south)
    spec = [
        ("start_approach", far_offset),
        ("approach_outer", mid_offset),
        ("just_outside", r + 15.0),
        ("just_inside", inner_offset),
        ("center", 0.0),
        ("just_inside_exit", -inner_offset),
        ("just_outside_exit", -(r + 15.0)),
        ("depart_far", -far_offset),
    ]

    base_time = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    elapsed_s = 0.0
    prev_lat, prev_lng = None, None
    waypoints: list[dict] = []
    for name, offset_north in spec:
        bearing = 0.0 if offset_north >= 0 else 180.0
        lat, lng = destination_point(location.lat, location.lng, bearing, abs(offset_north))
        lat, lng = round(lat, 7), round(lng, 7)
        dist = haversine_m(location.lat, location.lng, lat, lng)
        if prev_lat is not None:
            elapsed_s += haversine_m(prev_lat, prev_lng, lat, lng) / WALK_SPEED_MPS
        prev_lat, prev_lng = lat, lng
        t = base_time + timedelta(seconds=round(elapsed_s))
        waypoints.append({
            "name": name,
            "lat": lat,
            "lng": lng,
            "accuracy_m": 10.0,
            "offset_s": round(elapsed_s),
            "time": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "distance_m": round(dist, 2),
            "expected_in_radius": dist <= r,
        })
    return waypoints


def route_payload(echo: Echo, location: Location, waypoints: list[dict]) -> dict:
    return {
        "echo_id": echo.id,
        "location_id": location.id,
        "location_name": location.name,
        "radius_m": location.radius_m,
        "walk_speed_mps": WALK_SPEED_MPS,
        "waypoints": waypoints,
    }


def format_table(payload: dict) -> str:
    lines = [
        f"Echo {payload['echo_id']} -> location {payload['location_id']} ({payload['location_name']}), "
        f"radius {payload['radius_m']:g} m",
        "name                 lat          lng        offset_s  dist_m   expected",
        "-------------------  -----------  ---------  --------  -------  --------",
    ]
    for wp in payload["waypoints"]:
        expected = "in (200)" if wp["expected_in_radius"] else "out (400)"
        lines.append(
            f"{wp['name']:<19}  {wp['lat']:<11.7f}  {wp['lng']:<9.7f}  "
            f"{wp['offset_s']:>8d}  {wp['distance_m']:>7.2f}  {expected}"
        )
    return "\n".join(lines)


def format_gpx(payload: dict) -> str:
    ET.register_namespace("", GPX_NS)
    gpx = ET.Element(f"{{{GPX_NS}}}gpx", {"version": "1.1", "creator": "echoes-mock-route"})
    metadata = ET.SubElement(gpx, f"{{{GPX_NS}}}metadata")
    ET.SubElement(metadata, f"{{{GPX_NS}}}name").text = f"Echoes mock route: {payload['location_name']}"
    route = ET.SubElement(gpx, f"{{{GPX_NS}}}rte")
    ET.SubElement(route, f"{{{GPX_NS}}}name").text = f"{payload['echo_id']} proximity test"
    for wp in payload["waypoints"]:
        pt = ET.SubElement(route, f"{{{GPX_NS}}}rtept", {"lat": f"{wp['lat']:.7f}", "lon": f"{wp['lng']:.7f}"})
        ET.SubElement(pt, f"{{{GPX_NS}}}name").text = wp["name"]
        expect = "inside (unlock allowed)" if wp["expected_in_radius"] else "outside (unlock must be rejected)"
        ET.SubElement(pt, f"{{{GPX_NS}}}desc").text = f"{wp['distance_m']:.1f} m from target; expected {expect}"
        ET.SubElement(pt, f"{{{GPX_NS}}}time").text = wp["time"]
    return ET.tostring(gpx, encoding="unicode", xml_declaration=False) + "\n"


def post_json(url: str, body: dict, timeout: float = 10.0) -> tuple[int, dict]:
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST", headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            parsed = json.loads(e.read().decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            parsed = {"error": str(e)}
        return e.code, parsed


def replay_route(base_url: str, echo_id: str, waypoints: list[dict]) -> tuple[bool, list[dict]]:
    url = base_url.rstrip("/") + "/api/unlock/visit"
    results: list[dict] = []
    for wp in waypoints:
        try:
            status, body = post_json(url, {"echo_id": echo_id, "lat": wp["lat"], "lng": wp["lng"]})
        except (urllib.error.URLError, OSError) as e:
            results.append({
                "name": wp["name"], "passed": False, "status": None,
                "detail": f"request failed (is the server running and URL correct?): {e}",
            })
            continue

        if wp["expected_in_radius"]:
            dist = body.get("distance_m")
            passed = (
                status == 200
                and body.get("ok") is True
                and body.get("mode") == "visit"
                and isinstance(dist, (int, float))
                and dist <= body.get("radius_m", 0)
            )
            detail = f"HTTP {status}, distance_m={dist}" if passed else f"expected 200 visit unlock, got HTTP {status}: {body}"
        else:
            passed = status == 400 and "Too far" in str(body.get("error", ""))
            detail = f"HTTP {status}, {body.get('error')}" if passed else f"expected 400 'Too far' rejection, got HTTP {status}: {body}"

        results.append({"name": wp["name"], "passed": passed, "status": status, "detail": detail})
    return all(r["passed"] for r in results), results


def load_echo_and_location(pack_dir: str, echo_id: str | None) -> tuple[Echo, Location]:
    try:
        pack = load_city_pack(pack_dir)
    except ContentError as e:
        raise SystemExit(f"INVALID: {e}") from e
    errors = validate_pack(pack)
    if errors:
        raise SystemExit("INVALID: " + "; ".join(errors))

    echoes = parse_echoes(pack["echoes"])
    locations = parse_locations(pack["locations"])
    echo = next((e for e in echoes if e.id == echo_id), None) if echo_id else echoes[0]
    if echo is None:
        raise SystemExit(f"Unknown echo id {echo_id!r}; available: {', '.join(e.id for e in echoes)}")
    return echo, locations[echo.location_id]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate and replay mock GPS routes for Echoes city packs")
    parser.add_argument("pack_dir", nargs="?", default="content/city-packs/pilot-city", help="City pack directory")
    parser.add_argument("--echo", default=None, help="Echo id to target (defaults to earliest day_index echo)")
    parser.add_argument("--format", choices=["table", "json", "gpx"], default="table", help="Output format")
    parser.add_argument("--out", default=None, help="Write output to a file instead of stdout (for table/json/gpx)")
    parser.add_argument("--replay", default=None, metavar="BASE_URL", help="Replay against a running server, e.g. http://127.0.0.1:8765")
    args = parser.parse_args(argv)

    echo, location = load_echo_and_location(args.pack_dir, args.echo)
    waypoints = build_route(echo, location)
    payload = route_payload(echo, location, waypoints)

    if args.replay:
        ok, results = replay_route(args.replay, echo.id, waypoints)
        for r in results:
            mark = "PASS" if r["passed"] else "FAIL"
            print(f"[{mark}] {r['name']:<18} {r['detail']}")
        print("REPLAY OK: in-radius unlocks and out-of-radius rejections verified." if ok else "REPLAY FAILED")
        if not args.out:
            return 0 if ok else 1

    if args.format == "json":
        text = json.dumps(payload, indent=2) + "\n"
    elif args.format == "gpx":
        text = format_gpx(payload)
    else:
        text = format_table(payload) + "\n"

    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8", newline="\n")
        print(f"Wrote {args.format} route to {args.out}")
    elif not args.replay:
        print(text, end="" if text.endswith("\n") else "\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
