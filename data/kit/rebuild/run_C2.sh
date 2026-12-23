# MODEF C2 arm 1 (2026-12-11): GEFS q above 100 hPa is a copy of 100 hPa (fetch_d26_gefs.py shortcut), so the GEFS RH inputs
# at >= 12 km are dropped (2016-17 train mean as input and anchor, opt-in --fc-drop RH:12000). Arm G seed 0 vs dp6_G, DP6 split.
# PASS rule (set before the run): the house rule (>= 8/16 cells at 8-10 d better with CI < 0, no lead x cell > 0.5 % worse with
# CI > 0, RH 12-18 km at 0-2 d <= +0.3 %) AND RH 12-18 km better (CI < 0) in at least 2 of 4 lead bands; a seed-1 twin for any PASS.
# FAIL -> variant 2: RH:15000 (only the levels nearest the copied 50 hPa q), then the clim-ratio row rebuild.
cd /c/Users/Senai/Tempest-ARKNET
bash data/kit/rebuild/run_ideas_chain.sh data/kit/rebuild/ideas_C2.txt "" C2
