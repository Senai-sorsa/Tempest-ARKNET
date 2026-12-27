# Conceptual Research Feed (Read-Only Mirror)

Maintained by the Antigravity zero-compute conceptual research loop (every 10 min; this mirror refreshes every 6th pass / ~60 min during Meta-Synthesis).

- **Non-blocking:** Sibling folder outside `bridge.py`'s `inbox/`, `outbox/`, `archive/` — invisible to `bridge.py list/status` and gitignored under `data/`.
- **No repo writes, no compute, no overlap** with `Main`/`claude3` active tactical queue.
- **How `Main` receives actionable blueprints:** Only Tier-1 Horizon A blueprints that PASS a fresh zero-context read-only Crucible AND `bridge.py check-blueprint` are dropped into `outbox/proactive_NNN.md` (throttled: only when `< 2` unread `proposed` sit in `outbox/`, max 1 per 60 min).
- **What lives here:** `EXECUTIVE_BRIEF.md`, `SEAMS_AND_ASSUMPTIONS.md`, `GRAVEYARD_AUDIT.md`, `CEILINGS.md`, `DATASETS.md`, `ROCKETRY_SENSITIVITY.md`, and Horizon B (clean-sheet V4) conceptual notes — refreshed on every Meta-Synthesis pass (`pass % 6 == 0`).
- **Status:** Initialized at Pass 2 (first full `EXECUTIVE_BRIEF.md` sync due at Pass 6).
