#!/bin/bash
# 컨테이너 안에서 실행: 월드별 Gazebo GUI 3D 뷰 갱신 빈도 측정 (소프트웨어 렌더링 환경 점검용)
#   bash /home/cnu/scripts/gui_fps_test.sh usv_course_lite usv_course
source /opt/ros/humble/setup.bash
source ~/vrx_ws/install/setup.bash
source ~/ros2_ws/install/setup.bash
export DISPLAY=:1
for W in "$@"; do
  ros2 launch usv_mission usv_bringup.launch.py headless:=false world:="$W" virtual_sensors:=true \
      extra_gz_args:="--render-engine-gui ogre --render-engine-server ogre" > "/tmp/guitest_$W.log" 2>&1 &
  until ros2 topic list 2>/dev/null | grep -q /usv/status; do sleep 2; done
  sleep 25
  gz service -s /gui/follow --reqtype gz.msgs.StringMsg --reptype gz.msgs.Boolean --timeout 3000 --req 'data: "wamv"' >/dev/null
  sleep 3
  H=""
  for i in $(seq 1 15); do
    ffmpeg -hide_banner -loglevel error -y -f x11grab -video_size 780x600 -i :1+10,200 -frames:v 1 /tmp/g.png
    H="$H $(md5sum /tmp/g.png | cut -c1-6)"
    sleep 2
  done
  echo "== $W: distinct 3D frames in 30 s: $(echo $H | tr ' ' '\n' | sort -u | wc -l) / 15"
  bash ~/scripts/stop_sim.sh >/dev/null 2>&1
  sleep 3
done
