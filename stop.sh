#!/bin/bash
# 시뮬레이터·브리지·자율운항 노드를 모두 끈다 (gz sim 까지 확실히).
pkill -f "ros2 launch" 2>/dev/null
pkill -f "parameter_bridge" 2>/dev/null
pkill -f "_node" 2>/dev/null
pkill -f "status_overlay" 2>/dev/null
pkill -f "topic echo" 2>/dev/null
pkill -f "gz sim" 2>/dev/null
sleep 2
pkill -9 -f "gz sim" 2>/dev/null
pkill -9 -f "ruby" 2>/dev/null
echo "[stop] done"
