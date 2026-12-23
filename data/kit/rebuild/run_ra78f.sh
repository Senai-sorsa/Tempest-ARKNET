cd /c/Users/Senai/Tempest-ARKNET
# RA78f: balloon T departures <= 1 km in the fine-tune targets (see configs/rebuild/ra78f_tlow.toml). nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
B=data/train/rebuild_balloon_ft_uvrhT1k.npz
D=data/train/rebuild_balloon_ft_uvrhT1k_ee_tfs_tfd25.npz
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
a=ra78f_tlow
ram 6000000; echo "RA78f build start $(date +%H:%M)" >> $L
test -e $B || eval nice -n 10 env $P -u scripts/global/build_balloon_ft.py --base data/train/rebuild_g4v3_1M_vfad.npz --vars u,v,RH,T --max-h-var T:1000 --out $B > data/kit/rebuild/build_$a.log 2>&1
test -e $B || { echo "RA78f failed: build $(date +%H:%M)" >> $L; exit 1; }
test -e $D || eval $P -u scripts/global/rebase_overlay.py data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd25.npz $B $D >> data/kit/rebuild/build_$a.log 2>&1
test -e $D || { echo "RA78f failed: rebase $(date +%H:%M)" >> $L; exit 1; }
echo "RA78f data ready $(date +%H:%M)" >> $L
slot; echo "RA78f start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "RA78f failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "RA78f trained $(date +%H:%M)" >> $L
ram 6000000; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "RA78f failed: bench $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_RA78f.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 sb4_ee i5f_ft $a > data/kit/rebuild/exp_RA78f.log 2>&1
test -e data/kit/rebuild/exp_RA78f_blh.log || eval $P $S/ra78a2.py "$(pwd -W)" i5f_ft $a dev_clim > data/kit/rebuild/exp_RA78f_blh.log 2>&1
echo "RA78f scored $(date +%H:%M)" >> $L
