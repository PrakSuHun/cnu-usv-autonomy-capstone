#!/usr/bin/env python3
"""가제보 보기 카메라 연출: 상태 기록(sl_<태그>_status.csv)의 마지막 줄을 보고 구간마다 비스듬한 고정 시점으로 옮긴다.

  python3 tools/cam_director.py <상태 기록 파일>      (컨테이너 안, 가제보 창이 떠 있을 때)
시점은 (카메라 동 북 높이, 보는 점 동 북 높이) — official/60-텀프로젝트/TP_haeyang/view.sh 와 같은 좌표.
화면만 바꾼다. 주행·판정에는 관여하지 않는다.
"""
import json
import os
import subprocess
import sys
import time

VIEWS = {                                    # 녹화 창이 세로로 길어(1050x760) 보는 점을 카메라 쪽으로 당겨 수면이 화면을 채우게 했다
    'gates':  (18, -58, 24, 4, -24, 0),      # 출발선 뒤 남동쪽에서 게이트 열
    'dock':   (-26, -2, 15, -5, 15, 0),      # 남서쪽에서 WP1 과 도킹장 표지판
    'search': (-16, -16, 28, -36, 10, 0),    # 남동쪽에서 탐색 부표 셋
    'wp2':    (-4, -36, 16, -18, -17, 0),    # WP2 와 장애물 구간 입구
    'obs':    (-22, -62, 32, -44, -34, 0),   # 장애물 구간 전체
    'goal':   (-52, -60, 17, -64, -42, 0),   # 종료 게이트
}
VIEW_SH = os.path.join(os.environ.get('USV_REPO', os.path.expanduser('~/repo')),
                       'official/60-텀프로젝트/TP_haeyang/view.sh')


def pick(st, x, y, cur):
    if st in ('WAIT', 'GATES'):
        return 'gates'
    if st == 'WP1' or st.startswith('DOCK'):
        return 'dock'
    if st == 'SEARCH':
        return 'search' if (x < -8 or cur == 'search') else 'dock'
    if st == 'WP2':
        return 'wp2'
    if st in ('OBS', 'GOAL', 'DONE'):
        return 'goal' if (x < -54 or cur == 'goal') else 'obs'
    return cur


def last_line(path):
    try:
        with open(path, 'rb') as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 4000))
            lines = f.read().decode('utf-8', 'ignore').strip().split('\n')
        return json.loads(lines[-1])
    except Exception:
        return None


def main():
    path, cur = sys.argv[1], None
    while True:
        d = last_line(path)
        if d:
            v = pick(d.get('state', ''), d.get('x', 0.0), d.get('y', 0.0), cur)
            if v and v != cur:
                subprocess.run(['bash', VIEW_SH, '--'] + [str(a) for a in VIEWS[v]],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                print(f"{time.time():.3f} {d.get('elapsed', 0):.1f} {v}", flush=True)
                cur = v
        time.sleep(0.5)


if __name__ == '__main__':
    main()
