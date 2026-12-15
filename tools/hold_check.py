#!/usr/bin/env python3
"""위치유지 판정(요구조건 3-2: 부표 반경 5 m 안 · 대지속력 0.1 m/s 이하 · 5 s 연속)을 /usv/status 기록으로 엄격하게 다시 센다.

  python3 tools/hold_check.py output/sl_<태그>_status.csv ...
속력은 speed_true(시뮬레이터 참값, Simulink 주행 기록에만 있음)가 있으면 그것으로, 없으면 측위 속력으로 센다.
"""
import math
import sys

from analyze_haeyang import WP1, WP2, load

for f in sys.argv[1:]:
    rows = load(f)
    for key, b in (('WP1', WP1), ('WP2', WP2)):
        out = []
        for fld in ('speed_true', 'speed'):
            best, s = 0.0, None
            for r in rows:
                if r['state'] == key and fld in r and r[fld] <= 0.1 and math.hypot(r['x'] - b[0], r['y'] - b[1]) <= 5.0:
                    s = r['elapsed'] if s is None else s
                    best = max(best, r['elapsed'] - s)
                else:
                    s = None
            if any(fld in r for r in rows):
                out.append(f"{'참값' if fld == 'speed_true' else '측위'} 속력 기준 최장 연속 {best:.1f} s {'O' if best >= 5.0 else 'X'}")
        print(f'{f} {key}: ' + ' · '.join(out))
    last = rows[-1]
    if 'contact_pub' in last:
        print(f"{f} 접촉(중계 노드가 /vrx/contacts 를 직접 센 것): {last['contacts'] or '없음'} · 접촉 토픽 발행자 {min(r['contact_pub'] for r in rows[len(rows)//10:])}~{last['contact_pub']} (1 이상이면 연결됨)")
