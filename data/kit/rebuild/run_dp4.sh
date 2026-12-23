cd /c/Users/Senai/Tempest-ARKNET
set -e
P="env PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -u -W ignore"
test -e data/kit/rebuild/armfit_cases.csv || $P scripts/global/dp5_cloudnet_cases.py --armfit --per-year 80
test -e data/kit/rebuild/armfit_ra78h_tz1k.npz || $P scripts/global/rebuild_bench.py model --pt models/rebuild/ra78h_tz1k.pt --raw --tag armfit --model-out armfit_ra78h_tz1k
echo DP4_BENCH_DONE
