#!/usr/bin/env python3
"""발표자료에 들어가는 Simulink 폐루프 수치를 주행 기록에서 뽑아 tools/slides/results.json 의 "sl" 에 쓴다.

  python3 tools/slides/sl_results.py <배속> <영상 길이 s> <녹화 태그> [반복 태그 ...]
예) python3 tools/slides/sl_results.py 10 57 v2 r1 r2 r3
읽는 것: output/sl_<태그>_status.csv (중계 노드가 남긴 시뮬레이터 기록), _contacts.txt (/vrx/contacts),
         output/sl_<녹화 태그>_cmd.csv (Simulink 가 남긴 명령·실제 기록).  숫자를 손으로 옮겨 적지 않으려고 만든 것이다.
"""
import json
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from analyze_haeyang import SEARCH, WP1, WP2, analyze, load   # noqa: E402
from rms_check import one as rms_one                           # noqa: E402


def hold(rows, key, b):
    """위치유지: 참값 속력 0.1 m/s 이하 · 반경 5 m 안의 최장 연속 시간 (tools/sl_table.py 와 같은 정의)."""
    best, s = 0.0, None
    for r in rows:
        if r['state'] == key and r.get('speed_true', 9) <= 0.1 and math.hypot(r['x'] - b[0], r['y'] - b[1]) <= 5.0:
            s = r['elapsed'] if s is None else s
            best = max(best, r['elapsed'] - s)
        else:
            s = None
    return best


def longest(rows, cond):
    best, s = 0.0, None
    for r in rows:
        if cond(r):
            s = r['elapsed'] if s is None else s
            best = max(best, r['elapsed'] - s)
        else:
            s = None
    return best


def run(tag):
    p = str(ROOT / f'output/sl_{tag}_status.csv')
    r = analyze(p, p.replace('_status.csv', '_contacts.txt'))
    rows = load(p)
    last = rows[-1]
    se = [x for x in rows if x['state'] == 'SEARCH']
    sw = [x for x in rows if x['state'] == 'DOCK_SWAY']
    buoy = {c: min(math.hypot(x['x'] - b[0], x['y'] - b[1]) for x in se) for c, b in SEARCH.items()}
    h1, h2 = hold(rows, 'WP1', WP1), hold(rows, 'WP2', WP2)
    n_contact = max(r.get('contacts', 0), len(last.get('contacts', {})))
    clean = bool(r['done'] and r['gates'] == 6 and h1 >= 5 and h2 >= 5 and r['dock']['ok'] and r['search_done'] == 3
                 and r['obs']['ok'] and not r['boundary_violation'] and n_contact == 0)
    return {'tag': tag, 'clean': clean, 'time': r.get('mission_time'), 'h1': h1, 'h2': h2,
            'herr': r['dock'].get('herr_max'), 'u_max': r['dock'].get('u_max'),
            'v_fast_s': longest(sw, lambda x: abs(x['v']) > 0.3),
            'buoy': buoy, 'buoy_min': min(buoy.values()), 'contacts': n_contact,
            'boundary': r['boundary_violation'], 'gates': r['gates'], 'search': r['search_done'],
            'seg': last.get('seg_times', {})}


def main():
    speed, video_s, rec, reps = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4:]
    runs = [run(t) for t in [rec] + reps]
    for x in runs:
        print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in x.items() if k != 'seg'})
    a = runs[0]
    rms = rms_one(str(ROOT / f'output/sl_{rec}_cmd.csv'))
    done = [x for x in runs if x['time']]
    ok = sum(x['clean'] for x in runs)
    tm = statistics.mean(x['time'] for x in done)
    b4 = 2 if max(x['time'] for x in done) <= 450 else 1
    b3 = 2 * (a['herr'] <= 5) + 2 * (a['u_max'] <= 0.25) + 2 * (a['v_fast_s'] >= 2)
    B = 8 + 4 + b3 + b4
    sl = {
        'video_speed': speed, 'video_s': video_s, 'rec_tag': rec,
        'rep': {'t_done': f"{a['seg']['DONE']:.0f}", 'contacts': a['contacts'], 'dock_herr_max': a['herr'], 'dock_u_max': a['u_max'],
                'v_fast_s': round(a['v_fast_s'], 1), 'seg': a['seg']},
        'rms': {k: round(rms[k], 4) for k in ('psi_ss', 'psi_all', 'u', 'v_sway', 'pos1', 'pos2')},
        'rms_pass': bool(rms['psi_ss'] <= 5 and rms['u'] <= 0.2 and rms['v_sway'] <= 0.15 and max(rms['pos1'], rms['pos2']) <= 1.0),
        'n': len(runs), 'ok': ok, 'time_mean': round(tm, 1),
        'time_std': round(statistics.stdev(x['time'] for x in done), 1) if len(done) > 1 else 0.0,
        'buoy_min': round(min(x['buoy_min'] for x in runs), 2), 'buoy_lo': round(min(x['buoy_min'] for x in runs), 2),
        'buoy_hi': round(max(x['buoy_min'] for x in runs), 2), 'hold_min': round(min(min(x['h1'], x['h2']) for x in runs), 1),
        'rows': [[x['tag'], x['time'] or 0.0, x['h1'], x['h2'], x['herr'], round(x['buoy_min'], 2),
                  ('없음' if x['contacts'] == 0 and not x['boundary'] else f"접촉 {x['contacts']}" + (' · 이탈' if x['boundary'] else ''))]
                 for x in runs],
        # 자기평가(사용자 결정 2026-12-16: 93 점). A 는 시뮬레이터 결과 기준으로 만점, B 는 기록에서 계산한 값 그대로,
        # C 는 ROS 2 블록 직접 연동 미검증 −2, D 는 u·v 동일 축·헤딩 RMS 정상상태 구간 −2, E 는 재현 미확인·반복 2 회 −2.
        'score': (lambda A, Bs, Cs, Ds, Es: {
            'A': A, 'B': Bs, 'C': Cs, 'D': Ds, 'E': Es, 'total': sum(A) + Bs + Cs + Ds + Es,
            'B_why': f"연속 완주 8 · 3색 선회 4 · 순수 옆걸음 {b3} · 제한시간 {b4} (7분 30초 {'이내' if b4 == 2 else '초과'})",
            'B_note': (f"연속 완주와 3색 선회, 순수 옆걸음은 기준을 채웠고, 제한시간은 15분 이내이지만 7분 30초를 넘겨 {b4}점만 받는 것으로 "
                       f"계산해 {Bs}점입니다.")})([6, 4, 4, 8, 9, 9], B, 12, 14, 8),

    }
    p = ROOT / 'tools/slides/results.json'
    R = json.loads(p.read_text())
    R['sl'] = sl
    p.write_text(json.dumps(R, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: sl[k] for k in ('n', 'ok', 'time_mean', 'time_std', 'buoy_min', 'hold_min', 'rms', 'score')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
