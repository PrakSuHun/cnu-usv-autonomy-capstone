#!/bin/bash
# 컨테이너 안에서 실행: 공식 월드 7 구간 미션을 GUI 로 돌리며 2 칸 화면(왼쪽 가제보 · 오른쪽 GCS 패널)을 mp4 로 녹화한다.
#   bash /home/cnu/scripts/record_haeyang.sh [태그] [최대 초=900]
# 남기는 것: ~/output/rec_<태그>.mp4, rec_<태그>.log, rec_<태그>_status.csv, rec_<태그>_contacts.txt
# 화면 1600x900: 가제보 창을 (0,0) 1000x900 으로, GCS 패널을 (1000,0) 600x900 으로 놓는다 (xdotool).
TAG="${1:-$(date +%H%M%S)}"; LIMIT="${2:-900}"
source /opt/ros/humble/setup.bash
source ~/vrx_ws/install/setup.bash
source ~/ros2_ws/install/setup.bash
export USV_REPO="${USV_REPO:-$HOME/repo}"
export DISPLAY=:1
bash ~/scripts/stop_sim.sh >/dev/null 2>&1
OUT=~/output/rec_${TAG}.mp4; LOG=~/output/rec_${TAG}.log

ros2 launch usv_mission haeyang_bringup.launch.py headless:=false > "$LOG" 2>&1 &
until ros2 topic list 2>/dev/null | grep -q /usv/status; do sleep 1; done
echo "[record] 노드 준비 완료"
# 가제보 창 배치 (창이 뜰 때까지 기다림)
for i in $(seq 1 30); do
  WID=$(xdotool search --onlyvisible --name "Gazebo" | head -1)
  [ -n "$WID" ] && break; sleep 1
done
if [ -n "$WID" ]; then
  xdotool windowmove "$WID" 0 0 windowsize "$WID" 1000 850
  echo "[record] 가제보 창 배치 ($WID)"
else
  echo "[record] 가제보 창을 못 찾음 — 전체 화면 그대로 녹화"
fi
# 보기 카메라: 코스 전체(동 -85~25, 북 -57~37)가 1000x850 창에 들어오는 높이 56 m 수직 내려다보기 (교수님 view.sh 사용)
#   다른 자리: VIEW="all" / VIEW="bird" 처럼 view.sh 의 자리 이름, 또는 VIEW="-- 동 북 높이 동 북 높이"
sleep 2; bash "$USV_REPO/official/60-텀프로젝트/TP_haeyang/view.sh" ${VIEW:--- -30 -10 56 -30 -10 0} >/dev/null 2>&1 || echo "[record] view.sh 실패 (카메라 기본값)"
python3 ~/tools/gcs_panel.py --geometry 600x820+1000+0 > /tmp/gcs_panel.log 2>&1 &
(ros2 topic echo /vrx/contacts ros_gz_interfaces/msg/Contacts > ~/output/rec_${TAG}_contacts.txt 2>/dev/null || true) &
ros2 topic echo --csv --full-length /usv/status > ~/output/rec_${TAG}_status.csv 2>/dev/null &
sleep 4

ffmpeg -hide_banner -loglevel error -y -video_size 1600x850 -framerate 15 -f x11grab -i :1 \
  -c:v libx264 -preset veryfast -crf 23 -pix_fmt yuv420p "$OUT" > /tmp/ffmpeg.log 2>&1 &
FF=$!
echo "[record] 녹화 시작 → $OUT"
T0=$(date +%s)
until timeout 5 ros2 topic echo --once /usv/status 2>/dev/null | grep -q '"DONE"'; do
  sleep 3
  if [ $(( $(date +%s) - T0 )) -gt "$LIMIT" ]; then echo "[record] 시간 초과 (${LIMIT}s)"; break; fi
done
sleep 8
kill -INT $FF; wait $FF 2>/dev/null
pkill -f gcs_panel.py; pkill -f "topic echo"
bash ~/scripts/stop_sim.sh >/dev/null 2>&1
echo "[record] 완료: $OUT"
grep -a "mission_haeyang_node\]" "$LOG" | sed 's/\x1b\[[0-9;]*m//g; s/.*\]: //' | grep -v "process started" | tail -30
