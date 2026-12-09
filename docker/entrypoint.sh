#!/bin/bash
# 컨테이너 시작 시 가상 데스크톱(VNC :1) + noVNC(6080)를 띄운다.
# 브라우저에서 http://localhost:6080/vnc.html 로 접속하면 Gazebo 화면을 볼 수 있다.
# (로컬 전용 개발 환경이므로 VNC 비밀번호는 걸지 않는다)
set -e

rm -f /tmp/.X1-lock /tmp/.X11-unix/X1
Xtigervnc :1 -geometry "${VNC_GEOMETRY:-1600x900}" -depth 24 -rfbport 5901 \
  -SecurityTypes None -AlwaysShared >/tmp/vnc.log 2>&1 &
for _ in $(seq 1 30); do xdpyinfo -display :1 >/dev/null 2>&1 && break; sleep 0.2; done

DISPLAY=:1 dbus-launch --exit-with-session startxfce4 >/tmp/xfce.log 2>&1 &
websockify --web=/usr/share/novnc/ 6080 localhost:5901 >/tmp/novnc.log 2>&1 &

echo "[entrypoint] noVNC: http://localhost:6080/vnc.html"
exec "$@"
