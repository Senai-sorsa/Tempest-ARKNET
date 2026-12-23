cd /c/Users/Senai/Tempest-ARKNET
# GX19c: seed repeat of gx19b_ple16; same scores.
L=data/kit/rebuild/chain_GX19c.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16.npz
a=gx19c_ple16_s100
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 78 ]; do sleep 60; done
echo "$a train start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "GX19c failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "GX19c failed: bench $(date +%H:%M)" >> $L; exit 1; }
echo "$a benched $(date +%H:%M)" >> $L
eval $P scripts/global/rebuild_t46_score.py ra78h_tz1k gx19b_ple16 $a > data/kit/rebuild/exp_GX19c.log 2>&1
eval $P $S/ra78a2.py "$(pwd -W)" ra78h_tz1k gx19b_ple16 $a dev_clim > data/kit/rebuild/exp_GX19c_blh.log 2>&1
eval $P $S/oro_split.py ra78h_tz1k gx19b_ple16 $a > data/kit/rebuild/exp_GX19c_oro.log 2>&1
eval GX19_DATA=$D $P data/kit/rebuild/gx19_ood.py models/rebuild/ra78h_tz1k.pt models/rebuild/$a.pt > data/kit/rebuild/exp_GX19c_ood.log 2>&1
eval $P /c/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad/oro_vs.py ra78h_tz1k gx19b_ple16 $a > data/kit/rebuild/exp_GX19c_orovs.log 2>&1
eval ALLDEV=1 $P /c/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad/dev_vs.py ra78h_tz1k gx19b_ple16 $a > data/kit/rebuild/exp_GX19c_devvs.log 2>&1
echo "GX19c scored $(date +%H:%M)" >> $L
