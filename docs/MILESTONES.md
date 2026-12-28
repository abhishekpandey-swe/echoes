# Milestones & Path Ahead

**Purpose:** a stable, high-level reference for where *Echoes of Yesterday* is going and what has to be true before moving to the next stage. It intentionally contains no timelines or estimates; for sprint-level execution details see [`Echoes_Agile_Implementation_Plan.md`](Echoes_Agile_Implementation_Plan.md).

**Status anchor:** v0.2.2 — M1 engineering is complete; M1 real-world validation is the active gap; M2–M4 have not started.

---

## The four milestones

The project advances through four gates. Each gate answers one existential question; the next gate should not begin in earnest until the previous question is answered with evidence.

```text
M1  Proof of the loop       ->  M2  Proof of native mobile
    (does the story land?)       (does it survive a real phone?)
                  |
                  v
M3  Proof of product        ->  M4  Proof of business & scale
    (will people finish?)        (can it ship and sustain?)
```

### M1 — Proof of the loop

**Question:** Is receiving an echo → traveling to a place → unlocking a memory → responding emotionally satisfying at all?

**Goal:** Put a small, complete slice of the core loop in real people's hands and observe where they stop.

**What "done" looks like:**
- A deterministic, content-driven core: scheduling, proximity rules, two unlock paths, tone history, endings, reliable save/resume.
- A playable pilot pack and a low-friction way to run it (CLI + browser + phone-installable web app).
- Real-world playtesting with people outside the project: can they complete the loop, do they understand the rules without explanation, and do they want the next echo?

**Current state:** Engineering complete and open-sourced (v0.2.2, 106 tests, 5-echo pilot pack, custom-pack example, mobile-web PWA with HTTPS GPS guidance). **Real-world validation has not happened yet** — this is the active gap.

**Key risk:** "Playable" is not the same as "validated." Friction (permissions, GPS accuracy indoors/downtown, physical travel, daily pacing) or weak narrative pull can kill the premise before any native code is written.

### M2 — Proof of native mobile

**Question:** Does the loop survive contact with a real phone: GPS drift, permission denials, battery, background/resume, AR tracking and its fallback?

**Goal:** Establish a native Android client that boots, loads content, saves state, and unlocks an echo through real location.

**What "done" looks like:**
- Unity project scaffolded with a clean port of the engine-agnostic core rules to C#.
- Phone UI shell, content loader, local save with migration support, and CI builds.
- Native location provider with 40 m proximity enforcement, accuracy/staleness handling, permission flow, and a debug location-spoof route for repeatable testing.
- A memory reveal that works both in AR and through a mandatory non-AR fallback, with tokens and Archive persisting across restarts.

**Current state:** Not started. `game/` is a scoped placeholder; Unity is not installed on the development machine. The Python core and browser location loop de-risk the rules and UX, but not device behavior. The device/GPS/AR fallback test plan and host-side mock-route generator/replay are ready ([`DEVICE_TEST_HARNESS.md`](DEVICE_TEST_HARNESS.md), `tools/mock_route.py`); a named physical Android test device is still missing.

**Key risk:** Device realities are the unproven part — a physical Android test device is needed; emulator GPS and AR are not reliable substitutes.

### M3 — Proof of product (vertical slice / beta gate)

**Question:** Will people actually walk 15 echoes, return on later days, and care how the story ends?

**Goal:** A complete Act I vertical slice on a real Android device, tested with a closed group of players. This is the **go/no-go gate for scaling**.

**What "done" looks like:**
- Full 15-echo pilot with the one-echo-per-day scheduler, deduction path, tokens, Archive, and settings.
- Beta build deployable to real phones with crash logging and feedback capture.
- Evidence on completion, drop-off points, walkability, pacing, emotional impact, and accessibility.
- Core defects triaged; save migration, GPS unlock, and AR fallback verified on device.

**Key risk:** Discovery and retention. If players abandon the walk or don't come back, more content, a backend, or monetization will not fix it. Scope stays fixed at 15 echoes until this gate passes.

### M4 — Proof of business & scale

**Question:** Can the full game ship and sustain itself across content, platforms, and operations?

**Goal:** Turn the validated vertical slice into a release-quality **separate official mobile app** alongside the permanently free open-source core.

**What "done" looks like:**
- Optional backend for the official app's sync/entitlements with local-first behavior (offline play for already-unlocked content unaffected by outages). The open-source prototype in this repo never requires a backend or entitlement check.
- In the **separate official mobile app only**: one-time purchase gate at echo 15 with restore, no ads or consumables, and a proprietary 60-echo official campaign kept outside this repo's CC BY 4.0 content. Everything merged into this repo stays MIT/CC BY 4.0 and free.
- Complete content: 60 echoes across 5 districts, tone-driven flags, all 5 endings reachable by deterministic test profiles, art/audio integrated.
- Hardening: device matrix, GPS/battery profiling, privacy disclosures, crash/analytics, store submission readiness.
- Android release candidate first; iOS build via Mac CI/TestFlight once that infrastructure exists.

**Key risk:** Scope creep across 60 echoes + AR + backend + two platforms, plus the iOS platform gap on a Windows-only development machine.

---

## Decision rules that govern the path

1. **Validate before building.** Real-device, real-location playtesting of the existing web prototype comes before committing to the Unity port. The cheapest experiment that can change the plan should run first.
2. **M3 gates M4.** No commercial backend, IAP, or 60-echo official campaign production until the 15-echo slice has been played and validated by real users.
3. **Android-first.** iOS waits until Mac CI/Xcode is available; platform abstractions keep the door open without paying the cost early.
4. **Fallbacks are first-class.** The non-AR reveal and demo visit / accessible text alternatives are real features, not afterthoughts — they cover camera refusal, low light, poor GPS, and accessibility.
5. **Content runs in parallel, not as a tail.** Narrative, location QA, art, and tone/ending coverage advance alongside engineering once M2 is underway; they are the long pole at scale.
6. **Open-source core + separate official commercial app (decided).** This repository is permanently free and open-source (code/tooling MIT, original content/docs/art CC BY 4.0, no paywall/IAP/ads/consumables in this repo's builds, and nothing merged here gets relicensed). A **separate official Unity mobile app** may charge a one-time purchase (planned at echo 15, with restore, no ads/consumables) for native mobile polish, a proprietary 60-echo official campaign (kept outside this repo), and optional sync services. It may reuse MIT/CC BY 4.0 work from this repo under those licenses with attribution. Full policy: [`OPEN_SOURCE_GITHUB_PLAN.md`](OPEN_SOURCE_GITHUB_PLAN.md#target-model-decided-open-source-core--separate-official-mobile-app).
7. **Quality gates are non-negotiable at M3/M4.** No beta or release (including the official app's commercial build) if save migration, GPS unlock, AR fallback, purchase restore (where applicable), or privacy disclosures regress.

---

## Where to look next

- **Current release and working features:** [`../README.md`](../README.md), [`../CHANGELOG.md`](../CHANGELOG.md)
- **Phone playtesting today:** [`MOBILE_WEB.md`](MOBILE_WEB.md)
- **Device, GPS & AR fallback test harness:** [`DEVICE_TEST_HARNESS.md`](DEVICE_TEST_HARNESS.md) (`tools/mock_route.py`)
- **M1 evidence tracker and recruitment copy:** [`PLAYTEST_FINDINGS.md`](PLAYTEST_FINDINGS.md)
- **Detailed sprint/execution plan and risk register:** [`Echoes_Agile_Implementation_Plan.md`](Echoes_Agile_Implementation_Plan.md)
- **Browser location loop design:** [`Phase_2_Location_Loop_Plan.md`](Phase_2_Location_Loop_Plan.md)
- **Open-source publishing & community plan:** [`OPEN_SOURCE_GITHUB_PLAN.md`](OPEN_SOURCE_GITHUB_PLAN.md)
- **Claimable tasks derived from these milestones:** [`TASKS.md`](TASKS.md)
- **Planned native client layout:** [`../game/README.md`](../game/README.md)

This is a living document: update the status anchor and each milestone's "Current state" when a gate is cleared.
