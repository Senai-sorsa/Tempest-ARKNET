cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# I4c: fit the <= 2020 cloud / boundary-layer climatology (light CPU, ~6 min, ~1.5 GB). Run with nohup bash <file> &
test -e models/global/cloud_clim_le2020.npz || PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -u -W ignore scripts/global/add_cloud_clim_feature.py fit models/global/cloud_clim_le2020.npz >> data/kit/rebuild/i4c_clim.log 2>&1
echo "exit $? $(date +%H:%M)" >> data/kit/rebuild/i4c_clim.log
