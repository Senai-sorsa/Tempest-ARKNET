cd /c/Users/Senai/Tempest-ARKNET
# GX22k (GX22h + ft_anchor_fade T 3 km): fine-tune + bench + t46 + DEV block-CI vs GX22h and S2, then coupling diag. waits for GX22j scored. nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_GX22k.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix.npz
a=gx22k_tfade3
until grep -qE "scored|failed" data/kit/rebuild/chain_GX22j.log && [ -e $D ] && s1=$(stat -c%s $D) && sleep 120 && [ "$s1" = "$(stat -c%s $D)" ] && [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ]; do sleep 60; done
echo "$a train start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "GX22k failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --ix-fill0 --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "GX22k failed: bench $(date +%H:%M)" >> $L; exit 1; }
echo "$a benched $(date +%H:%M)" >> $L
eval $P scripts/global/rebuild_t46_score.py s2_gx19b_i17c $a > data/kit/rebuild/exp_GX22k.log 2>&1
eval ALLDEV=1 $P $S/dev_vs.py gx22h_ssruv s2_gx19b_i17c $a > data/kit/rebuild/exp_GX22k_devvs.log 2>&1
echo "GX22k scored $(date +%H:%M)" >> $L
CUDA_VISIBLE_DEVICES=-1 eval $P -u $S/gx22_diag.py $a > data/kit/rebuild/${a}_diag.log 2>&1
