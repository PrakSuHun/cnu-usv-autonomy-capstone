#!/bin/bash
# 호스트(Mac/Linux)에서 실행하는 원커맨드 실행 스크립트.
#   ./scripts/run.sh up        컨테이너 시작 (noVNC: http://localhost:6080/vnc.html, 비번 usv2026)
#   ./scripts/run.sh build     컨테이너 안에서 ros2_ws colcon 빌드
#   ./scripts/run.sh sim       시뮬레이터 + 자율운항 노드 실행 (GUI)
#   ./scripts/run.sh headless  GUI 없이 실행
#   ./scripts/run.sh stop      시뮬레이터/노드만 종료
#   ./scripts/run.sh demo [월드]  미션 전체를 GUI 로 실행하며 mp4 녹화 → output/demo_*.mp4
#   ./scripts/run.sh record [초]  컨테이너 화면 녹화 → output/demo_*.mp4
#   ./scripts/run.sh shell     컨테이너 bash
#   ./scripts/run.sh down      컨테이너 종료
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
C="docker compose -f ${ROOT}/docker/docker-compose.yml"
ENV="source /opt/ros/humble/setup.bash && source ~/vrx_ws/install/setup.bash && [ -f ~/ros2_ws/install/setup.bash ] && source ~/ros2_ws/install/setup.bash;"
IN="docker exec -it usv bash -c"

case "${1:-}" in
  up)       $C up -d; echo "noVNC → http://localhost:6080/vnc.html";;
  build)    $IN "$ENV cd ~/ros2_ws && colcon build --symlink-install && echo BUILD_OK";;
  sim)      $IN "$ENV ros2 launch usv_mission usv_bringup.launch.py";;
  headless) $IN "$ENV ros2 launch usv_mission usv_bringup.launch.py headless:=true";;
  stop)     docker exec usv bash ~/scripts/stop_sim.sh;;
  demo)     docker exec usv bash ~/scripts/record_mission.sh "${2:-usv_course}" "/home/cnu/output/demo_$(date +%Y%m%d_%H%M%S).mp4";;
  record)   docker exec usv bash ~/scripts/record_demo.sh "${2:-300}";;
  shell)    docker exec -it usv bash -l;;
  down)     $C down;;
  *)        sed -n '2,11p' "$0";;
esac
