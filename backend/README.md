# Backend (Planned, Optional)

**Scope:** placeholder for the optional serverless backend (Firebase Cloud Functions + Firestore) — not implemented; gameplay is local-first and does not require it.

This folder is a placeholder for an optional serverless backend (Firebase Cloud Functions + Firestore) as described in the Game Design Document.

## Planned scope

- Anonymous token sync
- Community city-vote polls
- Optional remote config / feature flags

This placeholder never gates open-source play: the prototype and custom packs work offline with no backend, and no backend, sync, or IAP work starts until M3 passes and the open-source/commercial boundary rules in [`docs/OPEN_SOURCE_GITHUB_PLAN.md`](../docs/OPEN_SOURCE_GITHUB_PLAN.md#target-model-decided-open-source-core--separate-official-mobile-app) are respected. Purchase entitlements for the official commercial mobile app belong to that separate product's infrastructure, not to a paywall in this repo.

No secrets or service-account keys should ever be committed here.
