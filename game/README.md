# Unity Client (Planned)

**Scope:** placeholder for the planned Unity 2022 LTS + AR Foundation mobile client (iOS/Android) — no Unity project has been created yet.

**Licensing & boundary:** C# client code committed under `game/` is MIT, and packs loaded from `content/` or via `ECHOES_PACK` are open (CC BY 4.0) and playable with no paywall in this repo. A separate official commercial mobile app (native polish, proprietary 60-echo official campaign, optional sync) may exist outside this grant and charge a one-time unlock at M4 — see [`docs/OPEN_SOURCE_GITHUB_PLAN.md`](../docs/OPEN_SOURCE_GITHUB_PLAN.md#target-model-decided-open-source-core--separate-official-mobile-app).

## Planned layout

```text
game/
  Assets/
    App/          # bootstrap, scene flow, DI/service locator
    Core/         # save, clock/scheduler, events, analytics adapters
    Content/      # schemas, loaders, manifests, validators
    Narrative/    # echo runtime, tone, endings, flags
    MapGPS/       # location provider, proximity rules, route/district logic
    AR/           # AR Foundation overlay, anchor alignment, non-AR fallback
    Archive/      # timeline, tokens, deduction minigame
    UI/           # phone-fiction screens
    Tests/
      EditMode/
      PlayMode/
  Packages/
  ProjectSettings/
```

## Getting started (when Unity is available)

1. Install Unity Hub + Unity 2022 LTS with Android Build Support.
2. Create/open the Unity project in this folder.
3. Port the deterministic rules from `src/echoes_core/` into C# assemblies under `Assets/`.
4. Implement the UI from `docs/wireframes/`.

iOS builds require macOS + Xcode (or a Mac CI runner). See `docs/Echoes_Agile_Implementation_Plan.md` for the full plan.

Before M2 native work starts (and only after M1's playtest gate passes), read [`docs/DEVICE_TEST_HARNESS.md`](../docs/DEVICE_TEST_HARNESS.md): it defines the physical device matrix, `MockRouteLocationProvider` contract (fed by `tools/mock_route.py` routes), and the proximity/permission/battery/non-AR fallback checklists every native build must pass.
