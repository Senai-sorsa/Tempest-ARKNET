# Ideas chain: each line of $1 = "<tag> <dp6_gefs.py train flags>"; trains arm G (seed 0) then judges vs base tag $2 (judge_ab.py).
# nohup bash <file> <variants file> <base tag> <chain name>
cd /c/Users/Senai/Tempest-ARKNET
J='C:/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad/judge_ab.py'
L=data/kit/rebuild/chain_$3.log
while read -r tag flags; do
  [ -z "$tag" ] && continue
  [ -e results/MF_global/dp6_G$tag.pt ] && { echo "$tag exists, skip train" >> $L; } || {
    echo "start $tag $(date +%H:%M) flags: $flags" >> $L
    CUDA_VISIBLE_DEVICES=-1 PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore scripts/global/dp6_gefs.py train --arm G --seed 0 --tag $tag $flags > data/kit/rebuild/train_dp6_G$tag.log 2>&1 || { echo "failed train $tag" >> $L; continue; }
  }
  PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore $J "$2" $tag > data/kit/rebuild/judge_G$tag.log 2>&1 || { echo "failed judge $tag" >> $L; continue; }
  echo "judged $tag $(date +%H:%M): $(tail -1 data/kit/rebuild/judge_G$tag.log)" >> $L
done < "$1"
echo "chain done $(date +%H:%M)" >> $L
