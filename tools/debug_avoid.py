#!/usr/bin/env python3
"""기록된 포즈를 가상 LiDAR → 회피기에 다시 넣어 선택 방향을 재현한다 (디버그용).

  python3 tools/debug_avoid.py output/record_xxx_status.csv [부표 x] [부표 y]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ros2_ws', 'src', 'usv_mission'))
from plot_run import buoy_positions, load  # noqa: E402
from usv_mission.mission_node import ObstacleAvoider  # noqa: E402
from usv_mission.virtual_sensors_node import Circle  # noqa: E402
from sensor_msgs.msg import LaserScan  # noqa: E402

WP = [(-541, 194), (-535, 208), (-533, 225), (-512, 214)]


def make_scan(buoys, x, y, yaw, n=72):
    rs = []
    for i in range(n):
        a = -math.pi + i * 2 * math.pi / n
        dx, dy = math.cos(yaw + a), math.sin(yaw + a)
        best = 41.0
        for b in buoys:
            t = b.ray_hit(x, y, dx, dy)
            if t is not None and 2.0 < t < best:
                best = t
        rs.append(best)
    s = LaserScan()
    s.angle_min, s.angle_increment, s.range_min, s.range_max = -math.pi, 2 * math.pi / n, 2.0, 40.0
    s.ranges = rs
    return s


def wrap(a):
    return math.atan2(math.sin(a), math.cos(a))


def main(path, bx, by):
    buoys = [Circle(x, y, 0.4) for x, y in buoy_positions()]
    av = ObstacleAvoider(14.0, 2.8, 10.0, 7.0)
    for r in load(path):
        if r['state'] != 'TRANSIT':
            continue
        d = math.hypot(r['x'] - bx, r['y'] - by)
        if d > 10:
            continue
        yaw = math.radians(r['yaw_deg'])
        g = WP[min(int(r.get('wp_idx', 0)), len(WP) - 1)]
        gb = wrap(math.atan2(g[1] - r['y'], g[0] - r['x']) - yaw)
        s = make_scan(buoys, r['x'], r['y'], yaw)
        th, clear = av.choose(s, gb)
        bb = math.degrees(wrap(math.atan2(by - r['y'], bx - r['x']) - yaw))
        print('t=%4.0f pos=(%.1f,%.1f) yaw=%4.0f | buoy d=%4.1f bearing=%4.0f | goal=%4.0f -> th=%4.0f clear=%5.1f front=%5.1f'
              % (r['elapsed'], r['x'], r['y'], r['yaw_deg'], d, bb, math.degrees(gb), math.degrees(th), clear, av.front_min(s)))


if __name__ == '__main__':
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else -531.71, float(sys.argv[3]) if len(sys.argv) > 3 else 204.47)
