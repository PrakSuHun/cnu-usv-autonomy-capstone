#!/bin/bash
# 컨테이너 안에서 실행: 월드별 시뮬레이션 속도(RTF) 측정. 인자로 월드 이름들을 받는다.
#   bash ~/scripts/bench_world.sh sydney_regatta usv_course
# 각 월드를 헤드리스로 45초 돌린 뒤 /stats 의 real_time_factor 를 출력한다.
source /opt/ros/humble/setup.bash
source ~/vrx_ws/install/setup.bash
[ -f ~/ros2_ws/install/setup.bash ] && source ~/ros2_ws/install/setup.bash
W=~/ros2_ws/install/usv_worlds/share/usv_worlds
export GZ_SIM_RESOURCE_PATH=$GZ_SIM_RESOURCE_PATH:$W/models:$W/worlds
EXTRA="${EXTRA_GZ_ARGS:-}"
for w in "$@"; do
  gz sim -s -r $EXTRA "$w.sdf" > "/tmp/gz_$w.log" 2>&1 &
  sleep "${BENCH_SEC:-45}"
  rtf=$(timeout 8 gz topic -e -t /stats 2>/dev/null | grep -m1 real_time_factor)
  echo "== $w: ${rtf:-no stats}"
  pkill -f "gz sim" 2>/dev/null; sleep 3; pkill -9 -f "gz sim" 2>/dev/null; pkill -9 -f ruby 2>/dev/null; sleep 2
done
