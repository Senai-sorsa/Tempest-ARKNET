cd /c/Users/Senai/Tempest-ARKNET
# V3 2.8 (2026-12-19) follow-ups. (1) s1.94e2 SimSchaake low+high (sshigh on top of sslow: BL wins of low + vario wins of high) s100/s200/s300 raw and lqm, + BL score.
# (2) post-hoc stack preview: lr4nf_msw3 + lapse map + sshigh (and + sslow) vs gxs_lr4nf_s100_lqm70s50. (3) s1.102a last arm h: frf no condition w256 d2 3k, --center (shape only), 32 Euler steps. Never overwrites.
L=data/kit/v3/gxs/chain.log; G=data/kit/v3/gxs
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
score() { f=$G/score_$1.log; n=$1; b=$2; shift 2; test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1; echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L; }
ss() { test -e data/kit/rebuild/$1_ss$2.npz || eval $P scripts/global/v3_simschaake.py $1 --zone $2 --featbase $3 > $G/ss_$1_$2.log 2>&1; }
for s in s100 s200 s300; do
  b=gxs_lr4nf_$s; ss ${b}_sslow high $b; score ${b}_sslow_sshigh $b ${b}_sslow_sshigh
  q=${b}_lqm70s50; ss ${q}_sslow high $b; score ${q}_sslow_sshigh $q ${q}_sslow_sshigh
  f=$G/bl_sslh_$s.log; test -e $f || eval $P scripts/global/v3_bl_score.py $b ${b}_sshigh ${b}_sslow_sshigh ${q}_sslow_sshigh > $f 2>&1
done
m=lr4nf_msw3_lqm70s50; ss $m high gxs_lr4nf_s100; score ${m}_sshigh gxs_lr4nf_s100_lqm70s50 ${m}_sshigh
ss $m low gxs_lr4nf_s100; ss ${m}_sslow high gxs_lr4nf_s100; score ${m}_sslow_sshigh gxs_lr4nf_s100_lqm70s50 ${m}_sslow_sshigh
B=gxs_lr4nf_s100; FR=scripts/global/v3_flow_refiner.py
test -e models/rebuild/frf_${B}h.pt || eval $P -u $FR fit $B --ptag _b5 --tag h --w 256 --depth 2 --steps 3000 --nocond --center > $G/frf_fit_s100h.log 2>&1
eval $P -u $FR apply $B --steps-ode 32 --tag h > $G/frf_apply_s100h_32.log 2>&1
score ${B}_frf32h $B ${B}_frf32h
echo "gemq24 done $(date '+%m-%d %H:%M')" >> $L
