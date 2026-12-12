"""측위 노드: GPS(NavSatFix) + IMU → 월드 ENU 좌표의 Odometry(/usv/odom).

- 위치: GPS 위경도를 월드 원점 기준 ENU로 변환 (geo.EnuConverter)
- 헤딩: IMU 쿼터니언의 yaw (x축=동쪽 기준, 반시계 양수)
- 속도: 위치 차분을 선체 전진축으로 투영한 전진속도(surge), IMU 각속도 z
"""
import math

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu, NavSatFix
from nav_msgs.msg import Odometry

from .geo import EnuConverter, yaw_from_quaternion


class LocalizationNode(Node):
    def __init__(self):
        super().__init__('localization_node')
        self.declare_parameter('origin_lat', -33.724223)   # sydney_regatta 월드 원점
        self.declare_parameter('origin_lon', 150.679736)
        self.declare_parameter('gps_topic', '/wamv/sensors/gps/gps/fix')
        self.declare_parameter('imu_topic', '/wamv/sensors/imu/imu/data')
        self.declare_parameter('speed_filter_alpha', 0.3)
        self.declare_parameter('gps_antenna_x', 0.0)   # 안테나가 선체 중심 뒤에 있으면 음수 (예: -0.85)

        self.enu = EnuConverter(
            self.get_parameter('origin_lat').value,
            self.get_parameter('origin_lon').value)
        self.alpha = self.get_parameter('speed_filter_alpha').value
        self.ant_x = self.get_parameter('gps_antenna_x').value

        self.yaw = None
        self.yaw_rate = 0.0
        self.quat = None
        self.prev = None          # (t, x, y)
        self.surge = 0.0
        self.sway = 0.0

        self.pub = self.create_publisher(Odometry, '/usv/odom', 10)
        self.create_subscription(Imu, self.get_parameter('imu_topic').value,
                                 self.on_imu, qos_profile_sensor_data)
        self.create_subscription(NavSatFix, self.get_parameter('gps_topic').value,
                                 self.on_gps, qos_profile_sensor_data)
        self.get_logger().info('localization_node 시작 (GPS+IMU → /usv/odom)')

    def on_imu(self, msg: Imu):
        q = msg.orientation
        self.quat = q
        self.yaw = yaw_from_quaternion(q.x, q.y, q.z, q.w)
        self.yaw_rate = msg.angular_velocity.z

    def on_gps(self, msg: NavSatFix):
        if self.yaw is None:
            return
        x, y, _ = self.enu.to_enu(msg.latitude, msg.longitude, msg.altitude)
        # 안테나 오프셋 보정: 안테나 위치 = 선체 중심 + ant_x·(선수 방향) → 중심 = 안테나 − ant_x·(선수 방향)
        x -= self.ant_x * math.cos(self.yaw)
        y -= self.ant_x * math.sin(self.yaw)
        t = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
        if self.prev is not None:
            dt = t - self.prev[0]
            if 1e-3 < dt < 1.0:
                vx = (x - self.prev[1]) / dt
                vy = (y - self.prev[2]) / dt
                c, s = math.cos(self.yaw), math.sin(self.yaw)
                surge = vx * c + vy * s
                sway = -vx * s + vy * c
                self.surge += self.alpha * (surge - self.surge)
                self.sway += self.alpha * (sway - self.sway)
        self.prev = (t, x, y)

        odom = Odometry()
        odom.header.stamp = msg.header.stamp
        odom.header.frame_id = 'world'
        odom.child_frame_id = 'wamv/base_link'
        odom.pose.pose.position.x = x
        odom.pose.pose.position.y = y
        odom.pose.pose.position.z = 0.0
        odom.pose.pose.orientation = self.quat
        odom.twist.twist.linear.x = self.surge
        odom.twist.twist.linear.y = self.sway
        odom.twist.twist.angular.z = self.yaw_rate
        self.pub.publish(odom)


def main():
    rclpy.init()
    node = LocalizationNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
