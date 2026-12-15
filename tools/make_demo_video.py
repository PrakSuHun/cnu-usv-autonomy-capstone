#!/usr/bin/env python3
"""Simulink 폐루프 주행 발표 영상 (1920x1080).

  왼쪽  가제보 창 녹화 (컨테이너 x11grab, 구간마다 시점 전환 — tools/cam_director.py)
  오른쪽 MATLAB GCS 창 캡처 (matlab/TP_mode_label.m 의 TP_shot) + 7 구간 체크리스트
  아래  현재 구간(= Stateflow 상태), 끝나면 "임무 완료" 와 판정 수치

  python3 tools/make_demo_video.py <태그> [배속=1] [출력 mp4]        (컨테이너 안: ffmpeg · PIL · 나눔 글꼴)
입력: output/sl_<태그>_gz.mp4, _gz_start.txt, sl_<태그>_gcs/gcs_<벽시계 ms>_<모델 시각>.jpg, sl_<태그>_status.csv
체크리스트의 구간 시각과 끝 화면의 수치는 전부 상태 기록(중계 노드가 시뮬레이터 값으로 쓴 것)의 마지막 줄에서 읽는다.
두 화면은 벽시계로 맞춘다 (Mac 과 컨테이너는 같은 시계). 구간 전환 시각은 GCS 프레임의 (벽시계, 모델 시각) 쌍으로 보간한다.
"""
import glob
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

tag = sys.argv[1]
speed = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
root = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'output'))
out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(root, f'sl_{tag}_demo.mp4')
work = os.path.join(root, f'sl_{tag}_demo')
os.makedirs(work, exist_ok=True)

FD = '/usr/share/fonts/truetype/nanum/'
def font(sz, bold=True):
    return ImageFont.truetype(FD + ('NanumSquareB.ttf' if bold else 'NanumSquareR.ttf'), sz)

BG, PANEL, NAVY = (6, 24, 38), (11, 40, 61), (9, 40, 61)
TEAL, CYAN, WHITE, MUTED, DIM, AMBER = (0, 150, 158), (100, 228, 212), (255, 255, 255), (150, 180, 196), (70, 100, 118), (255, 190, 90)
W, H = 1920, 1080
GZ = (16, 110, 1050, 760)       # 가제보 화면 자리 x y w h
GC = (1082, 110, 822, 482)      # GCS 화면 자리
CL = (1082, 606, 822, 264)      # 체크리스트
BT = (16, 884, 1888, 180)       # 아래 띠

STATES = ['GATES', 'WP1', 'DOCK_LOOK', 'DOCK_ALIGN', 'DOCK_SWAY', 'DOCKED', 'DOCK_EXIT', 'SEARCH', 'WP2', 'OBS', 'GOAL', 'DONE']
SEC_OF = {'WAIT': 0, 'GATES': 1, 'WP1': 2, 'DOCK_LOOK': 3, 'DOCK_ALIGN': 3, 'DOCK_SWAY': 3, 'DOCKED': 3, 'DOCK_EXIT': 3,
          'SEARCH': 4, 'WP2': 5, 'OBS': 6, 'GOAL': 7, 'DONE': 8}
SECS = ['항로추종', '위치유지 WP1', '옆걸음 도킹', '부표 탐색', '위치유지 WP2', '장애물 회피', '종료 게이트']
TITLE = {
    'WAIT': ('출발 대기', 'Simulink 연결을 기다리는 중'),
    'GATES': ('① 항로추종', '적·녹 게이트 6 쌍을 차례로 통과'),
    'WP1': ('② 위치유지 WP1', '부표 반경 5 m 안에서 0.1 m/s 이하로 정지 유지'),
    'DOCK_LOOK': ('③ 도킹 — 표식 식별', '세 베이의 표식을 보고 지정 표식(초록 원) 베이를 확정'),
    'DOCK_ALIGN': ('③ 도킹 — 선수 정렬', '베이 앞에서 선수각을 맞춤'),
    'DOCK_SWAY': ('③ 도킹 — 옆걸음 진입', '선수각을 유지한 채 선수 추진기로 횡이동'),
    'DOCKED': ('③ 도킹 완료', '베이 안에서 정지'),
    'DOCK_EXIT': ('③ 도킹 — 이탈', '베이를 빠져나와 탐색 구역으로'),
    'SEARCH': ('④ 부표 탐색', '빨강·초록 부표는 시계, 노랑 부표는 반시계 방향으로 선회'),
    'WP2': ('⑤ 위치유지 WP2', '장애물 구간 앞에서 다시 정지 유지'),
    'OBS': ('⑥ 장애물 회피', '차단벽 4 열 사이를 접촉 없이 통과'),
    'GOAL': ('⑦ 종료 게이트', '마지막 게이트로 진입'),
    'DONE': ('임무 완료', '7 개 구간을 사람 개입 없이 연속 완주'),
}

# ---------- 입력 ----------
last = json.loads(open(os.path.join(root, f'sl_{tag}_status.csv')).read().strip().split('\n')[-1])
seg = last['seg_times']
fr = sorted(glob.glob(os.path.join(root, f'sl_{tag}_gcs', 'gcs_*.jpg')))
ts = [int(os.path.basename(f).split('_')[1]) / 1000.0 for f in fr]
tm = [float(os.path.basename(f).split('_')[2][:-4]) for f in fr]
gz = os.path.join(root, f'sl_{tag}_gz.mp4')
t_gz = float(open(os.path.join(root, f'sl_{tag}_gz_start.txt')).read())
a = max(ts[0] - 3.0, t_gz)
dur = ts[-1] + 4.0 - a

def wall(model_t):
    if model_t <= tm[0]:
        return ts[0] + (model_t - tm[0])
    for i in range(1, len(tm)):
        if model_t <= tm[i]:
            k = (model_t - tm[i - 1]) / max(tm[i] - tm[i - 1], 1e-6)
            return ts[i - 1] + k * (ts[i] - ts[i - 1])
    return ts[-1] + (model_t - tm[-1])

starts = [('WAIT', 0.0)] + [(s, max(0.0, wall(seg[s]) - a)) for s in STATES if s in seg]
done_ok = 'DONE' in seg
t_done = starts[-1][1] if done_ok else None

# ---------- 그림 ----------
def check(d, cx, cy, r, col):
    d.line([(cx - r * 0.5, cy), (cx - r * 0.1, cy + r * 0.42), (cx + r * 0.55, cy - r * 0.4)], fill=col, width=max(3, int(r * 0.26)), joint='curve')

def frame(state):
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    # 위 띠
    d.rectangle([0, 0, W, 70], fill=NAVY)
    d.rectangle([0, 70, W, 73], fill=TEAL)
    d.text((24, 16), 'Simulink · Stateflow 가 가제보 USV 를 직접 조종', font=font(36), fill=WHITE)
    d.text((868, 26), '해양누리공원 KABOAT 코스 · 7 개 구간 연속 임무', font=font(24, False), fill=CYAN)
    sp = f'{speed:g} 배속 · 편집 없음' if speed != 1 else '실시간 · 편집 없음'
    w = d.textlength(sp, font=font(24))
    d.rounded_rectangle([W - w - 56, 14, W - 20, 58], 22, fill=TEAL)
    d.text((W - w - 38, 23), sp, font=font(24), fill=WHITE)
    # 화면 이름
    d.text((GZ[0] + 2, 82), '가제보 VRX (Docker 컨테이너) — 선체 · 유체력 · 센서', font=font(20), fill=MUTED)
    d.text((GC[0] + 2, 82), 'MATLAB GCS (Mac) — 항적 · 선수방향 · 모드 · 실시간 그래프', font=font(20), fill=MUTED)
    for x, y, w_, h_ in (GZ, GC):
        d.rectangle([x - 2, y - 2, x + w_ + 1, y + h_ + 1], outline=(30, 70, 95), width=2)
    # 체크리스트
    x0, y0, cw, ch = CL
    d.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], 14, fill=PANEL)
    d.text((x0 + 20, y0 + 12), '임무 진행', font=font(24), fill=WHITE)
    d.text((x0 + 132, y0 + 16), '— 구간 전환은 Stateflow 상태, 시각은 시뮬레이터 시간', font=font(18, False), fill=MUTED)
    cur = SEC_OF[state]
    for i, name in enumerate(SECS):
        n = i + 1
        col, row = (0, i) if i < 4 else (1, i - 4)
        x, y = x0 + 22 + col * 404, y0 + 54 + row * 51
        st = 'done' if cur > n else ('now' if cur == n else 'todo')
        if st == 'now':
            d.rounded_rectangle([x - 8, y - 5, x + 384, y + 43], 10, fill=(14, 62, 84), outline=CYAN, width=2)
        cx, cy, r = x + 18, y + 19, 17
        if st == 'done':
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=TEAL)
            check(d, cx, cy, r, WHITE)
        else:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=CYAN if st == 'now' else DIM, width=3)
            t = str(n)
            d.text((cx - d.textlength(t, font=font(20)) / 2, cy - 11), t, font=font(20), fill=CYAN if st == 'now' else DIM)
        d.text((x + 48, y + 5), name, font=font(25), fill=WHITE if st != 'todo' else DIM)
        nxt = [s for s in STATES if SEC_OF[s] == n + 1]
        if st == 'done' and nxt and nxt[0] in seg:
            t = f'{seg[nxt[0]]:.0f} s'
            d.text((x + 372 - d.textlength(t, font=font(22, False)), y + 8), t, font=font(22, False), fill=CYAN)
        elif st == 'now':
            t = '진행 중'
            d.text((x + 372 - d.textlength(t, font=font(20)), y + 9), t, font=font(20), fill=AMBER)
    # 여덟 번째 칸: 완주
    x, y = x0 + 22 + 404, y0 + 54 + 3 * 51
    if state == 'DONE':
        d.rounded_rectangle([x - 8, y - 5, x + 384, y + 43], 10, fill=TEAL)
        check(d, x + 18, y + 19, 17, WHITE)
        d.text((x + 48, y + 5), f'완주  {seg["DONE"]:.0f} s', font=font(25), fill=WHITE)
    else:
        d.text((x + 48, y + 5), '완주', font=font(25), fill=DIM)
        d.ellipse([x + 1, y + 2, x + 35, y + 36], outline=DIM, width=3)
    # 아래 띠
    x0, y0, bw, bh = BT
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], 14, fill=PANEL)
    big, sub = TITLE[state]
    if state == 'DONE':
        d.rounded_rectangle([x0, y0, x0 + 14, y0 + bh], 6, fill=CYAN)
        d.text((x0 + 40, y0 + 22), '임무 완료 — 7 / 7 구간 연속 완주', font=font(60), fill=CYAN)
        d.text((x0 + 42, y0 + 106), '판정은 시뮬레이터 기록(위치 · /vrx/contacts)으로 했다. 판단 · 유도 · 제어는 전부 Simulink.', font=font(26, False), fill=WHITE)
        cards = [('임무 시간', f'{seg["DONE"]:.0f} s'), ('게이트', f'{len(last.get("gates", []))} / 6'),
                 ('부표 선회', f'{last.get("search_i", 0)} / 3'),
                 ('접촉', f'{len(last.get("contacts", {}))} 건'),
                 ('경계 이탈', '있음' if last.get('boundary_violation') else '없음')]
        cx = x0 + bw - 20 - len(cards) * 150
        for k, (lab, val) in enumerate(cards):
            bx = cx + k * 150
            d.rounded_rectangle([bx, y0 + 22, bx + 138, y0 + bh - 22], 10, fill=(14, 62, 84))
            d.text((bx + 69 - d.textlength(val, font=font(38)) / 2, y0 + 40), val, font=font(38), fill=WHITE)
            d.text((bx + 69 - d.textlength(lab, font=font(21, False)) / 2, y0 + 100), lab, font=font(21, False), fill=CYAN)
    else:
        d.rounded_rectangle([x0, y0, x0 + 14, y0 + bh], 6, fill=TEAL)
        d.text((x0 + 40, y0 + 20), big, font=font(58), fill=WHITE)
        d.text((x0 + 42, y0 + 104), sub, font=font(30, False), fill=CYAN)
        if state != 'WAIT':
            t = f'Stateflow 상태  {state}'
            d.text((x0 + bw - 28 - d.textlength(t, font=font(30)), y0 + 30), t, font=font(30), fill=AMBER)
        t = '판단 · 유도 · 제어 = Mac 의 Simulink   ↔ TCP ↔   선체 · 센서 = Docker 의 가제보'
        d.text((x0 + bw - 28 - d.textlength(t, font=font(24, False)), y0 + 112), t, font=font(24, False), fill=MUTED)
    return im

# 가제보 화면 위에 얹는 것: 도구 막대 가리개(늘), 완주 띠(끝)
ov = Image.new('RGB', (396, 100), NAVY)
d = ImageDraw.Draw(ov)
d.text((18, 14), 'GAZEBO · VRX', font=font(30), fill=WHITE)
d.text((18, 58), '구간마다 시점 자동 전환', font=font(22, False), fill=CYAN)
ov.save(os.path.join(work, 'ov_static.png'))
ov = Image.new('RGB', (GZ[2], 110), (0, 127, 133))
d = ImageDraw.Draw(ov)
if done_ok:
    check(d, 80, 55, 34, WHITE)
    d.text((140, 12), '완주', font=font(56), fill=WHITE)
    t = f'{seg["DONE"]:.0f} s · 접촉 {len(last.get("contacts", {}))} 건 · 게이트 {len(last.get("gates", []))}/6 · 부표 {last.get("search_i", 0)}/3'
    d.text((290, 32), t, font=font(38), fill=WHITE)
ov.save(os.path.join(work, 'ov_done.png'))

# ---------- 합성 (배속은 입력 단계에서 걸어 필요한 장만 합성한다) ----------
k = 1.0 / speed
fps = 30 if speed > 1 else 15
hold = 5.0
bgl = os.path.join(work, 'bg.txt')
with open(bgl, 'w') as f:
    for i, (s, t0) in enumerate(starts):
        p = os.path.join(work, f'bg_{i:02d}_{s}.png')
        frame(s).save(p)
        t1 = starts[i + 1][1] if i + 1 < len(starts) else dur + 1.0
        if t1 - t0 > 0.01:
            f.write(f"file '{p}'\nduration {(t1 - t0) * k:.4f}\n")
    f.write(f"file '{p}'\n")
lst = os.path.join(work, 'gcs.txt')
with open(lst, 'w') as f:
    for x, y, p in zip(ts, ts[1:] + [ts[-1] + 2.0], fr):
        f.write(f"file '{p}'\nduration {(y - x) * k:.4f}\n")
    f.write(f"file '{fr[-1]}'\n")
pr = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', gz],
                    capture_output=True, text=True).stdout.strip().split(',')
gw, gh = int(pr[0]), int(pr[1])
top = 104                                   # xfce 패널 + 창 제목 + 가제보 주황 머리띠
chh = min(gh - top - 36, GZ[3])             # 아래 36 px(가제보 재생 단추 줄)는 버린다
cww = min(gw, int(chh * GZ[2] / GZ[3]) // 2 * 2)
d2 = dur * k
td = f"{t_done * k:.3f}" if done_ok else '1e9'
flt = (f"[0:v]trim=start={a - t_gz:.3f}:duration={dur:.3f},setpts=(PTS-STARTPTS)*{k:.6f},fps={fps},crop={cww}:{chh}:{(gw - cww) // 2}:{top},"
       f"scale={GZ[2]}:{GZ[3]}:flags=lanczos,eq=brightness=0.05:contrast=1.08:saturation=1.15[g];"
       f"[1:v]fps={fps},tpad=start_duration={(ts[0] - a) * k:.3f}:start_mode=clone,trim=duration={d2:.3f},setpts=PTS-STARTPTS,"
       f"scale={GC[2]}:{GC[3]}:flags=lanczos[c];"
       f"[2:v]fps={fps},trim=duration={d2:.3f},setpts=PTS-STARTPTS,format=yuv420p[b];"
       f"[b][g]overlay={GZ[0]}:{GZ[1]}[x1];[x1][c]overlay={GC[0]}:{GC[1]}[x2];"
       f"[x2][3:v]overlay={GZ[0]}:{GZ[1]}[x3];[x3][4:v]overlay={GZ[0]}:{GZ[1] + GZ[3] - 150}:enable='gte(t,{td})'[x4];"
       f"[x4]trim=duration={d2:.3f},tpad=stop_mode=clone:stop_duration={hold}[v]")
subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', gz, '-f', 'concat', '-safe', '0', '-i', lst,
                '-f', 'concat', '-safe', '0', '-i', bgl, '-framerate', str(fps), '-loop', '1', '-i', os.path.join(work, 'ov_static.png'),
                '-framerate', str(fps), '-loop', '1', '-i', os.path.join(work, 'ov_done.png'),
                '-filter_complex', flt, '-map', '[v]', '-c:v', 'libx264', '-preset', 'medium', '-crf', '23' if speed > 1 else '25',
                '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-t', f'{d2 + hold:.3f}', out], check=True)
print(out, f'{d2 + hold:.1f} s', '완주' if done_ok else '미완주(DONE 없음)')
