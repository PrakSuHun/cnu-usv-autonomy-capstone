#!/bin/bash
# 컨테이너 안에서 실행: 시뮬레이터와 자율운항 노드를 모두 종료한다.
# (스크립트 파일로 실행하므로 pkill 패턴이 자기 자신에 매칭되지 않는다)
pkill -f "ros2 launch" 2>/dev/null
pkill -f "gz sim" 2>/dev/null
pkill -f "parameter_bridge" 2>/dev/null
pkill -f "_node" 2>/dev/null
pkill -f "status_overlay" 2>/dev/null
pkill -f "topic echo" 2>/dev/null
pkill -INT -f "x11grab" 2>/dev/null
sleep 2
pkill -9 -f "gz sim" 2>/dev/null
pkill -9 -f "ruby" 2>/dev/null
pkill -9 -f "gcs_panel.py" 2>/dev/null
pkill -9 -f "status_overlay.py" 2>/dev/null
# 죽은 노드가 남긴 Fast-DDS 공유메모리 조각은 다음 실행의 토픽 발견(discovery)을 막는다 (2026-12-13 실측: GPS 구독자 0) — ROS 프로세스가 없을 때 지운다
if ! pgrep -f "ros2 (launch|run|topic)|_node$" >/dev/null 2>&1; then
  rm -rf /dev/shm/fastrtps_* /dev/shm/sem.fastrtps_* 2>/dev/null
  ros2 daemon stop >/dev/null 2>&1; ros2 daemon start >/dev/null 2>&1
fi
echo "[stop_sim] done"
