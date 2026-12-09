"""좌표 변환 유틸리티.

Gazebo(VRX)는 월드 원점의 위경도를 기준으로 WGS84 타원체 위의 ENU(동-북-상) 좌표계를 쓴다.
GPS(NavSatFix)의 위경도를 똑같은 방식(측지 → ECEF → ENU)으로 바꾸면
시뮬레이터 월드 좌표와 cm 단위로 일치하므로, 월드 파일에 적은 좌표를 그대로 웨이포인트로 쓸 수 있다.
"""
import math

# WGS84
_A = 6378137.0
_F = 1.0 / 298.257223563
_E2 = _F * (2.0 - _F)


def _geodetic_to_ecef(lat_deg, lon_deg, h):
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    s = math.sin(lat)
    n = _A / math.sqrt(1.0 - _E2 * s * s)
    x = (n + h) * math.cos(lat) * math.cos(lon)
    y = (n + h) * math.cos(lat) * math.sin(lon)
    z = (n * (1.0 - _E2) + h) * s
    return x, y, z


class EnuConverter:
    """월드 원점(lat0, lon0)을 기준으로 위경도 → ENU(x=동, y=북) 변환."""

    def __init__(self, lat0_deg, lon0_deg, h0=0.0):
        self.x0, self.y0, self.z0 = _geodetic_to_ecef(lat0_deg, lon0_deg, h0)
        lat0 = math.radians(lat0_deg)
        lon0 = math.radians(lon0_deg)
        sl, cl = math.sin(lat0), math.cos(lat0)
        so, co = math.sin(lon0), math.cos(lon0)
        # ECEF → ENU 회전행렬
        self.r = (
            (-so, co, 0.0),
            (-sl * co, -sl * so, cl),
            (cl * co, cl * so, sl),
        )

    def to_enu(self, lat_deg, lon_deg, h=0.0):
        x, y, z = _geodetic_to_ecef(lat_deg, lon_deg, h)
        dx, dy, dz = x - self.x0, y - self.y0, z - self.z0
        e = self.r[0][0] * dx + self.r[0][1] * dy + self.r[0][2] * dz
        n = self.r[1][0] * dx + self.r[1][1] * dy + self.r[1][2] * dz
        u = self.r[2][0] * dx + self.r[2][1] * dy + self.r[2][2] * dz
        return e, n, u


def wrap_angle(a):
    """각도를 (-pi, pi] 범위로 접는다."""
    return math.atan2(math.sin(a), math.cos(a))


def yaw_from_quaternion(x, y, z, w):
    siny_cosp = 2.0 * (w * z + x * y)
    cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
    return math.atan2(siny_cosp, cosy_cosp)


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v
