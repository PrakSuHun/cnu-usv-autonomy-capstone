#!/bin/bash
# 컨테이너 안에서 실행: WAM-V 센서 구성별 RTF 측정 (자율운항 노드 없이 시뮬레이터만).
#   bash /home/cnu/scripts/bench_wamv.sh "USV_CAMERA=0 USV_LIDAR=0" "USV_CAMERA=1 USV_LIDAR=0" "USV_CAMERA=0 USV_LIDAR=1"
source /opt/ros/humble/setup.bash
source ~/vrx_ws/install/setup.bash
source ~/ros2_ws/install/setup.bash
for cfg in "$@"; do
  env $cfg ros2 launch usv_mission usv_bringup.launch.py headless:=true autonomy:="${AUTONOMY:-false}" > /tmp/bench.log 2>&1 &
  sleep "${BENCH_SEC:-60}"
  rtf=$(timeout 8 gz topic -e -t /stats 2>/dev/null | grep -m1 real_time_factor)
  echo "== [$cfg] ${rtf:-no stats}"
  bash /home/cnu/scripts/stop_sim.sh >/dev/null 2>&1
  sleep 3
done
