"""인지 요약 브리지: Simulink 가 받기 쉬운 숫자 토픽으로 인지 결과를 요약해 발행한다 (autonomy:=false 모드).

  /usv/scan (LaserScan) ──▶ /usv/percep/front_min   [m]   정면 ±15° 최소 거리
                        ──▶ /usv/percep/avoid_rel   [rad] 목표 방위(/usv/percep/goal_rel 입력)에 대해 VFH 가 고른 진행 방위 (선체 기준)
                        ──▶ /usv/percep/avoid_clear [m]   그 방향 여유 거리와 전방 ±60° 최소 거리 중 작은 값 (감속 기준)
  /usv/placards (JSON) ──▶ /usv/percep/bay          [1..3] 지정 표식이 보이는 베이 (투표 최다), 0 = 미식별

Simulink 는 /usv/percep/goal_rel (std_msgs/Float64, 선체 기준 목표 방위 rad) 을 발행해 회피 후보 계산의 기준을 준다.
회피기(avoid.py)는 파이썬 미션 노드와 같은 것 — 유도 결정(어느 점으로 갈지·언제 전환할지)은 Simulink/Stateflow 가 한다.
"""
import json
import math

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Float64, String

from .avoid import ObstacleAvoider

CAM_HFOV = 1.3962634


class PercepBridge(Node):
    def __init__(self):
        super().__init__('percep_bridge_node')
        d = self.declare_parameter
        d('avoid_lookahead', 12.0); d('avoid_half_width', 2.4); d('avoid_slow_distance', 8.0); d('avoid_danger_distance', 5.0)
        d('dock_bay_x', [-8.6, 0.0, 8.6]); d('dock_back_y', 29.8); d('dock_target_shape', 'circle'); d('dock_target_color', 'green')
        g = lambda n: self.get_parameter(n).value  # noqa: E731
        self.avoider = ObstacleAvoider(g('avoid_lookahead'), g('avoid_half_width'), g('avoid_slow_distance'), g('avoid_danger_distance'))
        self.bay_x, self.back_y = g('dock_bay_x'), g('dock_back_y')
        self.target = (g('dock_target_shape'), g('dock_target_color'))
        self.goal_rel = 0.0; self.pose = None; self.votes = {}
        self.pub = {n: self.create_publisher(Float64, f'/usv/percep/{n}', 10) for n in ('front_min', 'avoid_rel', 'avoid_clear', 'bay')}
        self.create_subscription(Float64, '/usv/percep/goal_rel', lambda m: setattr(self, 'goal_rel', m.data), 10)
        self.create_subscription(LaserScan, '/usv/scan', self.on_scan, 10)
        self.create_subscription(String, '/usv/placards', self.on_plac, 10)
        from nav_msgs.msg import Odometry
        from .geo import yaw_from_quaternion
        self._yaw = yaw_from_quaternion
        self.create_subscription(Odometry, '/usv/odom', self.on_odom, 10)
        self.get_logger().info('percep_bridge_node 시작 (/usv/scan, /usv/placards → /usv/percep/*)')

    def on_odom(self, m):
        p, q = m.pose.pose.position, m.pose.pose.orientation
        self.pose = (p.x, p.y, self._yaw(q.x, q.y, q.z, q.w))

    def on_scan(self, scan):
        th, clear = self.avoider.choose(scan, self.goal_rel)
        # avoid_clear 는 미션 노드의 감속 기준과 같게 "고른 방향 여유" 와 "전방 ±60° 최소 거리" 중 작은 값으로 낸다
        out = {'front_min': self.avoider.front_min(scan), 'avoid_rel': th,
               'avoid_clear': min(clear, self.avoider.front_min(scan, 60.0), 99.0)}
        for k, v in out.items():
            msg = Float64(); msg.data = float(v); self.pub[k].publish(msg)

    def on_plac(self, m):
        if self.pose is None:
            return
        plac = json.loads(m.data)
        w = plac['width']; fx = (w / 2) / math.tan(CAM_HFOV / 2)
        pred = []
        for i, bx in enumerate(self.bay_x):
            b = math.atan2(self.back_y - self.pose[1], bx - self.pose[0]) - self.pose[2]
            b = math.atan2(math.sin(b), math.cos(b))
            pred.append((i + 1, w / 2 - fx * math.tan(b)))
        for det in plac['detections']:
            if (det['shape'], det['color']) != self.target:
                continue
            bay, err = min(((b, abs(det['cx'] - px)) for b, px in pred), key=lambda t: t[1])
            if err < 120:
                self.votes[bay] = self.votes.get(bay, 0) + 1
        msg = Float64()
        msg.data = float(max(self.votes, key=self.votes.get)) if sum(self.votes.values()) >= 10 else 0.0
        self.pub['bay'].publish(msg)


def main():
    rclpy.init()
    node = PercepBridge()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node(); rclpy.try_shutdown()


if __name__ == '__main__':
    main()
