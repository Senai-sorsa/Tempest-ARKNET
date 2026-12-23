cd /c/Users/Senai/Tempest-ARKNET
# V3 2.6 follow-ups: after the main sweep chain (last arm dp85) and any other v3_gxs_chain.sh run end, train gxs_x4 and gxs_x2lr2, then score both vs gxs_x2_s100.
busy() { ps -ef | grep -v grep | grep -q "v3_gxs_chain.sh"; }
until grep -q "^gxs_dp85_s100 scored" data/kit/v3/gxs/chain.log && ! busy; do sleep 120; done
bash scripts/global/v3_gxs_chain.sh x4 x2lr2
PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore scripts/global/v3_e_score.py gxs_x2_s100 gxs_x4_s100 gxs_x2lr2_s100 > data/kit/v3/gxs/score_followups_vs_x2_s100.log 2>&1
echo "followups scored $(date '+%m-%d %H:%M')" >> data/kit/v3/gxs/chain.log
