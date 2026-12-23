cd /c/Users/Senai/Tempest-ARKNET
# DP8: GX1 lead-ramp clim router on the Mode F arms (A = HRES, G = GEFS), 2019 test. CPU, waits for DP6.
P="env PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -u -W ignore"
until grep -q "DP6 done" data/kit/rebuild/chain_DP6.log 2>/dev/null; do sleep 120; done
$P scripts/global/dp6_gefs.py router --arms G,A --ramps 8-14,5-14,10-15 > data/kit/rebuild/dp8_router.log 2>&1
echo "DP8 done $(date +%H:%M)" >> data/kit/rebuild/dp8_router.log
