#!/bin/bash
# 컨테이너 시작 시 가상 데스크톱(VNC :1) + noVNC(6080)를 띄운다.
# 브라우저에서 http://localhost:6080/vnc.html 로 접속하면 Gazebo 화면을 볼 수 있다.
set -e

mkdir -p ~/.vnc
if [ ! -f ~/.vnc/passwd ]; then
  echo "${VNC_PASSWORD:-usv2026}" | vncpasswd -f > ~/.vnc/passwd
  chmod 600 ~/.vnc/passwd
fi

vncserver -kill :1 >/dev/null 2>&1 || true
rm -f /tmp/.X1-lock /tmp/.X11-unix/X1
vncserver :1 -geometry "${VNC_GEOMETRY:-1600x900}" -depth 24 -localhost no \
  -xstartup /usr/bin/startxfce4 >/tmp/vnc.log 2>&1

websockify --web=/usr/share/novnc/ 6080 localhost:5901 >/tmp/novnc.log 2>&1 &

echo "[entrypoint] noVNC: http://localhost:6080/vnc.html  (password: ${VNC_PASSWORD:-usv2026})"
exec "$@"
