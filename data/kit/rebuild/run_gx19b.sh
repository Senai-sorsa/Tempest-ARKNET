cd /c/Users/Senai/Tempest-ARKNET
# GX19 v2: waits for the GX5 v3 chain (one GPU job at a time), then one fine-tune + bench + scores vs ra78h_tz1k (t46, BLH, rough quarter, OOD). nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_GX19b.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16.npz
a=gx19b_ple16
until grep -qE "GX5v3 scored|GX5v3 failed" data/kit/rebuild/chain_GX5v3.log; do sleep 120; done
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 78 ]; do sleep 60; done
echo "$a train start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "GX19b failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "GX19b failed: bench $(date +%H:%M)" >> $L; exit 1; }
echo "$a benched $(date +%H:%M)" >> $L
eval $P scripts/global/rebuild_t46_score.py ra78h_tz1k gx19_ple $a > data/kit/rebuild/exp_GX19b.log 2>&1
eval $P $S/ra78a2.py "$(pwd -W)" ra78h_tz1k gx19_ple $a dev_clim > data/kit/rebuild/exp_GX19b_blh.log 2>&1
eval $P $S/oro_split.py ra78h_tz1k gx19_ple $a > data/kit/rebuild/exp_GX19b_oro.log 2>&1
eval $P data/kit/rebuild/gx19_ood.py models/rebuild/ra78h_tz1k.pt models/rebuild/gx19_ple.pt models/rebuild/$a.pt > data/kit/rebuild/exp_GX19b_ood.log 2>&1
eval $P /c/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad/oro_vs.py ra78h_tz1k gx19_ple $a > data/kit/rebuild/exp_GX19b_orovs.log 2>&1
eval ALLDEV=1 $P /c/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad/dev_vs.py ra78h_tz1k gx19_ple $a > data/kit/rebuild/exp_GX19b_devvs.log 2>&1
echo "GX19b scored $(date +%H:%M)" >> $L
