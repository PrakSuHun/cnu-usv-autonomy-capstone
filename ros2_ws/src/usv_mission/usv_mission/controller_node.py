"""제어 노드: 속도·선회율 명령(/usv/cmd, Twist) → 좌/우 추진기 추력(N).

Simulink 로 그리면 아래 블록도와 같다.
   v_des ──┐ (피드포워드: 항력 모델 X_u·v + X_uu·v|v|) ──┐
   v      ─┴─ PI ─────────────────────────────────────────┼──▶ T_common ─┐
   r_des ──┐                                              │              ├─▶ T_left  = T_common − T_diff
   r      ─┴─ P (+피드포워드) ──▶ T_diff ──────────────────┘              └─▶ T_right = T_common + T_diff
 - v: 전진속도(m/s, /usv/odom twist.linear.x), r: 선회각속도(rad/s, IMU)
 - 추력 명령은 ±max_thrust 로 포화, 명령이 끊기면(cmd_timeout) 0 N 으로 정지
"""
import math

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from std_msgs.msg import Float64

from .geo import clamp


class ControllerNode(Node):
    def __init__(self):
        super().__init__('controller_node')
        # WAM-V 항력 계수 (vrx wamv_gazebo_thruster_config.xacro 와 동일)
        self.declare_parameter('x_u', 51.3)
        self.declare_parameter('x_uu', 72.4)
        self.declare_parameter('kp_v', 250.0)
        self.declare_parameter('ki_v', 40.0)
        self.declare_parameter('i_limit', 400.0)
        self.declare_parameter('kp_r', 900.0)
        self.declare_parameter('kff_r', 300.0)
        self.declare_parameter('max_thrust', 1200.0)
        self.declare_parameter('max_diff', 800.0)
        self.declare_parameter('rate_hz', 20.0)
        self.declare_parameter('cmd_timeout', 1.0)

        p = lambda n: self.get_parameter(n).value  # noqa: E731
        self.x_u, self.x_uu = p('x_u'), p('x_uu')
        self.kp_v, self.ki_v, self.i_lim = p('kp_v'), p('ki_v'), p('i_limit')
        self.kp_r, self.kff_r = p('kp_r'), p('kff_r')
        self.max_t, self.max_d = p('max_thrust'), p('max_diff')
        self.timeout = p('cmd_timeout')
        self.dt = 1.0 / p('rate_hz')

        self.v = 0.0
        self.r = 0.0
        self.v_des = 0.0
        self.r_des = 0.0
        self.i_term = 0.0
        self.last_cmd_time = None

        self.pub_l = self.create_publisher(Float64, '/wamv/thrusters/left/thrust', 10)
        self.pub_r = self.create_publisher(Float64, '/wamv/thrusters/right/thrust', 10)
        self.create_subscription(Odometry, '/usv/odom', self.on_odom, 10)
        self.create_subscription(Twist, '/usv/cmd', self.on_cmd, 10)
        self.create_timer(self.dt, self.step)
        self.get_logger().info('controller_node 시작 (/usv/cmd → thrusters)')

    def on_odom(self, msg: Odometry):
        self.v = msg.twist.twist.linear.x
        self.r = msg.twist.twist.angular.z

    def on_cmd(self, msg: Twist):
        self.v_des = msg.linear.x
        self.r_des = msg.angular.z
        self.last_cmd_time = self.get_clock().now()

    def step(self):
        now = self.get_clock().now()
        if self.last_cmd_time is None or \
                (now - self.last_cmd_time).nanoseconds * 1e-9 > self.timeout:
            self.i_term = 0.0
            self._publish(0.0, 0.0)
            return

        # 전진: 항력 피드포워드 + PI
        v_err = self.v_des - self.v
        self.i_term = clamp(self.i_term + self.ki_v * v_err * self.dt, -self.i_lim, self.i_lim)
        ff = self.x_u * self.v_des + self.x_uu * self.v_des * abs(self.v_des)
        t_common = 0.5 * ff + self.kp_v * v_err + self.i_term
        if abs(self.v_des) < 1e-3 and abs(self.v) < 0.15:
            self.i_term = 0.0   # 정지 명령 중 적분 누적 방지
        # 선회: P + 피드포워드, 차동 추력
        t_diff = clamp(self.kff_r * self.r_des + self.kp_r * (self.r_des - self.r),
                       -self.max_d, self.max_d)

        left = clamp(t_common - t_diff, -self.max_t, self.max_t)
        right = clamp(t_common + t_diff, -self.max_t, self.max_t)
        self._publish(left, right)

    def _publish(self, left, right):
        ml, mr = Float64(), Float64()
        ml.data, mr.data = float(left), float(right)
        self.pub_l.publish(ml)
        self.pub_r.publish(mr)


def main():
    rclpy.init()
    node = ControllerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node._publish(0.0, 0.0)
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
