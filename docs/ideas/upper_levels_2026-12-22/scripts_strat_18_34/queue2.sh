#!/bin/bash
D=docs/ideas/upper_levels_2026-12-22/scripts_strat_18_34
until [ -f "$S34/p_state30_6.npz" ]; do sleep 10; done; sleep 5
for v in eof knn; do for f in 0 1 2 3 4 5 6; do bash $D/run.sh e5_simple.py $v $f; done; done >> $D/e5.log 2>&1
for f in 3 6; do bash $D/run.sh e5_simple.py gbm $f; done >> $D/e5.log 2>&1
