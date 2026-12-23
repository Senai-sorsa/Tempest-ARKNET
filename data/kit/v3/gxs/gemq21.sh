cd /c/Users/Senai/Tempest-ARKNET
# V3 2.8 B0 (2026-12-19): s1.102a v2 flow refiner. v1 trained on in-sample <= 2021 rows (truth-mu spread < member spread there) and learned to shrink spread.
# v2 pairs come from the b5 bench (2019-21, out of sample like DEV). Arms (rerun as e/f/g after a load fix; b/c/d logs are the crash): b = no condition w256 d2 3k steps; c = mu condition w256 d2 3k; d = no condition w512 d4 6k. Apply 4 Euler steps, score vs gxs_lr4nf_s100. Never overwrites.
L=data/kit/v3/gxs/chain.log; G=data/kit/v3/gxs
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
score() { f=$G/score_$1.log; n=$1; b=$2; shift 2; test -e $f || eval $P scripts/global/v3_e_score.py $b "$@" > $f 2>&1; echo "$n scored: $(grep '^DONE' $f | tr '\n' ' ') $(date '+%m-%d %H:%M')" >> $L; }
FR="scripts/global/v3_flow_refiner.py"; B=gxs_lr4nf_s100
test -e data/kit/v3/flow/pairs_${B}_b5.npz || eval $P -u $FR build-b5 $B > $G/frf_build_b5_s100.log 2>&1
fitarm() { t=$1; shift; test -e models/rebuild/frf_${B}$t.pt || eval $P -u $FR fit $B --ptag _b5 --tag $t "$@" > $G/frf_fit_s100$t.log 2>&1
  echo "frf fit $t: $(tail -1 $G/frf_fit_s100$t.log) $(date '+%m-%d %H:%M')" >> $L
  eval $P -u $FR apply $B --steps-ode 4 --tag $t > $G/frf_apply_s100${t}_4.log 2>&1
  score ${B}_frf4$t $B ${B}_frf4$t; }
fitarm e --w 256 --depth 2 --steps 3000 --nocond
fitarm f --w 256 --depth 2 --steps 3000
fitarm g --w 512 --depth 4 --steps 6000 --nocond
echo "gemq21 (frf v2) done $(date '+%m-%d %H:%M')" >> $L
