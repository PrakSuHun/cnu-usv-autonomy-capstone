#!/usr/bin/env python3
"""미션 기록(/usv/status CSV)을 분석해 채점표용 수치를 뽑는다.

  python3 tools/analyze_run.py output/record_xxx_status.csv

출력: 단계별 소요 시간, 부표 최근접 거리·접촉 추정 횟수(선체 반폭 1.22 m + 부표 반경 0.33 m 보다 가까우면 접촉),
      위치 유지 평균/최대 오차, 도킹 베이·최종 위치(도크 좌표), 총 소요 시간
"""
import math
import sys

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import gen_world as gw  # noqa: E402
from plot_run import buoy_positions, load  # noqa: E402

CONTACT_DIST = 1.22 + 0.33 + 0.1     # 선체 반폭 + 부표 반경 + 여유
ORDER = ['WAIT', 'UNDOCK', 'TRANSIT', 'STATION', 'TO_DOCK', 'ALIGN', 'APPROACH', 'DOCKED']


def main(path):
    rows = load(path)
    if not rows:
        sys.exit('기록이 비어 있음')
    print(f'기록 {len(rows)}개, 시뮬레이션 {rows[0]["elapsed"]:.1f} → {rows[-1]["elapsed"]:.1f} s')

    # 단계별 시간
    print('\n[단계별 소요 시간]')
    starts = {}
    for r in rows:
        starts.setdefault(r['state'], r['elapsed'])
    for a, b in zip(ORDER, ORDER[1:]):
        if a in starts and b in starts:
            print(f'  {a:9s} {starts[b] - starts[a]:6.1f} s   ({starts[a]:.1f} → {starts[b]:.1f})')
    if 'DOCKED' in starts:
        print(f'  총 소요(이안 시작 → 도킹 완료): {starts["DOCKED"] - starts.get("UNDOCK", 0):.1f} s')

    # 부표 접촉
    print('\n[장애물 회피]')
    buoys = buoy_positions()
    contacts, min_d = [], float('inf')
    for i, (bx, by) in enumerate(buoys):
        d = min(math.hypot(r['x'] - bx, r['y'] - by) for r in rows)
        min_d = min(min_d, d)
        if d < CONTACT_DIST:
            contacts.append((i, round(d, 2)))
    print(f'  부표 {len(buoys)}개 중 접촉 추정: {len(contacts)}개 {contacts if contacts else ""}')
    print(f'  부표 최근접 거리: {min_d:.2f} m  (접촉 기준 {CONTACT_DIST:.2f} m)')

    # 위치 유지
    st = [r for r in rows if r['state'] == 'STATION' and 'station_err' in r]
    if st:
        errs = [r['station_err'] for r in st]
        inside = [e for e in errs if e <= gw.__dict__.get('STATION_RADIUS', 5.0)]
        print('\n[위치 유지]')
        print(f'  반경 내 기록 {len(inside)}/{len(errs)}, 평균 오차 {sum(inside)/max(len(inside),1):.2f} m, '
              f'최대 오차(반경 내) {max(inside) if inside else 0:.2f} m, 최소 오차 {min(errs):.2f} m')

    # 도킹
    last = rows[-1]
    ox, oy, yaw = gw.DOCK
    c, s = math.cos(yaw), math.sin(yaw)
    dx, dy = last['x'] - ox, last['y'] - oy
    xm, ym = dx * c + dy * s, -dx * s + dy * c
    bay = min((1, 2, 3), key=lambda b: abs(ym - [3, 9, 15][b - 1]))
    print('\n[도킹]')
    print(f'  최종 상태 {last["state"]}, 선택 베이 {last.get("bay")}, 정답 베이 2 (녹색 삼각형)')
    print(f'  최종 위치(도크 좌표) x={xm:.2f} y={ym:.2f} → 베이 {bay} 중심선 오차 {abs(ym - [3, 9, 15][bay - 1]):.2f} m')


if __name__ == '__main__':
    main(sys.argv[1])
