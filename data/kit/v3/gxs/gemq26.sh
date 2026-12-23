cd /c/Users/Senai/Tempest-ARKNET
L=data/kit/v3/gxs/chain.log; G=data/kit/v3/gxs
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
score() { f=$G/score_$1.log; n=$1; b=$2; shift 2; test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1; echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L; }
ss() { test -e data/kit/rebuild/$1_ss$2.npz || eval $P scripts/global/v3_simschaake.py $1 --zone $2 --featbase $3 > $G/ss_$1_$2.log 2>&1; }
# V3 2.8 GX25 post-hoc stack preview on seeds 200 / 300 (2026-12-20): mean-swap (msw3b / msw3c) + lapse map + SimSchaake high vs gxs_lr4nf_sN_lqm70s50 (tag ..._sshigh2) and vs the raw seed (..._vsraw2); s100 vs raw too. CPU. Never overwrites.
# (Tags end in 2: the first launch lacked the ss() helper and left two FileNotFound score logs for msw3b.)
for x in "b s200" "c s300"; do set -- $x; m=lr4nf_msw3$1_lqm70s50; b=gxs_lr4nf_$2
  ss $m high $b; score ${m}_sshigh2 ${b}_lqm70s50 ${m}_sshigh; score ${m}_sshigh_vsraw2 $b ${m}_sshigh
done
score lr4nf_msw3_lqm70s50_sshigh_vsraw2 gxs_lr4nf_s100 lr4nf_msw3_lqm70s50_sshigh
echo "gemq26 done $(date '+%m-%d %H:%M')" >> $L
