# flight_sim_trial (legacy)

Rocket flight-sim validation: Tempest atmospheres against the standard atmosphere, with apogee and landing
sensitivity. Results and method: `FINDINGS.md`. `true_validation/` is the later validation package (`fsval`).

Note (2026-12-21): `FINDINGS.md` says the folder is untracked and unused. That is out of date. It is tracked in
git, and `scripts/il201_shear_apogee.py`, `scripts/p6_apogee_sensitivity.py` and `new_plan_kit/b9_*` read
files from it, so do not move or remove it. `src/` is a nested clone of the simulator; never `git add -A`.
