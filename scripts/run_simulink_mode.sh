#!/bin/bash
# 컨테이너 안에서 실행: 판단·제어 노드 없이 시뮬레이터·측위·인지·TCP 중계만 띄우고, Simulink(TP_auto_tcp) 주행을 기록한다.
#   bash /home/cnu/scripts/run_simulink_mode.sh <태그> [최대 초=1200] [gui]
#   gui 일 때 가제보 창(1100x900)을 녹화하고, tools/cam_director.py 가 구간마다 보기 카메라를 옮긴다 (CAM=top 이면 예전처럼 위에서 고정)
# 뜬 뒤 Mac 의 MATLAB 에서  cd matlab; run_tp_tcp   를 돌리면 배가 움직인다.
# 결과: ~/output/sl_<태그>.log, sl_<태그>_status.csv, sl_<태그>_contacts.txt, (gui 일 때) sl_<태그>_gz.mp4
TAG="${1:-$(date +%H%M%S)}"; LIMIT="${2:-1200}"; GUI="${3:-}"
source /opt/ros/humble/setup.bash
source ~/vrx_ws/install/setup.bash
source ~/ros2_ws/install/setup.bash
export USV_REPO="${USV_REPO:-$HOME/repo}" DISPLAY=:1
# 녹화할 때는 가제보 창을 VNC 화면(:1)이 아니라 녹화 전용 가상 화면(Xvfb :7)에 띄운다 (REC_DISPLAY=:1 이면 VNC 화면 — 눈으로 보면서 돌릴 때).
# 주의(2026-12-16): 가제보 화면은 수 초~수십 초씩 멈춘다 (녹화 7 개 모두, 화면을 바꿔도 같음). 시뮬레이션·제어는 그동안에도 정상이다.
#   소프트웨어 렌더러(llvmpipe)의 그리기 스레드 하나가 한 장을 붙잡고 있는 것까지 확인했고, 원인은 못 고쳤다 (docs/HANDOFF.md 함정).
#   시뮬레이터 안 카메라로 찍는 방법(sl_v4·v5)은 같은 멈춤이 시뮬레이션까지 세워 주행이 깨졌다 — 쓰지 말 것.
if [ "$GUI" = gui ] && [ "${REC_DISPLAY:-:7}" != ":1" ]; then
  export DISPLAY="${REC_DISPLAY:-:7}"
  if ! xdpyinfo >/dev/null 2>&1; then Xvfb $DISPLAY -screen 0 1600x1000x24 +extension GLX -nolisten tcp >/tmp/xvfb_rec.log 2>&1 & XVFB=$!; sleep 2; fi
fi
O=~/output/sl_${TAG}
rm -f ${O}.ready ${O}_freeze.txt
HL=true; [ "$GUI" = gui ] && HL=false
DOCK="${DOCK:-green:circle}"
export SL_LOG=${O}_status.csv
# 컨테이너 안 ROS 2 토픽 발견이 가끔 실패한다 (가상 센서 → 인지 요약이 안 이어짐, 2026-12-15 sl_f2: 인지 값이 한 번도 안 옴).
# 인지 값이 실제로 흐르는 것(percep_ok)을 확인한 뒤에만 준비 완료를 알리고, 60 s(창을 띄울 때는 110 s) 안에 안 되면 다시 띄운다 (최대 4 번).
WAITN=60; [ "$GUI" = gui ] && WAITN=110
for TRY in 1 2 3 4; do
  bash ~/scripts/stop_sim.sh >/dev/null 2>&1
  # 공유메모리 조각은 ROS 데몬까지 멈춘 뒤에 지운다 (살아 있는 참여자의 조각을 지우면 토픽 발견이 통째로 깨진다)
  ros2 daemon stop >/dev/null 2>&1; sleep 1
  rm -rf /dev/shm/fastrtps_* /dev/shm/sem.fastrtps_* 2>/dev/null
  ros2 daemon start >/dev/null 2>&1
  rm -f ${O}_status.csv
  ros2 launch usv_mission haeyang_bringup.launch.py headless:=$HL autonomy:=false dock_color:="${DOCK%%:*}" dock_shape:="${DOCK##*:}" > ${O}.log 2>&1 &
  OKN=0
  for i in $(seq 1 $WAITN); do
    sleep 1
    [ -s ${O}_status.csv ] && tail -n 1 ${O}_status.csv | grep -q '"percep_ok": true' && OKN=1 && break
  done
  [ "$OKN" = 1 ] && break
  echo "[simulink] 시도 $TRY: 인지 값이 오지 않음 — 다시 띄운다"
done
[ "$OKN" = 1 ] || { echo "[simulink] 인지 값이 끝내 오지 않음 — 중단"; bash ~/scripts/stop_sim.sh >/dev/null 2>&1; touch ${O}.failed; exit 1; }
(ros2 topic echo /vrx/contacts ros_gz_interfaces/msg/Contacts > ${O}_contacts.txt 2>/dev/null || true) &
if [ "$GUI" = gui ]; then
  for i in $(seq 1 30); do WID=$(xdotool search --onlyvisible --name "Gazebo" | head -1); [ -n "$WID" ] && break; sleep 1; done
  if [ "${CAM:-director}" = top ]; then
    GW=1000; GH=850
    [ -n "$WID" ] && xdotool windowmove "$WID" 0 0 windowsize "$WID" $GW $GH
    sleep 2; bash "$USV_REPO/official/60-텀프로젝트/TP_haeyang/view.sh" ${VIEW:--- -30 -10 56 -30 -10 0} >/dev/null 2>&1
  else
    GW=1100; GH=900
    [ -n "$WID" ] && xdotool windowmove "$WID" 0 0 windowsize "$WID" $GW $GH
    sleep 2; python3 ~/tools/cam_director.py ${O}_status.csv > ${O}_cam.txt 2>&1 &
    CAMPID=$!; sleep 4
  fi
  ffmpeg -hide_banner -loglevel error -y -video_size ${GW}x${GH} -framerate 15 -f x11grab -i $DISPLAY \
    -c:v libx264 -preset veryfast -crf 20 -pix_fmt yuv420p ${O}_gz.mp4 > /tmp/ffmpeg_sl.log 2>&1 &
  FF=$!; date +%s.%N > ${O}_gz_start.txt
  # 화면 멈춤 감시: 3 초마다 화면을 작게 떠서 직전과 같으면 ${O}_freeze.txt 에 적는다 (배가 서 있을 때도 적히니 상태 기록과 같이 볼 것)
  ( PREV=""; N=0
    while kill -0 $FF 2>/dev/null; do
      H=$(ffmpeg -hide_banner -loglevel error -f x11grab -video_size ${GW}x${GH} -i $DISPLAY -frames:v 1 -vf scale=220:180 -f rawvideo - 2>/dev/null | md5sum | cut -c1-12)
      if [ "$H" = "$PREV" ]; then N=$((N+1)); echo "$(date +%s) same x$N" >> ${O}_freeze.txt; else N=0; fi
      PREV="$H"; sleep 3
    done ) &
fi
sleep 2; touch ${O}.ready
echo "[simulink] 준비 완료 — MATLAB 에서 run_tp_tcp"
T0=$(date +%s)
until tail -n 1 ${O}_status.csv | grep -q '"state": "DONE"'; do
  sleep 2
  if [ $(( $(date +%s) - T0 )) -gt "$LIMIT" ]; then echo "[simulink] 시간 초과 (${LIMIT}s)"; break; fi
done
sleep 6
[ -n "${FF:-}" ] && { kill -INT $FF; wait $FF 2>/dev/null; }
[ -n "${CAMPID:-}" ] && kill $CAMPID 2>/dev/null
[ -n "${XVFB:-}" ] && { sleep 1; kill $XVFB 2>/dev/null; }
pkill -f "topic echo"
bash ~/scripts/stop_sim.sh >/dev/null 2>&1
rm -f ${O}.ready
echo "[simulink] 끝. 기록 ${O}_status.csv"
