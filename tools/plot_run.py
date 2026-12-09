#!/usr/bin/env python3
"""/usv/status 기록(CSV, `ros2 topic echo --csv /usv/status`)으로 궤적·상태 그림을 만든다.

사용법: python3 tools/plot_run.py output/run3_status.csv media/trajectory.png
코스 요소(부두, 부표, 위치 유지 링, 도크)는 tools/gen_world.py 의 배치와 동일하게 그린다.
"""
import math
import re
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import gen_world as gw  # noqa: E402

COLORS = {'WAIT': '#9e9e9e', 'UNDOCK': '#7b1fa2', 'TRANSIT': '#1976d2', 'STATION': '#f9a825',
          'TO_DOCK': '#0097a7', 'ALIGN': '#e64a19', 'APPROACH': '#c62828', 'DOCKED': '#2e7d32',
          'ESCAPE': '#616161'}


_FIELD = re.compile(r'"(state|elapsed|x|y|yaw_deg|station_err|bay)":\s*("?[-\w.]+"?)')


def load(path):
    """상태 JSON 기록을 읽는다. `ros2 topic echo --csv` 가 128자에서 잘라 놓은 줄도 정규식으로 복구."""
    rows = []
    for line in open(path, encoding='utf-8'):
        if '"state"' not in line:
            continue
        row = {}
        for k, v in _FIELD.findall(line):
            v = v.strip('"')
            try:
                row[k] = float(v) if k not in ('state', 'bay') else v
            except ValueError:
                row[k] = v
        if {'state', 'elapsed', 'x', 'y'} <= row.keys():
            if rows and row['elapsed'] < rows[-1]['elapsed'] - 1.0:
                rows = []           # 기록기가 여러 실행에 걸쳐 돌았으면 마지막 실행만 사용
            rows.append(row)
    return rows


def buoy_positions():
    xml = gw.buoys()
    return [(float(a), float(b)) for a, b in re.findall(r'<pose>([-\d.]+) ([-\d.]+) 0', xml)]


def draw_course(ax):
    # 출발 부두 (dock_2022_base: 모델 x∈[-1,7], y∈[-1,19], yaw=pi → 월드 x∈[-555,-547], y∈[171,191])
    ox, oy, yaw = gw.PIER
    ax.add_patch(Rectangle((ox - 7, oy - 19), 8, 20, fc='#bcaaa4', ec='#5d4037', alpha=0.7, label='출발 부두'))
    for x, y in buoy_positions():
        ax.add_patch(Circle((x, y), 0.6, fc='#ff7043', ec='k', lw=0.4))
    ax.add_patch(Circle(gw.STATION, 5.0, fill=False, ec='#f9a825', lw=2, ls='--', label='위치 유지 반경 5 m'))
    ax.plot(*gw.STATION, 'x', c='#f9a825', ms=8)
    # 도크 (모델 좌표 → 월드)
    dx, dy, dyaw = gw.DOCK
    c, s = math.cos(dyaw), math.sin(dyaw)

    def w(xm, ym):
        return dx + xm * c - ym * s, dy + xm * s + ym * c
    for ym in (0, 6, 12, 18):   # 핑거
        xs, ys = zip(w(-1, ym - 1), w(5, ym - 1), w(5, ym + 1), w(-1, ym + 1))
        ax.fill(xs, ys, fc='#90a4ae', ec='#37474f')
    xs, ys = zip(w(5, -1), w(7, -1), w(7, 19), w(5, 19))
    ax.fill(xs, ys, fc='#90a4ae', ec='#37474f', label='도크 (3 베이)')
    for i, (shape, color) in gw.PLACARDS.items():
        px, py = w(5.75, [3, 9, 15][i - 1])
        ax.plot(px, py, 's', c=color, ms=7, mec='k')
        ax.annotate(f'bay{i}', (px, py), textcoords='offset points', xytext=(4, 4), fontsize=7)


def main(csv_path, out_path):
    rows = load(csv_path)
    if not rows:
        sys.exit('기록이 비어 있음')
    plt.rcParams['font.family'] = ['AppleGothic', 'NanumGothic', 'DejaVu Sans']
    plt.rcParams['axes.unicode_minus'] = False
    fig, ax = plt.subplots(figsize=(10, 8))
    draw_course(ax)
    seen = set()
    for a, b in zip(rows, rows[1:]):
        st = b['state']
        ax.plot([a['x'], b['x']], [a['y'], b['y']], c=COLORS.get(st, 'k'), lw=2,
                label=st if st not in seen else None)
        seen.add(st)
    ax.plot(rows[0]['x'], rows[0]['y'], 'o', c='k', ms=6)
    ax.plot(rows[-1]['x'], rows[-1]['y'], '*', c='k', ms=12)
    ax.set_aspect('equal')
    ax.set_xlabel('x (동, m)')
    ax.set_ylabel('y (북, m)')
    ax.set_title(f'WAM-V 궤적 — 총 {rows[-1]["elapsed"]:.0f} s, 최종 상태 {rows[-1]["state"]}')
    ax.grid(alpha=0.3)
    ax.legend(loc='lower right', fontsize=8)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    print('wrote', out_path)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'trajectory.png')
