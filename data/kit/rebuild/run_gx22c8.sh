cd /c/Users/Senai/Tempest-ARKNET
# GX22c8 (row 0oe, 2026-12-12): C8 retrain on lat-aware (c8) balloon obs. Rule in configs/rebuild/gx22c8_s100.toml header (set before).
# nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_GX22c8.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
K=data/kit/rebuild/c8
B=data/train/rebuild_balloon_ft_uvrhT1k_c8x.npz
DB=data/train/rebuild_balloon_ft_uvrhT1kdb_c8x.npz
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle_c8x.npz
Z=data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz
free() { powershell -c "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1KB)"; }
ram() { until [ "$(free | tr -d '\r')" -gt $1 ]; do sleep 60; done; }
ram 7000; echo "build start $(date +%H:%M)" >> $L
test -e $B || eval CUDA_VISIBLE_DEVICES=-1 nice -n 10 env $P -u scripts/global/build_balloon_ft.py --base data/train/rebuild_g4v3_1M_vfad.npz --vars u,v,RH,T --max-h-var T:1000 --pairs data/train/balloon_pairs_c8x_c8.npz --out $B > $K/build_T1k.log 2>&1
test -e $B || { echo "failed: build $(date +%H:%M)" >> $L; exit 1; }
E=data/train/rebuild_balloon_ft_uvrh_c8x.npz   # ERA5-T reference of the same c8 rows (the shipped T1kdb used rebuild_balloon_ft_uvrh.npz = T59, --vars u,v,RH)
ram 7000; test -e $E || eval CUDA_VISIBLE_DEVICES=-1 nice -n 10 env $P -u scripts/global/build_balloon_ft.py --base data/train/rebuild_g4v3_1M_vfad.npz --vars u,v,RH --pairs data/train/balloon_pairs_c8x_c8.npz --out $E > $K/build_uvrh.log 2>&1
test -e $E || { echo "failed: build uvrh $(date +%H:%M)" >> $L; exit 1; }
ram 6000; test -e $DB || eval CUDA_VISIBLE_DEVICES=-1 $P -u scripts/global/debias_departure.py $E $B $DB > $K/build_db.log 2>&1
test -e $DB || { echo "failed: debias $(date +%H:%M)" >> $L; exit 1; }
ram 6000; test -e $D || eval CUDA_VISIBLE_DEVICES=-1 $P -u scripts/global/rebase_overlay.py data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz $DB $D > $K/build_rebase.log 2>&1
test -e $D || { echo "failed: rebase $(date +%H:%M)" >> $L; exit 1; }
echo "data ready $(date +%H:%M)" >> $L
for s in 100 200; do
a=gx22c8_s$s
until [ "$(free | tr -d '\r')" -gt 6000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 78 ] && [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | tr -d '\r ')" -lt 8000 ]; do sleep 60; done
echo "$a train start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "failed: train $a $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ram 4000; test -e data/kit/rebuild/$a.npz || eval CUDA_VISIBLE_DEVICES=-1 $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --ix-fill0 --ztrop $Z --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "failed: bench $a $(date +%H:%M)" >> $L; exit 1; }
for t in c8 cur; do eval TRUTH=data/kit/rebuild/dev_truth_$t.npz ALLDEV=1 $P $K/dev_vs_truth.py gx22le_s$s $a > data/kit/rebuild/exp_GX22c8_s${s}_$t.log 2>&1; done
eval ALLDEV=1 $P $K/dev_vs_truth.py gx22le_s$s $a > data/kit/rebuild/exp_GX22c8_s${s}_g0.log 2>&1
echo "$a scored $(date +%H:%M)" >> $L
done
echo "GX22c8 all scored $(date +%H:%M)" >> $L
