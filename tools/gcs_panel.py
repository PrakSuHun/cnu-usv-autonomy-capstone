#!/usr/bin/env python3
"""GCS 패널 (파이썬판) — 지도 위 실시간 항적·선수방향·현재 모드 + 실시간 플롯 4 개.

  DISPLAY=:1 python3 tools/gcs_panel.py [--geometry 600x900+1000+0]

/usv/status(JSON) 와 추진기 토픽을 받아 1 Hz 로 다시 그린다. 2 칸 녹화에서 오른쪽 칸이 된다
(왼쪽 칸은 가제보 창). MATLAB GCS(TP_gcs.m) 와 같은 구성 — 왼쪽 위 지도, 오른쪽 그래프.
  플롯 ① 선수각 ψ_cmd vs ψ   ② 전진속도 u_cmd vs u   ③ 횡속도 v_cmd vs v   ④ 추력 FL·FR·FB
위성지도: tools/basemap_haeyang.png 와 basemap_haeyang.json(extent) 이 있으면 지도 밑에 깐다.
"""
import json
import math
import os
import sys
import threading
import time

import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt  # noqa: E402
import rclpy  # noqa: E402
from geometry_msgs.msg import Twist  # noqa: E402
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg  # noqa: E402
from rclpy.node import Node  # noqa: E402
from std_msgs.msg import Float64, String  # noqa: E402
import tkinter as tk  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plot_haeyang import draw_course  # noqa: E402

STATE_KO = {'WAIT': '대기', 'GATES': '① 항로추종 (게이트 6)', 'WP1': '② 위치유지 WP1', 'DOCK_LOOK': '③ 도킹 — 표식 식별',
            'DOCK_ALIGN': '③ 도킹 — 정렬(동향)', 'DOCK_SWAY': '③ 도킹 — 옆걸음 진입', 'DOCKED': '③ 도킹 완료', 'DOCK_EXIT': '③ 도킹 — 옆걸음 이탈',
            'SEARCH': '④ 탐색 (부표 선회)', 'WP2': '⑤ 위치유지 WP2', 'OBS': '⑥ 장애물 회피', 'GOAL': '⑦ 종료 게이트', 'DONE': '임무 완료',
            'ESCAPE': '끼임 탈출'}
WINDOW = 120.0


class GcsNode(Node):
    def __init__(self):
        super().__init__('gcs_panel')
        self.lock = threading.Lock()
        self.hist = []                       # (t, x, y, yaw, psi_cmd, u, u_cmd, v, v_cmd, FL, FR, FB)
        self.status = None
        self.cmd = (0.0, 0.0, 0.0)
        self.thr = [0.0, 0.0, 0.0]
        self.create_subscription(String, '/usv/status', self.on_status, 10)
        self.create_subscription(Twist, '/usv/cmd', self.on_cmd, 10)
        for i, n in enumerate(('left', 'right', 'bow')):
            self.create_subscription(Float64, f'/wamv/thrusters/{n}/thrust', lambda m, i=i: self.thr.__setitem__(i, m.data), 10)

    def on_cmd(self, m):
        self.cmd = (m.linear.x, m.linear.y, m.angular.z)

    def on_status(self, m):
        try:
            s = json.loads(m.data)
        except json.JSONDecodeError:
            return
        with self.lock:
            self.status = s
            self.hist.append((s['elapsed'], s['x'], s['y'], s['yaw_deg'], s.get('psi_cmd_deg', s['yaw_deg']),
                              s['u'], s['v_cmd'], s['v'], s['vy_cmd'], *self.thr))
            if len(self.hist) > 2000:
                self.hist = self.hist[-2000:]


class Panel:
    def __init__(self, node, geometry):
        self.node = node
        self.root = tk.Tk(); self.root.title('GCS — haeyangnuri'); self.root.geometry(geometry)
        plt.rcParams['font.family'] = ['NanumGothic', 'NanumSquareRound', 'DejaVu Sans']; plt.rcParams['axes.unicode_minus'] = False
        self.fig = plt.figure(figsize=(6, 9), dpi=100, facecolor='#f4f4f4')
        gs = self.fig.add_gridspec(6, 1, height_ratios=[4.2, 0.35, 1, 1, 1, 1], hspace=0.55, left=0.13, right=0.97, top=0.97, bottom=0.05)
        self.ax_map = self.fig.add_subplot(gs[0]); self.ax_mode = self.fig.add_subplot(gs[1]); self.ax_mode.axis('off')
        self.axs = [self.fig.add_subplot(gs[i]) for i in range(2, 6)]
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.root); self.canvas.get_tk_widget().pack(fill='both', expand=True)
        draw_course(self.ax_map)          # 위성 바탕(basemap_haeyang.png) 포함
        self.ax_map.set_xlim(-75, 20); self.ax_map.set_ylim(-50, 35); self.ax_map.set_title('항적 (ENU, m)', fontsize=9)
        self.ax_map.tick_params(labelsize=7); self.ax_map.set_xlabel(''); self.ax_map.set_ylabel('')
        self.track, = self.ax_map.plot([], [], color='#ff4081', lw=1.6)
        self.boat = self.ax_map.fill([], [], color='#ffeb3b', ec='black', zorder=5)[0]
        self.hdg, = self.ax_map.plot([], [], color='#ffeb3b', lw=1.5, zorder=5)
        self.mode_txt = self.ax_mode.text(0.0, 0.5, '', fontsize=11, weight='bold', va='center', transform=self.ax_mode.transAxes)
        self.info_txt = self.ax_map.text(0.02, 0.02, '', fontsize=7, transform=self.ax_map.transAxes, family='monospace',
                                         bbox=dict(boxstyle='round', fc='white', alpha=0.8))
        titles = ['선수각 ψ [deg]: 명령(점선) vs 실제', '전진속도 u [m/s]', '횡속도 v [m/s]', '추력 [N]: 좌·우·선수']
        self.lines = []
        for ax, t in zip(self.axs, titles):
            ax.set_title(t, fontsize=8, pad=2); ax.tick_params(labelsize=6); ax.grid(alpha=0.3)
            if t.startswith('추력'):
                self.lines.append([ax.plot([], [], lw=1, label=n)[0] for n in ('FL', 'FR', 'FB')])
                ax.legend(fontsize=6, loc='upper left', ncol=3)
            else:
                self.lines.append([ax.plot([], [], 'k--', lw=1)[0], ax.plot([], [], color='#1976d2', lw=1.2)[0]])
        self.canvas.draw()
        self.root.after(1000, self.refresh)

    def refresh(self):
        with self.node.lock:
            h = list(self.node.hist); s = self.node.status
        if s:
            t = [r[0] for r in h]; self.track.set_data([r[1] for r in h], [r[2] for r in h])
            x, y, yaw = s['x'], s['y'], math.radians(s['yaw_deg'])
            L, W = 4.9 * 1.5, 2.46 * 1.5                      # 지도 위 선체 1.5 배 확대
            pts = [(L / 2, 0), (-L / 2, W / 2), (-L / 2, -W / 2)]
            self.boat.set_xy([(x + px * math.cos(yaw) - py * math.sin(yaw), y + px * math.sin(yaw) + py * math.cos(yaw)) for px, py in pts])
            self.hdg.set_data([x, x + 8 * math.cos(yaw)], [y, y + 8 * math.sin(yaw)])
            self.mode_txt.set_text(f"모드: {STATE_KO.get(s['state'], s['state'])}      t = {s['elapsed']:.0f} s")
            self.info_txt.set_text(f"x {x:7.1f}  y {y:7.1f}  ψ {s['yaw_deg']:6.1f}°\nu {s['u']:5.2f}  v {s['v']:5.2f}  게이트 {len(s.get('gates', []))}/6"
                                   + (f"  베이 {s['bay']}" if s.get('bay') else ''))
            t0 = max(0.0, t[-1] - WINDOW) if t else 0.0
            sel = [r for r in h if r[0] >= t0]; ts = [r[0] for r in sel]
            series = [((4, 3), (6, 5), (8, 7)), ]
            for k, (ci, ai) in enumerate(((4, 3), (6, 5), (8, 7))):
                self.lines[k][0].set_data(ts, [r[ci] for r in sel]); self.lines[k][1].set_data(ts, [r[ai] for r in sel])
            for j in range(3):
                self.lines[3][j].set_data(ts, [r[9 + j] for r in sel])
            for ax in self.axs:
                ax.set_xlim(t0, max(t0 + WINDOW, (ts[-1] if ts else WINDOW))); ax.relim(); ax.autoscale_view(scalex=False)
            self.axs[0].set_ylim(-180, 180)
            self.canvas.draw_idle()
        self.root.after(1000, self.refresh)


def main():
    geometry = '600x900+1000+0'
    if '--geometry' in sys.argv:
        geometry = sys.argv[sys.argv.index('--geometry') + 1]
    rclpy.init()
    node = GcsNode()
    threading.Thread(target=rclpy.spin, args=(node,), daemon=True).start()
    panel = Panel(node, geometry)
    try:
        panel.root.mainloop()
    finally:
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
