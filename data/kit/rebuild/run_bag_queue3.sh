# Bag-mode queue 3 (2026-12-11): Q3 pre-freeze kink checks (scripts/q3_kinks.py; rules and next actions inside each check).
# Read-only checks, no training, no locked data. Runbook: data/kit/rebuild/q3/README_Q3.md. Runs beside queues 1-2 (CPU-light except K1).
#   K1 full pytest now (after the guard)      K6 split-half replication of gx22tp2 vs gx22k after "GX22tp2 all scored"
#   K2-K5 rerun at the end (code may change)  K7 queue health + q3/REPORT.md after "queue2 done"
cd /c/Users/Senai/Tempest-ARKNET
R=data/kit/rebuild
Q=$R/queue_bag_2026-12-11.log
source <(sed -n '/^PY=/,/^rule()/p' $R/run_bag_queue.sh | grep -v "^( while\|^TH=")
K() { PYTHONPATH=. $PY -W ignore scripts/q3_kinks.py "$@" > $R/q3/last_run_$1.out 2>&1; log "Q3 $(tail -n 1 $R/q3/last_run_$1.out)"; }
log "queue3 start (Q3 kinks)"
guard; K K1
until grep -q "GX22tp2 all scored" $R/chain_GX22tp2.log; do sleep 120; done
guard; K K6
until grep -q "queue2 done" $Q; do sleep 300; done
K K2; K K3; K K4; K K5; K K7
PYTHONPATH=. $PY -W ignore scripts/q3_kinks.py report > /dev/null 2>&1
log "queue3 done (see data/kit/rebuild/q3/REPORT.md)"
