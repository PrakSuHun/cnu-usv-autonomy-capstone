"""카메라 인지 노드: 도크 표식(placard) 색상·형상 검출.

- 입력: 전방 좌측 카메라 (1280x720, 수평 FOV 80°)
- 처리: HSV 색 분할(red/green/blue/yellow) → 외곽선 → 형상 분류(triangle/rectangle/circle/cross)
- 출력: /usv/placards (std_msgs/String, JSON 리스트) 와 디버그 영상 /usv/placard_debug
  [{"shape": "triangle", "color": "green", "cx": 612.0, "cy": 300.0, "area": 850.0}, ...]

ament_python 패키지에서는 커스텀 메시지를 정의할 수 없으므로 JSON 문자열로 발행한다.
"""
import json

import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from std_msgs.msg import String

# HSV 범위 (OpenCV: H 0~179). 빨강은 색상환 양끝이라 두 구간.
COLOR_RANGES = {
    'red':    [((0, 120, 70), (8, 255, 255)), ((170, 120, 70), (179, 255, 255))],
    'green':  [((40, 100, 60), (85, 255, 255))],
    'blue':   [((95, 120, 60), (130, 255, 255))],
    'yellow': [((18, 120, 100), (36, 255, 255))],
}
DRAW_BGR = {'red': (0, 0, 255), 'green': (0, 255, 0), 'blue': (255, 0, 0), 'yellow': (0, 255, 255)}


def classify_shape(contour):
    """외곽선의 꼭짓점 수·원형도·충실도(solidity)로 형상을 분류한다."""
    area = cv2.contourArea(contour)
    if area <= 0:
        return None
    peri = cv2.arcLength(contour, True)
    hull = cv2.convexHull(contour)
    hull_area = cv2.contourArea(hull)
    solidity = area / hull_area if hull_area > 0 else 0.0
    circularity = 4.0 * np.pi * area / (peri * peri) if peri > 0 else 0.0
    approx = cv2.approxPolyDP(contour, 0.04 * peri, True)
    n = len(approx)

    # 십자(cross): 볼록 껍질 대비 면적이 작음 (오목한 형상)
    if solidity < 0.75:
        return 'cross'
    if n == 3:
        return 'triangle'
    if n == 4 and solidity > 0.9:
        return 'rectangle'
    if circularity > 0.8:
        return 'circle'
    if n >= 7 and solidity > 0.9:
        return 'circle'
    return None


class CameraNode(Node):
    def __init__(self):
        super().__init__('camera_node')
        self.declare_parameter('image_topic', '/wamv/sensors/cameras/front_left_camera_sensor/image_raw')
        self.declare_parameter('min_area', 120.0)
        self.declare_parameter('max_area', 60000.0)
        self.declare_parameter('roi_top_ratio', 0.0)     # 상단 일부만 보고 싶을 때
        self.declare_parameter('roi_bottom_ratio', 0.75)  # 수면 반사 제외 (아래 25% 버림)
        self.declare_parameter('publish_debug', True)

        self.min_area = self.get_parameter('min_area').value
        self.max_area = self.get_parameter('max_area').value
        self.roi_top = self.get_parameter('roi_top_ratio').value
        self.roi_bottom = self.get_parameter('roi_bottom_ratio').value
        self.debug = self.get_parameter('publish_debug').value

        self.bridge = CvBridge()
        self.pub = self.create_publisher(String, '/usv/placards', 10)
        self.pub_dbg = self.create_publisher(Image, '/usv/placard_debug', 1)
        self.create_subscription(Image, self.get_parameter('image_topic').value,
                                 self.on_image, qos_profile_sensor_data)
        self.get_logger().info('camera_node 시작 (image → /usv/placards)')

    def on_image(self, msg: Image):
        bgr = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        h, w = bgr.shape[:2]
        y0, y1 = int(h * self.roi_top), int(h * self.roi_bottom)
        roi = bgr[y0:y1]
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        hsv = cv2.GaussianBlur(hsv, (5, 5), 0)

        dets = []
        for color, ranges in COLOR_RANGES.items():
            mask = None
            for lo, hi in ranges:
                m = cv2.inRange(hsv, np.array(lo, np.uint8), np.array(hi, np.uint8))
                mask = m if mask is None else cv2.bitwise_or(mask, m)
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for c in contours:
                area = cv2.contourArea(c)
                if area < self.min_area or area > self.max_area:
                    continue
                shape = classify_shape(c)
                if shape is None:
                    continue
                mnt = cv2.moments(c)
                cx = mnt['m10'] / mnt['m00']
                cy = mnt['m01'] / mnt['m00'] + y0
                dets.append({'shape': shape, 'color': color,
                             'cx': round(cx, 1), 'cy': round(cy, 1), 'area': round(area, 1)})
                if self.debug:
                    cv2.drawContours(bgr, [c + np.array([0, y0])], -1, DRAW_BGR[color], 2)
                    cv2.putText(bgr, f'{color} {shape}', (int(cx) - 40, int(cy) - 12),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, DRAW_BGR[color], 1)

        out = String()
        out.data = json.dumps({'stamp': msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9,
                               'width': w, 'height': h, 'detections': dets})
        self.pub.publish(out)
        if self.debug:
            cv2.line(bgr, (0, y1), (w, y1), (200, 200, 200), 1)
            dbg = self.bridge.cv2_to_imgmsg(bgr, encoding='bgr8')
            dbg.header = msg.header
            self.pub_dbg.publish(dbg)


def main():
    rclpy.init()
    node = CameraNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
