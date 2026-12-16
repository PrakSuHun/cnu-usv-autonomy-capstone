#!/usr/bin/env python3
"""생성기 판 발표자료의 스크립트(output/ppt-redesign/script.md)를 발표자 노트에서 만든다.
최종 대본 docs/presentation_script.md 는 손으로 쓴 것이라 여기서 덮어쓰지 않는다.

  python3 tools/slides/write_script.py      (make_slides.js 가 쓴 output/ppt-redesign/notes.json 을 읽는다)
슬라이드 노트와 스크립트가 따로 놀지 않게 한 곳(tools/slides/make_slides.js)에서만 고친다.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
N = json.loads((ROOT / 'output/ppt-redesign/notes.json').read_text())
tot = sum(x['seconds'] for x in N)
L = ['# 발표 스크립트 — USV 자율운항 텀프로젝트 (5 분 이내)', '',
     f'생성기 판 발표자료 `output/ppt-redesign/presentation_generated.pptx` {len(N)} 장 · 합계 {tot // 60} 분 {tot % 60} 초 (제한 5 분). '
     '순서는 요구조건 8-2 절의 계획(연속 완주 영상 → Simulink 구조 → Stateflow 차트 → 파이썬 인지 → 실시간 플롯 → 실패와 대책)을 따르되 5 분에 맞춰 줄였다. '
     '슬라이드에는 말로 다 하지 않는 근거(표·식·수치)를 남겨 질문에 대비한다.',
     '이 파일은 `tools/slides/write_script.py` 가 발표자 노트에서 만든다 — 고칠 때는 `tools/slides/make_slides.js` 를 고친다.', '',
     '| 장 | 제목 | 배분 | 누적 |', '|---|---|---|---|']
acc = 0
for x in N:
    acc += x['seconds']
    L.append(f"| {x['n']} | {x['title']} | {x['seconds']} s | {acc // 60}:{acc % 60:02d} |")
L.append('')
for x in N:
    L += [f"## {x['n']}. {x['title']}  ({x['seconds']} s)", '', x['text'], '', f"<sub>근거: {x['src']}</sub>", '']
L += ['## 질문 대비', '',
      '- **왜 Simulink 를 ROS 2 블록이 아니라 TCP 로 붙였나** — Mac 의 MATLAB 과 Docker 컨테이너 사이에서 DDS 가 통하지 않았다(디스커버리 서버·유니캐스트 피어 모두 실패). '
      '제출 모델 `TP_auto_vrx.slx` 는 ROS 2 블록 그대로이고, 통신 상자 셋의 속만 바꾼 `TP_auto_tcp.slx` 로 폐루프를 검증했다. ROS 2 블록 직접 연동은 Windows + WSL 에서 확인이 남았다.',
      '- **가상 센서는 어디까지인가** — LiDAR 히스토그램과 표식 검출만 월드 기하로 합성했다. GPS·IMU·추진기·유체력·접촉 판정은 가제보 그대로다.',
      '- **7 분 30 초를 넘긴 이유** — 위치유지 접근과 탐색 선회를 접촉 여유 위주로 잡았다. 순항 속력과 정지 판정 대기를 줄이면 단축 여지가 있다.',
      '- **파이썬 제어기(`controller_node.py`)가 저장소에 있는데** — ROS 2 단독 기준 구현용이다. Simulink 주행은 `autonomy:=false` 로 그 노드를 띄우지 않는다.', '']
(ROOT / 'output/ppt-redesign/script.md').write_text('\n'.join(L))
print('output/ppt-redesign/script.md', len(N), 'slides', tot, 's')
