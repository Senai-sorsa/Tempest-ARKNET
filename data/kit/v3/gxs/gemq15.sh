cd /c/Users/Senai/Tempest-ARKNET
# V3 2.8 Wave 0 (2026-12-19): s1.94e SimSchaake (v3_simschaake.py) on lr4nf s100/s200/s300, raw vs gxs_lr4nf_sN and lapse-mapped vs gxs_lr4nf_sN_lqm70s50; BL score too. CPU only. Never overwrites.
L=data/kit/v3/gxs/chain.log; G=data/kit/v3/gxs
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
score() { f=$G/score_$1.log; n=$1; b=$2; shift 2; test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1; echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L; }
ss() { test -e data/kit/rebuild/$1_ss$2.npz || eval $P scripts/global/v3_simschaake.py $1 --zone $2 --featbase $3 > $G/ss_$1_$2.log 2>&1; }
for s in s100 s200 s300; do
  for z in full low high; do
    ss gxs_lr4nf_$s $z gxs_lr4nf_$s; score gxs_lr4nf_${s}_ss$z gxs_lr4nf_$s gxs_lr4nf_${s}_ss$z
    ss gxs_lr4nf_${s}_lqm70s50 $z gxs_lr4nf_$s; score gxs_lr4nf_${s}_lqm70s50_ss$z gxs_lr4nf_${s}_lqm70s50 gxs_lr4nf_${s}_lqm70s50_ss$z
  done
  f=$G/bl_ss_$s.log; test -e $f || eval $P scripts/global/v3_bl_score.py gxs_lr4nf_$s gxs_lr4nf_${s}_ssfull gxs_lr4nf_${s}_sslow gxs_lr4nf_${s}_lqm70s50 gxs_lr4nf_${s}_lqm70s50_sslow > $f 2>&1
done
echo "gemq15 done $(date '+%m-%d %H:%M')" >> $L
