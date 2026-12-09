#!/usr/bin/env python3
"""시연 영상용 상태 오버레이 창.

/usv/status(JSON) 를 구독해 Gazebo 창 옆(화면 오른쪽)에 현재 임무 단계·경과 시간·위치 오차 등을 크게 표시한다.
화면 녹화(ffmpeg x11grab)에 Gazebo 3D 화면과 함께 찍힌다.

  DISPLAY=:1 python3 tools/status_overlay.py
"""
import json
import threading
import tkinter as tk

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

STATE_KO = {
    'WAIT': ('대기', '#9e9e9e'),
    'UNDOCK': ('① 이안 (부두 이탈)', '#7b1fa2'),
    'TRANSIT': ('② 장애물 회피 (부표 36개)', '#1976d2'),
    'STATION': ('③ 위치 유지 (반경 5 m · 5 s)', '#f9a825'),
    'TO_DOCK': ('④ 도크 접근 이동', '#0097a7'),
    'ALIGN': ('④ 도크 정렬 · 표식 인식', '#e64a19'),
    'APPROACH': ('④ 베이 진입 (시각 서보)', '#c62828'),
    'DOCKED': ('✔ 도킹 완료', '#2e7d32'),
    'ESCAPE': ('끼임 탈출 (후진·선회)', '#616161'),
}


class Overlay(Node):
    def __init__(self, ui):
        super().__init__('status_overlay')
        self.ui = ui
        self.create_subscription(String, '/usv/status', self.cb, 10)
        self.contacts = 0

    def cb(self, msg):
        try:
            self.ui.update_status(json.loads(msg.data))
        except json.JSONDecodeError:
            pass


class UI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title('USV mission')
        self.root.geometry('380x520+1212+40')
        self.root.configure(bg='#111')
        f = ('NanumGothic', 13)
        self.l_title = tk.Label(self.root, text='USV 자율운항 Term Project', font=('NanumGothic', 15, 'bold'),
                                fg='white', bg='#111')
        self.l_title.pack(pady=(14, 4))
        self.l_sub = tk.Label(self.root, text='충남대 캡스톤디자인 2026-2 · 박수훈', font=('NanumGothic', 10),
                              fg='#aaa', bg='#111')
        self.l_sub.pack()
        self.l_state = tk.Label(self.root, text='대기', font=('NanumGothic', 17, 'bold'), fg='white', bg='#9e9e9e',
                                wraplength=340, justify='center', pady=12)
        self.l_state.pack(fill='x', padx=16, pady=16)
        self.l_time = tk.Label(self.root, text='경과  0.0 s', font=('NanumGothic', 22, 'bold'), fg='white', bg='#111')
        self.l_time.pack()
        self.l_pos = tk.Label(self.root, text='', font=f, fg='#ddd', bg='#111', justify='left')
        self.l_pos.pack(pady=(10, 0))
        self.l_extra = tk.Label(self.root, text='', font=f, fg='#ffd54f', bg='#111', justify='left', wraplength=340)
        self.l_extra.pack(pady=(10, 0))
        self.l_sensors = tk.Label(self.root, text='센서: GNSS · IMU (Gazebo)\n인지: 가상 LiDAR · 가상 카메라*',
                                  font=('NanumGothic', 10), fg='#888', bg='#111', justify='left')
        self.l_sensors.pack(side='bottom', pady=10)
        self.done = []

    def update_status(self, s):
        name, color = STATE_KO.get(s['state'], (s['state'], '#444'))
        self.l_state.configure(text=name, bg=color)
        self.l_time.configure(text=f"경과  {s['elapsed']:.1f} s")
        self.l_pos.configure(text=f"위치  x {s['x']:.1f}   y {s['y']:.1f}\n헤딩  {s['yaw_deg']:.0f}°   "
                                  f"속도명령 {s['v_cmd']:.1f} m/s")
        extra = []
        if s['state'] == 'STATION' and 'station_err' in s:
            extra.append(f"목표점 오차  {s['station_err']:.2f} m  (허용 5 m)")
        if s['state'] in ('TRANSIT', 'TO_DOCK'):
            extra.append(f"전방 여유거리  {s.get('clear', 0):.1f} m")
        if s.get('votes'):
            extra.append('표식 투표  ' + ', '.join(f"베이{k}: {v}" for k, v in s['votes'].items()))
        if s.get('bay'):
            extra.append(f"선택 베이  {s['bay']}  (목표: 녹색 삼각형)")
        self.l_extra.configure(text='\n'.join(extra))


def main():
    rclpy.init()
    ui = UI()
    node = Overlay(ui)
    threading.Thread(target=rclpy.spin, args=(node,), daemon=True).start()
    try:
        ui.root.mainloop()
    finally:
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
