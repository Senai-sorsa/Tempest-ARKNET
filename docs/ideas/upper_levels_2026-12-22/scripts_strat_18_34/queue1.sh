#!/bin/bash
# one process at a time: waits for the base folds, then the variants
D=docs/ideas/upper_levels_2026-12-22/scripts_strat_18_34
until [ -f "$S34/p_base_5.npz" ]; do sleep 10; done; sleep 5
bash $D/run.sh d2b_joint.py > $D/d2b_joint.log 2>&1
for v in state1 mix state30; do for f in 0 1 2 3 4 5 6; do bash $D/run.sh nets2.py $v $f; done; done >> $D/nets2.log 2>&1
