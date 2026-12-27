cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# V3 E7 stability-input bench (V3_FINAL_PLAN §4 C8): after the E5 chain and the stab_clim fit, build the st overlay, train e7_st, bench raw, score vs e0_mini on 0-1 km shear.
L=data/kit/v3/e0/chain_e7.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=8 nice .venv/Scripts/python -W ignore"
ramok() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 3000000 ]; do sleep 60; done; }
S=data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25.npz
D=data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25_st.npz
T=models/global/stab_clim_le2020.npz
until test -e $T && grep -q "^wrote" data/kit/v3/e0/e7_fit.log 2>/dev/null; do sleep 60; done
ramok; test -e $D || eval $P -u scripts/global/add_stability_clim_feature.py overlay $S $D $T > data/kit/v3/e0/e7_overlay.log 2>&1
test -e $D || { echo "E7 failed: overlay $(date +%H:%M)" >> $L; exit 1; }
echo "E7 overlay ok $(date +%H:%M)" >> $L
until grep -q "E5 scored\|E5 skipped" data/kit/v3/e0/chain_e5.log 2>/dev/null; do sleep 60; done
for a in e7_st; do
  until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done
  ramok; echo "$a train start $(date +%H:%M)" >> $L
  test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/v3/e0/train_$a.log 2>&1
  test -e models/rebuild/$a.pt || { echo "E7 failed: $a train $(date +%H:%M)" >> $L; continue; }
  ramok; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/v3/e0/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || echo "E7 failed: $a bench $(date +%H:%M)" >> $L
done
ramok; eval E_TARGETS=ushear_0_1,vshear_0_1 $P scripts/global/v3_e_score.py e0_mini e7_st > data/kit/v3/e0/score_e7.log 2>&1
echo "E7 scored $(date +%H:%M)" >> $L
