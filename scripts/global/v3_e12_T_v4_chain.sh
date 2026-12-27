cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# V3 0q7 (2026-12-16): after e12e v4 (all MLS days) writes its climatology, cross-check it vs NDACC lidar (e12f v4) and build bundle upper_T_v2 (new tags).
L=data/kit/v3/e12/chain_T_v4.log
P="PYTHONPATH=. OMP_NUM_THREADS=4 nice .venv/Scripts/python.exe -W ignore -u"
until [ -e data/kit/v3/e12/e12e_mls_v4.json ]; do sleep 60; done
eval $P scripts/global/e12f_mls_clim_vs_lidar.py --clim data/kit/v3/e12/e12e_mls_v4_clim.npz --out data/kit/v3/e12/e12f_v4.json > data/kit/v3/e12/e12f_v4.log 2>&1 || { echo "e12f v4 failed $(date +%H:%M)" >> $L; exit 1; }
eval $P scripts/global/build_upper_T_bundle.py --clim data/kit/v3/e12/e12e_mls_v4_clim.npz --out models/global/upper_T_v2 > data/kit/v3/e12/build_upper_T_v2.log 2>&1 || { echo "upper_T_v2 failed $(date +%H:%M)" >> $L; exit 1; }
echo "T v4 done $(date +%H:%M)" >> $L
