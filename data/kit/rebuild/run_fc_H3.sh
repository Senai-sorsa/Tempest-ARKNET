#!/bin/bash
# Block H variants after 0n4 (pair FAIL on Ri<0.25: the gauss reorder adds wind shear). Same rule as 0n4 (fc_H_judge.py).
#  H3a: gauss reorder on T and RH only (--tmpl-vars TR), wind keeps its own member order.
#  H3b: gauss reorder only at or below 12 km (--tmpl-zmax 12000).
# Seed 0 first; seed-1 twin only for an arm that passes on seed 0.
cd /c/Users/Senai/Tempest-ARKNET
L=data/kit/rebuild/queue_bag_2026-12-11.log
B="--reorder-w 1.0 --tmpl gauss --cb-kind diff --cb-lag 12 --cb-lag-t 36 --adjust a1 --adjust-cap 9 --adjust-cap-zmin 1000 --adjust-cap-zmax 12000"
run() { echo "$(date +%H:%M) fc start fc_$1" >> $L
  CUDA_VISIBLE_DEVICES=-1 .venv/Scripts/python.exe -E -u -W ignore scripts/flight_realism_card.py card --tag full_fc_$1 --seed $2 $B $3 \
    > data/kit/rebuild/final_combo/fc_$1.log 2>&1
  echo "$(date +%H:%M) fc done fc_$1: $(grep 'inside band (all)' data/kit/rebuild/final_combo/fc_$1.log)" >> $L; }
run h3a_s0 0 "--tmpl-vars TR"
run h3b_s0 0 "--tmpl-zmax 12000"
