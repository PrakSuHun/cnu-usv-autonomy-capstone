#!/bin/bash
# 컨테이너 안에서 실행: 미션 전체를 GUI 로 실행하면서 화면을 mp4 로 녹화한다.
#   bash /home/cnu/scripts/record_mission.sh [월드] [출력 mp4]
# 1) 시뮬레이터(GUI) + 자율운항 노드 실행  2) 상태 오버레이 창  3) ffmpeg 화면 녹화
# 4) 20 초 뒤 GUI 카메라가 WAM-V 를 추적  5) DOCKED 후 15 초 더 찍고 종료
WORLD="${1:-usv_course}"
OUT="${2:-$HOME/output/demo_$(date +%Y%m%d_%H%M%S).mp4}"
source /opt/ros/humble/setup.bash
source ~/vrx_ws/install/setup.bash
source ~/ros2_ws/install/setup.bash
export DISPLAY=:1
STAMP=$(date +%Y%m%d_%H%M%S)

ros2 launch usv_mission usv_bringup.launch.py headless:=false world:="$WORLD" virtual_sensors:=true \
    extra_gz_args:="--render-engine-gui ogre --render-engine-server ogre" > ~/output/record_${STAMP}.log 2>&1 &
until ros2 topic list 2>/dev/null | grep -q /usv/status; do sleep 1; done
echo "[record] 노드 준비 완료"

python3 ~/tools/status_overlay.py > /tmp/overlay.log 2>&1 &
ros2 topic echo /vrx/contacts > ~/output/record_${STAMP}_contacts.txt 2>/dev/null &
ros2 topic echo --csv --full-length /usv/status > ~/output/record_${STAMP}_status.csv 2>/dev/null &
sleep 3

ffmpeg -hide_banner -loglevel error -y -video_size 1600x900 -framerate 20 -f x11grab -i :1 \
  -c:v libx264 -preset veryfast -crf 22 -pix_fmt yuv420p "$OUT" > /tmp/ffmpeg.log 2>&1 &
FF=$!
echo "[record] 녹화 시작 → $OUT"

sleep 22
if [ "${FOLLOW:-0}" = "1" ]; then
  gz service -s /gui/follow --reqtype gz.msgs.StringMsg --reptype gz.msgs.Boolean --timeout 3000 --req 'data: "wamv"' >/dev/null
  gz service -s /gui/follow/offset --reqtype gz.msgs.Vector3d --reptype gz.msgs.Boolean --timeout 3000 --req 'x: -16, y: -9, z: 8' >/dev/null
  echo "[record] 카메라 추적 시작"
else
  echo "[record] 고정 조감 카메라 (FOLLOW=1 이면 WAM-V 추적)"
fi

until timeout 5 ros2 topic echo --once /usv/status 2>/dev/null | grep -q DOCKED; do sleep 2; done
echo "[record] DOCKED 감지"
sleep 15
kill -INT $FF; wait $FF 2>/dev/null
pkill -f status_overlay.py; pkill -f "topic echo"
bash ~/scripts/stop_sim.sh >/dev/null 2>&1
echo "[record] 완료: $OUT  (접촉 로그: ~/output/record_${STAMP}_contacts.txt)"
