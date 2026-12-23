cd /c/Users/Senai/Tempest-ARKNET
# RA23g: post-hoc dry convective adjustment of member T >= 1 km (scratchpad ra23g.py made the *_lclip arms). Scoring only. nohup bash <file> &
L=data/kit/rebuild/chain_H.log
S=/c/Users/Senai/AppData/Local/Temp/claude/s/670539649372/scratchpad
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
echo "RA23g start $(date +%H:%M)" >> $L
A="i5f_ft i5f_ft_lclip sb11s_i5f_rhmix025 sb11s_i5f_rhmix025_lclip"
ram 6000000; test -e data/kit/rebuild/exp_RA23g.log || eval $P scripts/global/rebuild_t46_score.py sb4_ee_s100 sb4_ee $A > data/kit/rebuild/exp_RA23g.log 2>&1
ram 6000000; test -e data/kit/rebuild/exp_RA23g_phys.log || eval $P $S/ra_phys2.py t43_am_daily $A > data/kit/rebuild/exp_RA23g_phys.log 2>&1
ram 6000000; test -e data/kit/rebuild/exp_zone_RA23g.log || eval $P scripts/global/rebuild_zone_score.py $A > data/kit/rebuild/exp_zone_RA23g.log 2>&1
ram 6000000; test -e data/kit/rebuild/exp_RA23g_oro.log || eval $P $S/oro_split.py $A > data/kit/rebuild/exp_RA23g_oro.log 2>&1
echo "RA23g scored $(date +%H:%M)" >> $L
