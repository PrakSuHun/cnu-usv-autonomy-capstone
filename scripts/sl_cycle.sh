#!/bin/bash
# Mac(호스트)에서 실행: Simulink 폐루프 1 회 = 컨테이너 시뮬레이터 띄우기 → MATLAB run_tp_tcp → 시뮬레이터 기록 분석
#   bash scripts/sl_cycle.sh <태그> [gui] [rec]
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; TAG="$1"; GUI="${2:-}"; REC=false; [ "${3:-}" = rec ] && REC=true
cd "$ROOT"
docker exec usv bash /home/cnu/scripts/run_simulink_mode.sh "$TAG" 1200 $GUI > "output/sl_${TAG}_container.txt" 2>&1 &
rm -f "output/sl_${TAG}.failed"
until [ -f "output/sl_${TAG}.ready" ]; do sleep 2; [ -f "output/sl_${TAG}.failed" ] && { cat "output/sl_${TAG}_container.txt"; exit 1; }; done
(cd matlab && /Applications/MATLAB_R2026b.app/bin/matlab -batch "run_tp_tcp('$TAG', $REC)" > "../output/sl_${TAG}_matlab.log" 2>&1)
wait
grep "수신\|run_tp_tcp\]\|오류" "output/sl_${TAG}_matlab.log"
python3 tools/analyze_haeyang.py "output/sl_${TAG}_status.csv" "output/sl_${TAG}_contacts.txt"
python3 tools/hold_check.py "output/sl_${TAG}_status.csv"
