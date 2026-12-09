"""미션 매니저(판단) 노드: 상태기계 + 유도(guidance) + 장애물 회피.

상태 전이
  WAIT ─▶ UNDOCK ─▶ TRANSIT(웨이포인트, LiDAR 회피) ─▶ STATION(반경 5 m 내 5초 유지)
       ─▶ TO_DOCK(도크 전방 대기점) ─▶ ALIGN(헤딩 정렬 + 카메라로 목표 표식 베이 식별)
       ─▶ APPROACH(베이 중심선 추종 + 시각 서보) ─▶ DOCKED

입력: /usv/odom(측위), /usv/scan(LiDAR 2D), /usv/placards(카메라 표식)
출력: /usv/cmd (Twist: linear.x=전진속도 m/s, angular.z=선회율 rad/s), /usv/status (JSON)
"""
import json
import math
import time

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String

from .geo import clamp, wrap_angle, yaw_from_quaternion

CAM_HFOV = 1.3962634   # 80°, vrx wamv_camera.xacro


class ObstacleAvoider:
    """LaserScan(선체 좌표 극좌표 히스토그램) 기반의 VFH 식 방향 선택."""

    def __init__(self, lookahead, half_width, slow_dist, danger_dist=6.0, max_turn_deg=90, step_deg=5):
        self.lookahead = lookahead
        self.half_width = half_width
        self.slow_dist = slow_dist
        self.danger = danger_dist
        self.cands = [math.radians(d) for d in range(-max_turn_deg, max_turn_deg + 1, step_deg)]
        self.prev = 0.0
        self.last_clear = float('inf')

    def choose(self, scan: LaserScan, goal_bearing):
        """goal_bearing: 선체 기준 목표 방위(rad). 반환 (선택 방위, 그 방향 여유거리)."""
        pts = []
        a = scan.angle_min
        for r in scan.ranges:
            if scan.range_min < r < self.lookahead:
                pts.append((r, a))
            a += scan.angle_increment

        best, best_cost, best_clear = goal_bearing, float('inf'), float('inf')
        margin = self.half_width + 1.5          # 이 안으로 스치는 장애물에는 완만한 비용
        for th in self.cands:
            clear = float('inf')
            graze = 0.0
            for r, ang in pts:
                d = ang - th
                along = r * math.cos(d)
                lateral = abs(r * math.sin(d))
                if along <= 0:
                    continue
                # 가까운 장애물은 선회 중 선체가 호를 그리며 스치므로 통로 폭을 더 넓게 본다
                hw = self.half_width + (0.6 if r < 6.0 else 0.0)
                if lateral < hw:
                    clear = min(clear, along)
                elif lateral < margin and along < self.slow_dist:
                    graze = max(graze, (margin - lateral) / (margin - self.half_width))
            cost = abs(wrap_angle(th - goal_bearing)) + 0.15 * abs(th - self.prev) + 0.8 * graze
            if clear < self.danger:
                cost += 4.0 + (self.danger - clear) * 0.5          # 임박: 강하게 배제
            elif clear < self.lookahead:
                cost += 1.2 * (self.lookahead - clear) / (self.lookahead - self.danger)   # 멀리: 완만한 패널티
            if cost < best_cost:
                best, best_cost, best_clear = th, cost, clear
        self.prev = best
        self.last_clear = best_clear
        return best, best_clear

    def front_min(self, scan: LaserScan, half_angle_deg=20.0):
        """정면 ±half_angle 내 최소 거리."""
        m = float('inf')
        a = scan.angle_min
        ha = math.radians(half_angle_deg)
        for r in scan.ranges:
            if abs(wrap_angle(a)) < ha and r > scan.range_min:
                m = min(m, r)
            a += scan.angle_increment
        return m


class MissionNode(Node):
    def __init__(self):
        super().__init__('mission_node')
        d = self.declare_parameter
        d('start_delay', 5.0)
        d('rate_hz', 10.0)
        # 속도/유도
        d('cruise_speed', 2.0)
        d('approach_speed', 1.0)
        d('dock_speed', 0.6)
        d('kp_heading', 1.2)
        d('max_yaw_rate', 0.6)
        d('waypoint_radius', 4.0)
        # 이안
        d('undock_reverse_distance', 12.0)
        d('undock_reverse_speed', 0.8)
        # 회피
        d('avoid_lookahead', 16.0)
        d('avoid_half_width', 3.5)
        d('avoid_slow_distance', 10.0)
        d('emergency_distance', 3.0)
        d('avoid_danger_distance', 6.0)
        # 경로
        d('waypoints', [0.0, 0.0])            # [x0,y0,x1,y1,...]
        d('station_point', [0.0, 0.0])
        d('station_radius', 5.0)
        d('station_hold_sec', 5.0)
        d('station_tolerance', 1.5)
        d('dock_waypoints', [0.0, 0.0])
        # 도크 (dock_2022 모델 좌표계: 베이는 -x 쪽으로 열려 있음)
        d('dock_origin', [-480.0, 190.0, 1.0])  # x, y, yaw
        d('dock_bay_y', [3.0, 9.0, 15.0])
        d('dock_placard_x', 5.75)
        d('dock_standoff_x', -13.0)
        d('dock_inside_x', 2.5)
        d('dock_front_stop', 2.0)
        d('target_shape', 'triangle')
        d('target_color', 'green')
        d('default_bay', 2)
        d('align_vote_sec', 6.0)
        d('align_timeout_sec', 20.0)
        d('visual_servo_gain', 0.5)

        g = lambda n: self.get_parameter(n).value  # noqa: E731
        self.dt = 1.0 / g('rate_hz')
        self.start_delay = g('start_delay')
        self.v_cruise, self.v_app, self.v_dock = g('cruise_speed'), g('approach_speed'), g('dock_speed')
        self.kp_h, self.r_max = g('kp_heading'), g('max_yaw_rate')
        self.wp_radius = g('waypoint_radius')
        self.undock_dist, self.undock_speed = g('undock_reverse_distance'), g('undock_reverse_speed')
        self.emergency = g('emergency_distance')
        self.avoider = ObstacleAvoider(g('avoid_lookahead'), g('avoid_half_width'), g('avoid_slow_distance'),
                                       g('avoid_danger_distance'))

        wp = g('waypoints')
        self.waypoints = [(wp[i], wp[i + 1]) for i in range(0, len(wp) - 1, 2)]
        sp = g('station_point')
        self.station = (sp[0], sp[1])
        self.station_r, self.station_hold, self.station_tol = g('station_radius'), g('station_hold_sec'), g('station_tolerance')
        dw = g('dock_waypoints')
        self.dock_waypoints = [(dw[i], dw[i + 1]) for i in range(0, len(dw) - 1, 2)]
        self.dock_ox, self.dock_oy, self.dock_yaw = g('dock_origin')
        self.bay_y = g('dock_bay_y')
        self.placard_x, self.standoff_x = g('dock_placard_x'), g('dock_standoff_x')
        self.inside_x, self.front_stop = g('dock_inside_x'), g('dock_front_stop')
        self.target = (g('target_shape'), g('target_color'))
        self.default_bay = g('default_bay')
        self.vote_sec, self.align_timeout = g('align_vote_sec'), g('align_timeout_sec')
        self.vs_gain = g('visual_servo_gain')

        # 상태
        self.state = 'WAIT'
        self.state_t0 = None
        self.t0 = None
        self.pose = None          # (x, y, yaw)
        self.scan = None
        self.placards = None      # 최근 검출 dict
        self.wp_idx = 0
        self.wp_best = None          # 현재 웨이포인트까지의 최근접 거리 (정체 감시)
        self.wp_best_t = 0.0
        self.stall_sec = 25.0
        self.wp_stalls = 0
        self.prog = {}               # 상태별 목표 접근 진전 기록 (progress_guard)
        # 끼임 감시: 항해 상태에서 20 s 동안 2 m 이상 못 움직이면 후진·선회로 탈출(ESCAPE) 후 복귀
        self.move_ref = None         # (x, y, t)
        self.escape_until = 0.0
        self.escape_return = None
        self.escape_count = 0
        self.undock_start = None
        self.station_enter_t = None
        self.station_errors = []
        self.bay_votes = {}
        self.chosen_bay = None
        self.align_t0 = None
        self.log_every = 0

        self.pub_cmd = self.create_publisher(Twist, '/usv/cmd', 10)
        self.pub_status = self.create_publisher(String, '/usv/status', 10)
        self.create_subscription(Odometry, '/usv/odom', self.on_odom, 10)
        self.create_subscription(LaserScan, '/usv/scan', self.on_scan, 10)
        self.create_subscription(String, '/usv/placards', self.on_placards, 10)
        self.create_timer(self.dt, self.step)
        self.get_logger().info(f'mission_node 시작: 웨이포인트 {len(self.waypoints)}개, '
                               f'목표 표식 {self.target[1]} {self.target[0]}')

    # ---------- 콜백 ----------
    def on_odom(self, msg: Odometry):
        p, q = msg.pose.pose.position, msg.pose.pose.orientation
        self.pose = (p.x, p.y, yaw_from_quaternion(q.x, q.y, q.z, q.w))

    def on_scan(self, msg: LaserScan):
        self.scan = msg

    def on_placards(self, msg: String):
        self.placards = json.loads(msg.data)

    # ---------- 유틸 ----------
    def now(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def set_state(self, s):
        self.get_logger().info(f'[{self.elapsed():6.1f}s] {self.state} → {s}')
        self.state = s
        self.state_t0 = self.now()

    def elapsed(self):
        return 0.0 if self.t0 is None else self.now() - self.t0

    def dist_to(self, pt):
        return math.hypot(pt[0] - self.pose[0], pt[1] - self.pose[1])

    def bearing_to(self, pt):
        """목표점의 선체 기준 방위(rad, 좌측 +)."""
        return wrap_angle(math.atan2(pt[1] - self.pose[1], pt[0] - self.pose[0]) - self.pose[2])

    def heading_cmd(self, heading_des):
        return clamp(self.kp_h * wrap_angle(heading_des - self.pose[2]), -self.r_max, self.r_max)

    def to_dock_frame(self, x, y):
        dx, dy = x - self.dock_ox, y - self.dock_oy
        c, s = math.cos(self.dock_yaw), math.sin(self.dock_yaw)
        return dx * c + dy * s, -dx * s + dy * c

    def from_dock_frame(self, xm, ym):
        c, s = math.cos(self.dock_yaw), math.sin(self.dock_yaw)
        return self.dock_ox + xm * c - ym * s, self.dock_oy + xm * s + ym * c

    def send(self, v, r):
        t = Twist()
        t.linear.x, t.angular.z = float(v), float(r)
        self.pub_cmd.publish(t)

    def go_to(self, pt, speed, avoid=True):
        """목표점으로 향하는 (v, r). avoid=True 면 LiDAR 회피 방향 선택."""
        goal_b = self.bearing_to(pt)
        if abs(goal_b) > math.radians(100):
            # 목표가 뒤쪽: 전진하지 말고 제자리 선회로 먼저 목표를 바라본다 (회피 후보 ±90° 로는 못 돌아섬)
            return 0.0, math.copysign(self.r_max, goal_b)
        if avoid and self.scan is not None:
            th, clear = self.avoider.choose(self.scan, goal_b)
            front = self.avoider.front_min(self.scan)
            near = self.avoider.front_min(self.scan, 60.0)      # 전방 ±60° 안 가장 가까운 장애물
            # 선택 방향의 여유와 전방 장애물 거리 중 작은 쪽으로 감속 → 선회 반경을 줄여 스침 방지
            v = speed * clamp(min(clear, near) / self.avoider.slow_dist, 0.25, 1.0)
            if abs(goal_b) > math.radians(60):
                v *= 0.3        # 목표가 옆/뒤에 있으면 감속해서 제자리 선회 (전속으로 원을 그리는 것 방지)
            if front < self.emergency:
                v = -0.3  # 코앞 장애물: 잠깐 후진
            r = clamp(self.kp_h * th, -self.r_max, self.r_max)
            return v, r
        r = clamp(self.kp_h * goal_b, -self.r_max, self.r_max)
        v = speed * (0.3 if abs(goal_b) > math.radians(60) else 1.0)
        return v, r

    def hold_at(self, pt, heading=None):
        """위치 유지: 허용오차 밖이면 접근, 안이면 정지(+헤딩 정렬)."""
        dist = self.dist_to(pt)
        if dist > self.station_tol:
            v = clamp(0.6 * dist, 0.3, 1.2)
            b = self.bearing_to(pt)
            if abs(b) > math.radians(90):       # 뒤에 있으면 후진으로 복귀 (선미가 목표 쪽으로 돌도록)
                return -min(v, 0.6), clamp(self.kp_h * wrap_angle(b - math.pi), -self.r_max, self.r_max)
            return v * (0.4 if abs(b) > math.radians(45) else 1.0), clamp(self.kp_h * b, -self.r_max, self.r_max)
        r = 0.0 if heading is None else self.heading_cmd(heading)
        return 0.0, r

    # ---------- 도크 표식 → 베이 매칭 ----------
    def vote_bay(self):
        if not self.placards or self.placards.get('detections') is None:
            return
        w = self.placards['width']
        fx = (w / 2.0) / math.tan(CAM_HFOV / 2.0)
        predicted = []
        for i, by in enumerate(self.bay_y):
            px, py = self.from_dock_frame(self.placard_x, by)
            b = self.bearing_to((px, py))
            predicted.append((i + 1, w / 2.0 - fx * math.tan(b)))
        for det in self.placards['detections']:
            if (det['shape'], det['color']) != self.target:
                continue
            bay, err = min(((b, abs(det['cx'] - pxl)) for b, pxl in predicted), key=lambda t: t[1])
            if err < 150:
                self.bay_votes[bay] = self.bay_votes.get(bay, 0) + 1

    def target_placard_px(self):
        """현재 프레임에서 목표 표식의 화면 x 오프셋(정규화, 좌측 +) 또는 None."""
        if not self.placards:
            return None
        w = self.placards['width']
        fx = (w / 2.0) / math.tan(CAM_HFOV / 2.0)
        best = None
        for det in self.placards['detections']:
            if (det['shape'], det['color']) == self.target:
                if best is None or det['area'] > best['area']:
                    best = det
        if best is None:
            return None
        return -math.atan((best['cx'] - w / 2.0) / fx)

    # ---------- 메인 루프 ----------
    def step(self):
        if self.pose is None:
            return
        if self.t0 is None:
            self.t0 = self.now()
            self.state_t0 = self.t0
        self.check_stuck()
        handler = getattr(self, 'st_' + self.state.lower())
        v, r = handler()
        self.send(v, r)
        self.log_every += 1
        if self.log_every % 10 == 0:
            self.publish_status(v, r)

    def progress_guard(self, target, key):
        """목표점까지 최근접 거리가 25 s 동안 0.5 m 도 줄지 않으면 ESCAPE 로 전환하고 True 를 돌려준다."""
        d = self.dist_to(target)
        best = self.prog.get(key)
        if best is None or d < best[0] - 0.5:
            self.prog[key] = (d, self.now())
            return False
        if self.now() - best[1] > self.stall_sec:
            self.get_logger().warn(f'{self.state}: 목표 접근 정체 {self.stall_sec:.0f}s (최근접 {best[0]:.1f} m) — 후진 탈출 후 재시도')
            self.prog[key] = None
            self.escape_return, self.escape_until = self.state, self.now() + 7.0
            self.set_state('ESCAPE')
            return True
        return False

    def check_stuck(self):
        """항해 중(TRANSIT/STATION 접근/TO_DOCK) 20 s 동안 2 m 이상 못 움직이면 ESCAPE 로 전환."""
        navigating = self.state in ('TRANSIT', 'TO_DOCK') or \
            (self.state == 'STATION' and self.dist_to(self.station) > self.station_r)
        t = self.now()
        if not navigating:
            self.move_ref = None
            return
        if self.move_ref is None or math.hypot(self.pose[0] - self.move_ref[0], self.pose[1] - self.move_ref[1]) > 2.0:
            self.move_ref = (self.pose[0], self.pose[1], t)
        elif t - self.move_ref[2] > 20.0:
            self.escape_count += 1
            self.get_logger().warn(f'끼임 감지 ({self.state}, 20 s 동안 2 m 미만 이동) — 후진·선회 탈출 #{self.escape_count}')
            self.escape_return = self.state
            self.escape_until = t + 7.0
            self.move_ref = None
            self.set_state('ESCAPE')

    def st_escape(self):
        if self.now() >= self.escape_until:
            self.set_state(self.escape_return)
            return 0.0, 0.0
        # 장애물이 적은 쪽으로 선회하며 후진
        turn = 0.35
        if self.scan is not None:
            turn = 0.35 if self.avoider.choose(self.scan, 0.0)[0] >= 0 else -0.35
        return -0.6, turn

    def st_wait(self):
        if self.elapsed() > self.start_delay and self.scan is not None:
            self.undock_start = (self.pose[0], self.pose[1], self.pose[2])
            self.set_state('UNDOCK')
        return 0.0, 0.0

    def st_undock(self):
        # 선체 헤딩을 유지한 채 직후진으로 부두에서 빠져나온다
        moved = math.hypot(self.pose[0] - self.undock_start[0], self.pose[1] - self.undock_start[1])
        if moved > self.undock_dist:
            self.set_state('TRANSIT')
            return 0.0, 0.0
        return -self.undock_speed, self.heading_cmd(self.undock_start[2]) * 0.5

    def st_transit(self):
        if self.wp_idx >= len(self.waypoints):
            self.set_state('STATION')
            return 0.0, 0.0
        wp = self.waypoints[self.wp_idx]
        d = self.dist_to(wp)
        # 진전 감시: 25 s 동안 목표에 가까워지지 못하면(회피 국소 최소) 다음 웨이포인트로 넘어간다
        if self.wp_best is None or d < self.wp_best - 0.5:
            self.wp_best, self.wp_best_t = d, self.now()
        elif self.now() - self.wp_best_t > self.stall_sec:
            self.wp_stalls += 1
            if self.wp_stalls == 1:
                # 1차: 후진·선회로 빠져나온 뒤 다시 시도
                self.get_logger().warn(f'웨이포인트 {self.wp_idx + 1} 접근 정체 {self.stall_sec:.0f}s (최근접 {self.wp_best:.1f} m) — 탈출 후 재시도')
                self.wp_best = None
                self.escape_return, self.escape_until = 'TRANSIT', self.now() + 7.0
                self.set_state('ESCAPE')
                return -0.6, 0.0
            self.get_logger().warn(f'웨이포인트 {self.wp_idx + 1} 접근 정체 재발 — 다음 점으로')
            self.wp_idx += 1
            self.wp_best = None
            self.wp_stalls = 0
            return self.go_to(wp, self.v_cruise)
        if d < self.wp_radius:
            self.get_logger().info(f'웨이포인트 {self.wp_idx + 1}/{len(self.waypoints)} 도달')
            self.wp_idx += 1
            self.wp_best = None
            self.wp_stalls = 0
        return self.go_to(wp, self.v_cruise)

    def st_station(self):
        dist = self.dist_to(self.station)
        inside = dist < self.station_r
        t = self.now()
        if inside:
            if self.station_enter_t is None:
                self.station_enter_t = t
                self.get_logger().info(f'위치 유지 반경 진입 (오차 {dist:.1f} m)')
            self.station_errors.append(dist)
            if t - self.station_enter_t >= self.station_hold:
                mean = sum(self.station_errors) / len(self.station_errors)
                self.get_logger().info(f'위치 유지 완료: {t - self.station_enter_t:.1f}s, 평균오차 {mean:.2f} m')
                self.wp_idx = 0
                self.set_state('TO_DOCK')
        else:
            if self.station_enter_t is not None:
                self.get_logger().warn(f'위치 유지 반경 이탈 (오차 {dist:.1f} m) — 타이머 리셋')
            self.station_enter_t = None
            self.station_errors = []
        if dist > self.station_r * 1.5:
            if self.progress_guard(self.station, 'station'):
                return -0.6, 0.0
            return self.go_to(self.station, self.v_app)
        return self.hold_at(self.station)

    def st_to_dock(self):
        standoff = self.from_dock_frame(self.standoff_x, self.bay_y[self.default_bay - 1])
        pts = self.dock_waypoints + [standoff]
        if self.wp_idx >= len(pts):
            self.align_t0 = self.now()
            self.set_state('ALIGN')
            return 0.0, 0.0
        wp = pts[self.wp_idx]
        if self.dist_to(wp) < (self.wp_radius if self.wp_idx < len(pts) - 1 else 2.0):
            self.wp_idx += 1
            self.prog.pop('dock', None)
        elif self.progress_guard(wp, 'dock'):
            return -0.6, 0.0
        return self.go_to(wp, self.v_app if self.wp_idx == len(pts) - 1 else self.v_cruise)

    def st_align(self):
        standoff = self.from_dock_frame(self.standoff_x, self.bay_y[self.default_bay - 1])
        v, r = self.hold_at(standoff, heading=self.dock_yaw)
        aligned = abs(wrap_angle(self.dock_yaw - self.pose[2])) < math.radians(12)
        t = self.now() - self.align_t0
        if aligned:
            self.vote_bay()
        total = sum(self.bay_votes.values())
        if (aligned and total >= 10 and t > self.vote_sec) or t > self.align_timeout:
            if total > 0:
                self.chosen_bay = max(self.bay_votes, key=self.bay_votes.get)
                self.get_logger().info(f'표식 인식 결과: 베이 {self.chosen_bay} (투표 {self.bay_votes})')
            else:
                self.chosen_bay = self.default_bay
                self.get_logger().warn(f'표식 미검출 — 기본 베이 {self.chosen_bay} 사용')
            self.set_state('APPROACH')
        return v, r

    def st_approach(self):
        by = self.bay_y[self.chosen_bay - 1]
        xm, ym = self.to_dock_frame(self.pose[0], self.pose[1])
        front = self.avoider.front_min(self.scan, 12.0) if self.scan else float('inf')
        if xm >= self.inside_x or (xm > -1.0 and front < self.front_stop):
            self.get_logger().info(f'도킹 완료: 베이 {self.chosen_bay}, 총 소요 {self.elapsed():.1f}s')
            self.set_state('DOCKED')
            return 0.0, 0.0
        # 베이 중심선(y=by) 을 향한 LOS 유도
        look = 6.0
        tx, ty = self.from_dock_frame(xm + look, by)
        heading_los = math.atan2(ty - self.pose[1], tx - self.pose[0])
        heading_des = heading_los
        # 가까워지면 카메라 시각 서보 혼합
        if xm > -9.0:
            off = self.target_placard_px()
            if off is not None:
                heading_vis = self.pose[2] + off
                heading_des = wrap_angle(heading_los + self.vs_gain * wrap_angle(heading_vis - heading_los))
        v = self.v_app if xm < -5.0 else self.v_dock
        return v, self.heading_cmd(heading_des)

    def st_docked(self):
        # 베이 안에서 정지. 약한 전진 추력으로 밀착 유지
        return 0.15, self.heading_cmd(self.dock_yaw) * 0.5

    def publish_status(self, v, r):
        s = {
            'state': self.state, 'elapsed': round(self.elapsed(), 1),
            'x': round(self.pose[0], 1), 'y': round(self.pose[1], 1),
            'yaw_deg': round(math.degrees(self.pose[2]), 1),
            'v_cmd': round(v, 2), 'r_cmd': round(r, 2),
            'wp_idx': self.wp_idx, 'bay': self.chosen_bay, 'votes': self.bay_votes,
            'clear': round(min(self.avoider.last_clear, 99.0), 1),
        }
        if self.state == 'STATION':
            s['station_err'] = round(self.dist_to(self.station), 2)
        m = String()
        m.data = json.dumps(s, ensure_ascii=False)
        self.pub_status.publish(m)


def main():
    rclpy.init()
    node = MissionNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.send(0.0, 0.0)
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
