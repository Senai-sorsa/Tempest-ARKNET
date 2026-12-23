# MODEF B4 arm 1 (2026-12-11): RH as a bounded target. Arm G seed 0, `--rh-bounded` (censored-Gaussian CRPS for RH in [0, 100] %
# in the training loss and validation), DP6 split (train 2016-17, val 2018, judge 2019), vs dp6_G.
# Judge: judge_abc.py = judge_ab.py with both arms' RH columns scored as the censored Gaussian (the tool clips RH draws); the plain
# judge_ab.py runs too, for reference only.
# PASS rule (set before the run; targeted, B4 changes RH only): on judge_abc (a) no lead x var x band cell > 0.5 % worse with CI > 0,
# (b) >= 6/16 RH lead x band cells better with CI < 0, (c) RH 12-18 km at 0-2 d <= +0.3 %; a seed-1 twin for any PASS.
# FAIL -> variant b: --rh-bounded --lr 3e-4 --init results/MF_global/dp6_G.pt (fine-tune the plain G net with the bounded loss).
cd /c/Users/Senai/Tempest-ARKNET
L=data/kit/rebuild/chain_B4.log
S=C:/Users/Senai/AppData/Local/Temp/claude/s
tag=${1:-_b4a}; seed=${2:-0}; shift 2 2>/dev/null; flags="--rh-bounded $*"
echo "start $tag seed $seed $(date +%H:%M) flags: $flags" >> $L
[ -e results/MF_global/dp6_G$tag.pt ] && echo "$tag exists, skip train" >> $L || \
CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore scripts/global/dp6_gefs.py train --arm G --seed $seed --tag $tag $flags > data/kit/rebuild/train_dp6_G$tag.log 2>&1 || { echo "failed train $tag" >> $L; exit 1; }
PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore $S/294667345353/scratchpad/judge_abc.py "" $tag > data/kit/rebuild/judgec_G$tag.log 2>&1 || echo "failed judgec $tag" >> $L
PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore $S/414480365268/scratchpad/judge_ab.py "" $tag > data/kit/rebuild/judge_G$tag.log 2>&1 || echo "failed judge $tag" >> $L
echo "judged $tag $(date +%H:%M): censored: $(tail -1 data/kit/rebuild/judgec_G$tag.log) | plain: $(tail -1 data/kit/rebuild/judge_G$tag.log)" >> $L
