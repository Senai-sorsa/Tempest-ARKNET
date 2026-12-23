# usage: bash chain2.sh WP WPL
cd "$(dirname "$0")"
bash run.sh p8a_days.py "$1" > p8a_days.log 2>&1
bash run.sh p8_gap.py "$1" "$2" > p8_gap.log 2>&1
bash run.sh p5_v.py "$1" > p5_v.log 2>&1
bash run.sh p6_mix.py "$1" > p6_mix.log 2>&1
