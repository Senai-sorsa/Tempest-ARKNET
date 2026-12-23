cd /c/Users/Senai/Tempest-ARKNET
# Polar cold-tail origin check: zone score of the anchor's init model (i9_base) beside t46c, sb4_ee and SB11k. CPU only. Run with nohup bash <file> &
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 7000000 ]; do sleep 60; done
test -e data/kit/rebuild/exp_zone_basechk.log || eval $P scripts/global/rebuild_zone_score.py t46c_wind_half i9_base sb4_ee sb11k_anchor12k_taper4500 > data/kit/rebuild/exp_zone_basechk.log 2>&1
