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
echo "[stop_sim] done"
