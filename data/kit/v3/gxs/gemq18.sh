cd /c/Users/Senai/Tempest-ARKNET
# V3 2.8 (2026-12-19): s1.93b mean-swap seed confirm: 3-seed mean + s200 / s300 deviations vs gxs_lr4nf_s200 / s300, raw and + lapse map. CPU. Never overwrites.
L=data/kit/v3/gxs/chain.log; G=data/kit/v3/gxs
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz
Z=data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
score() { f=$G/score_$1.log; n=$1; b=$2; shift 2; test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1; echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L; }
for o in "lr4nf_msw3b gxs_lr4nf_s200" "lr4nf_msw3c gxs_lr4nf_s300"; do set -- $o
  score $1 $2 $1
  test -e data/kit/rebuild/$1_lqm70s50.npz || eval $P scripts/global/v3_lapse_map.py $1 --w 0.7 --split 0.5 > $G/lapse_$1.log 2>&1
  score $1_lqm70s50 $2_lqm70s50 $1_lqm70s50
done
echo "gemq18 done $(date '+%m-%d %H:%M')" >> $L
