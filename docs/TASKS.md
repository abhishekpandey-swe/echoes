# Task Board & Next Steps

**Purpose:** concrete, claimable work derived from [Milestones & Path Ahead](MILESTONES.md). Use this to decide what to ask the community for and what to pick up ourselves. No timelines here; each item states its milestone, why it matters, and what "done" means.

**Current focus:** M1 real-world validation is the active gap. M2 starts only once M1 produces evidence; M4 work is explicitly gated on M3.

---

## Ask the community for help (`help wanted`)

Small, self-contained tasks — no private infrastructure required (all except #4 need no Unity install). Contributors comment with a short plan before assignment (see [CONTRIBUTING.md](../CONTRIBUTING.md)). Default is one active starter assignment per person.

| Issue | Milestone | Task | Why it matters | Done when |
|---|---|---|---|---|
| [#13](https://github.com/ambujbansal/echoes/issues/13) | M1/M2 | Verify keyboard navigation and focus flow in **Firefox** (unassigned) | Chromium + CI passed; cross-browser accessibility is still unverified | Firefox version/OS + pass/fail notes for the checklist |
| [#5](https://github.com/ambujbansal/echoes/issues/5) | M1 | Add a short browser walkthrough GIF to README (**assigned to @abhishekpandey-swe**, plan approved) | Lowers the barrier to trying the prototype | GIF recorded and linked; README updated |
| [#2](https://github.com/ambujbansal/echoes/issues/2) | M1/M3 | Draft Echo #6 narrative outline and 3-tone response choices (unassigned) | Grows the story beyond the 5-echo pilot | Location from `locations.json`, beats, 3 tones, validated pack |
| [#15](https://github.com/ambujbansal/echoes/issues/15) | M1 | Create a phone playtest kit and collect first real-device reports (unassigned) | Turns "is it fun?" into observable evidence | Reusable non-technical prompt/form + 2+ real-device reports |
| [#16](https://github.com/ambujbansal/echoes/issues/16) | M1/M3 | Contribute a second, real-world 3-echo city pack (unassigned) | Proves `ECHOES_PACK` works for real neighborhoods | Validated pack, CLI + browser load, license/attribution notes |
| [#17](https://github.com/ambujbansal/echoes/issues/17) | M2 prep | Write a docs-only Unity C# porting checklist (**reserved for @8Ashwinee**; formal assignment pending their comment on #17) | Makes the Python→C# port turnkey; no Unity needed | Module/test mapping to `game/Assets/` covering all core rules |
| [#4](https://github.com/ambujbansal/echoes/issues/4) | M2 (after M1 gate) | Scaffold the Unity 2022 LTS project in `game/` (unassigned; **requires Unity 2022 LTS + Android module locally and M1 go/no-go**) | Unblocks the native client once M1 validates the game loop | Editor/Android CI build boots, loads 1 echo, save round-trips |

> Note: #4 is not a starter task — it requires Unity installed locally and waits on the M1 playtest gate (#19). #17 is held for @8Ashwinee so their plan is not duplicated; others should pick from #2, #13, #15, or #16.

## Pick up ourselves (owner/core)

These need product judgment, private access, or hardware — not ideal for a first-time contributor.

| Issue | Milestone | Task | Why it matters | Done when |
|---|---|---|---|---|
| [#19](https://github.com/ambujbansal/echoes/issues/19) | M1 gate | Run real-world playtests of v0.2.2 and record go/no-go evidence ([tracker](PLAYTEST_FINDINGS.md)) | The decision that determines whether M2 is worth starting | 5+ real-device reports + explicit proceed/adjust/pivot decision |
| [#20](https://github.com/ambujbansal/echoes/issues/20) | M2 readiness | Name physical Android device & execute on-device checks ([harness doc](DEVICE_TEST_HARNESS.md) + `tools/mock_route.py` ready) | Emulator GPS/AR can't validate the real loop | Named physical device in device matrix + mock-route and fallback checklists executed on it (host HTTP mock-route replay already verified) |

## Not opened yet (gated on earlier milestones)

Do not create these issues until their prerequisite gate clears — that is what keeps scope from expanding too early.

- **M2 — C# port of `src/echoes_core/` + native `ILocationProvider`:** blocked on M1 go/no-go evidence (#19), #4 (Unity scaffold), and #20 (physical device + on-device harness checks).
- **M3 — 15-echo Act I pack, deduction minigame, scheduler/DST edge cases, closed beta:** blocked on M1 go/no-go evidence (#19).
- **M4 (separate official mobile app) — sync/entitlement backend, purchase gate, 60-echo official campaign (5 endings), Android RC, iOS Mac CI:** blocked on M3 beta validation. Boundary policy is settled (#21; see [MILESTONES.md](MILESTONES.md) rule 6 and [OPEN_SOURCE_GITHUB_PLAN.md](OPEN_SOURCE_GITHUB_PLAN.md#target-model-decided-open-source-core--separate-official-mobile-app)); proprietary commercial campaign content stays outside this repo.

---

## How to use this with the community

1. Point new contributors at the **Ask the community** table (or the [`good first issue`](https://github.com/ambujbansal/echoes/labels/good%20first%20issue) / [`help wanted`](https://github.com/ambujbansal/echoes/labels/help%20wanted) labels) and pinned welcome issue #9.
2. Assign only after a short plan is confirmed; default one active starter assignment per person.
3. Re-check [MILESTONES.md](MILESTONES.md) whenever a gate closes, and move or close tasks here accordingly.
