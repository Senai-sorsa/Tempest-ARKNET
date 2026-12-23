# 0nv block D LOO -rep_sd / -rep_bias on the block C pick mf2r_rec_ens2 (2026-12-12). Rule (set before, = 0if LOO rule):
# keep a layer if removing it costs >= 0.2 % in some lead x var x band cell (read on "net swap: full vs ref_full", net = -layer,
# ref = with layer; "worse" there = removing hurts). Self-check first: default env must reproduce fc_C_mf2r_rec_ens2.log exactly.
cd /c/Users/Senai/Tempest-ARKNET
F=data/kit/rebuild/final_combo; R=data/kit/rebuild; PY=".venv/Scripts/python.exe"; Q=$R/queue_bag_2026-12-11.log
E=$F/mf_mf2r_rec_ens2.npz
env CUDA_VISIBLE_DEVICES=-1 GX_TOP=750 MF_NPZ=$E MF_NPZ_REF=$F/mf_shipped.npz $PY -E -u -W ignore $R/stack_modef.py . > $F/fc_C_mf2r_rec_ens2_recheck.log 2>&1
cmp -s $F/fc_C_mf2r_rec_ens2_recheck.log $F/fc_C_mf2r_rec_ens2.log && echo "$(date +%H:%M) 0nv self-check: stack_modef default env reproduces fc_C_mf2r_rec_ens2.log bit-for-bit" >> $Q || { echo "$(date +%H:%M) 0nv self-check FAILED (diff vs fc_C_mf2r_rec_ens2.log); stops" >> $Q; exit 1; }
for x in sd bias; do
  L=$F/fc_D_rec_ens2_no_rep$x.log; [ -e $L ] && continue
  env CUDA_VISIBLE_DEVICES=-1 GX_TOP=750 MF_NO_REP=$x MF_NPZ=$E MF_NPZ_REF=$E $PY -E -u -W ignore $R/stack_modef.py . > $L 2>&1
  echo "$(date +%H:%M) 0nv -rep_$x: $(grep -m1 '== net swap: full vs ref_full' $L | cut -c1-200)" >> $Q
done
