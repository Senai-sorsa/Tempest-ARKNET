#!/bin/bash
# Block H rerun (0n4): the run_final_combo.sh H line omitted --reorder-w, so the gauss template never ran (output identical to
# the adjust-only card). Same pair with --reorder-w 1.0 (as card_full_gd12t36*). Rule unchanged (run_final_combo.sh header):
# pair stays only if on both seeds it keeps the adjust card's superadiabatic / Ri<0.25 shares within 0.05 log ratio, the gauss
# card's lag4km cells within 0.02, and ES / VS not worse than the better single by > 0.5 %.
cd /c/Users/Senai/Tempest-ARKNET
L=data/kit/rebuild/queue_bag_2026-12-11.log
for s in 0 1; do
  echo "$(date +%H:%M) fc start fc_H2_card_adjgd_w1_s$s" >> $L
  CUDA_VISIBLE_DEVICES=-1 .venv/Scripts/python.exe -E -u -W ignore scripts/flight_realism_card.py card --tag full_fc_adjgd_w1_s$s --seed $s \
    --reorder-w 1.0 --tmpl gauss --cb-kind diff --cb-lag 12 --cb-lag-t 36 --adjust a1 --adjust-cap 9 --adjust-cap-zmin 1000 --adjust-cap-zmax 12000 \
    > data/kit/rebuild/final_combo/fc_H2_card_adjgd_w1_s$s.log 2>&1
  echo "$(date +%H:%M) fc done fc_H2_card_adjgd_w1_s$s: $(grep 'inside band (all)' data/kit/rebuild/final_combo/fc_H2_card_adjgd_w1_s$s.log)" >> $L
done
