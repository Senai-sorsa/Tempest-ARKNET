cd /c/Users/Senai/Tempest-ARKNET
# GX19: waits for the GX5 v2 chain (one GPU job at a time), then one fine-tune + bench + scores vs ra78h_tz1k (t46, BLH, rough quarter, OOD). nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_GX19.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple.npz
a=gx19_ple
until grep -qE "GX5v2 scored|GX5v2 failed|GX5 v2 failed" data/kit/rebuild/chain_GX5v2.log; do sleep 120; done
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 78 ]; do sleep 60; done
echo "$a train start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "GX19 failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "GX19 failed: bench $(date +%H:%M)" >> $L; exit 1; }
echo "$a benched $(date +%H:%M)" >> $L
eval $P scripts/global/rebuild_t46_score.py ra78h_tz1k $a > data/kit/rebuild/exp_GX19.log 2>&1
eval $P $S/ra78a2.py "$(pwd -W)" ra78h_tz1k $a dev_clim > data/kit/rebuild/exp_GX19_blh.log 2>&1
eval $P $S/oro_split.py ra78h_tz1k $a > data/kit/rebuild/exp_GX19_oro.log 2>&1
eval $P data/kit/rebuild/gx19_ood.py > data/kit/rebuild/exp_GX19_ood.log 2>&1
echo "GX19 scored $(date +%H:%M)" >> $L
