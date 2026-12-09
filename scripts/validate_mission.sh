#!/bin/bash
# 컨테이너 안에서 실행: 미션을 헤드리스로 돌려 DOCKED 까지 기다린 뒤 지표(접촉·오차·시간)를 출력한다.
#   bash /home/cnu/scripts/validate_mission.sh [월드=usv_course_lite] [최대 대기 초=420]
WORLD="${1:-usv_course_lite}"; LIMIT="${2:-420}"
source /opt/ros/humble/setup.bash
source ~/vrx_ws/install/setup.bash
source ~/ros2_ws/install/setup.bash
STAMP=$(date +%Y%m%d_%H%M%S)
bash ~/scripts/stop_sim.sh >/dev/null 2>&1
ros2 launch usv_mission usv_bringup.launch.py headless:=true world:="$WORLD" virtual_sensors:=true > ~/output/validate_${STAMP}.log 2>&1 &
until ros2 topic list 2>/dev/null | grep -q /usv/status; do sleep 1; done
ros2 topic echo --csv --full-length /usv/status > ~/output/validate_${STAMP}_status.csv 2>/dev/null &
T0=$(date +%s)
until timeout 5 ros2 topic echo --once /usv/status 2>/dev/null | grep -q DOCKED; do
  sleep 3
  if [ $(( $(date +%s) - T0 )) -gt "$LIMIT" ]; then echo "[validate] 시간 초과 (${LIMIT}s)"; break; fi
done
sleep 3
pkill -f "topic echo"
bash ~/scripts/stop_sim.sh >/dev/null 2>&1
echo "[validate] 기록: ~/output/validate_${STAMP}_status.csv"
python3 ~/tools/analyze_run.py ~/output/validate_${STAMP}_status.csv 2>&1 | grep -v -i font
python3 ~/tools/plot_run.py ~/output/validate_${STAMP}_status.csv ~/output/plots/validate_${STAMP}.png 2>&1 | grep wrote
