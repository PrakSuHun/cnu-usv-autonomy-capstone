#!/bin/bash
# 호스트(Mac/Linux)에서 실행하는 원커맨드 실행 스크립트.
#   ./scripts/run.sh up        컨테이너 시작 (noVNC: http://localhost:6080/vnc.html, 비번 usv2026)
#   ./scripts/run.sh build     컨테이너 안에서 ros2_ws colcon 빌드
#   ./scripts/run.sh sim       시뮬레이터 + 자율운항 노드 실행 (GUI)
#   ./scripts/run.sh headless  GUI 없이 실행
#   ./scripts/run.sh shell     컨테이너 bash
#   ./scripts/run.sh down      컨테이너 종료
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
C="docker compose -f ${ROOT}/docker/docker-compose.yml"
IN="docker exec -it usv bash -lc"

case "${1:-}" in
  up)       $C up -d; echo "noVNC → http://localhost:6080/vnc.html  (password: usv2026)";;
  build)    $IN "cd ~/ros2_ws && colcon build --symlink-install && echo BUILD_OK";;
  sim)      $IN "source ~/ros2_ws/install/setup.bash && ros2 launch usv_mission usv_bringup.launch.py";;
  headless) $IN "source ~/ros2_ws/install/setup.bash && ros2 launch usv_mission usv_bringup.launch.py headless:=true";;
  shell)    docker exec -it usv bash -l;;
  down)     $C down;;
  *)        sed -n '2,9p' "$0";;
esac
