#!/bin/bash
# 호스트(Mac/Linux)에서 실행하는 원커맨드 실행 스크립트 (Docker 환경).
#   ./scripts/run.sh up            컨테이너 시작 (noVNC: http://localhost:6080/vnc.html)
#   ./scripts/run.sh build         컨테이너 안에서 ros2_ws colcon 빌드
#   ./scripts/run.sh sim           공식 월드 7 구간 미션 실행 (GUI, = bash run_all.sh)
#   ./scripts/run.sh headless      GUI 없이 실행 (= bash run_all.sh headless)
#   ./scripts/run.sh validate [태그] 헤드리스로 DONE 까지 돌리고 기록 → output/hy_<태그>_*.csv/log
#   ./scripts/run.sh demo [태그]    GUI + GCS 패널 2 칸 화면을 mp4 로 녹화 → output/rec_<태그>.mp4
#   ./scripts/run.sh stop          시뮬레이터/노드만 종료
#   ./scripts/run.sh shell         컨테이너 bash
#   ./scripts/run.sh down          컨테이너 종료
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
C="docker compose -f ${ROOT}/docker/docker-compose.yml"
ENV="source /opt/ros/humble/setup.bash && source ~/vrx_ws/install/setup.bash && [ -f ~/ros2_ws/install/setup.bash ] && source ~/ros2_ws/install/setup.bash;"
IN="docker exec -it usv bash -c"

case "${1:-}" in
  up)       $C up -d; echo "noVNC → http://localhost:6080/vnc.html";;
  build)    $IN "$ENV cd ~/ros2_ws && colcon build --symlink-install && echo BUILD_OK";;
  sim)      $IN "cd ~/repo && bash run_all.sh";;
  headless) $IN "cd ~/repo && bash run_all.sh headless";;
  validate) docker exec usv bash ~/scripts/validate_haeyang.sh 900 "${2:-$(date +%H%M%S)}";;
  demo)     docker exec usv bash ~/scripts/record_haeyang.sh "${2:-$(date +%H%M%S)}";;
  stop)     docker exec usv bash ~/scripts/stop_sim.sh;;
  shell)    docker exec -it usv bash -l;;
  down)     $C down;;
  *)        sed -n '2,11p' "$0";;
esac
