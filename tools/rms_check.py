#!/usr/bin/env python3
"""실시간 제어 플롯 넷(요구조건 4-D4~D7)의 성능 숫자 — 명령 대비 실제의 RMS.

  python3 tools/rms_check.py output/sl_<태그>_cmd.csv [...]
입력은 Simulink 가 주행 중 남긴 기록(matlab/TP_mode_label.m → run_tp_tcp.m):
  t,mode,psi,u,v,x_n,y_n,psi_d,u_d,v_d,x_cmd,y_cmd   (NED, 각도 rad, 20 Hz)
  psi_d u_d v_d 는 Guidance 블록 출력, psi u v x_n y_n 은 Navigation(측위) 값이다.

  D4 헤딩   정상상태 오차 RMS ≤ 5°      — 명령이 3 s 동안 5° 넘게 바뀌지 않은 표본만 (전 구간 값도 같이 낸다)
  D5 전진   u_cmd − u RMS ≤ 0.2 m/s     — 임무 전 구간 (mode 1~11)
  D6 횡속도 v_cmd − v RMS ≤ 0.15 m/s    — 옆걸음 도킹 구간 (mode 5 = DOCK_SWAY)
  D7 위치   정지점까지 거리 RMS ≤ 1.0 m — 위치유지 구간 (mode 2·9) 에서 정지점 1.5 m 안에 처음 든 뒤부터
"""
import csv
import math
import sys


def rms(a):
    return math.sqrt(sum(x * x for x in a) / len(a)) if a else float('nan')


def wrap(a):
    return math.atan2(math.sin(a), math.cos(a))


def one(path):
    R = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(path))]
    R = [r for r in R if 1 <= r['mode'] <= 11]
    epsi = [math.degrees(wrap(r['psi_d'] - r['psi'])) for r in R]
    # 정상상태: 지난 3 s (60 표본) 동안 명령 변화가 5° 이내
    ss = []
    for i in range(60, len(R)):
        w = [abs(math.degrees(wrap(R[j]['psi_d'] - R[i]['psi_d']))) for j in range(i - 60, i, 6)]
        if max(w) <= 5.0:
            ss.append(epsi[i])
    eu = [r['u_d'] - r['u'] for r in R]
    ev = [r['v_d'] - r['v'] for r in R if r['mode'] == 5]
    pos = {}
    for m in (2, 9):
        seg, on = [], False
        for r in R:
            if r['mode'] != m or math.isnan(r['x_cmd']):
                continue
            d = math.hypot(r['x_cmd'] - r['x_n'], r['y_cmd'] - r['y_n'])
            on = on or d <= 1.5
            if on:
                seg.append(d)
        pos[m] = seg
    return {
        'psi_ss': rms(ss), 'psi_all': rms(epsi), 'n_ss': len(ss), 'n': len(R),
        'u': rms(eu), 'v_sway': rms(ev), 'n_sway': len(ev),
        'pos1': rms(pos[2]), 'pos2': rms(pos[9]), 'n_pos': (len(pos[2]), len(pos[9])),
    }


def main():
    print('| 기록 | D4 헤딩 정상상태 RMS [°] (기준 ≤5) | 헤딩 전 구간 [°] | D5 전진 RMS [m/s] (≤0.2) | D6 옆걸음 횡속도 RMS [m/s] (≤0.15) | D7 위치유지 RMS [m] WP1 / WP2 (≤1.0) |')
    print('|---|---|---|---|---|---|')
    ok = lambda v, lim: 'O' if v <= lim else 'X'
    for p in sys.argv[1:]:
        r = one(p)
        tag = p.split('/')[-1].replace('_cmd.csv', '')
        print(f"| {tag} | {r['psi_ss']:.2f} {ok(r['psi_ss'], 5)} (표본 {100 * r['n_ss'] / max(r['n'], 1):.0f} %) | {r['psi_all']:.1f} | "
              f"{r['u']:.3f} {ok(r['u'], 0.2)} | {r['v_sway']:.3f} {ok(r['v_sway'], 0.15)} ({r['n_sway'] / 20:.0f} s) | "
              f"{r['pos1']:.2f} {ok(r['pos1'], 1.0)} / {r['pos2']:.2f} {ok(r['pos2'], 1.0)} |")


if __name__ == '__main__':
    main()
