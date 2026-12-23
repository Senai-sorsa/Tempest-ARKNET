cd /c/Users/Senai/Tempest-ARKNET
# V3 2.8 Wave 0 (2026-12-19): s1.93a/b zero-training seed ensembles (v3_pool_recal.py) scored vs gxs_lr4nf_s100; then the lapse overlay on top vs gxs_lr4nf_s100_lqm70s50. CPU only. Never overwrites.
L=data/kit/v3/gxs/chain.log; G=data/kit/v3/gxs
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz
Z=data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
score() { f=$G/score_$1.log; n=$1; b=$2; shift 2; test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1; echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L; }
for a in lr4nf_prc3 lr4nf_prc3g lr4nf_msw3; do score $a gxs_lr4nf_s100 $a; done
for a in lr4nf_prc3 lr4nf_prc3g lr4nf_msw3; do
  test -e data/kit/rebuild/${a}_lqm70s50.npz || eval $P scripts/global/v3_lapse_map.py $a --w 0.7 --split 0.5 > $G/lapse_$a.log 2>&1
  score ${a}_lqm70s50 gxs_lr4nf_s100_lqm70s50 ${a}_lqm70s50
done
echo "gemq14 done $(date '+%m-%d %H:%M')" >> $L
