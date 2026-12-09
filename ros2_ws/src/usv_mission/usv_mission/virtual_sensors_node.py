"""가상 센서 노드 (개발 PC 제약에 따른 대체 인지 입력).

개발 환경(Mac, Docker, GPU 없음)에서는 Gazebo 의 GPU LiDAR/카메라를 소프트웨어 렌더링으로 돌리면
시뮬레이션이 실시간의 1/10 이하로 떨어지거나 멈춘다. 그래서 이 노드는 월드 파일의 장애물 배치와
GPS/IMU 로 추정한 자선 위치(/usv/odom)로부터 LiDAR·카메라 출력을 **기하학적으로 합성**한다.

 - 가상 LiDAR  : 선체 기준 5° 간격 72 빔 레이캐스팅(부표=원, 도크/부두 블록=사각형) → LaserScan /usv/scan
                 lidar_node 와 동일한 메시지 형식이므로 mission_node 는 어느 쪽이든 그대로 동작한다.
 - 가상 카메라  : 도크 표식(위치·법선·형상·색)을 핀홀 투영해 camera_node 와 같은 JSON 을 /usv/placards 로 발행.
                 시야각 80°, 유효 거리, 표식이 카메라를 향하고 있는지(법선 내적)를 검사한다.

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
PLACARD_HEIGHT = 1.5      # 표식 중심 높이(m), 카메라 높이 ~1.9 m, 피치 -15°
CAM_Z, CAM_PITCH = 1.9, math.radians(15)


class Circle:
    def __init__(self, x, y, r):
        self.x, self.y, self.r = x, y, r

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

    def __init__(self, cx, cy, hx, hy, yaw):
        self.cx, self.cy, self.hx, self.hy = cx, cy, hx, hy
        self.c, self.s = math.cos(yaw), math.sin(yaw)

    def ray_hit(self, ox, oy, dx, dy):
        # 박스 로컬 좌표로 변환 후 slab 교차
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


class VirtualSensorsNode(Node):
    def __init__(self):
        super().__init__('virtual_sensors_node')
        d = self.declare_parameter
        d('world_file', '')
        d('emulate_lidar', True)
        d('emulate_camera', True)
        d('num_bins', 72)
        d('max_range', 40.0)
        d('min_range', 0.3)      # 실제 LiDAR 와 달리 선체 반사가 없으므로 근접 장애물도 그대로 본다
        d('range_noise', 0.05)
        d('rate_hz', 10.0)
        d('pier_origin', [-548.0, 190.0, 3.14159])
        d('dock_origin', [-480.0, 190.0, 1.0])
        d('dock_bay_y', [3.0, 9.0, 15.0])
        d('dock_placard_x', 5.75)
        d('placards', ['red:circle', 'green:triangle', 'blue:cross'])   # 베이1,2,3
        d('camera_max_range', 35.0)

        g = lambda n: self.get_parameter(n).value  # noqa: E731
        self.n = g('num_bins')
        self.max_r, self.min_r, self.noise = g('max_range'), g('min_range'), g('range_noise')
        self.dock = g('dock_origin')
        self.bay_y, self.placard_x = g('dock_bay_y'), g('dock_placard_x')
        self.placard_spec = [tuple(p.split(':')) for p in g('placards')]
        self.cam_range = g('camera_max_range')
        self.pose = None
        self.rnd = random.Random(7)

        self.obstacles = []
        self.obstacles += self.load_buoys(g('world_file'))
        self.obstacles += self.dock_blocks(g('pier_origin'))
        self.obstacles += self.dock_blocks(self.dock)
        self.get_logger().warn(f'가상 센서 사용: 장애물 {len(self.obstacles)}개 (부표/부두/도크). '
                               f'LiDAR={g("emulate_lidar")} 카메라={g("emulate_camera")}')

        self.pub_scan = self.create_publisher(LaserScan, '/usv/scan', 10) if g('emulate_lidar') else None
        self.pub_plac = self.create_publisher(String, '/usv/placards', 10) if g('emulate_camera') else None
        self.create_subscription(Odometry, '/usv/odom', self.on_odom, 10)
        self.create_timer(1.0 / g('rate_hz'), self.step)

    # ---------- 장애물 구성 ----------
    def load_buoys(self, path):
        out = []
        if not path:
            return out
        try:
            xml = open(path, encoding='utf-8').read()
        except OSError as e:
            self.get_logger().error(f'월드 파일을 열 수 없음: {e}')
            return out
        for m in re.finditer(r'<name>buoy_[^<]*</name>\s*<pose>([-\d.]+) ([-\d.]+) ', xml):
            out.append(Circle(float(m.group(1)), float(m.group(2)), 0.4))
        return out

    @staticmethod
    def dock_blocks(origin):
        """dock_2022_base: 2x2 블록이 x=0,2,4 (y=0,6,12,18) 와 x=6 (y=0..18, 2 간격)에 놓인다."""
        ox, oy, yaw = origin
        c, s = math.cos(yaw), math.sin(yaw)
        blocks = []

        def add(xm, ym, hx, hy):
            blocks.append(Box(ox + xm * c - ym * s, oy + xm * s + ym * c, hx, hy, yaw))
        for ym in (0, 6, 12, 18):
            add(2.0, ym, 3.0, 1.0)        # 핑거: x∈[-1,5] 를 한 덩어리로
        add(6.0, 9.0, 1.0, 10.0)          # 뒷벽: x∈[5,7], y∈[-1,19]
        return blocks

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
        ox, oy, dyaw = self.dock
        c, s = math.cos(dyaw), math.sin(dyaw)
        fx = (CAM_W / 2) / math.tan(CAM_HFOV / 2)
        fy = fx
        dets = []
        for (color, shape), by in zip(self.placard_spec, self.bay_y):
            px, py = ox + self.placard_x * c - by * s, oy + self.placard_x * s + by * c
            nx, ny = -c, -s                        # 표식 법선: 도크 -x 방향(베이 입구 쪽)
            vx, vy = x - px, y - py
            dist = math.hypot(vx, vy)
            if dist > self.cam_range or (vx * nx + vy * ny) / max(dist, 1e-6) < 0.3:
                continue                           # 멀거나 표식 뒷면/측면
            bearing = wrap_angle(math.atan2(py - y, px - x) - yaw)
            if abs(bearing) > CAM_HFOV / 2 - 0.02:
                continue
            cx = CAM_W / 2 - fx * math.tan(bearing)
            elev = math.atan2(PLACARD_HEIGHT - CAM_Z, dist) + CAM_PITCH
            cy = CAM_H / 2 - fy * math.tan(elev)
            if not (0 <= cy <= CAM_H):
                continue
            # 0.5 x 0.67 m 표식의 화면 면적 (대략)
            area = (0.5 * fx / dist) * (0.67 * fy / dist) * 0.7
            dets.append({'shape': shape, 'color': color, 'cx': round(cx, 1), 'cy': round(cy, 1),
                         'area': round(area, 1)})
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
