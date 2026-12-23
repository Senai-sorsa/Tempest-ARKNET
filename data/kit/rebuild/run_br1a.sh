cd /c/Users/Senai/Tempest-ARKNET
# BR1a: RA78h recipe with debiased full-column balloon T (configs/rebuild/br1a_tfull.toml). nohup bash <file> > /dev/null 2>&1 &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
R=data/train/rebuild_balloon_ft_uvrhT.npz          # raw: balloon u, v, RH, T (T full column)
B=data/train/rebuild_balloon_ft_uvrhTdb.npz        # T taken out of its station x month mean
D=data/train/rebuild_balloon_ft_uvrhTdb_ee_tfs_tfd25.npz
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
a=br1a_tfull
echo "BR1a build $(date +%H:%M)" >> $L
ram 6000000; test -e $R || eval nice -n 10 env $P -u scripts/global/build_balloon_ft.py --base data/train/rebuild_g4v3_1M_vfad.npz --vars u,v,RH,T --out $R > data/kit/rebuild/build_$a.log 2>&1
test -e $R || { echo "BR1a failed: build $(date +%H:%M)" >> $L; exit 1; }
ram 6000000; test -e $B || eval $P -u scripts/global/debias_departure.py data/train/rebuild_balloon_ft_uvrh.npz $R $B >> data/kit/rebuild/build_$a.log 2>&1
test -e $B || { echo "BR1a failed: debias $(date +%H:%M)" >> $L; exit 1; }
test -e $D || eval $P -u scripts/global/rebase_overlay.py data/train/rebuild_balloon_ft_uvrh_ee_tfs_tfd25.npz $B $D >> data/kit/rebuild/build_$a.log 2>&1
test -e $D || { echo "BR1a failed: rebase $(date +%H:%M)" >> $L; exit 1; }
slot; echo "BR1a start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$a.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "BR1a failed: train $(date +%H:%M)" >> $L; exit 1; }
echo "BR1a trained $(date +%H:%M)" >> $L
ram 6000000; test -e data/kit/rebuild/$a.npz || eval $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "BR1a failed: bench $(date +%H:%M)" >> $L; exit 1; }
test -e data/kit/rebuild/exp_BR1a.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee i5f_ft ra78h_tz1k $a > data/kit/rebuild/exp_BR1a.log 2>&1
test -e data/kit/rebuild/exp_BR1a_blh.log || eval $P $S/ra78a2.py "$(pwd -W)" i5f_ft ra78h_tz1k $a dev_clim > data/kit/rebuild/exp_BR1a_blh.log 2>&1
test -e data/kit/rebuild/exp_BR1a_bias.log || eval $P $S/br1_bias.py "$(pwd -W)" i5f_ft ra78h_tz1k $a > data/kit/rebuild/exp_BR1a_bias.log 2>&1
echo "BR1a scored $(date +%H:%M)" >> $L
