#!/bin/bash
# 채점자용 원커맨드: 월드(haeyangnuri) · 배(3 추진기) · 인지·판단·제어 노드를 한 번에 띄운다.
#   bash run_all.sh                 # GUI
#   bash run_all.sh headless        # GUI 없이
#   DOCK=red:triangle bash run_all.sh   # 지정 표식을 바꿀 때 (색:모양)
#   AUTONOMY=0 bash run_all.sh      # 판단·제어 노드 없이 (측위·인지만) — Simulink 가 /usv/odom·/usv/scan 을 받아 추진기를 낼 때
#
# 전제 — ROS 2 Humble + Gazebo Garden + VRX(humble) 가 ~/vrx_ws 에 있는 Ubuntu 22.04 (WSL2 포함).
# Docker 로 쓰려면 ./scripts/run.sh up 뒤 ./scripts/run.sh shell 안에서 이 스크립트를 친다.
# ROS_DOMAIN_ID / GZ_PARTITION 은 아래 값으로 고정한다 (교수님 요구조건 6-1 절).
set -e
export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-7}"
export GZ_PARTITION="${GZ_PARTITION:-hy1}"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export USV_REPO="$REPO"
MODE="${1:-gui}"
DOCK="${DOCK:-green:circle}"
AUTO=true; [ "${AUTONOMY:-1}" = "0" ] && AUTO=false

source /opt/ros/humble/setup.bash
source ~/vrx_ws/install/setup.bash

# 1) 우리 패키지 빌드 (처음 한 번. 이미 있으면 몇 초)
if [ ! -f "$REPO/ros2_ws/install/setup.bash" ]; then
  (cd "$REPO/ros2_ws" && colcon build --symlink-install)
fi
source "$REPO/ros2_ws/install/setup.bash"

# 2) 배 URDF — 없으면 교수님 스크립트로 만든다 (절대경로가 박히므로 저장소에 넣지 않는다)
[ -f ~/capstone_ws/wamv/wamv_term_lite.urdf ] || bash "$REPO/official/60-텀프로젝트/TP_vrx_lite/make_wamv_term.sh" lite

HEADLESS=false; [ "$MODE" = headless ] && HEADLESS=true
echo "[run_all] ROS_DOMAIN_ID=$ROS_DOMAIN_ID GZ_PARTITION=$GZ_PARTITION  mode=$MODE  dock=$DOCK  autonomy=$AUTO"
echo "[run_all] 끝낼 때: bash stop.sh"
exec ros2 launch usv_mission haeyang_bringup.launch.py headless:=$HEADLESS autonomy:=$AUTO \
     dock_color:="${DOCK%%:*}" dock_shape:="${DOCK##*:}"
