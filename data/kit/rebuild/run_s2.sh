cd /c/Users/Senai/Tempest-ARKNET
# S2 (GX19b + GX-I17c in one model): one fine-tune + bench + t46 / DEV block-CI vs ra78h_tz1k and both singles. nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_S2.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix.npz
a=s2_gx19b_i17c
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ]; do sleep 60; done
echo "$a train start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "S2 failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --ix-fill0 --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "S2 failed: bench $(date +%H:%M)" >> $L; exit 1; }
echo "$a benched $(date +%H:%M)" >> $L
eval $P scripts/global/rebuild_t46_score.py ra78h_tz1k gx19b_ple16 gx_i17c $a > data/kit/rebuild/exp_S2.log 2>&1
eval ALLDEV=1 $P $S/dev_vs.py ra78h_tz1k gx19b_ple16 gx_i17c $a > data/kit/rebuild/exp_S2_devvs.log 2>&1
eval ALLDEV=1 $P $S/dev_vs.py gx19b_ple16 $a > data/kit/rebuild/exp_S2_vs19b.log 2>&1
echo "S2 scored $(date +%H:%M)" >> $L
