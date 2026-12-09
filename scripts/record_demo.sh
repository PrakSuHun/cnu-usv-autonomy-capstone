#!/bin/bash
# 컨테이너 안에서 실행: 가상 데스크톱(:1) 화면을 mp4 로 녹화한다.
#   ./scripts/record_demo.sh [초] [출력파일]
# 기본 300초, ~/output/demo_<시각>.mp4
DUR="${1:-300}"
OUT="${2:-$HOME/output/demo_$(date +%Y%m%d_%H%M%S).mp4}"
GEOM="$(xdpyinfo -display :1 2>/dev/null | awk '/dimensions/{print $2}')"
GEOM="${GEOM:-1600x900}"
echo "[record] ${GEOM} @ :1 → ${OUT} (${DUR}s)"
ffmpeg -hide_banner -loglevel warning -y \
  -video_size "${GEOM}" -framerate 20 -f x11grab -i :1 \
  -t "${DUR}" -c:v libx264 -preset veryfast -crf 23 -pix_fmt yuv420p "${OUT}"
echo "[record] 저장 완료: ${OUT}"
