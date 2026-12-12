"""공식 텀프로젝트(haeyangnuri) 미션 매니저 — KABOAT 종합임무 7 구간 연속 수행.

상태 사슬
  WAIT → GATES(6쌍) → WP1 → DOCK_LOOK(표식 식별) → DOCK_ALIGN(선수각 동향) → DOCK_SWAY(옆걸음 진입)
       → DOCKED → DOCK_EXIT → SEARCH(빨강·초록·노랑 선회) → WP2 → OBS(차단벽 지그재그) → GOAL → DONE
  (어느 항해 상태든 끼임·정체 시 ESCAPE 후 복귀)

입력: /usv/odom, /usv/scan, /usv/placards   출력: /usv/cmd (Twist: x=전진, y=횡속도, z각=선회율), /usv/status
※ 이 노드는 "판단·유도 지령" 을 내는 자리다. 추력 계산은 controller_node(→ Simulink 이식 대상) 에 있다.
"""
import json
import math

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String

from .geo import clamp, wrap_angle, yaw_from_quaternion
from .avoid import ObstacleAvoider

CAM_HFOV = 1.3962634


class MissionHaeyangNode(Node):
    def __init__(self):
        super().__init__('mission_haeyang_node')
        d = self.declare_parameter
        d('start_delay', 3.0); d('rate_hz', 10.0)
        d('cruise_speed', 1.5); d('slow_speed', 0.8); d('kp_heading', 1.2); d('max_yaw_rate', 0.6)
        d('gates', [0.0, -26.0]); d('gate_half_width', 4.5); d('gate_pass_radius', 1.5)
        d('wp1', [0.0, 10.0]); d('wp2', [-20.0, -14.0]); d('wp2_via', [-28.0, 0.0]); d('station_radius', 5.0); d('station_hold_sec', 6.0)
        d('station_speed_max', 0.1); d('station_stand_off', 2.0)
        d('dock_bay_x', [-8.6, 0.0, 8.6]); d('dock_placards', ['blue:square', 'green:circle', 'red:triangle'])
        d('dock_entrance_y', 22.5); d('dock_back_y', 29.8); d('dock_stage_y', 15.5); d('dock_inside_y', 26.0)
        d('dock_target_shape', 'circle'); d('dock_target_color', 'green'); d('dock_sideways', True)
        d('dock_heading_deg', 0.0); d('dock_sway_speed', 0.4); d('dock_look_via', [5.5, 7.5, 5.5, 13.0])
        d('search_buoys', ['red:-31.0:28.0']); d('search_order', ['red', 'green', 'yellow'])
        d('search_radius', 5.0); d('search_points', 12)
        d('obs_entry', [-30.0, -15.0]); d('obs_waypoints', [-34.5, -16.5]); d('obs_boundary', [-70.0, -30.0, -46.0, -8.0])
        d('goal_gate', [-70.0, -39.0]); d('goal_half_width', 5.0)
        d('avoid_lookahead', 12.0); d('avoid_half_width', 2.4); d('avoid_slow_distance', 8.0)
        d('avoid_danger_distance', 5.0); d('emergency_distance', 2.5); d('waypoint_radius', 2.5); d('stall_sec', 25.0)

        g = lambda n: self.get_parameter(n).value  # noqa: E731
        self.dt = 1.0 / g('rate_hz'); self.start_delay = g('start_delay')
        self.v_cruise, self.v_slow = g('cruise_speed'), g('slow_speed')
        self.kp_h, self.r_max = g('kp_heading'), g('max_yaw_rate')
        gl = g('gates'); self.gates = [(gl[i], gl[i + 1]) for i in range(0, len(gl) - 1, 2)]
        self.gate_hw, self.gate_pr = g('gate_half_width'), g('gate_pass_radius')
        self.wp1, self.wp2, self.wp2_via = tuple(g('wp1')), tuple(g('wp2')), tuple(g('wp2_via')); self.wp2_via_done = False
        self.st_r, self.st_hold, self.st_vmax, self.st_off = g('station_radius'), g('station_hold_sec'), g('station_speed_max'), g('station_stand_off')
        self.bay_x = g('dock_bay_x'); self.placards = [tuple(p.split(':')) for p in g('dock_placards')]
        self.dock_entry_y, self.dock_back_y, self.stage_y, self.inside_y = g('dock_entrance_y'), g('dock_back_y'), g('dock_stage_y'), g('dock_inside_y')
        self.target = (g('dock_target_shape'), g('dock_target_color'))
        self.dock_sideways, self.dock_heading = g('dock_sideways'), math.radians(g('dock_heading_deg'))
        self.sway_v = g('dock_sway_speed'); lv = g('dock_look_via'); self.look_via = [(lv[i], lv[i + 1]) for i in range(0, len(lv) - 1, 2)]; self.look_via_i = 0
        self.search = {}
        for s in g('search_buoys'):
            c, x, y = s.split(':'); self.search[c] = (float(x), float(y))
        self.search_order, self.search_r, self.search_n = g('search_order'), g('search_radius'), int(g('search_points'))
        self.obs_entry = tuple(g('obs_entry')); ow = g('obs_waypoints')
        self.obs_wps = [(ow[i], ow[i + 1]) for i in range(0, len(ow) - 1, 2)]
        self.bound = g('obs_boundary'); self.goal = tuple(g('goal_gate')); self.goal_hw = g('goal_half_width')
        self.avoider = ObstacleAvoider(g('avoid_lookahead'), g('avoid_half_width'), g('avoid_slow_distance'), g('avoid_danger_distance'))
        self.emergency, self.wp_radius, self.stall_sec = g('emergency_distance'), g('waypoint_radius'), g('stall_sec')

        self.state = 'WAIT'; self.t0 = None; self.state_t0 = None
        self.pose = None; self.vel = (0.0, 0.0); self.scan = None; self.plac = None
        self.gate_i = 0; self.gates_passed = []; self.prev_pos = None
        self.station_enter = None; self.station_errs = []
        self.bay = None; self.votes = {}; self.look_t0 = None
        self.search_i = 0; self.loiter = []; self.loiter_i = 0
        self.obs_i = 0; self.boundary_violation = False; self.obs_entered = False
        self.seg_times = {}; self.contacts = 0
        self.escape_until = 0.0; self.escape_return = None; self.move_ref = None; self.prog = {}; self.stuck_t0 = None
        self.log_n = 0; self.psi_cmd = math.pi / 2

        self.pub_cmd = self.create_publisher(Twist, '/usv/cmd', 10)
        self.pub_status = self.create_publisher(String, '/usv/status', 10)
        self.create_subscription(Odometry, '/usv/odom', self.on_odom, 10)
        self.create_subscription(LaserScan, '/usv/scan', self.on_scan, 10)
        self.create_subscription(String, '/usv/placards', self.on_plac, 10)
        self.create_timer(self.dt, self.step)
        self.get_logger().info(f'haeyangnuri 7 구간 미션 시작 대기. 지정 표식: {self.target[1]} {self.target[0]}')

    # ---------- 콜백·유틸 ----------
    def on_odom(self, m):
        p, q = m.pose.pose.position, m.pose.pose.orientation
        self.pose = (p.x, p.y, yaw_from_quaternion(q.x, q.y, q.z, q.w))
        self.vel = (m.twist.twist.linear.x, m.twist.twist.linear.y)

    def on_scan(self, m):
        self.scan = m

    def on_plac(self, m):
        self.plac = json.loads(m.data)

    def now(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def elapsed(self):
        return 0.0 if self.t0 is None else self.now() - self.t0

    def set_state(self, s):
        self.get_logger().info(f'[{self.elapsed():6.1f}s] {self.state} → {s}')
        self.seg_times.setdefault(s, round(self.elapsed(), 1))
        self.state = s; self.state_t0 = self.now(); self.move_ref = None

    def dist_to(self, p):
        return math.hypot(p[0] - self.pose[0], p[1] - self.pose[1])

    def bearing_to(self, p):
        return wrap_angle(math.atan2(p[1] - self.pose[1], p[0] - self.pose[0]) - self.pose[2])

    def heading_cmd(self, h):
        self.psi_cmd = h                                   # GCS 플롯용: 선수각 명령 ψ_cmd
        return clamp(self.kp_h * wrap_angle(h - self.pose[2]), -self.r_max, self.r_max)

    def send(self, v, r, vy=0.0):
        t = Twist(); t.linear.x, t.linear.y, t.angular.z = float(v), float(vy), float(r)
        self.pub_cmd.publish(t)

    def go_to(self, p, speed, avoid=True, pivot_deg=100.0):
        gb = self.bearing_to(p)
        self.psi_cmd = self.pose[2] + gb
        if abs(gb) > math.radians(pivot_deg):          # 목표가 크게 벗어나면 제자리 선회부터
            return 0.0, math.copysign(self.r_max, gb)
        if avoid and self.scan is not None:
            th, clear = self.avoider.choose(self.scan, gb)
            self.psi_cmd = self.pose[2] + th
            front = self.avoider.front_min(self.scan)
            near = self.avoider.front_min(self.scan, 60.0)
            v = speed * clamp(min(clear, near) / self.avoider.slow_dist, 0.25, 1.0)
            if abs(gb) > math.radians(60):
                v *= 0.3
            if front < self.emergency:
                v = -0.3
            return v, clamp(self.kp_h * th, -self.r_max, self.r_max)
        r = clamp(self.kp_h * gb, -self.r_max, self.r_max)
        return speed * (0.3 if abs(gb) > math.radians(60) else 1.0), r

    def hold_at(self, p, heading):
        """3 자유도 정지 유지: 위치 오차를 선체 전진·횡 성분으로 나눠 명령한다 (선수추진기 사용)."""
        dx, dy = p[0] - self.pose[0], p[1] - self.pose[1]
        c, s = math.cos(self.pose[2]), math.sin(self.pose[2])
        ex, ey = dx * c + dy * s, -dx * s + dy * c        # 선체 좌표 오차 (앞, 좌)
        # PD 위치 유지 (낮은 게인 + 불감대: 파도 속에서 출렁이지 않게)
        v = 0.0 if abs(ex) < 0.25 else clamp(0.3 * ex - 0.5 * self.vel[0], -0.45, 0.45)
        vy = 0.0 if abs(ey) < 0.25 else clamp(0.3 * ey - 0.5 * self.vel[1], -0.3, 0.3)
        return v, self.heading_cmd(heading), vy

    def progress_guard(self, target, key):
        d = self.dist_to(target); best = self.prog.get(key)
        if best is None or d < best[0] - 0.5:
            self.prog[key] = (d, self.now()); return False
        if self.now() - best[1] > self.stall_sec:
            self.get_logger().warn(f'{self.state}: 접근 정체 {self.stall_sec:.0f}s (최근접 {best[0]:.1f} m) — 후진 탈출')
            self.prog[key] = None; self.escape_return = self.state; self.escape_until = self.now() + 6.0
            self.set_state('ESCAPE'); return True
        return False

    def check_stuck(self, v, r, vy):
        """전진 명령(≥0.3 m/s) 인데 8 s 넘게 거의 움직이지 않으면(부표·벽에 걸림) ESCAPE 로 빠져나온다."""
        if self.state in ('WAIT', 'DONE', 'ESCAPE', 'DOCK_SWAY', 'DOCKED', 'DOCK_EXIT'):
            self.stuck_t0 = None; return v, r, vy
        moving = math.hypot(*self.vel) > 0.08 or v < 0.3
        if moving:
            self.stuck_t0 = None; return v, r, vy
        if self.stuck_t0 is None:
            self.stuck_t0 = self.now(); return v, r, vy
        if self.now() - self.stuck_t0 > 8.0:
            self.get_logger().warn(f'{self.state}: 전진 명령 중 8 s 정지(걸림) — 후진 탈출')
            self.stuck_t0 = None; self.escape_return = self.state; self.escape_until = self.now() + 6.0
            self.set_state('ESCAPE'); return -0.5, 0.0, 0.0
        return v, r, vy

    # ---------- 메인 ----------
    def step(self):
        if self.pose is None:
            return
        if self.t0 is None:
            self.t0 = self.now(); self.state_t0 = self.t0
        x, y = self.pose[0], self.pose[1]
        # 가상경계선 이탈 감시: 진입 게이트를 지난 뒤(obs_i ≥ 1) 종료 게이트 전까지. 1 m 여유는 측위 오차 몫
        if self.state in ('OBS', 'GOAL', 'ESCAPE'):
            inside = self.bound[0] - 1 <= x <= self.bound[1] + 1 and self.bound[2] - 1 <= y <= self.bound[3] + 1
            if self.state == 'OBS' and x < self.bound[1] - 1.5 and inside:
                self.obs_entered = True                     # 진입구를 지나 구역 안에 한 번 들어온 뒤부터 감시
            if self.obs_entered and not inside and not self.boundary_violation and not (x < self.bound[0]):
                self.boundary_violation = True
                self.get_logger().error(f'가상경계선 이탈! ({x:.1f}, {y:.1f})')
        out = getattr(self, 'st_' + self.state.lower())()
        v, r, vy = (out + (0.0,))[:3]
        v, r, vy = self.check_stuck(v, r, vy)
        self.send(v, r, vy)
        self.prev_pos = (x, y)
        self.log_n += 1
        if self.log_n % 10 == 0:
            self.publish_status(v, r, vy)

    # ---------- 상태 ----------
    def st_wait(self):
        if self.elapsed() > self.start_delay and self.scan is not None:
            self.set_state('GATES')
        return 0.0, 0.0

    def st_gates(self):
        if self.gate_i >= len(self.gates):
            self.set_state('WP1'); return 0.0, 0.0
        gx, gy = self.gates[self.gate_i]
        # 통과 판정: 게이트 선(y=gy) 을 북쪽으로 넘고 중심에서 반폭 안
        if self.prev_pos and self.prev_pos[1] < gy <= self.pose[1] and abs(self.pose[0] - gx) < self.gate_hw:
            self.gates_passed.append(self.gate_i + 1)
            self.get_logger().info(f'게이트 {self.gate_i + 1}/6 통과 (x 오차 {self.pose[0] - gx:+.2f} m)')
            self.gate_i += 1
            return self.go_to(self.gates[min(self.gate_i, 5)], self.v_cruise, avoid=False)
        # 게이트 2 m 앞까지는 LOS 로, 침로는 중심선을 향해
        tgt = (gx, gy)
        if self.gate_i + 1 < len(self.gates) and self.dist_to(tgt) < 3.0:
            tgt = self.gates[self.gate_i + 1]
        v, r = self.go_to(tgt, self.v_cruise, avoid=False)
        return v, r

    def _station(self, buoy, next_state, key):
        goal = (buoy[0], buoy[1] - self.st_off)          # 부표 남쪽 2 m 에 정지 (부표에 닿지 않게)
        d_buoy = self.dist_to(buoy)
        spd = math.hypot(*self.vel)
        if self.dist_to(goal) > 2.5 and self.station_enter is None:
            if self.progress_guard(goal, key):
                return -0.5, 0.0
            # 멀리서는 회피 켜고 순항, 6 m 안에서는 부표 자체가 정면 장애물로 잡히므로 회피 없이 LOS 로 접근
            far = self.dist_to(goal) > 6.0
            v, r = self.go_to(goal, self.v_cruise if far else self.v_slow, avoid=far)
            return min(v, 0.35 * self.dist_to(goal)), r           # 유지점에 가까워질수록 감속 (overshoot 방지)
        v, r, vy = self.hold_at(goal, self.pose[2] if self.station_enter else math.pi / 2)
        t = self.now()
        if d_buoy <= self.st_r and spd <= self.st_vmax and self.dist_to(goal) < 1.5:
            if self.station_enter is None:
                self.station_enter = t
                self.get_logger().info(f'{key}: 반경 {d_buoy:.1f} m · 속력 {spd:.2f} m/s — 정지 유지 시작')
            self.station_errs.append(d_buoy)
            if t - self.station_enter >= self.st_hold:
                self.get_logger().info(f'{key} 성공: {t - self.station_enter:.1f} s 정지, 평균 거리 {sum(self.station_errs) / len(self.station_errs):.2f} m')
                self.station_enter = None; self.station_errs = []
                self.set_state(next_state)
        elif self.station_enter is not None and (d_buoy > self.st_r or spd > self.st_vmax * 3.5):
            self.get_logger().warn(f'{key}: 유지 중단 (거리 {d_buoy:.1f} m, 속력 {spd:.2f} m/s) — 다시')
            self.station_enter = None; self.station_errs = []
        return v, r, vy

    def st_wp1(self):
        return self._station(self.wp1, 'DOCK_LOOK', 'wp1')

    def st_wp2(self):
        # 노랑 부표에서 WP2 로 곧장 가면 장애물 구역 북동 모서리(진입 게이트·돔)를 스치므로 동쪽 경유점을 거친다
        if not self.wp2_via_done:
            if self.dist_to(self.wp2_via) < 3.0:
                self.wp2_via_done = True
            else:
                if self.progress_guard(self.wp2_via, 'wp2_via'):
                    return -0.5, 0.0
                return self.go_to(self.wp2_via, self.v_cruise)
        return self._station(self.wp2, 'OBS', 'wp2')

    # ----- 도킹 -----
    def st_dock_look(self):
        """베이 앞 대기선 중앙에서 북쪽(도크)을 보며 표식을 투표로 식별한다."""
        stage = (self.bay_x[1], self.stage_y)
        # WP1 부표(0,10) 가 대기선으로 가는 직선 위에 있으므로 동쪽 경유점들을 돌아간다 (부표에서 ≥3 m)
        while self.look_via_i < len(self.look_via) and self.dist_to(self.look_via[self.look_via_i]) < 2.0:
            self.look_via_i += 1
        if self.look_via_i < len(self.look_via):
            via = self.look_via[self.look_via_i]
            if self.progress_guard(via, f'dock_via{self.look_via_i}'):
                return -0.5, 0.0
            # 바로 앞 3 m 에 부표가 있으므로 전진하며 돌지 않고 먼저 제자리에서 경유점을 바라본다
            v, r = self.go_to(via, self.v_slow, avoid=False, pivot_deg=25.0)
            return min(v, max(0.3, 0.35 * self.dist_to(via))), r
        if self.dist_to(stage) > 1.5:
            if self.progress_guard(stage, 'dock_look'):
                return -0.5, 0.0
            v, r = self.go_to(stage, self.v_slow, avoid=False)
            return min(v, 0.35 * self.dist_to(stage)), r
        v, r, vy = self.hold_at(stage, math.pi / 2)
        if abs(wrap_angle(math.pi / 2 - self.pose[2])) < math.radians(10):
            if self.look_t0 is None:
                self.look_t0 = self.now()
            self.vote()
            total = sum(self.votes.values())
            if (total >= 10 and self.now() - self.look_t0 > 4.0) or self.now() - self.look_t0 > 15.0:
                self.bay = max(self.votes, key=self.votes.get) if total else 2
                self.get_logger().info(f'표식 식별: 베이 {self.bay} (투표 {self.votes}) → 지정 {self.target[1]} {self.target[0]}')
                self.set_state('DOCK_ALIGN')
        return v, r, vy

    def vote(self):
        if not self.plac:
            return
        w = self.plac['width']; fx = (w / 2) / math.tan(CAM_HFOV / 2)
        pred = []
        for i, bx in enumerate(self.bay_x):
            b = self.bearing_to((bx, self.dock_back_y))
            pred.append((i + 1, w / 2 - fx * math.tan(b)))
        for det in self.plac['detections']:
            if (det['shape'], det['color']) != self.target:
                continue
            bay, err = min(((b, abs(det['cx'] - px)) for b, px in pred), key=lambda t: t[1])
            if err < 120:
                self.votes[bay] = self.votes.get(bay, 0) + 1

    def st_dock_align(self):
        """선택한 베이 앞으로 옮긴 뒤 선수각을 동향으로 돌린다 (옆걸음 준비)."""
        stage = (self.bay_x[self.bay - 1], self.stage_y)
        if self.dist_to(stage) > 1.0:
            v, r, vy = self.hold_at(stage, math.pi / 2)
            return v, r, vy
        v, r, vy = self.hold_at(stage, self.dock_heading)
        if abs(wrap_angle(self.dock_heading - self.pose[2])) < math.radians(5) and math.hypot(*self.vel) < 0.2:
            self.set_state('DOCK_SWAY')
        return v, r, vy

    def st_dock_sway(self):
        """순수 옆걸음: 선수각 고정, 횡속도 명령으로 북쪽(베이) 으로 이동."""
        bx = self.bay_x[self.bay - 1]
        if self.pose[1] >= self.inside_y:
            self.get_logger().info(f'도킹 완료: 베이 {self.bay}, y={self.pose[1]:.1f}, 선수각 오차 {math.degrees(wrap_angle(self.dock_heading - self.pose[2])):+.1f}°')
            self.set_state('DOCKED'); return 0.0, 0.0, 0.0
        # 선체 좌표: 동향이면 +y(좌현) 가 북쪽. 베이 중심선(x=bx) 유지는 전진 성분으로
        ex = (bx - self.pose[0]) * math.cos(self.pose[2]) + (self.inside_y - self.pose[1]) * math.sin(self.pose[2])
        v = clamp(0.4 * ex - 0.5 * self.vel[0], -0.25, 0.25)
        vy = self.sway_v if math.cos(self.dock_heading - self.pose[2]) > 0 else -self.sway_v
        # 북쪽으로 가는 횡 방향 부호: 선체 +y(좌현) 가 북쪽과 같은 방향이면 양수 (북(0,1) 의 선체 y 성분 = cos(yaw))
        vy = math.copysign(self.sway_v, math.cos(self.pose[2]))
        herr = abs(wrap_angle(self.dock_heading - self.pose[2]))
        if herr > math.radians(25):
            vy, v = 0.0, 0.0        # 선수각이 크게 틀어지면 횡이동을 멈추고 자세부터 회복
        elif herr > math.radians(10):
            vy *= 0.5
        return v, self.heading_cmd(self.dock_heading), vy

    def st_docked(self):
        v, r, vy = self.hold_at((self.bay_x[self.bay - 1], self.pose[1]), self.dock_heading)
        if self.now() - self.state_t0 > 3.0:
            self.set_state('DOCK_EXIT')
        return v, r, vy

    def st_dock_exit(self):
        bx = self.bay_x[self.bay - 1]
        if self.pose[1] <= self.stage_y + 1.0:
            self.search_i = 0; self.loiter = []
            self.set_state('SEARCH'); return 0.0, 0.0, 0.0
        north_body_y = math.cos(self.pose[2])
        ex = (bx - self.pose[0]) * math.cos(self.pose[2])
        return clamp(0.4 * ex, -0.25, 0.25), self.heading_cmd(self.dock_heading), -math.copysign(self.sway_v, north_body_y)

    # ----- 탐색 (부표 선회) -----
    def st_search(self):
        if self.search_i >= len(self.search_order):
            self.set_state('WP2'); return 0.0, 0.0
        color = self.search_order[self.search_i]
        b = self.search[color]
        if not self.loiter:
            cw = color in ('red', 'green')           # 빨강·초록 우현선회(시계), 노랑 좌현(반시계)
            a0 = math.atan2(self.pose[1] - b[1], self.pose[0] - b[0])     # 현재 위치의 방위각에서 시작
            step = -2 * math.pi / self.search_n if cw else 2 * math.pi / self.search_n
            self.loiter = [(b[0] + self.search_r * math.cos(a0 + k * step), b[1] + self.search_r * math.sin(a0 + k * step))
                           for k in range(self.search_n + 2)]
            self.loiter_i = 0
            self.get_logger().info(f'탐색 {color}: {"우현(시계)" if cw else "좌현(반시계)"} 선회 시작, 반경 {self.search_r} m')
        tgt = self.loiter[self.loiter_i]
        if self.dist_to(tgt) < 2.0:
            self.loiter_i += 1
            if self.loiter_i >= len(self.loiter):
                self.get_logger().info(f'탐색 {color}: 1 회전 완료')
                self.search_i += 1; self.loiter = []
                return 0.0, 0.0
            tgt = self.loiter[self.loiter_i]
        if self.progress_guard(tgt, f'search{self.search_i}_{self.loiter_i}'):
            return -0.5, 0.0
        avoid = self.loiter_i == 0          # 진입까지는 회피, 궤도 위에서는 LOS 만
        return self.go_to(tgt, self.v_slow if not avoid else self.v_cruise, avoid=avoid)

    # ----- 장애물 구간 -----
    def st_obs(self):
        pts = [self.obs_entry] + self.obs_wps
        if self.obs_i >= len(pts):
            self.set_state('GOAL'); return 0.0, 0.0
        tgt = pts[self.obs_i]
        if self.dist_to(tgt) < self.wp_radius:
            self.obs_i += 1; self.prog.pop('obs', None)
            return self.go_to(tgt, self.v_slow)
        if self.progress_guard(tgt, 'obs'):
            return -0.5, 0.0
        return self.go_to(tgt, self.v_slow if self.obs_i > 0 else self.v_cruise)

    def st_goal(self):
        if self.prev_pos and self.prev_pos[0] > self.goal[0] >= self.pose[0] and abs(self.pose[1] - self.goal[1]) < self.goal_hw:
            self.get_logger().info(f'종료 게이트 통과 — 전 구간 완료, 총 {self.elapsed():.1f} s')
            self.set_state('DONE'); return 0.0, 0.0
        return self.go_to((self.goal[0] - 3.0, self.goal[1]), self.v_cruise)

    def st_done(self):
        return 0.0, 0.0

    def st_escape(self):
        if self.now() >= self.escape_until:
            self.set_state(self.escape_return); return 0.0, 0.0
        turn = 0.35 if (self.scan is None or self.avoider.choose(self.scan, 0.0)[0] >= 0) else -0.35
        return -0.6, turn

    def publish_status(self, v, r, vy):
        spd = math.hypot(*self.vel)
        s = {'state': self.state, 'elapsed': round(self.elapsed(), 1), 'x': round(self.pose[0], 2), 'y': round(self.pose[1], 2),
             'yaw_deg': round(math.degrees(self.pose[2]), 1), 'u': round(self.vel[0], 2), 'v': round(self.vel[1], 2),
             'speed': round(spd, 2), 'v_cmd': round(v, 2), 'vy_cmd': round(vy, 2), 'r_cmd': round(r, 2),
             'gates': self.gates_passed, 'bay': self.bay, 'votes': self.votes, 'search_i': self.search_i,
             'boundary_violation': self.boundary_violation, 'seg_times': self.seg_times,
             'clear': round(min(self.avoider.last_clear, 99.0), 1),
             'psi_cmd_deg': round(math.degrees(wrap_angle(self.psi_cmd)), 1)}
        if self.state in ('WP1', 'WP2'):
            s['station_err'] = round(self.dist_to(self.wp1 if self.state == 'WP1' else self.wp2), 2)
        m = String(); m.data = json.dumps(s, ensure_ascii=False); self.pub_status.publish(m)


def main():
    rclpy.init()
    node = MissionHaeyangNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.send(0.0, 0.0); node.destroy_node(); rclpy.try_shutdown()


if __name__ == '__main__':
    main()
