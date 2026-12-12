#!/bin/bash
# 컨테이너 안에서 실행: 7 구간 미션을 N 회 반복(헤드리스)하고 집계표를 만든다 (요구조건: 5 회 반복 시행 집계).
#   bash /home/cnu/scripts/repeat_haeyang.sh [N=5] [접두어=r]
# 결과: ~/output/hy_<접두어><k>_*.{log,status.csv,contacts.txt}, ~/output/repeat_<접두어>.md (markdown 표)
N="${1:-5}"; P="${2:-r}"
for k in $(seq 1 "$N"); do
  echo "===== 반복 $k / $N ($(date +%H:%M:%S)) ====="
  bash ~/scripts/validate_haeyang.sh 900 "${P}${k}" | tail -3
  sleep 5
done
FILES=$(for k in $(seq 1 "$N"); do echo ~/output/hy_${P}${k}_status.csv; done)
python3 ~/tools/analyze_haeyang.py --table $FILES | tee ~/output/repeat_${P}.md
