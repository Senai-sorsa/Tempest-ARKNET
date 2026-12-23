cd /c/Users/Senai/Tempest-ARKNET
# S2 seed twin: waits for S2 scored, then train + bench + scores vs the seed-100 singles. nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_S2s.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix.npz
a=s2_gx19b_i17c_s100
until grep -q "S2 scored" data/kit/rebuild/chain_S2.log 2>/dev/null; do sleep 120; done
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ]; do sleep 60; done
echo "$a train start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "S2s failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --ix-fill0 --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "S2s failed: bench $(date +%H:%M)" >> $L; exit 1; }
echo "$a benched $(date +%H:%M)" >> $L
eval $P scripts/global/rebuild_t46_score.py ra78h_tz1k_s100 gx19c_ple16_s100 gx_i17c_s100 $a > data/kit/rebuild/exp_S2s.log 2>&1
eval ALLDEV=1 $P $S/dev_vs.py ra78h_tz1k_s100 gx19c_ple16_s100 gx_i17c_s100 $a > data/kit/rebuild/exp_S2s_devvs.log 2>&1
eval ALLDEV=1 $P $S/dev_vs.py gx19c_ple16_s100 $a > data/kit/rebuild/exp_S2s_vs19c.log 2>&1
echo "S2s scored $(date +%H:%M)" >> $L
