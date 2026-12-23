cd /c/Users/Senai/Tempest-ARKNET
# GX22le (row 0o6, 2026-12-12): leak removal, gx22k_tfade3 seeds 100 and 200 retrained on the _tle table (ztrop_clim from tropo_clim v1 fit <= 2021).
# Rule in configs/rebuild/gx22le_s100.toml header (set before). One GPU job, seeds in sequence, then arm R on CPU. nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_GX22le.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz
Z=data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz
for s in 100 200; do
a=gx22le_s$s
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 6000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ]; do sleep 60; done
echo "$a train start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "GX22le failed: train $a $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 4000000 ]; do sleep 60; done
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --ix-fill0 --ztrop $Z --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "GX22le failed: bench $a $(date +%H:%M)" >> $L; exit 1; }
echo "$a benched $(date +%H:%M)" >> $L
eval ALLDEV=1 $P $S/dev_vs.py gx22k_tfade3_s$s s2_gx19b_i17c_s$s $a > data/kit/rebuild/exp_GX22le_s${s}_devvs.log 2>&1
echo "$a scored $(date +%H:%M)" >> $L
done
echo "GX22le all scored $(date +%H:%M)" >> $L
# arm R: runtime-only swap (shipped-recipe nets, no retrain), CPU bench
for s in 100 200; do
a=gx22k_tfade3_s${s}_zle
test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/gx22k_tfade3_s$s.pt --raw --ix-fill0 --ztrop $Z --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
eval ALLDEV=1 $P $S/dev_vs.py gx22k_tfade3_s$s s2_gx19b_i17c_s$s $a > data/kit/rebuild/exp_GX22le_R_s${s}_devvs.log 2>&1
echo "$a scored $(date +%H:%M)" >> $L
done
echo "GX22le arm R done $(date +%H:%M)" >> $L
