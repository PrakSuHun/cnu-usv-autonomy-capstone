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
        # 3 추진기(선수추진기) — 횡속도 명령(Twist.linear.y) 을 선수 추력 + 선미 방위각 횡추력으로 배분
        self.declare_parameter('use_bow', False)
        self.declare_parameter('kp_sway', 500.0)
        self.declare_parameter('kff_sway', 150.0)
        self.declare_parameter('max_bow', 400.0)
        self.declare_parameter('stern_sway', False)

        p = lambda n: self.get_parameter(n).value  # noqa: E731
        self.x_u, self.x_uu = p('x_u'), p('x_uu')
        self.kp_v, self.ki_v, self.i_lim = p('kp_v'), p('ki_v'), p('i_limit')
        self.kp_r, self.kff_r = p('kp_r'), p('kff_r')
        self.max_t, self.max_d = p('max_thrust'), p('max_diff')
        self.timeout = p('cmd_timeout')
        self.dt = 1.0 / p('rate_hz')
        self.use_bow = p('use_bow')
        self.kp_sway, self.kff_sway, self.max_bow = p('kp_sway'), p('kff_sway'), p('max_bow')
        self.stern_sway = p('stern_sway')

        self.v = 0.0
        self.vy = 0.0
        self.r = 0.0
        self.v_des = 0.0
        self.vy_des = 0.0
        self.r_des = 0.0
        self.i_term = 0.0
        self.last_cmd_time = None
        self.az_l = self.az_r = 0.0   # 선미 추진기 방위각 [rad] (0 = 전진, +pi/2 = 좌현 횡추력)

        self.pub_l = self.create_publisher(Float64, '/wamv/thrusters/left/thrust', 10)
        self.pub_r = self.create_publisher(Float64, '/wamv/thrusters/right/thrust', 10)
        self.pub_b = self.create_publisher(Float64, '/wamv/thrusters/bow/thrust', 10)
        self.pub_lpos = self.create_publisher(Float64, '/wamv/thrusters/left/pos', 10)
        self.pub_rpos = self.create_publisher(Float64, '/wamv/thrusters/right/pos', 10)
        self.create_subscription(Odometry, '/usv/odom', self.on_odom, 10)
        self.create_subscription(Twist, '/usv/cmd', self.on_cmd, 10)
        self.create_timer(self.dt, self.step)
        self.get_logger().info('controller_node 시작 (/usv/cmd → thrusters)')

    def on_odom(self, msg: Odometry):
        self.v = msg.twist.twist.linear.x
        self.vy = msg.twist.twist.linear.y
        self.r = msg.twist.twist.angular.z

    def on_cmd(self, msg: Twist):
        self.v_des = msg.linear.x
        self.vy_des = msg.linear.y if self.use_bow else 0.0
        self.r_des = msg.angular.z
        self.last_cmd_time = self.get_clock().now()

    def step(self):
        now = self.get_clock().now()
        if self.last_cmd_time is None or \
                (now - self.last_cmd_time).nanoseconds * 1e-9 > self.timeout:
            self.i_term = 0.0
            self._publish(0.0, 0.0, 0.0)
            return

        # 전진 성분: 항력 피드포워드 + PI, 선회 성분: 차동 추력 (아래 공통)
        v_err = self.v_des - self.v
        self.i_term = clamp(self.i_term + self.ki_v * v_err * self.dt, -self.i_lim, self.i_lim)
        ff = self.x_u * self.v_des + self.x_uu * self.v_des * abs(self.v_des)
        t_common = 0.5 * ff + self.kp_v * v_err + self.i_term
        if abs(self.v_des) < 1e-3 and abs(self.v) < 0.15:
            self.i_term = 0.0
        t_diff = clamp(self.kff_r * self.r_des + self.kp_r * (self.r_des - self.r), -self.max_d, self.max_d)
        fwd_l = clamp(t_common - t_diff, -self.max_t, self.max_t)
        fwd_r = clamp(t_common + t_diff, -self.max_t, self.max_t)

        # 횡 성분(옆걸음·위치유지): 선수추진기 F_b 와 선미 추진기 방위각 횡추력 F_s 로 모멘트를 상쇄
        # (F_b·0.75 = F_s·2.37 → F_s ≈ 0.32·F_b). 선미 추진기는 전진·횡 성분을 벡터 합성해 방위각을 돌린다.
        if self.use_bow and abs(self.vy_des) > 0.02:
            f_lat = clamp(self.kff_sway * self.vy_des + self.kp_sway * (self.vy_des - self.vy),
                          -self.max_bow * 1.3, self.max_bow * 1.3)
            if self.stern_sway:
                # 선미 추진기도 횡으로 돌려 모멘트를 상쇄 (방위각 회전 지연 때문에 과도 응답이 생길 수 있음)
                f_bow = clamp(f_lat / 1.32, -self.max_bow, self.max_bow)
                f_each = 0.32 * f_bow / 2.0                       # 선미 한 쪽당 횡추력 (+ = 좌현)
                self.az_l = math.atan2(f_each, fwd_l) if abs(fwd_l) + abs(f_each) > 1e-6 else 0.0
                self.az_r = math.atan2(f_each, fwd_r) if abs(fwd_r) + abs(f_each) > 1e-6 else 0.0
                left = clamp(math.hypot(fwd_l, f_each), 0.0, self.max_t)
                right = clamp(math.hypot(fwd_r, f_each), 0.0, self.max_t)
            else:
                # 선수추진기만 횡추력. 선수추진기가 만드는 요 모멘트는 선회율 제어(차동 추력 t_diff)가 상쇄한다
                f_bow = clamp(f_lat, -self.max_bow, self.max_bow)
                self.az_l = self.az_r = 0.0
                left, right = fwd_l, fwd_r
            self._publish(left, right, -f_bow)     # bow 는 +지령이 우현(-y) 이므로 부호 반전
            return
        self.az_l = self.az_r = 0.0
        self._publish(fwd_l, fwd_r, 0.0)
        return

    def _publish(self, left, right, bow=0.0):
        ml, mr, mb, pl, pr = Float64(), Float64(), Float64(), Float64(), Float64()
        ml.data, mr.data, mb.data = float(left), float(right), float(bow)
        pl.data, pr.data = float(self.az_l), float(self.az_r)
        self.pub_l.publish(ml)
        self.pub_r.publish(mr)
        if self.use_bow:
            self.pub_b.publish(mb)
            self.pub_lpos.publish(pl)
            self.pub_rpos.publish(pr)


def main():
    rclpy.init()
    node = ControllerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node._publish(0.0, 0.0, 0.0)
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
