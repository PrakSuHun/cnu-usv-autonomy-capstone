"""가상 센서 노드 (개발 PC 제약에 따른 대체 인지 입력).

개발 환경(Mac, Docker, GPU 없음)에서는 Gazebo 의 GPU LiDAR/카메라를 소프트웨어 렌더링으로 돌리면
시뮬레이션이 실시간의 1/10 이하로 떨어지거나 멈춘다. 그래서 이 노드는 월드 파일의 장애물 배치와
GPS/IMU 로 추정한 자선 위치(/usv/odom)로부터 LiDAR·카메라 출력을 **기하학적으로 합성**한다.

 - 가상 LiDAR  : 선체 기준 5° 간격 72 빔 레이캐스팅(부표=원, 차단벽·도크 벽=사각형) → LaserScan /usv/scan
                 lidar_node 와 동일한 메시지 형식이므로 mission 노드는 어느 쪽이든 그대로 동작한다.
 - 가상 카메라  : 색 부표·도크 표식(위치·법선·형상·색)을 핀홀 투영해 camera_node 와 같은 JSON 을 /usv/placards 로 발행.

월드 두 가지를 지원한다.
 - world: haeyangnuri (공식 텀프로젝트) — SDF 의 모델 이름·포즈로 장애물을 만든다 (gate*, wp*_buoy, search_*, dome*, pillar*, barrier*, haeyang_dock)
 - world: usv_course   (초기 자체 코스)   — buoy_* 와 dock_2022 블록

※ 실제 센서 노드(lidar_node, camera_node)와 인터페이스가 같아서 GPU 가 있는 PC 에서는
   launch 인자 `virtual_sensors:=false` 로 바꾸기만 하면 실제 센서 파이프라인으로 돌아간다.
"""
import json
import math
import random
import re

import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String

from .geo import wrap_angle, yaw_from_quaternion

CAM_HFOV = 1.3962634
CAM_W, CAM_H = 640, 360


class Circle:
    def __init__(self, x, y, r, tag=''):
        self.x, self.y, self.r, self.tag = x, y, r, tag

    def ray_hit(self, ox, oy, dx, dy):
        fx, fy = ox - self.x, oy - self.y
        b = 2 * (fx * dx + fy * dy)
        c = fx * fx + fy * fy - self.r * self.r
        disc = b * b - 4 * c
        if disc < 0:
            return None
        t = (-b - math.sqrt(disc)) / 2
        return t if t > 0 else None


class Box:
    """축이 임의로 회전한 사각형 (중심, 반폭, 반높이, yaw)."""

    def __init__(self, cx, cy, hx, hy, yaw, tag=''):
        self.cx, self.cy, self.hx, self.hy, self.tag = cx, cy, hx, hy, tag
        self.c, self.s = math.cos(yaw), math.sin(yaw)

    def ray_hit(self, ox, oy, dx, dy):
        lx = (ox - self.cx) * self.c + (oy - self.cy) * self.s
        ly = -(ox - self.cx) * self.s + (oy - self.cy) * self.c
        ldx = dx * self.c + dy * self.s
        ldy = -dx * self.s + dy * self.c
        tmin, tmax = -math.inf, math.inf
        for p, d, h in ((lx, ldx, self.hx), (ly, ldy, self.hy)):
            if abs(d) < 1e-9:
                if abs(p) > h:
                    return None
                continue
            t1, t2 = (-h - p) / d, (h - p) / d
            if t1 > t2:
                t1, t2 = t2, t1
            tmin, tmax = max(tmin, t1), min(tmax, t2)
            if tmin > tmax:
                return None
        return tmin if tmin > 0 else None


# 공식 월드 모델 이름 → (반지름, 색) : 가상 카메라는 색이 있는 것만 본다
HAEYANG_RADIUS = {'gate': 0.75, 'obs_gate': 0.75, 'goal_gate': 0.75, 'wp': 0.5, 'search': 0.6, 'dome': 0.9, 'pillar': 0.7}


class VirtualSensorsNode(Node):
    def __init__(self):
        super().__init__('virtual_sensors_node')
        d = self.declare_parameter
        d('world', 'haeyangnuri')
        d('world_file', '')
        d('emulate_lidar', True)
        d('emulate_camera', True)
        d('num_bins', 72)
        d('max_range', 40.0)
        d('min_range', 0.3)
        d('range_noise', 0.05)
        d('rate_hz', 10.0)
        d('camera_max_range', 30.0)
        d('cam_z', 1.6)
        d('cam_pitch', 0.0)
        # usv_course (초기 자체 코스) 용
        d('pier_origin', [-548.0, 190.0, 3.14159])
        d('dock_origin', [-480.0, 190.0, 1.0])
        d('dock_bay_y', [3.0, 9.0, 15.0])
        d('dock_placard_x', 5.75)
        d('placards', ['red:circle', 'green:triangle', 'blue:cross'])
        # haeyangnuri 용 도크 (요구조건 3-3 절)
        d('dock_bay_x', [-8.6, 0.0, 8.6])
        d('dock_placards', ['blue:square', 'green:circle', 'red:triangle'])
        d('dock_entrance_y', 22.5)
        d('dock_back_y', 29.8)

        g = lambda n: self.get_parameter(n).value  # noqa: E731
        self.world = g('world')
        self.n = g('num_bins')
        self.max_r, self.min_r, self.noise = g('max_range'), g('min_range'), g('range_noise')
        self.cam_range, self.cam_z, self.cam_pitch = g('camera_max_range'), g('cam_z'), g('cam_pitch')
        self.rnd = random.Random(7)
        self.pose = None

        self.obstacles = []      # Circle / Box
        self.targets = []        # (x, y, nx, ny, color, shape, height)  — 가상 카메라가 보는 것
        if self.world == 'haeyangnuri':
            self.build_haeyang(g('world_file'), g('dock_bay_x'), g('dock_placards'), g('dock_entrance_y'), g('dock_back_y'))
        else:
            self.build_usv_course(g('world_file'), g('pier_origin'), g('dock_origin'), g('dock_bay_y'), g('dock_placard_x'), g('placards'))
        self.get_logger().warn(f'가상 센서 사용 (world={self.world}): 장애물 {len(self.obstacles)}개, 시각 표적 {len(self.targets)}개. '
                               f'LiDAR={g("emulate_lidar")} 카메라={g("emulate_camera")}')

        self.pub_scan = self.create_publisher(LaserScan, '/usv/scan', 10) if g('emulate_lidar') else None
        self.pub_plac = self.create_publisher(String, '/usv/placards', 10) if g('emulate_camera') else None
        self.create_subscription(Odometry, '/usv/odom', self.on_odom, 10)
        self.create_timer(1.0 / g('rate_hz'), self.step)

    # ---------- 월드 구성: haeyangnuri ----------
    def build_haeyang(self, path, bay_x, placards, entry_y, back_y):
        try:
            xml = open(path, encoding='utf-8').read()
        except OSError as e:
            self.get_logger().error(f'월드 파일을 열 수 없음: {e}')
            xml = ''
        world = xml.split('<world', 1)[1] if '<world' in xml else ''
        for m in re.finditer(r'<model name="([^"]*)">(.*?)</model>', world, re.S):
            name, body = m.group(1), m.group(2)
            p = re.search(r'<pose>([^<]*)</pose>', body)
            pose = [float(v) for v in p.group(1).split()] if p else None
            kind = re.sub(r'\d.*$', '', name.split('_')[0]) if not name.startswith(('obs_gate', 'goal_gate')) else name.rsplit('_', 1)[0]
            if name.startswith('barrier'):
                lp = re.search(r'<link[^>]*>.*?<pose>([^<]*)</pose>', body, re.S)
                if lp:
                    v = [float(t) for t in lp.group(1).split()]
                    self.obstacles.append(Box(v[0], v[1], 11.0, 0.45, v[5], name))     # 22 x 0.9 m
                continue
            if name == 'haeyang_dock':
                hx = 13.2
                self.obstacles.append(Box(0.0, back_y, hx, 0.3, 0.0, 'dock_back'))
                for wx in (-hx, -4.3, 4.3, hx):
                    self.obstacles.append(Box(wx, (entry_y + back_y) / 2, 0.3, (back_y - entry_y) / 2, 0.0, 'dock_wall'))
                continue
            if pose is None:
                continue
            x, y = pose[0], pose[1]
            if kind in HAEYANG_RADIUS:
                self.obstacles.append(Circle(x, y, HAEYANG_RADIUS[kind], name))
                color = name.split('_')[-1]
                if color in ('red', 'green', 'yellow'):
                    shape = 'ball' if 'gate' in name else 'buoy'
                    self.targets.append((x, y, None, None, color, shape, 1.0 if 'search' in name else 0.5))
        # 도크 표식: 베이 위 기둥, 중심 높이 1.2 m, 남쪽(입구) 을 향함
        for bx, spec in zip(bay_x, placards):
            color, shape = spec.split(':')
            self.targets.append((bx, back_y, 0.0, -1.0, color, shape, 1.2))

    # ---------- 월드 구성: usv_course ----------
    def build_usv_course(self, path, pier, dock, bay_y, placard_x, placards):
        try:
            xml = open(path, encoding='utf-8').read()
        except OSError:
            xml = ''
        for m in re.finditer(r'<name>buoy_[^<]*</name>\s*<pose>([-\d.]+) ([-\d.]+) ', xml):
            self.obstacles.append(Circle(float(m.group(1)), float(m.group(2)), 0.4))
        for origin in (pier, dock):
            ox, oy, yaw = origin
            c, s = math.cos(yaw), math.sin(yaw)

            def add(xm, ym, hx, hy):
                self.obstacles.append(Box(ox + xm * c - ym * s, oy + xm * s + ym * c, hx, hy, yaw))
            for ym in (0, 6, 12, 18):
                add(2.0, ym, 3.0, 1.0)
            add(6.0, 9.0, 1.0, 10.0)
        ox, oy, yaw = dock
        c, s = math.cos(yaw), math.sin(yaw)
        for by, spec in zip(bay_y, placards):
            color, shape = spec.split(':')
            self.targets.append((ox + placard_x * c - by * s, oy + placard_x * s + by * c, -c, -s, color, shape, 1.5))

    # ---------- 콜백 ----------
    def on_odom(self, msg: Odometry):
        p, q = msg.pose.pose.position, msg.pose.pose.orientation
        self.pose = (p.x, p.y, yaw_from_quaternion(q.x, q.y, q.z, q.w), msg.header.stamp)

    def step(self):
        if self.pose is None:
            return
        x, y, yaw, stamp = self.pose
        if self.pub_scan:
            self.pub_scan.publish(self.make_scan(x, y, yaw, stamp))
        if self.pub_plac:
            self.pub_plac.publish(self.make_placards(x, y, yaw, stamp))

    # ---------- 가상 LiDAR ----------
    def make_scan(self, x, y, yaw, stamp):
        ranges = []
        for i in range(self.n):
            a = -math.pi + i * 2 * math.pi / self.n
            dx, dy = math.cos(yaw + a), math.sin(yaw + a)
            best = self.max_r + 1.0
            for ob in self.obstacles:
                t = ob.ray_hit(x, y, dx, dy)
                if t is not None and self.min_r < t < best:
                    best = t
            if best <= self.max_r:
                best += self.rnd.gauss(0.0, self.noise)
            ranges.append(float(best))
        scan = LaserScan()
        scan.header.stamp = stamp
        scan.header.frame_id = 'wamv/base_link'
        scan.angle_min = -math.pi
        scan.angle_max = math.pi - 2 * math.pi / self.n
        scan.angle_increment = 2 * math.pi / self.n
        scan.range_min, scan.range_max = float(self.min_r), float(self.max_r)
        scan.ranges = ranges
        return scan

    # ---------- 가상 카메라 ----------
    def make_placards(self, x, y, yaw, stamp):
        fx = (CAM_W / 2) / math.tan(CAM_HFOV / 2)
        dets = []
        for px, py, nx, ny, color, shape, h in self.targets:
            vx, vy = x - px, y - py
            dist = math.hypot(vx, vy)
            if dist > self.cam_range or dist < 1.0:
                continue
            if nx is not None and (vx * nx + vy * ny) / max(dist, 1e-6) < 0.3:
                continue                           # 표식 뒷면/측면
            bearing = wrap_angle(math.atan2(py - y, px - x) - yaw)
            if abs(bearing) > CAM_HFOV / 2 - 0.02:
                continue
            cx = CAM_W / 2 - fx * math.tan(bearing)
            elev = math.atan2(h - self.cam_z, dist) + self.cam_pitch
            cy = CAM_H / 2 - fx * math.tan(elev)
            if not (0 <= cy <= CAM_H):
                continue
            size = 0.5 if shape not in ('ball', 'buoy') else 1.2
            area = (size * fx / dist) * (size * fx / dist) * 0.7
            dets.append({'shape': shape, 'color': color, 'cx': round(cx, 1), 'cy': round(cy, 1),
                         'area': round(area, 1), 'range': round(dist, 1), 'bearing_deg': round(math.degrees(bearing), 1)})
        msg = String()
        msg.data = json.dumps({'stamp': stamp.sec + stamp.nanosec * 1e-9, 'width': CAM_W, 'height': CAM_H,
                               'detections': dets, 'virtual': True})
        return msg


def main():
    rclpy.init()
    node = VirtualSensorsNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
