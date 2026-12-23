cd /c/Users/Senai/Tempest-ARKNET
# V3 s1.82: after the s1.81 stack, train lr4 with the stratospheric T anchor kept (fade 6000 m, no fade), score vs gx22le (chain) and vs gxs_x2_s100 / gxs_lr4_s100.
until grep -q "^stack scored" data/kit/v3/gxs/chain.log; do sleep 120; done
bash scripts/global/v3_gxs_chain.sh lr4f6 lr4nf
export E_TARGETS="crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T"
PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore scripts/global/v3_e_score.py gxs_x2_s100 gxs_lr4f6_s100 gxs_lr4nf_s100 > data/kit/v3/gxs/score_anchor_vs_x2_s100.log 2>&1
PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore scripts/global/v3_e_score.py gxs_lr4_s100 gxs_lr4f6_s100 gxs_lr4nf_s100 > data/kit/v3/gxs/score_anchor_vs_lr4_s100.log 2>&1
echo "anchor scored $(date '+%m-%d %H:%M')" >> data/kit/v3/gxs/chain.log
