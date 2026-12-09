#!/bin/bash
# 컨테이너 안에서 실행: 센서 구성/렌더 엔진별로 실제 센서 출력 주기와 RTF 를 측정한다.
#   bash /home/cnu/scripts/bench_sensors.sh "ENGINE=ogre USV_CAM_W=320 USV_CAM_H=180 USV_LIDAR_SAMPLES=360"
# 각 설정: 시뮬레이터만 띄우고 40초 대기 → 20초 동안 image/points 메시지 수 → RTF
source /opt/ros/humble/setup.bash
source ~/vrx_ws/install/setup.bash
source ~/ros2_ws/install/setup.bash
WORLD="${WORLD:-usv_course}"
P=/world/$WORLD/model/wamv/link/wamv/base_link/sensor
for cfg in "$@"; do
  eng=$(echo "$cfg" | tr ' ' '\n' | grep '^ENGINE=' | cut -d= -f2); eng=${eng:-ogre2}
  env $cfg ros2 launch usv_mission usv_bringup.launch.py headless:=true autonomy:="${AUTONOMY:-false}" \
      world:="$WORLD" extra_gz_args:="--render-engine-server $eng" > /tmp/bench_sensors.log 2>&1 &
  sleep "${BENCH_SEC:-40}"
  img=$(timeout 20 gz topic -e -t $P/front_left_camera_sensor/image 2>/dev/null | grep -c '^header')
  pts=$(timeout 20 gz topic -e -t $P/lidar_wamv_sensor/scan/points 2>/dev/null | grep -c '^header')
  # RTF = 20초 동안 진행한 시뮬레이션 시간 / 20
  rtf=$(timeout 20 ros2 topic echo /clock --field clock.sec 2>/dev/null | grep -E '^[0-9]' | awk 'NR==1{f=$1} {l=$1} END{if(f!="") printf "%.3f", (l-f)/20; else print "?"}')
  echo "== [$cfg] image ${img}/20s  points ${pts}/20s  RTF ${rtf}"
  bash /home/cnu/scripts/stop_sim.sh >/dev/null 2>&1
  sleep 3
done
