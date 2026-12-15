#!/usr/bin/env python3
"""Simulink 폐루프 반복 시행 집계표 (markdown).  python3 tools/sl_table.py output/sl_f1_status.csv output/sl_f2_status.csv ...

analyze_haeyang.py 의 판정에 더해: 위치유지를 참값 속력 기준 연속 시간으로 세고, 접촉은 /vrx/contacts 기록 파일과
중계 노드가 직접 센 값 둘 다 보며, 접촉 토픽(contact_pub)과 인지 요약(percep_ok)이 주행 내내 연결돼 있었는지도 적는다.
"""
import math
import statistics
import sys

from analyze_haeyang import WP1, WP2, analyze, load


def hold(rows, key, b):
    best, s = 0.0, None
    for r in rows:
        if r['state'] == key and r.get('speed_true', 9) <= 0.1 and math.hypot(r['x'] - b[0], r['y'] - b[1]) <= 5.0:
            s = r['elapsed'] if s is None else s
            best = max(best, r['elapsed'] - s)
        else:
            s = None
    return best


print('| 회 | 완주 | 시간(s) | 게이트 | WP1 연속 유지(s) | 도킹(선수각 최대°) | 탐색 | WP2 연속 유지(s) | 장애물 | 경계이탈 | 접촉 (기록 파일 / 중계 노드) | 접촉·인지 토픽 연결 |')
print('|---|---|---|---|---|---|---|---|---|---|---|---|')
times, ok = [], 0
for i, p in enumerate(sys.argv[1:], 1):
    r = analyze(p, p.replace('_status.csv', '_contacts.txt')); rows = load(p); last = rows[-1]
    h1, h2 = hold(rows, 'WP1', WP1), hold(rows, 'WP2', WP2)
    d = r['dock']
    n_node = len(last.get('contacts', {}))
    live = rows[len(rows) // 10:]
    link = min(x.get('contact_pub', 0) for x in live) >= 1 and all(x.get('percep_ok', True) for x in live) \
        and len(set(x['clear'] for x in rows)) > 1          # 인지 값이 실제로 변했는가 (끊기면 기본값 99 에 머문다)
    clean = r['done'] and r['gates'] == 6 and h1 >= 5 and h2 >= 5 and d['ok'] and r['search_done'] == 3 and r['obs']['ok'] \
        and not r['boundary_violation'] and r.get('contacts', 0) == 0 and n_node == 0 and link
    ok += clean
    if 'mission_time' in r:
        times.append(r['mission_time'])
    print(f"| {i} | {'O' if r['done'] else 'X'} | {r.get('mission_time', r['total'])} | {r['gates']}/6 | {h1:.1f} {'O' if h1 >= 5 else 'X'} | "
          f"{'O' if d['ok'] else 'X'} ({d.get('herr_max', '-')}) | {r['search_done']}/3 | {h2:.1f} {'O' if h2 >= 5 else 'X'} | "
          f"{'O' if r['obs']['ok'] else 'X'} | {'O' if r['boundary_violation'] else 'X'} | {r.get('contacts', 0)} / {n_node} | {'O' if link else 'X'} |")
print(f"\n전 항목 통과 {ok}/{len(sys.argv) - 1} · 완주 {len(times)}/{len(sys.argv) - 1} · 시간 평균 {statistics.mean(times):.1f} s" +
      (f" ± {statistics.stdev(times):.1f}" if len(times) > 1 else ''))
