"""LiDAR 인지 노드: 3D 포인트클라우드 → 2D 장애물 극좌표 히스토그램(LaserScan /usv/scan).

처리 순서
 1. 수면 반사 제거: 센서 기준 높이(z)가 water_z_min 이상인 점만 사용 (수면은 약 -1.7 m)
 2. 자기 선체 제거: 거리 < min_range 제외
 3. 2D 투영 후 각도 bin별 최소 거리 → LaserScan 으로 발행
    (장애물이 없는 bin은 range_max 보다 큰 값 = 자유 공간)
센서는 선체 전방을 +x 로 보는 선체 좌표계에 장착되어 있으므로 결과도 선체 좌표계이다.
"""
import math

import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan, PointCloud2
from sensor_msgs_py import point_cloud2


class LidarNode(Node):
    def __init__(self):
        super().__init__('lidar_node')
        self.declare_parameter('cloud_topic', '/wamv/sensors/lidars/lidar_wamv_sensor/points')
        self.declare_parameter('num_bins', 72)          # 5° 간격
        self.declare_parameter('min_range', 2.0)        # 자기 선체 제거
        self.declare_parameter('max_range', 40.0)
        self.declare_parameter('water_z_min', -1.2)     # 센서 기준 높이, 이보다 낮은 점은 수면
        self.declare_parameter('z_max', 3.0)

        self.n = self.get_parameter('num_bins').value
        self.min_r = self.get_parameter('min_range').value
        self.max_r = self.get_parameter('max_range').value
        self.z_min = self.get_parameter('water_z_min').value
        self.z_max = self.get_parameter('z_max').value

        self.pub = self.create_publisher(LaserScan, '/usv/scan', 10)
        self.create_subscription(PointCloud2, self.get_parameter('cloud_topic').value,
                                 self.on_cloud, qos_profile_sensor_data)
        self.get_logger().info('lidar_node 시작 (PointCloud2 → /usv/scan)')

    def on_cloud(self, msg: PointCloud2):
        # 필드 dtype 이 섞여 있어(ring 등) read_points_numpy 는 못 쓰고 구조화 배열로 읽는다
        pts = point_cloud2.read_points(msg, field_names=('x', 'y', 'z'), skip_nans=True)
        if pts.size == 0:
            return
        x = np.asarray(pts['x'], dtype=np.float32)
        y = np.asarray(pts['y'], dtype=np.float32)
        z = np.asarray(pts['z'], dtype=np.float32)
        r = np.hypot(x, y)
        keep = (z > self.z_min) & (z < self.z_max) & (r > self.min_r) & (r < self.max_r)
        x, y, r = x[keep], y[keep], r[keep]

        ranges = np.full(self.n, self.max_r + 1.0, dtype=np.float32)   # 자유 공간
        if r.size:
            ang = np.arctan2(y, x)                       # (-pi, pi]
            idx = ((ang + math.pi) / (2 * math.pi) * self.n).astype(int) % self.n
            np.minimum.at(ranges, idx, r.astype(np.float32))

        scan = LaserScan()
        scan.header = msg.header
        scan.header.frame_id = 'wamv/base_link'
        scan.angle_min = -math.pi
        scan.angle_max = math.pi - 2 * math.pi / self.n
        scan.angle_increment = 2 * math.pi / self.n
        scan.range_min = float(self.min_r)
        scan.range_max = float(self.max_r)
        scan.ranges = ranges.tolist()
        self.pub.publish(scan)


def main():
    rclpy.init()
    node = LidarNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
