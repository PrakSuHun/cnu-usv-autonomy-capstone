#!/usr/bin/env python3
"""Simulink 폐루프 주행 영상: 왼쪽 가제보(컨테이너 x11grab) · 오른쪽 MATLAB GCS(TP_gcs 창 캡처)를 벽시계로 맞춰 나란히 붙인다.

  python3 tools/make_simulink_video.py <태그> [배속=1] [출력 mp4]
입력: output/sl_<태그>_gz.mp4, output/sl_<태그>_gz_start.txt (녹화 시작 벽시계), output/sl_<태그>_gcs/gcs_<벽시계 ms>_<모델 시각>.jpg
Mac 과 컨테이너(OrbStack)는 같은 시계를 쓴다.
"""
import glob
import os
import subprocess
import sys

tag = sys.argv[1]
speed = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'output')
out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(root, f'sl_{tag}_2pane.mp4')
gz = os.path.join(root, f'sl_{tag}_gz.mp4')
t_gz = float(open(os.path.join(root, f'sl_{tag}_gz_start.txt')).read())
fr = sorted(glob.glob(os.path.join(root, f'sl_{tag}_gcs', 'gcs_*.jpg')))
ts = [int(os.path.basename(f).split('_')[1]) / 1000.0 for f in fr]
lst = os.path.join(root, f'sl_{tag}_gcs.txt')
with open(lst, 'w') as f:
    for a, b, p in zip(ts, ts[1:] + [ts[-1] + 2.0], fr):
        f.write(f"file '{p}'\nduration {b - a:.3f}\n")
    f.write(f"file '{fr[-1]}'\n")
a = max(ts[0] - 3.0, t_gz)              # 첫 GCS 프레임 3 s 전부터
dur = ts[-1] + 4.0 - a
pts = f'setpts=PTS/{speed},' if speed != 1 else ''
flt = (f'[0:v]trim=start={a - t_gz:.3f}:duration={dur:.3f},setpts=PTS-STARTPTS,{pts}fps=15,scale=-2:850[l];'
       f'[1:v]fps=15,tpad=start_duration={ts[0] - a:.3f}:start_mode=clone,trim=duration={dur:.3f},setpts=PTS-STARTPTS,{pts}fps=15,scale=-2:850[r];'
       '[l][r]hstack=inputs=2,scale=1920:-2[v]')
subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', gz, '-f', 'concat', '-safe', '0', '-i', lst,
                '-filter_complex', flt, '-map', '[v]', '-c:v', 'libx264', '-preset', 'medium', '-crf', '24', '-pix_fmt', 'yuv420p',
                '-movflags', '+faststart', out], check=True)
print(out, f'{dur / speed:.0f} s')
