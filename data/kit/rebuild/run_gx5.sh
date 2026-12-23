cd /c/Users/Senai/Tempest-ARKNET
# GX5 trial: 3 fine-tunes serial on the GPU, each bench (CPU) overlapping the next training. nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_GX5.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 78 ]; do sleep 60; done; }
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25.npz
bench() { a=$1; until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
  test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz && echo "$a benched $(date +%H:%M)" >> $L || echo "GX5 failed: $a bench $(date +%H:%M)" >> $L; }
for a in gx5a_vidx gx5b_vphys250 gx5c_vphys500; do
  slot; echo "$a train start $(date +%H:%M)" >> $L
  test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
  test -e models/rebuild/$a.pt || { echo "GX5 failed: $a train $(date +%H:%M)" >> $L; continue; }
  echo "$a trained $(date +%H:%M)" >> $L
  bench $a &
done
wait
eval $P scripts/global/rebuild_t46_score.py ra78h_tz1k gx5a_vidx gx5b_vphys250 gx5c_vphys500 > data/kit/rebuild/exp_GX5.log 2>&1
eval $P $S/ra78a2.py "$(pwd -W)" ra78h_tz1k gx5a_vidx gx5b_vphys250 gx5c_vphys500 dev_clim > data/kit/rebuild/exp_GX5_blh.log 2>&1
echo "GX5 scored $(date +%H:%M)" >> $L
