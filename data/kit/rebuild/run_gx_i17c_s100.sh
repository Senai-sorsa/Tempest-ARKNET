cd /c/Users/Senai/Tempest-ARKNET
# GX-I17c seed check: ra78h_tz1k_s100 and gx_i17c_s100 (one GPU job at a time), bench, t46 + DEV block-CI. nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_GXI17c_s100.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
echo "start $(date +%H:%M)" >> $L
for a in ra78h_tz1k_s100 gx_i17c_s100; do
  D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25.npz; X=""
  case $a in gx_*) D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ix.npz; X="--ix-fill0";; esac
  until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ]; do sleep 60; done
  test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
  test -e models/rebuild/$a.pt || { echo "failed: train $a $(date +%H:%M)" >> $L; exit 1; }
  echo "$a trained $(date +%H:%M)" >> $L
  test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw $X --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
  test -e data/kit/rebuild/$a.npz || { echo "failed: bench $a $(date +%H:%M)" >> $L; exit 1; }
  echo "$a benched $(date +%H:%M)" >> $L
done
eval $P scripts/global/rebuild_t46_score.py ra78h_tz1k ra78h_tz1k_s100 gx_i17c gx_i17c_s100 > data/kit/rebuild/exp_GXI17c_s100.log 2>&1
eval ALLDEV=1 $P $S/dev_vs.py ra78h_tz1k_s100 gx_i17c_s100 > data/kit/rebuild/exp_GXI17c_s100_devvs.log 2>&1
echo "GXI17c_s100 scored $(date +%H:%M)" >> $L
