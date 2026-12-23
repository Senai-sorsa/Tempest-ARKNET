# MS1 (2026-12-11): MODEF_IDEAS step 6, stack of the two Mode F winners on the DP6 GEFS split (train 2016-17, val 2018, judge 2019):
# B1 conv trunk (--conv 64, 0lr) + C1 HRES-pretrained init fine-tuned on GEFS (lr 3e-4, 0lp). Needs the opt-in conv+init path
# (modeF_global.train, freeze 0). st1a = plain HRES dp6_A into the conv net; st1b = HRES arm A retrained with --conv 64 (dp6_A_st1).
# Rule (set before): STACK PASS if (1) the house rule vs dp6_G (>= 8/16 cells at 8-10 d better CI < 0, no lead x cell > 0.5 %
# worse CI > 0, RH 12-18 km 0-2 d <= +0.3 %) AND (2) vs each single winner (_b1a, _c1c): no lead x cell > 0.5 % worse with
# CI > 0 and >= 4/16 cells at 8-10 d better with CI < 0. A seed-1 twin for any PASS. Else the stack adds nothing; keep singles.
cd /c/Users/Senai/Tempest-ARKNET
L=data/kit/rebuild/chain_MS1.log
J='C:/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad/judge_ab.py'
[ -e results/MF_global/dp6_A_st1.pt ] || {
  echo "start arm A _st1 $(date +%H:%M)" >> $L
  CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore scripts/global/dp6_gefs.py train --arm A --seed 0 --tag _st1 --conv 64 > data/kit/rebuild/train_dp6_A_st1.log 2>&1 || echo "failed arm A _st1" >> $L
}
bash data/kit/rebuild/run_ideas_chain.sh data/kit/rebuild/ideas_MS1.txt "" MS1
for t in _st1a _st1b; do for b in _b1a _c1c; do
  [ -e results/MF_global/dp6_G$t.pt ] || continue
  PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore $J $b $t > data/kit/rebuild/judge_G${t}_vs$b.log 2>&1
  echo "judged $t vs $b $(date +%H:%M): $(tail -1 data/kit/rebuild/judge_G${t}_vs$b.log)" >> $L
done; done
echo "MS1 done $(date +%H:%M)" >> $L
