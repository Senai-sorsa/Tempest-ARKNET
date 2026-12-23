cd /c/Users/Senai/Tempest-ARKNET
# 0k3 third seed: S2 s200 and GX22h s200, each fine-tune + bench + B5 bench; then DEV block-CI and same-seed stacked tw check. nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_GX22h3.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix.npz
for a in s2_gx19b_i17c_s200 gx22h_ssruv_s200; do
  until [ -e $D ] && [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ]; do sleep 60; done
  echo "$a train start $(date +%H:%M)" >> $L
  test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
  test -e models/rebuild/$a.pt || { echo "GX22h3 failed: train $a $(date +%H:%M)" >> $L; exit 1; }
  until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
  test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --ix-fill0 --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/b5_$a.npz || CUDA_VISIBLE_DEVICES=-1 eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --ix-fill0 --tag b5 --model-out b5_$a > data/kit/rebuild/bench_b5_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz -a -e data/kit/rebuild/b5_$a.npz || { echo "GX22h3 failed: bench $a $(date +%H:%M)" >> $L; exit 1; }
  echo "$a benched $(date +%H:%M)" >> $L
done
eval ALLDEV=1 $P $S/dev_vs.py s2_gx19b_i17c_s200 gx22h_ssruv_s200 s2_gx19b_i17c > data/kit/rebuild/exp_GX22h3_devvs.log 2>&1
CUDA_VISIBLE_DEVICES=-1 eval $P -u data/kit/rebuild/stack_gx22c.py gx22h_ssruv_s200 tw base=s2_gx19b_i17c_s200 > data/kit/rebuild/stack_gx22h_ssruv_s200_tw.log 2>&1
echo "GX22h3 scored $(date +%H:%M)" >> $L
