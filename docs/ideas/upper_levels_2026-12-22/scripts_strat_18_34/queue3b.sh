#!/bin/bash
# light checks, slipped in between the net fits (PRIO 1 = polls faster than the queue)
D=docs/ideas/upper_levels_2026-12-22/scripts_strat_18_34; export PRIO=1
for s in d3_people d4_ro e1_noise e6_year; do bash $D/run.sh $s.py > $D/$s.log 2>&1; done
