# one after another; usage: bash chain.sh WP WW WPL
cd "$(dirname "$0")"
bash run.sh p4_shift.py "$1" > p4_shift.log 2>&1
bash run.sh p5_v.py "$1" > p5_v.log 2>&1
bash run.sh p6_mix.py "$1" > p6_mix.log 2>&1
bash run.sh p7a_lidar_rows.py "$1" "$3" > p7a_lidar_rows.log 2>&1
bash run.sh p2_feat.py "$3" "$2" 2019 2023 > p7b_lidar_feat.log 2>&1
bash run.sh p7_lidar.py "$1" "$3" > p7_lidar.log 2>&1
echo done
