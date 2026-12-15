"""TCP 중계: Mac 의 MATLAB/Simulink ↔ 컨테이너 ROS 2 (DDS 가 안 통하는 개발 환경용 검증 하네스, autonomy:=false 모드).

  /usv/odom (GPS+IMU 측위) · ground_truth_odometry · /usv/percep/*  ──▶ TCP 7777 한 줄 JSON (odom 이 올 때마다, 약 20 Hz)
  TCP 한 줄 JSON {"FL","FR","FB","goal_rel","mode"}  ──▶ /wamv/thrusters/{left,right,bow}/thrust · /usv/percep/goal_rel

이 노드는 판단·제어를 하지 않는다. 받은 추력을 그대로 내고, 명령이 1 s 끊기면 추력 0 을 낸다.

기록용 /usv/status 는 파이썬 미션 노드와 같은 JSON 형식으로 낸다 (analyze_haeyang.py 를 그대로 쓰려고).
  state = Simulink(Stateflow) 가 보낸 mode,  나머지(위치·게이트 통과·부표 선회·경계 이탈)는 시뮬레이터 위치로 이 노드가 따로 센다.
"""
import json
import math
import os
import socket
import threading
import time

import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from ros_gz_interfaces.msg import Contacts
from std_msgs.msg import Float64, String

from .geo import yaw_from_quaternion

MODES = ['WAIT', 'GATES', 'WP1', 'DOCK_LOOK', 'DOCK_ALIGN', 'DOCK_SWAY', 'DOCKED', 'DOCK_EXIT', 'SEARCH', 'WP2', 'OBS', 'GOAL', 'DONE']
GATES = [(0.0, -26.0), (2.6, -20.5), (2.6, -15.0), (0.0, -9.5), (-2.6, -4.0), (-2.6, 1.5)]
SEARCH = [((-31.0, 28.0), -1), ((-57.0, 23.0), -1), ((-42.0, 7.0), 1)]      # (중심, 규정 방향: -1 시계 · +1 반시계)
WP = {'WP1': (0.0, 10.0), 'WP2': (-20.0, -14.0)}
BOUND = (-70.0, -30.0, -46.0, -8.0)


def wrap(a):
    return math.atan2(math.sin(a), math.cos(a))


class TcpBridge(Node):
    def __init__(self):
        super().__init__('tcp_bridge_node')
        self.port = self.declare_parameter('tcp_port', 7777).value
        self.percep = {'front_min': 99.0, 'avoid_rel': 0.0, 'avoid_clear': 99.0, 'bay': 0.0}
        self.truth = None
        self.percep_t = None            # 인지 요약을 마지막으로 받은 시각 (가제보 시각)
        self.gs = 0.0
        self.lock = threading.Lock()
        self.client = None
        self.last_cmd = None            # 마지막 명령 벽시계
        self.cmd = (0.0, 0.0, 0.0)
        self.n_rx = self.n_tx = 0
        # 기록(심판)
        self.t = self.t0 = None
        self.mode = 0
        self.prev = None
        self.seg = {}
        self.gates = []
        self.sweep = [0.0, 0.0, 0.0]
        self.violation = False
        self.last_status = 0.0

        self.contacts = {}              # 선체와 닿은 물체 이름 → 메시지 수 (/vrx/contacts)
        path = os.environ.get('SL_LOG')                      # 주어지면 /usv/status 와 같은 줄을 파일에도 쓴다 (기록이 DDS 발견에 기대지 않게)
        self.logf = open(path, 'w', encoding='utf-8') if path else None
        self.create_subscription(Contacts, '/vrx/contacts', self.on_contacts, 50)
        self.pub_thr = [self.create_publisher(Float64, f'/wamv/thrusters/{s}/thrust', 10) for s in ('left', 'right', 'bow')]
        self.pub_goal = self.create_publisher(Float64, '/usv/percep/goal_rel', 10)
        self.pub_status = self.create_publisher(String, '/usv/status', 10)
        for k in self.percep:
            self.create_subscription(Float64, f'/usv/percep/{k}', lambda m, k=k: self.on_percep(k, m.data), 10)
        self.create_subscription(Odometry, '/wamv/sensors/position/ground_truth_odometry', self.on_truth, qos_profile_sensor_data)
        self.create_subscription(Odometry, '/usv/odom', self.on_odom, 10)
        self.wd = threading.Thread(target=self.watchdog, daemon=True)
        self.wd.start()
        threading.Thread(target=self.serve, daemon=True).start()
        self.get_logger().info(f'tcp_bridge_node 시작 (0.0.0.0:{self.port})')

    # ---------- ROS → TCP ----------
    def on_percep(self, k, v):
        self.percep[k] = v
        if k == 'front_min':
            self.percep_t = self.t

    def percep_ok(self):
        """인지 요약이 1 s 안에 들어왔는가. 아니면 valid=0 을 보내 Simulink 가 추력을 0 으로 두게 한다 (눈 감고 달리지 않게)."""
        return self.percep_t is not None and self.t is not None and self.t - self.percep_t < 1.0

    def on_truth(self, m):
        self.truth = (m.pose.pose.position.x, m.pose.pose.position.y)
        self.gs = math.hypot(m.twist.twist.linear.x, m.twist.twist.linear.y)      # 참값 대지속력 (판정 기록용)

    def on_odom(self, m):
        p, q, w = m.pose.pose.position, m.pose.pose.orientation, m.twist.twist
        self.t = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9
        yaw = yaw_from_quaternion(q.x, q.y, q.z, q.w)
        xt, yt = self.truth or (p.x, p.y)
        s = {'t': round(self.t, 3), 'x': p.x, 'y': p.y, 'yaw': yaw, 'u': w.linear.x, 'v': w.linear.y, 'r': w.angular.z,
             'xt': xt, 'yt': yt, **self.percep, 'valid': int(self.percep_ok())}
        with self.lock:
            c = self.client
        if c is not None:
            try:
                c.sendall((json.dumps(s) + '\n').encode())
                self.n_tx += 1
            except OSError:
                self.drop(c)
        self.referee(p.x, p.y, yaw, w.linear.x, w.linear.y)

    def on_contacts(self, m):
        for c in m.contacts:
            for nm in (c.collision1.name, c.collision2.name):
                model = nm.split('::')[0]
                if model != 'wamv':
                    self.contacts[model] = self.contacts.get(model, 0) + 1

    # ---------- TCP → ROS ----------
    def serve(self):
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(('0.0.0.0', self.port))
        srv.listen(1)
        while True:
            c, addr = srv.accept()
            c.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            c.settimeout(5.0)
            with self.lock:
                old, self.client = self.client, c
            if old is not None:
                old.close()
            self.get_logger().info('MATLAB 접속')
            threading.Thread(target=self.receive, args=(c,), daemon=True).start()

    def receive(self, c):
        buf = b''
        while True:
            try:
                d = c.recv(4096)
            except socket.timeout:
                continue
            except OSError:
                break
            if not d:
                break
            buf += d
            *lines, buf = buf.split(b'\n')
            for ln in lines:
                try:
                    m = json.loads(ln)
                    f = [float(m[k]) for k in ('FL', 'FR', 'FB')]
                    g, mode = float(m['goal_rel']), int(m.get('mode', 0))
                except (ValueError, KeyError, TypeError):
                    continue
                if not all(map(math.isfinite, f + [g])):
                    continue
                self.n_rx += 1
                self.mode = mode if 0 <= mode < len(MODES) else 0
                if self.t0 is None and self.mode > 0:
                    self.t0 = self.t
                self.cmd = tuple(f)
                self.last_cmd = time.monotonic()
                self.thrust(*f)
                self.pub_goal.publish(Float64(data=g))
        self.drop(c)

    def drop(self, c):
        with self.lock:
            if self.client is c:
                self.client = None
                self.get_logger().info(f'MATLAB 접속 끊김 (송신 {self.n_tx} · 수신 {self.n_rx})')
        c.close()

    def thrust(self, *f):
        for pb, v in zip(self.pub_thr, f):
            pb.publish(Float64(data=v))

    def watchdog(self):
        while True:
            time.sleep(0.2)
            if self.last_cmd is not None and time.monotonic() - self.last_cmd > 1.0:
                try:
                    self.thrust(0.0, 0.0, 0.0)
                except Exception:
                    return
                self.cmd = (0.0, 0.0, 0.0)

    # ---------- 기록: 시뮬레이터 위치로 따로 세는 심판 ----------
    def referee(self, x, y, yaw, u, v):
        st = MODES[self.mode]
        el = (self.t - self.t0) if self.t0 is not None else 0.0
        if self.t0 is not None and st not in self.seg:
            self.seg[st] = round(el, 1)
            self.get_logger().info(f'[{el:6.1f}s] Simulink 모드 → {st} (x={x:.1f}, y={y:.1f})')
        if self.prev is not None:
            px, py = self.prev
            for i, (gx, gy) in enumerate(GATES):
                if i + 1 not in self.gates and py < gy <= y and abs(x - gx) < 4.5:
                    self.gates.append(i + 1)
            if st == 'SEARCH':
                for i, ((bx, by), _) in enumerate(SEARCH):
                    if math.hypot(x - bx, y - by) < 9.0:
                        self.sweep[i] += wrap(math.atan2(y - by, x - bx) - math.atan2(py - by, px - bx))
        self.prev = (x, y)
        if st == 'OBS' and x < BOUND[1] and not (BOUND[0] <= x and BOUND[2] <= y <= BOUND[3]) and 'GOAL' not in self.seg:
            self.violation = True
        if self.t - self.last_status < 0.095:
            return
        self.last_status = self.t
        s = {'state': st, 'elapsed': round(el, 1), 'x': round(x, 2), 'y': round(y, 2), 'yaw_deg': round(math.degrees(yaw), 1),
             'u': round(u, 2), 'v': round(v, 2), 'speed': round(math.hypot(u, v), 2), 'speed_true': round(self.gs, 3), 'thrust': [round(f) for f in self.cmd],
             'gates': self.gates, 'bay': int(self.percep['bay']) or None,
             'search_i': sum(1 for a, (_, d) in zip(self.sweep, SEARCH) if math.degrees(a) * d >= 300.0),
             'boundary_violation': self.violation, 'seg_times': self.seg,
             'clear': round(min(self.percep['avoid_clear'], 99.0), 1), 'source': 'simulink',
             'contacts': self.contacts, 'contact_pub': self.count_publishers('/vrx/contacts'),
             'percep_ok': self.percep_ok()}   # contact_pub ≥ 1 = 접촉 토픽이 연결돼 있다
        if st in WP:
            s['station_err'] = round(math.hypot(x - WP[st][0], y - WP[st][1]), 2)
        line = json.dumps(s, ensure_ascii=False)
        self.pub_status.publish(String(data=line))
        if self.logf:
            self.logf.write(line + '\n'); self.logf.flush()


def main():
    rclpy.init()
    node = TcpBridge()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
