#!/bin/bash
# 컨테이너 안에서 실행: 공식 월드(haeyangnuri) 7 구간 미션을 헤드리스로 돌려 DONE 까지 기다린 뒤 기록을 남긴다.
#   bash /home/cnu/scripts/validate_haeyang.sh [최대 대기 초=900] [태그]
#   DOCK=red:triangle bash ... 로 지정 표식(색:모양)을 바꿀 수 있다 (기본 green:circle)
# 결과: ~/output/hy_<태그>.log, ~/output/hy_<태그>_status.csv, ~/output/hy_<태그>_contacts.txt
LIMIT="${1:-900}"; TAG="${2:-$(date +%H%M%S)}"
source /opt/ros/humble/setup.bash
source ~/vrx_ws/install/setup.bash
source ~/ros2_ws/install/setup.bash
export USV_REPO="${USV_REPO:-$HOME/repo}"
bash ~/scripts/stop_sim.sh >/dev/null 2>&1
LOG=~/output/hy_${TAG}.log
DOCK="${DOCK:-green:circle}"
ros2 launch usv_mission haeyang_bringup.launch.py headless:=true dock_color:="${DOCK%%:*}" dock_shape:="${DOCK##*:}" > "$LOG" 2>&1 &
until ros2 topic list 2>/dev/null | grep -q /usv/status; do sleep 1; done
ros2 topic echo --csv --full-length /usv/status > ~/output/hy_${TAG}_status.csv 2>/dev/null &
# 접촉 토픽은 타입 조회가 늦어 세그폴트가 날 수 있어 타입을 명시하고 실패해도 무시
(ros2 topic echo /vrx/contacts ros_gz_interfaces/msg/Contacts > ~/output/hy_${TAG}_contacts.txt 2>/dev/null || true) &
T0=$(date +%s)
until timeout 5 ros2 topic echo --once /usv/status 2>/dev/null | grep -q '"DONE"'; do
  sleep 3
  if [ $(( $(date +%s) - T0 )) -gt "$LIMIT" ]; then echo "[validate] 시간 초과 (${LIMIT}s)"; break; fi
done
sleep 3
pkill -f "topic echo"
bash ~/scripts/stop_sim.sh >/dev/null 2>&1
echo "[validate] 로그 $LOG"
grep -a "mission_haeyang_node\]" "$LOG" | sed 's/\x1b\[[0-9;]*m//g; s/.*\]: //' | grep -v "process started" | tail -40
