# Contributing

Thanks for your interest in Echoes of Yesterday.

## Current status

The project has a playable local prototype (Python CLI + browser/mobile web) with tested, content-driven core rules. The Python core is the reference implementation for the game rules, and any Unity C# client code developed in this repository stays MIT. A separate official commercial mobile app may package native Unity polish and a paid 60-echo official campaign (see [Will my contribution be put behind a paywall or relicensed?](#will-my-contribution-be-put-behind-a-paywall-or-relicensed)).

## Development setup

> **Platform note:** Windows uses `py`. On macOS or Linux, use `python3` instead of `py`.

```text
git clone https://github.com/ambujbansal/echoes.git
cd echoes
py -m pytest -q
py tools/validate_content.py content/city-packs/pilot-city
py tools/sync_status.py --check
```

Optional editable install for the `echoes` and `echoes-serve` commands:

```text
py -m pip install -e .
echoes list --json
echoes-serve --port 8765
```

## Developer Certificate of Origin (DCO)

All commits must include a `Signed-off-by:` trailer certifying that you have the right to submit the contribution under the project's licensing terms (see [DCO 1.1](https://developercertificate.org/)). Because `echoes` uses split licensing (`MIT` for code/tooling and `CC BY 4.0` for narrative/content/design docs, as noted in [Licensing of contributions](#licensing-of-contributions) below), signing off confirms you have the right to contribute under the applicable license.

Commit with `-s` to add the trailer automatically:

```bash
git commit -s -m "Your commit message"
```

The `DCO` check runs on pull requests and requires every commit in the PR to be signed off. Existing merged commits are grandfathered.

## Licensing of contributions

By opening a pull request you agree that code and tooling contributions (for example `src/`, `tools/`, `play.py`, `serve.py`, and future Unity C# scripts) are licensed under MIT ([`LICENSE`](LICENSE)), while narrative, city-pack content, design documents, and original visual assets are licensed under CC BY 4.0 ([`LICENSE-CONTENT`](LICENSE-CONTENT)); third-party assets remain under their own licenses listed in [`ATTRIBUTION.md`](ATTRIBUTION.md).

### Will my contribution be put behind a paywall or relicensed?

**No.** Everything merged into this repository stays under MIT (code/tooling) or CC BY 4.0 (narrative, packs, docs, art) permanently, with no paywall, IAP, ads, or entitlement locks in this repository's builds. Nothing you contribute is relicensed into a proprietary license.

What about a paid official app? A **separate official commercial mobile app** may charge a one-time unlock (planned at echo 15, with restore, no ads/consumables) for its native mobile presentation, its proprietary **60-echo official campaign** (kept outside this repo), and optional hosted sync. Like anyone else, that official app **may reuse MIT code or CC BY 4.0 packs from this repo under those same licenses** — CC BY 4.0 explicitly allows commercial reuse with attribution and indication of changes, and you keep copyright in your work. Only submit narrative or pack content here if you are comfortable with CC BY 4.0 allowing commercial reuse; proprietary official-campaign story text should not be submitted to this repository.

### Can I remix or publish my own city pack?

Yes. Original narrative content, city-pack JSON under `content/`, design docs, and original visual assets are licensed under **CC BY 4.0**, so you can remix, adapt, and share them (including commercially) as long as you give appropriate credit and indicate changes. Code, tooling, and future Unity C# scripts are **MIT**. Third-party assets keep their own licenses in [`ATTRIBUTION.md`](ATTRIBUTION.md) - please only commit assets you have the right to redistribute. If you contribute a new pack or narrative text, you agree it is licensed under CC BY 4.0 unless clearly marked otherwise.

## Guidelines

- Keep core gameplay logic deterministic and testable.
- Do not add paywalls, purchase gates, ads, or entitlement checks to this repository's prototype or open pack loading (`--pack` / `ECHOES_PACK`).
- Add/update tests for domain rules (scheduler, tone, endings, unlocks, save migrations).
- Validate content changes with `tools/validate_content.py`.
- Do not commit secrets, signing keys, or proprietary assets.
- For UI changes, include screenshots/wireframe updates.

## Issues and help requests

- Use GitHub issue forms for bugs/features/help requests. Questions and playtest notes fit best in [Discussions](https://github.com/ambujbansal/echoes/discussions).
- To claim a `help wanted` / `good first issue`, comment with a short plan (smallest slice, exact verification commands, ETA). Maintainers assign after the plan is confirmed to avoid duplicate work.
- Default: one active starter assignment per person. If you need to step back, leave a comment so the issue can be reassigned.
- A lightweight local triage summary is available via `py tools/triage_report.py` (read-only; uses your local `git credential fill` GitHub auth).

## Pull requests

- Create a focused branch (`feat/...`, `fix/...`, `content/...`, `docs/...`).
- Link the issue (e.g. `Closes #11`) and include acceptance criteria / test evidence.
- Keep PRs small and reviewable. Use the PR template checklist.
- Before opening/merging, run the relevant checks:

```text
py -m pytest -q
py tools/validate_content.py content/city-packs/pilot-city
py tools/sync_status.py --check
```

For browser/UI changes, also run `node --check src/echoes_cli/web/app.js` and include a quick manual smoke note (browser + steps). CI runs tests/validation/status checks on PRs.
