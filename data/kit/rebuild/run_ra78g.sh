cd /c/Users/Senai/Tempest-ARKNET
# RA78g: RA78f with debiased balloon T departures (configs/rebuild/ra78g_tdb.toml). nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
B=data/train/rebuild_balloon_ft_uvrhT1kdb.npz      # built by scripts/global/debias_departure.py at 08:5x
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25.npz
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
a=ra78g_tdb
test -e $B || { echo "RA78g failed: no base $(date +%H:%M)" >> $L; exit 1; }
test -e $D || eval $P -u scripts/global/rebase_overlay.py data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd25.npz $B $D > data/kit/rebuild/build_$a.log 2>&1
test -e $D || { echo "RA78g failed: rebase $(date +%H:%M)" >> $L; exit 1; }
slot; echo "RA78g start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "RA78g failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "RA78g trained $(date +%H:%M)" >> $L
ram 6000000; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "RA78g failed: bench $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_RA78g.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee i5f_ft ra78f_tlow $a > data/kit/rebuild/exp_RA78g.log 2>&1
test -e data/kit/rebuild/exp_RA78g_blh.log || eval $P $S/ra78a2.py "$(pwd -W)" i5f_ft ra78f_tlow $a dev_clim > data/kit/rebuild/exp_RA78g_blh.log 2>&1
echo "RA78g scored $(date +%H:%M)" >> $L
