#!/usr/bin/env python3
"""공식 월드(haeyangnuri) 미션 궤적 그림: 코스 요소(게이트·부표·도크·차단벽·가상경계) 위에 상태별 색으로 궤적을 그린다.

  python3 tools/plot_haeyang.py output/hy_hy9_status.csv [media/trajectory_haeyang.png]
  python3 tools/plot_haeyang.py --speed output/hy_hy9_status.csv media/speed_haeyang.png   # 속력·선수각 시계열

월드 파일: official/60-텀프로젝트/TP_haeyang/haeyangnuri.sdf (가상 센서 노드와 같은 규칙으로 읽음)
"""
import math
import os
import re
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze_haeyang import BOUND, SEARCH, WP1, WP2, load  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_CANDS = [os.path.join(ROOT, 'official', '60-텀프로젝트', 'TP_haeyang', 'haeyangnuri.sdf'),
          os.path.join(os.environ.get('USV_REPO', os.path.expanduser('~/repo')), 'official', '60-텀프로젝트', 'TP_haeyang', 'haeyangnuri.sdf'),
          os.path.expanduser('~/capstone_ws/worlds/haeyangnuri.sdf')]
WORLD = next((c for c in _CANDS if os.path.exists(c)), _CANDS[0])
STATE_COLOR = {'GATES': '#4fc3f7', 'WP1': '#ffd740', 'DOCK_LOOK': '#ce93d8', 'DOCK_ALIGN': '#ce93d8', 'DOCK_SWAY': '#e377c2',
               'DOCKED': '#e377c2', 'DOCK_EXIT': '#ce93d8', 'SEARCH': '#69f0ae', 'WP2': '#ffd740', 'OBS': '#ff5252',
               'GOAL': '#ffab91', 'ESCAPE': 'white', 'WAIT': 'gray', 'DONE': 'gray'}


def world_objects(path=WORLD):
    """(종류, x, y, 추가) 목록. barrier 는 (cx, cy, yaw), 나머지는 점."""
    out = []
    try:
        xml = open(path, encoding='utf-8').read()
    except OSError:
        return out
    world = xml.split('<world', 1)[1]
    for m in re.finditer(r'<model name="([^"]*)">(.*?)</model>', world, re.S):
        name, body = m.group(1), m.group(2)
        if name.startswith('barrier'):
            lp = re.search(r'<link[^>]*>.*?<pose>([^<]*)</pose>', body, re.S)
            if lp:
                v = [float(t) for t in lp.group(1).split()]
                out.append(('barrier', v[0], v[1], v[5]))
            continue
        p = re.search(r'<pose>([^<]*)</pose>', body)
        if not p:
            continue
        v = [float(t) for t in p.group(1).split()]
        out.append((name, v[0], v[1], None))
    return out


def draw_basemap(ax):
    """tools/basemap_haeyang.png(위성 타일, make_basemap.py) 이 있으면 ENU 범위에 맞춰 지도 밑에 깐다."""
    here = os.path.dirname(os.path.abspath(__file__))
    png, meta = os.path.join(here, 'basemap_haeyang.png'), os.path.join(here, 'basemap_haeyang.json')
    if os.path.exists(png) and os.path.exists(meta):
        import json
        ax.imshow(plt.imread(png), extent=json.load(open(meta))['extent'], zorder=0, alpha=0.9)
        return True
    return False


def draw_course(ax):
    draw_basemap(ax)
    for name, x, y, extra in world_objects():
        if name == 'barrier':
            ax.add_patch(Rectangle((x - 11.0 * math.cos(extra) + 0.45 * math.sin(extra), y - 11.0 * math.sin(extra) - 0.45 * math.cos(extra)),
                                   22.0, 0.9, angle=math.degrees(extra), color='#555555'))
        elif name.startswith(('gate', 'obs_gate', 'goal_gate')):
            ax.add_patch(Circle((x, y), 0.75, color='red' if name.endswith('red') else 'green'))
        elif name.startswith('search'):
            ax.add_patch(Circle((x, y), 0.6, color=name.split('_')[-1]))
            ax.add_patch(Circle((x, y), 5.0, fill=False, ls=':', color=name.split('_')[-1]))
        elif name.startswith('wp') and name.endswith('buoy'):
            ax.add_patch(Circle((x, y), 0.5, color='white', ec='black'))
            ax.add_patch(Circle((x, y), 5.0, fill=False, ls=':', color='white'))
        elif name.startswith('dome'):
            ax.add_patch(Circle((x, y), 0.9, color='#cccccc', ec='black'))
        elif name.startswith('pillar'):
            ax.add_patch(Circle((x, y), 0.6, color='orange'))
    # 도크: 뒷벽 y=29.8, 입구 y=22.5, 베이 폭 8 (칸막이 x=±13.2, ±4.3)
    ax.plot([-13.2, 13.2], [29.8, 29.8], color='saddlebrown', lw=3)
    for wx in (-13.2, -4.3, 4.3, 13.2):
        ax.plot([wx, wx], [22.5, 29.8], color='saddlebrown', lw=3)
    for bx, c in zip((-8.6, 0.0, 8.6), ('blue', 'green', 'red')):
        ax.plot(bx, 29.3, marker='s' if c == 'blue' else 'o' if c == 'green' else '^', color=c, ms=8)
    # 가상경계 (장애물 구간)
    ax.add_patch(Rectangle((BOUND[0], BOUND[2]), BOUND[1] - BOUND[0], BOUND[3] - BOUND[2], fill=False, ls='--', color='yellow', lw=1))
    ax.set_aspect('equal'); ax.grid(alpha=0.3)
    ax.set_xlabel('동 x [m]'); ax.set_ylabel('북 y [m]')


def plot_traj(rows, out):
    fig, ax = plt.subplots(figsize=(12, 10))
    draw_course(ax)
    for a, b in zip(rows, rows[1:]):
        ax.plot([a['x'], b['x']], [a['y'], b['y']], color=STATE_COLOR.get(a['state'], 'gray'), lw=2.0)
    seen = set()
    for r in rows:
        if r['state'] not in seen and r['state'] in STATE_COLOR:
            seen.add(r['state'])
            ax.plot([], [], color=STATE_COLOR[r['state']], label=r['state'])
    ax.plot(rows[0]['x'], rows[0]['y'], '^', color='white', mec='black', ms=10, label='출발')
    ax.plot(rows[-1]['x'], rows[-1]['y'], 'x', color='white', ms=10, mew=2, label=f"끝 ({rows[-1]['state']}, {rows[-1]['elapsed']:.0f} s)")
    ax.legend(loc='lower left', fontsize=8, ncol=2)
    ax.set_title('haeyangnuri 7 구간 미션 궤적 (/usv/odom, 상태별 색)')
    ax.set_xlim(-75, 20); ax.set_ylim(-50, 35)
    fig.tight_layout(); fig.savefig(out, dpi=130)
    print(out)


def plot_speed(rows, out):
    t = [r['elapsed'] for r in rows]
    fig, axs = plt.subplots(3, 1, figsize=(12, 7), sharex=True)
    axs[0].plot(t, [r['speed'] for r in rows], label='대지속력'); axs[0].plot(t, [r['v_cmd'] for r in rows], '--', label='전진 명령')
    axs[0].set_ylabel('m/s'); axs[0].legend(fontsize=8)
    axs[1].plot(t, [r['yaw_deg'] for r in rows]); axs[1].set_ylabel('선수각 [°]')
    axs[2].plot(t, [r.get('clear', 99) for r in rows]); axs[2].set_ylabel('전방 여유 [m]'); axs[2].set_ylim(0, 30)
    axs[2].set_xlabel('t [s]')
    seg = rows[-1].get('seg_times', {})
    for k, ts in seg.items():
        for ax in axs:
            ax.axvline(ts, color='gray', lw=0.5)
        axs[0].text(ts, axs[0].get_ylim()[1] * 0.95, k, rotation=90, fontsize=7, va='top')
    fig.tight_layout(); fig.savefig(out, dpi=130)
    print(out)


if __name__ == '__main__':
    plt.rcParams['font.family'] = ['AppleGothic', 'NanumGothic', 'DejaVu Sans']
    plt.rcParams['axes.unicode_minus'] = False
    a = sys.argv[1:]
    if a and a[0] == '--speed':
        rows = load(a[1]); plot_speed(rows, a[2] if len(a) > 2 else 'speed_haeyang.png')
    else:
        rows = load(a[0]); plot_traj(rows, a[1] if len(a) > 1 else 'trajectory_haeyang.png')
