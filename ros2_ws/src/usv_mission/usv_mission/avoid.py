"""2D LiDAR 히스토그램 기반 회피기 (VFH 축약판).

LaserScan 을 방위 구간(bin)으로 나눠 각 방향의 여유 거리를 재고, 목표 방위와의 차이·여유 거리로
비용을 매겨 가장 싼 진행 방향을 고른다. 9 주차 VFH 결과물을 미션 노드에서 바로 쓸 수 있게 옮긴 것.
"""
import math

from sensor_msgs.msg import LaserScan

from .geo import clamp, wrap_angle


class ObstacleAvoider:
    """LaserScan(선체 좌표 극좌표 히스토그램) 기반의 VFH 식 방향 선택."""

    def __init__(self, lookahead, half_width, slow_dist, danger_dist=6.0, max_turn_deg=90, step_deg=5):
        self.lookahead = lookahead
        self.half_width = half_width
        self.slow_dist = slow_dist
        self.danger = danger_dist
        self.cands = [math.radians(d) for d in range(-max_turn_deg, max_turn_deg + 1, step_deg)]
        self.prev = 0.0
        self.last_clear = float('inf')

    def choose(self, scan: LaserScan, goal_bearing):
        """goal_bearing: 선체 기준 목표 방위(rad). 반환 (선택 방위, 그 방향 여유거리)."""
        pts = []
        a = scan.angle_min
        for r in scan.ranges:
            if scan.range_min < r < self.lookahead:
                pts.append((r, a))
            a += scan.angle_increment

        best, best_cost, best_clear = goal_bearing, float('inf'), float('inf')
        margin = self.half_width + 1.5          # 이 안으로 스치는 장애물에는 완만한 비용
        for th in self.cands:
            clear = float('inf')
            graze = 0.0
            for r, ang in pts:
                d = ang - th
                along = r * math.cos(d)
                lateral = abs(r * math.sin(d))
                if along <= 0:
                    continue
                # 가까운 장애물은 선회 중 선체가 호를 그리며 스치므로 통로 폭을 더 넓게 본다
                hw = self.half_width + (0.6 if r < 6.0 else 0.0)
                if lateral < hw:
                    clear = min(clear, along)
                elif lateral < margin and along < self.slow_dist:
                    graze = max(graze, (margin - lateral) / (margin - self.half_width))
            cost = abs(wrap_angle(th - goal_bearing)) + 0.15 * abs(th - self.prev) + 0.8 * graze
            if clear < self.danger:
                cost += 4.0 + (self.danger - clear) * 0.5          # 임박: 강하게 배제
            elif clear < self.lookahead:
                cost += 1.2 * (self.lookahead - clear) / (self.lookahead - self.danger)   # 멀리: 완만한 패널티
            if cost < best_cost:
                best, best_cost, best_clear = th, cost, clear
        self.prev = best
        self.last_clear = best_clear
        return best, best_clear

    def front_min(self, scan: LaserScan, half_angle_deg=20.0):
        """정면 ±half_angle 내 최소 거리."""
        m = float('inf')
        a = scan.angle_min
        ha = math.radians(half_angle_deg)
        for r in scan.ranges:
            if abs(wrap_angle(a)) < ha and r > scan.range_min:
                m = min(m, r)
            a += scan.angle_increment
        return m
