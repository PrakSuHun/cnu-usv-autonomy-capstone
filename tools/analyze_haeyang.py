#!/usr/bin/env python3
"""공식 월드(haeyangnuri) 7 구간 미션 기록(/usv/status JSON 줄)을 분석해 채점표 수치를 뽑는다.

  python3 tools/analyze_haeyang.py output/hy_hy9_status.csv [output/hy_hy9_contacts.txt]
  python3 tools/analyze_haeyang.py --table output/hy_r1_status.csv output/hy_r2_status.csv ...   # 반복 실행 표 (markdown)

판정 기준은 텀프로젝트_요구조건.md 3 장을 그대로 쓴다.
  게이트 6 쌍(폭 9 m) 통과, 위치유지 반경 5 m·0.1 m/s·5 s, 옆걸음 도킹(선수각 오차 ≤5°), 탐색 부표 3 개 반경 5 m 1 회전,
  장애물 구간 가상경계(동 -70~-30, 북 -46~-8) 이탈 없음, 종료 게이트 통과, 접촉 기준 1.83 m.
"""
import json
import math
import statistics
import sys

ORDER = ['GATES', 'WP1', 'DOCK_LOOK', 'DOCK_ALIGN', 'DOCK_SWAY', 'DOCKED', 'DOCK_EXIT', 'SEARCH', 'WP2', 'OBS', 'GOAL', 'DONE']
SEG = {'GATES': '① 항로추종', 'WP1': '② 위치유지 1', 'DOCK_LOOK': '③ 도킹(식별)', 'DOCK_ALIGN': '③ 도킹(정렬)', 'DOCK_SWAY': '③ 도킹(옆걸음)',
       'DOCKED': '③ 도킹(정지)', 'DOCK_EXIT': '③ 도킹(이탈)', 'SEARCH': '④ 탐색', 'WP2': '⑤ 위치유지 2', 'OBS': '⑥ 장애물', 'GOAL': '⑦ 종료'}
WP1, WP2 = (0.0, 10.0), (-20.0, -14.0)
SEARCH = {'red': (-31.0, 28.0), 'green': (-57.0, 23.0), 'yellow': (-42.0, 7.0)}
BOUND = (-70.0, -30.0, -46.0, -8.0)
# 접촉 판정용 고정 장애물 (가상 센서와 같은 좌표)
OBST = [WP1, WP2] + list(SEARCH.values())
CONTACT = 1.83


def load(path):
    rows = []
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if '"state"' not in line:
            continue
        if line.startswith('"'):
            line = line[1:-1].replace('""', '"')
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if rows and r['elapsed'] < rows[-1]['elapsed'] - 1.0:
            rows = []
        rows.append(r)
    return rows


def analyze(path, contacts_path=None):
    rows = load(path)
    if not rows:
        return None
    last = rows[-1]
    seg = last.get('seg_times', {})
    starts = {}
    for r in rows:
        starts.setdefault(r['state'], r['elapsed'])
    res = {'file': path, 'rows': len(rows), 'end_state': last['state'], 'total': last['elapsed'],
           'gates': len(last.get('gates', [])), 'done': last['state'] == 'DONE',
           'boundary_violation': bool(last.get('boundary_violation')), 'bay': last.get('bay')}
    # 구간별 소요 시간 (시작 시각 차)
    order = [s for s in ORDER if s in seg]
    res['seg'] = {}
    for a, b in zip(order, order[1:]):
        res['seg'][a] = round(seg[b] - seg[a], 1)
    if 'DONE' in seg:
        res['mission_time'] = round(seg['DONE'] - seg.get('GATES', 0.0), 1)
    # 위치유지: 유지 상태에서 부표 거리·속력
    for key, buoy in (('WP1', WP1), ('WP2', WP2)):
        st = [r for r in rows if r['state'] == key]
        nxt = [s for s in ORDER[ORDER.index(key) + 1:] if s in seg]
        ok = bool(nxt)
        if st:
            d = [math.hypot(r['x'] - buoy[0], r['y'] - buoy[1]) for r in st]
            hold = [r for r in st if r.get('speed', 1) <= 0.1 and math.hypot(r['x'] - buoy[0], r['y'] - buoy[1]) <= 5.0]
            res[key.lower()] = {'ok': ok, 'min_d': round(min(d), 2), 'hold_rows': len(hold),
                                'hold_mean_d': round(statistics.mean(math.hypot(r['x'] - buoy[0], r['y'] - buoy[1]) for r in hold), 2) if hold else None}
        else:
            res[key.lower()] = {'ok': False}
    # 도킹: 옆걸음 구간 선수각 오차 최대, 진입 완료 여부, 전진속도 최대
    sw = [r for r in rows if r['state'] == 'DOCK_SWAY']
    if sw:
        herr = [abs((r['yaw_deg'] + 180) % 360 - 180) for r in sw]       # 목표 선수각 0°(동향)
        res['dock'] = {'ok': 'DOCKED' in seg, 'bay': last.get('bay'), 'votes': last.get('votes'),
                       'herr_max': round(max(herr), 1), 'herr_mean': round(statistics.mean(herr), 1),
                       'u_max': round(max(abs(r['u']) for r in sw), 2), 'y_max': round(max(r['y'] for r in sw), 2)}
    else:
        res['dock'] = {'ok': False}
    # 탐색: 부표마다 궤도 위 최근접·최원 거리
    se = [r for r in rows if r['state'] == 'SEARCH']
    res['search'] = {}
    for c, b in SEARCH.items():
        near_rows = [r for r in se if math.hypot(r['x'] - b[0], r['y'] - b[1]) < 9.0]
        d = [math.hypot(r['x'] - b[0], r['y'] - b[1]) for r in near_rows]
        # 부표 둘레 방위각의 누적 변화(도): 음수 = 시계(우현 선회), 양수 = 반시계(좌현 선회)
        sweep = 0.0
        for a, bb in zip(near_rows, near_rows[1:]):
            t0 = math.atan2(a['y'] - b[1], a['x'] - b[0]); t1 = math.atan2(bb['y'] - b[1], bb['x'] - b[0])
            sweep += math.degrees((t1 - t0 + math.pi) % (2 * math.pi) - math.pi)
        want_cw = c in ('red', 'green')
        res['search'][c] = {'rows': len(d), 'min_d': round(min(d), 2) if d else None, 'max_d': round(max(d), 2) if d else None,
                            'sweep_deg': round(sweep), 'dir_ok': (sweep <= -300) if want_cw else (sweep >= 300)}
    res['search_done'] = int(last.get('search_i', 0))
    # 장애물 구간: 가상경계 이탈·최소 여유
    ob = [r for r in rows if r['state'] in ('OBS', 'GOAL', 'ESCAPE') and r['x'] < -29.0]
    if ob:
        res['obs'] = {'ok': 'GOAL' in seg and not res['boundary_violation'],
                      'min_clear': round(min(r.get('clear', 99) for r in ob), 2),
                      'x_range': (round(min(r['x'] for r in ob), 1), round(max(r['x'] for r in ob), 1)),
                      'y_range': (round(min(r['y'] for r in ob), 1), round(max(r['y'] for r in ob), 1))}
    else:
        res['obs'] = {'ok': False}
    # 접촉 추정: 기록 위치가 부표에서 1.83 m 안
    near = set()
    for r in rows:
        for i, (bx, by) in enumerate(OBST):
            if math.hypot(r['x'] - bx, r['y'] - by) < CONTACT:
                near.add(i)
    res['contact_est'] = len(near)
    res['escapes'] = sum(1 for a, b in zip(rows, rows[1:]) if b['state'] == 'ESCAPE' and a['state'] != 'ESCAPE')
    if contacts_path:
        res.update(contact_episodes(contacts_path))
    return res


def contact_episodes(path):
    """/vrx/contacts 기록(ros2 topic echo)에서 선체-장애물 접촉을 센다. 같은 물체와 2 s 안에 이어지는 메시지는 한 번으로 본다."""
    import re
    try:
        txt = open(path, encoding='utf-8', errors='ignore').read()
    except OSError:
        return {}
    hits = {}
    for m in txt.split('---'):
        sec = re.search(r'sec: (\d+)', m)
        if not sec:
            continue
        t = int(sec.group(1))
        for name in set(re.findall(r'name: (\w+)::', m)):
            if name == 'wamv':
                continue
            hits.setdefault(name, []).append(t)
    episodes = []
    for name, ts in hits.items():
        ts.sort(); n = 1
        for a, b in zip(ts, ts[1:]):
            if b - a > 2:
                n += 1
        episodes.append((name, n, ts[0], ts[-1]))
    return {'contacts': sum(e[1] for e in episodes), 'contact_detail': episodes}


def report(res):
    print(f"기록 {res['rows']} 줄 · 종료 상태 {res['end_state']} · 총 {res['total']:.1f} s · 완주 {'O' if res['done'] else 'X'}")
    if 'mission_time' in res:
        print(f"  임무 시간(출발→종료 게이트): {res['mission_time']:.1f} s")
    print('[구간별 소요]')
    for k, v in res['seg'].items():
        print(f"  {SEG.get(k, k):14s} {v:7.1f} s")
    print(f"[①] 게이트 통과 {res['gates']}/6")
    for key in ('wp1', 'wp2'):
        w = res[key]
        print(f"[{'②' if key == 'wp1' else '⑤'}] {key.upper()} {'성공' if w['ok'] else '실패'}  " +
              (f"최근접 {w['min_d']} m · 유지 기록 {w['hold_rows']} 줄 · 평균 거리 {w['hold_mean_d']} m" if 'min_d' in w else ''))
    d = res['dock']
    print(f"[③] 도킹 {'성공' if d['ok'] else '실패'}  " + (f"베이 {d['bay']} 투표 {d['votes']} · 옆걸음 선수각 오차 최대 {d['herr_max']}° 평균 {d['herr_mean']}° · |u|max {d['u_max']} m/s · 최대 y {d['y_max']}" if 'herr_max' in d else ''))
    print(f"[④] 탐색 완료 부표 {res['search_done']}/3  " + ' '.join(f"{c}: {v['min_d']}~{v['max_d']} m, 회전 {v['sweep_deg']:+d}° {'O' if v['dir_ok'] else 'X'}" for c, v in res['search'].items() if v['rows']))
    o = res['obs']
    print(f"[⑥] 장애물 {'성공' if o['ok'] else '실패'}  " + (f"최소 여유 {o['min_clear']} m · x {o['x_range']} · y {o['y_range']} · 경계 이탈 {'있음' if res['boundary_violation'] else '없음'}" if 'min_clear' in o else ''))
    print(f"[안전] 접촉 추정(1.83 m 기준, 부표) {res['contact_est']} · 탈출(ESCAPE) {res['escapes']} 회" +
          (f" · /vrx/contacts 접촉 {res['contacts']} 회 {[(n, k) for n, k, _, _ in res['contact_detail']]}" if 'contacts' in res else ''))


def table(paths):
    rs = [analyze(p, p.replace('_status.csv', '_contacts.txt')) for p in paths]
    rs = [r for r in rs if r]
    print('| 회 | 완주 | 시간(s) | 게이트 | WP1 | 도킹(선수각 최대°) | 탐색 | WP2 | 장애물 | 경계이탈 | 접촉 | ESCAPE |')
    print('|---|---|---|---|---|---|---|---|---|---|---|---|')
    for i, r in enumerate(rs, 1):
        d = r['dock']
        print(f"| {i} | {'O' if r['done'] else 'X'} | {r.get('mission_time', r['total'])} | {r['gates']}/6 | {'O' if r['wp1']['ok'] else 'X'} | "
              f"{'O' if d['ok'] else 'X'}{(' (' + str(d['herr_max']) + ')') if 'herr_max' in d else ''} | {r['search_done']}/3 | "
              f"{'O' if r['wp2']['ok'] else 'X'} | {'O' if r['obs']['ok'] else 'X'} | {'O' if r['boundary_violation'] else 'X'} | {r.get('contacts', r['contact_est'])} | {r['escapes']} |")
    times = [r['mission_time'] for r in rs if 'mission_time' in r]
    if times:
        print(f"\n완주 {len(times)}/{len(rs)} · 시간 평균 {statistics.mean(times):.1f} s" +
              (f" ± {statistics.stdev(times):.1f}" if len(times) > 1 else ''))


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == '--table':
        table(a[1:])
    else:
        r = analyze(a[0], a[1] if len(a) > 1 else None)
        if r is None:
            sys.exit('기록이 비어 있음')
        report(r)
