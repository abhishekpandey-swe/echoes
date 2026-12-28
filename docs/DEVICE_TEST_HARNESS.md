# Device, GPS & AR Fallback Test Harness

**Scope:** owner task [#20](https://github.com/ambujbansal/echoes/issues/20) (M2 readiness), plus an immediate repeatable mock-GPS harness usable during **M1** phone playtests.

## Hardware & tooling status (be explicit)

- **Physical Android test device assigned:** _None yet._ The #20 hardware gate stays **open** until a named physical phone is listed in the device matrix below and the native/mock-location runs have been executed on it. Emulator GPS teleports cleanly without multipath and emulator virtual scenes do not exercise real camera tracking — they are not accepted substitutes for #20 sign-off.
- **On this development machine today (Dec 2026):** `adb` (Android SDK Platform-Tools) and Unity 2022 LTS are **not installed**. Host-side mock-route generation and HTTP replay **are implemented and tested now** in [`tools/mock_route.py`](../tools/mock_route.py).
- **What works today without any device or `adb`:** `py tools/mock_route.py` generates deterministic approach/departure routes and can replay them over HTTP against the local Python server to prove in-radius unlocks and out-of-radius rejections.
- **What needs Android SDK Platform-Tools + a physical phone:** running the same route on a real phone browser over USB (`adb reverse`), or a mock-location app.

---

## 1. Repeatable mock route (`tools/mock_route.py`)

Zero external dependencies. Uses `haversine_m` from `echoes_core.progress` (Earth radius 6,371,000 m) so expected distances match the server's proximity math.

```text
py tools/mock_route.py content/city-packs/pilot-city
py tools/mock_route.py content/city-packs/pilot-city --format json --out route.json
py tools/mock_route.py content/city-packs/pilot-city --format gpx --out route.gpx
```

Route shape for any target location (default radius `r = 40 m`): an 8-point straight north-to-south walk **through** the location, approaching from `max(250, 4r)` m north and continuing to `max(250, 4r)` m south. Inner waypoints sit at `max(r - 10, 0.5r)` m and outer waypoints at `r + 15` m so they stay decisively on each side of the boundary for a wide range of radii. Waypoints carry `offset_s` and ISO-8601 GPX `<time>` timestamps spaced at walking speed (`1.4 m/s`).

Verified pilot output for `--echo echo_001` (`loc_clock_tower`, `47.6062, -122.3321`, radius `40 m`):

| Step | Name | Lat | Lng | Time offset | Distance | Expected result |
|---|---|---|---|---|---|---|
| 1 | `start_approach` | 47.6084483 | -122.3321000 | 0 s | 250.00 m | Out: HTTP 400 `Too far` |
| 2 | `approach_outer` | 47.6072792 | -122.3321000 | 93 s | 120.00 m | Out: HTTP 400 `Too far` |
| 3 | `just_outside` | 47.6066946 | -122.3321000 | 139 s | 55.00 m | Out: HTTP 400 `Too far` |
| 4 | `just_inside` | 47.6064698 | -122.3321000 | 157 s | 30.00 m | In: HTTP 200 `visit` unlock |
| 5 | `center` | 47.6062000 | -122.3321000 | 179 s | 0.00 m | In: HTTP 200 `visit` unlock |
| 6 | `just_inside_exit` | 47.6059302 | -122.3321000 | 200 s | 30.00 m | In: HTTP 200 `visit` unlock |
| 7 | `just_outside_exit` | 47.6057054 | -122.3321000 | 218 s | 55.00 m | Out: HTTP 400 `Too far` |
| 8 | `depart_far` | 47.6039517 | -122.3321000 | 357 s | 250.00 m | Out: HTTP 400 `Too far` |

### Live HTTP replay check (works right now on loopback)

Use a disposable `--save` file so you never overwrite a real playtest save. Keep `--host 127.0.0.1` so nothing listens on Wi-Fi or external interfaces:

```text
py serve.py --host 127.0.0.1 --port 8765 --save .local/mock_test_save.json
```

In a second terminal:

```text
py tools/mock_route.py content/city-packs/pilot-city --echo echo_001 --replay http://127.0.0.1:8765
```

Expected: all 8 steps print `[PASS]` and the command exits `0` with `REPLAY OK` (exit `1` with `REPLAY FAILED` if any expectation mismatches). **Verified in this repo:** against the real `serve.py` process, steps 1–3 and 7–8 returned HTTP 400 `Too far from location: ... > 40.0m` and steps 4–6 returned HTTP 200 (`distance_m` ≈ 30.0 m, 0.0 m, 30.0 m). Regression tests in `tests/test_mock_route.py` also run this replay against an in-process server on every CI run.

**Note on current proximity rules:** the server checks `distance_m <= radius_m` only. It does **not** currently gate on GPS `accuracy` or fix age (timestamp) — those are explicitly listed as **M2 target rules** in section 4 below, not current behavior.

---

## 2. Physical Android test procedure (once Platform-Tools + phone are ready)

### 2.1 One-time host and phone setup

1. On Windows, install **Android SDK Platform-Tools** and confirm `adb --version` works. (Unity 2022 LTS + Android Build Support is needed only for native M2 builds, not for the browser harness.)
2. On the phone: **Settings -> About phone -> tap Build number 7 times** to enable Developer options -> **Developer options -> enable USB debugging**.
3. Connect via USB and run `adb devices`. Accept the RSA fingerprint prompt on the phone; `adb devices` must show `device` (not `unauthorized`).
4. Keep phone Chrome updated. For native tests later, note the installed **Google Play Services for AR** version (or confirm it is absent to test non-AR-only devices).

### 2.2 Real phone browser over USB — no public tunnel, no LAN exposure (`adb reverse`)

Remote testers who are not physically connected to your computer still need an HTTPS URL (see [`MOBILE_WEB.md`](MOBILE_WEB.md)). For **your own phone connected by USB** (or in-person USB playtests), you can avoid both public tunnels and Wi-Fi exposure:

1. Run the server bound **only to loopback**:
   ```text
   py serve.py --host 127.0.0.1 --port 8765
   ```
2. Forward the phone's loopback port to the PC over USB:
   ```text
   adb reverse tcp:8765 tcp:8765
   ```
3. On the phone, open `http://127.0.0.1:8765` in Chrome.

Why this works: traffic stays inside the USB cable (no Wi-Fi listener, no tunnel process), and browsers treat `http://127.0.0.1` as a **secure context**, so `navigator.geolocation` and service workers are permitted without HTTPS certificates. Remove the mapping when done with `adb reverse --remove tcp:8765` (or unplugging/rebooting clears it).

> Status: standard Android behavior, documented here for execution on a machine with `adb` installed; not yet executed on this PC because `adb` and a physical phone are not attached.

### 2.3 Driving simulated GPS on the real phone (two methods)

- **Method A — Chrome DevTools Sensors (USB tethered, per-point control):**
  1. With `adb reverse` active and `http://127.0.0.1:8765` open on the phone, open `chrome://inspect/#devices` in desktop Chrome on the PC and click **Inspect** under the phone's tab.
  2. In DevTools open **⋮ -> More tools -> Sensors -> Location**, choose **Custom location**, and enter each waypoint's `lat`/`lng` from `py tools/mock_route.py` (table or JSON).
  3. At steps 1–3 (outside 40 m) tap **Unlock with my GPS** and verify rejection; at steps 4–6 (inside 40 m) verify unlock; refresh state at steps 7–8 to confirm leaving the radius cannot retroactively re-trigger unlocks.
- **Method B — Android mock-location app playing `route.gpx` (untethered walk replay):**
  1. Copy `route.gpx` to the phone and enable a GPX-capable mock-location app (Developer options -> **Select mock location app**).
  2. Load the GPX route with **time-based playback enabled** so points advance at the 1.4 m/s walking cadence encoded in `<time>`, and set reported accuracy to ~10 m (or test degraded accuracy separately).
  3. Play the route while watching the echo status and **Unlock with my GPS**. Stop and disable mock location afterward so normal maps/navigation are not affected.

For M2 native Unity builds, the same `route.json`/`route.gpx` is the fixture input for a debug-only `MockRouteLocationProvider` behind `ILocationProvider` (speed multiplier `1x/10x/60x`, waypoint jump, loop toggle). Mock providers must be compiled out or disabled in non-development builds (`#if DEVELOPMENT_BUILD || UNITY_EDITOR`).

---

## 3. Device matrix (fill as hardware is tested)

| Device | Android version / API | RAM | ARCore certified / Play Services for AR | GPS notes | Role / status |
|---|---|---|---|---|---|
| _TBD — name physical device_ | _e.g. Android 13 / API 33_ | _TBD_ | _Yes / No_ | _Single/dual-band, urban canyon behavior_ | **Required for #20 hardware sign-off** |

Recommended minimum device profile: a real mid-range ARCore-supported phone (e.g. Pixel 6a/7a class or Galaxy A54/A55 class), Android 12 (API 31) or newer, 6 GB RAM, working gyroscope/accelerometer. Also record at least one non-AR / camera-denied scenario (an ARCore-unsupported device or Play Services for AR disabled) to exercise true fallback behavior.

---

## 4. Acceptance checklists (record pass/fail + evidence per build)

### 4.1 Proximity & mock-route unlocks (required for #20 mock-route gate)

- [ ] Out-of-radius waypoints (250 m, 120 m, 55 m) are rejected with a clear distance message and do **not** mark the echo unlocked.
- [ ] In-radius waypoints (30 m, 0 m, 30 m) unlock with `mode = visit` and show `full_memory` on the next view.
- [ ] Departing the radius afterward (55 m, 250 m) does not erase an already-earned unlock, and already-unlocked state persists after reload/restart.
- [ ] Radius boundary is inclusive at exactly `radius_m` (server rule `dist > radius_m` fails); confirm behavior at 39 m vs 41 m.
- [ ] Visit unlock + response completion awards a token; deduction unlock + response completion awards **no** token (engine rule in `ProgressService.complete_echo`, already unit-tested in Python — verify UI matches in native).

### 4.2 Permissions, GPS accuracy & staleness

| Check | Current prototype (v0.2.2 Python/web) | M2 native acceptance target |
|---|---|---|
| Permission prompt timing | Requests geolocation only when user taps **Use my location** / **Unlock with my GPS** | Same: never prompt at app cold start |
| Deny permission | Shows clear error message; **Demo visit** fallback remains usable | Friendly explanation + retry + non-AR/deduction path still reachable |
| Permanently deny ("Don't ask again") | Browser site-settings guidance in copy | Deep-link/instructions to Android Settings -> Apps -> Permissions; no infinite re-prompt loop |
| OS location services (GPS toggle) off while permission granted | Browser geolocation error surfaced | Distinct "turn on device location" message with Settings shortcut |
| Poor accuracy | Shown to user (`±m`); server still only checks distance | **M2 target:** warn when reported accuracy `> 50 m`; block or require explicit confirmation for visit unlock when accuracy `> 100 m` (thresholds tuned on device) |
| Stale fix | Timestamp not tracked | **M2 target:** reject or re-request fixes older than **30 s** at unlock time |

### 4.3 Battery, background/resume & save integrity

Record battery % and temperature state at start and after a **20-minute continuous GPS session** on device:

- [ ] Battery drain during 20 min active GPS + screen on is recorded (target to establish on chosen device; flag > 8%/20 min for investigation). Measure via Settings battery screen or `adb shell dumpsys battery`.
- [ ] Screen off for 2 minutes during an active walk -> unlock -> app resumes without state loss.
- [ ] App backgrounded mid-walk -> returns cleanly; foreground location updates resume without duplicate permission prompts.
- [ ] Process killed (`adb shell am force-stop <package>` or swipe from recents) after unlock before responding -> cold relaunch restores `unlocked_echoes` and `unlocked_mode`.
- [ ] Process killed after responding -> cold relaunch preserves `completed_echoes`, `tokens`, `tone_history`, and the 24 h cooldown (`next_available_at = last_completed_at + 24h`, remaining seconds non-negative). Note: client-supplied browser time vs monotonic clock edge cases belong to the M3 scheduler hardening scope.

### 4.4 Camera / AR availability & mandatory non-AR fallback (M2 native)

Fallback rule for M2: **non-AR reveal is a first-class completion path, not a degraded teaser.** If an echo was unlocked by physical visit (in-radius), revealing it through the non-AR fallback still grants the visit unlock reward (token on completion) and `full_memory` — the camera is presentation, not the entitlement. Camera denial must never strand a player who has already walked to a place.

Test every scenario with airplane mode (offline) as well:

- [ ] **AR available + camera granted:** AR overlay renders on target surface, tracking stabilizes within 5 s in normal indoor daylight, reveal completes, token/archive updates after response.
- [ ] **Camera permission denied** (deny once and permanently): reveal automatically falls back to the non-AR presentation (or offers a single obvious tap), with zero crashes and full narrative + 3-tone choice completion.
- [ ] **ARCore / Play Services for AR unavailable or unsupported device:** app detects capability before entering AR scene and routes directly to non-AR reveal (no AR splash crash or black screen).
- [ ] **Low light / featureless surface / tracking lost:** tracking-lost notice appears with a one-tap **Continue without AR** button; switching mid-reveal preserves unlocked state and current echo selection.
- [ ] **Offline / airplane mode:** non-AR reveal, responses, local save, and Archive all work with network off (M2 core requirement: local-first gameplay).

---

## 5. Per-run evidence log template

Copy one block per test session into an issue comment on #20 (or PR evidence):

```text
Device model / OS build:
ARCore / Play Services for AR version (or "unavailable"):
Build type & commit SHA (PWA / native debug / native release):
Pack tested (path or version):
Route source (mock_route.py JSON/GPX, DevTools Sensors, real walk):
Checklist sections run (4.1 / 4.2 / 4.3 / 4.4):
Pass count / total checks:
Failures (steps + expected vs actual + logcat lines if native):
Battery before/after (for 4.3 runs):
```
