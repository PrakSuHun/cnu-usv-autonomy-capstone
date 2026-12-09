#!/usr/bin/env python3
"""미션 로그(/usv/status CSV)로 2D 탑다운 애니메이션(mp4)을 만든다.

  python3 tools/animate_run.py media/mission_log.csv media/demo_topdown.mp4 [배속=2]

Gazebo 화면 녹화와 달리 렌더링 환경에 영향을 받지 않아 항상 재현된다.
코스 요소(부두·부표·위치 유지 링·도크)는 gen_world.py 배치와 동일하다.
"""
import math
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.animation as animation  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plot_run import COLORS, draw_course, load  # noqa: E402

STATE_KO = {'WAIT': '대기', 'UNDOCK': '① 이안', 'TRANSIT': '② 장애물 회피', 'STATION': '③ 위치 유지',
            'TO_DOCK': '④ 도크 접근', 'ALIGN': '④ 정렬·표식 인식', 'APPROACH': '④ 베이 진입', 'DOCKED': '✔ 도킹 완료',
            'ESCAPE': '끼임 탈출'}


def main(csv_path, out_path, speed=2.0):
    rows = load(csv_path)
    if not rows:
        sys.exit('기록이 비어 있음')
    plt.rcParams['font.family'] = ['NanumGothic', 'AppleGothic', 'DejaVu Sans']
    plt.rcParams['axes.unicode_minus'] = False
    fig, ax = plt.subplots(figsize=(12.8, 7.2), dpi=100)
    draw_course(ax)
    ax.set_xlim(-560, -468)
    ax.set_ylim(166, 238)
    ax.set_aspect('equal')
    ax.set_xlabel('x (동, m)')
    ax.set_ylabel('y (북, m)')
    ax.grid(alpha=0.25)
    ax.legend(loc='lower right', fontsize=8)
    trail, = ax.plot([], [], lw=2, c=COLORS['TRANSIT'], alpha=0.8)
    boat = ax.plot([], [], marker=(3, 0, 0), ms=16, c='k', ls='')[0]
    txt = ax.text(0.01, 0.98, '', transform=ax.transAxes, va='top', fontsize=12,
                  bbox=dict(fc='white', ec='#999', alpha=0.9))
    fig.suptitle('USV 자율운항 Term Project — 미션 로그 재생 (×%.0f)' % speed, fontsize=13)

    xs, ys = [], []

    def frame(i):
        r = rows[i]
        xs.append(r['x']); ys.append(r['y'])
        trail.set_data(xs, ys)
        trail.set_color(COLORS.get(r['state'], 'k'))
        boat.set_data([r['x']], [r['y']])
        boat.set_marker((3, 0, r['yaw_deg'] - 90))
        extra = ''
        if r['state'] == 'STATION' and 'station_err' in r:
            extra = '\n목표점 오차 %.2f m' % r['station_err']
        if r.get('bay') not in (None, 'null'):
            extra += '\n선택 베이 %s' % r['bay']
        txt.set_text('%s\n경과 %.1f s%s' % (STATE_KO.get(r['state'], r['state']), r['elapsed'], extra))
        return trail, boat, txt

    fps = int(round(speed))      # 기록이 1 Hz 이므로 fps = 배속
    anim = animation.FuncAnimation(fig, frame, frames=len(rows), interval=1000 / fps, blit=False)
    anim.save(out_path, writer=animation.FFMpegWriter(fps=fps, bitrate=2500))
    print('wrote', out_path, len(rows), 'frames')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 2.0)
