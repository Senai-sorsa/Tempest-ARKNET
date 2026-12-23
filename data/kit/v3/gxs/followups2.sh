cd /c/Users/Senai/Tempest-ARKNET
# V3 2.6 follow-ups, round 2: after followups.sh ends, train gxs_lr4 and score it vs gxs_lr2_s100.
until grep -q "^followups scored" data/kit/v3/gxs/chain.log; do sleep 120; done
bash scripts/global/v3_gxs_chain.sh lr4
PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore scripts/global/v3_e_score.py gxs_lr2_s100 gxs_lr4_s100 > data/kit/v3/gxs/score_gxs_lr4_vs_lr2_s100.log 2>&1
echo "followups2 scored $(date '+%m-%d %H:%M')" >> data/kit/v3/gxs/chain.log
