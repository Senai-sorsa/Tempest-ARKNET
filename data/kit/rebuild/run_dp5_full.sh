#!/bin/bash
# DP5 full rerun on the complete Cloudnet 2022-23 set (interim files kept as interim_cn_*).
set -e
P="env PYTHONPATH=. .venv/Scripts/python -u"
$P scripts/global/dp5_cloudnet_cases.py
$P scripts/global/rebuild_bench.py model --pt models/rebuild/ra78h_tz1k.pt --raw --tag cn --model-out cn_ra78h_tz1k
$P scripts/global/dp5_cloudnet_cases.py --score cn_ra78h_tz1k
$P scripts/global/dp5b_nordic.py
echo DP5_FULL_DONE
