# 발표 스크립트 — USV 자율운항 텀프로젝트 (5 분 이내)

발표자료 `media/presentation.pptx` 10 장 · 합계 4 분 30 초 (제한 5 분). 순서는 요구조건 8-2 절의 계획(연속 완주 영상 → Simulink 구조 → Stateflow 차트 → 파이썬 인지 → 실시간 플롯 → 실패와 대책)을 따르되 5 분에 맞춰 줄였다. 슬라이드에는 말로 다 하지 않는 근거(표·식·수치)를 남겨 질문에 대비한다.
이 파일은 `tools/slides/write_script.py` 가 발표자 노트에서 만든다 — 고칠 때는 `tools/slides/make_slides.js` 를 고친다.

| 장 | 제목 | 배분 | 누적 |
|---|---|---|---|
| 1 | USV 자율운항 — 7개 임무 연속 수행 | 8 s | 0:08 |
| 2 | 연속 완주 영상 | 38 s | 0:46 |
| 3 | Simulink 구조 ① 최상위 모델 | 30 s | 1:16 |
| 4 | Simulink 구조 ② 유도 · 제어 · 추력배분 | 30 s | 1:46 |
| 5 | Stateflow 미션 차트 | 30 s | 2:16 |
| 6 | 파이썬 인지 · 실행 환경 | 35 s | 2:51 |
| 7 | 실시간 플롯 · 반복 결과 | 32 s | 3:23 |
| 8 | 실패와 대책 | 30 s | 3:53 |
| 9 | 수업자료 → 구현 | 22 s | 4:15 |
| 10 | 채점표 · 자기평가 | 15 s | 4:30 |

## 1. USV 자율운항 — 7개 임무 연속 수행  (8 s)

안녕하세요, 박수훈입니다. 3추진기 무인선이 해양누리 코스의 일곱 임무를 사람 개입 없이 연속으로 수행하게 만들었습니다. 발표자료와 영상, 소스코드는 첫 장의 GitHub 링크에 있습니다.

<sub>근거: README.md; tools/slides/results.json</sub>

## 2. 연속 완주 영상  (38 s)

[영상을 클릭해 재생합니다. 20배속, 약 33초.] 왼쪽은 Docker 안의 가제보, 오른쪽은 Mac의 MATLAB GCS입니다. 게이트 여섯 쌍을 지나 WP1에서 멈추고, 표식을 확인한 뒤 옆걸음으로 도킹합니다. 부표 세 개를 규정 방향으로 돌고, WP2에서 멈춘 다음 장애물 구간을 지나 종료 게이트를 통과합니다. 임무 시간 514초, 접촉은 0건이고 시뮬레이터 기록으로 판정했습니다. 가제보 화면은 소프트웨어 렌더링이라 몇 구간에서 갱신이 늦습니다. 그때도 시뮬레이션과 제어는 계속 진행되고, 해당 구간은 영상에 표시했습니다.

<sub>근거: media/demo_simulink.mp4 (원본), media/demo_simulink_20x.mp4; output/sl_v3_status.csv</sub>

## 3. Simulink 구조 ① 최상위 모델  (30 s)

최상위 모델입니다. Navigation이 위치 x_n, y_n, 선수각 psi와 속도 u, v, r을 내고, Perception이 front_min, avoid_rel, avoid_clear, bay를 받습니다. Mission이 mode를 정하면 Guidance가 u_d, v_d, psi_d를 만들고, Control이 X, Y, N으로, Allocation이 FL, FR, FB로 바꿔 Thrusters로 보냅니다. done은 Guidance에서 Mission으로 되돌아갑니다.

<sub>근거: matlab/img/TP_auto_vrx.png; matlab/build_tp_auto.m (Ctrl, Alloc); matlab/setup.m ctrl_prm; matlab/guide_fcn.m; output/sl_v2_status.csv</sub>

## 4. Simulink 구조 ② 유도 · 제어 · 추력배분  (30 s)

Guidance는 mode에 따라 LOS, 정지유지, 옆걸음, 궤도 선회, 회피 방향 중 하나로 u_d, v_d, psi_d를 냅니다. Control에서 전진은 항력 피드포워드와 PI로 X를, 선회는 선수각 P와 선회율 제어로 N을, 횡이동은 Y를 만듭니다. Allocation은 Y를 선수 추진기에 주고 나머지를 좌우 추진기에 나눕니다. 옆걸음 도킹의 선수각 오차는 최대 4.2도였습니다.

<sub>근거: matlab/img/TP_auto_vrx__{Guidance,Control,Allocation}.png; matlab/build_tp_auto.m (Guide, Ctrl, Alloc); matlab/setup.m ctrl_prm; official/60-텀프로젝트/TP_manual/TP_manual_setup.m alloc_prm; output/sl_v2_status.csv</sub>

## 5. Stateflow 미션 차트  (30 s)

판단은 Stateflow 차트 하나, 열두 상태입니다. 전이 조건은 모두 done이 현재 mode와 같을 때입니다. 표의 시각은 영상의 기록으로, 44초에 표식 식별, 79초에 옆걸음, 133초에 탐색, 369초에 장애물 구간에 들어갔습니다. 영상의 체크리스트와 GCS의 모드 글자가 이 상태입니다.

<sub>근거: matlab/img/TP_auto_vrx__Mission_chart.png; output/sl_v2_status.csv seg_times; ros2_ws/src/usv_mission/usv_mission/{localization,virtual_sensors,percep_bridge}_node.py; launch/haeyang_bringup.launch.py (autonomy:=false)</sub>

## 6. 파이썬 인지 · 실행 환경  (35 s)

파이썬은 인지까지만 합니다. 측위 노드가 usv odom을, 가상 센서 노드가 scan과 placards를 내고, 인지 요약 노드가 거리와 방향, 베이 번호 네 값을 percep 토픽으로 넘깁니다. 파이썬 판단, 제어 노드는 실행하지 않습니다. 제 환경은 Mac이라 가제보와 ROS 2는 Docker에서, MATLAB은 Mac에서 돌렸고, DDS가 통하지 않아 통신 블록 내부만 TCP로 바꿔 연결했습니다. 센서 검출은 가상 센서입니다.

<sub>근거: ros2_ws/src/usv_mission/usv_mission/{localization,virtual_sensors,percep_bridge,tcp_bridge}_node.py; launch/haeyang_bringup.launch.py (autonomy:=false); matlab/build_tp_tcp.m; matlab/README.md</sub>

## 7. 실시간 플롯 · 반복 결과  (32 s)

GCS 그래프에 명령을 점선으로 겹쳐 주행 중에 그렸습니다. RMS는 헤딩 정상상태 1.7도, 전진속도 0.14, 옆걸음 횡속도 0.05 미터 매 초, 위치유지 0.6미터로 네 기준을 모두 채웠습니다. 고친 뒤 3번 돌려 3번 전 항목을 통과했고 접촉은 없었습니다. 제한시간 7분 30초는 넘겼습니다.

<sub>근거: matlab/TP_mode_label.m; tools/rms_check.py; output/sl_v2_cmd.csv; docs/repeat_table.md; tools/slides/sl_results.py</sub>

## 8. 실패와 대책  (30 s)

수치는 실패 기록에서 올렸습니다. 자체 로그는 성공인데 접촉 토픽에 접촉이 찍혀 정지점을 옮겼고, 옆걸음은 선수 추진기 단독으로 바꿨습니다. 무접촉이던 주행도 다시 보니 부표에 3미터까지 붙어 있어서, 궤도에 접선으로 진입하게 고쳐 4.5미터로 벌렸습니다.

<sub>근거: docs/report.md §6; docs/agent_log.md §2; output/sl_v1_status.csv (접촉 1), output/sl_f*_status.csv</sub>

## 9. 수업자료 → 구현  (22 s)

교수님 자료의 월드와 배, 수동조종 모델의 Navigation, Thrusters, GCS 블록, 추력배분식은 그대로 썼고, Perception, Stateflow 차트, Guidance, Control과 인지 노드, Mac용 하네스, 검증 도구를 새로 만들었습니다.

<sub>근거: matlab/build_tp_auto.m 머리말; matlab/setup.m; official/60-텀프로젝트/TP_manual/build_tp_manual.m; ros2_ws/src/usv_mission/usv_mission/avoid.py</sub>

## 10. 채점표 · 자기평가  (15 s)

자기평가는 93점입니다. 제한시간 7분 30초 초과, ROS 2 블록 직접 연동 미검증, 플롯 구성, 채점 PC 재현 미확인과 반복 3회만큼 뺐습니다. 인지 입력이 가상 센서라는 한계가 있습니다. 감사합니다.

<sub>근거: official/텀프로젝트_요구조건.md §4; tools/slides/results.json</sub>

## 질문 대비

- **왜 Simulink 를 ROS 2 블록이 아니라 TCP 로 붙였나** — Mac 의 MATLAB 과 Docker 컨테이너 사이에서 DDS 가 통하지 않았다(디스커버리 서버·유니캐스트 피어 모두 실패). 제출 모델 `TP_auto_vrx.slx` 는 ROS 2 블록 그대로이고, 통신 상자 셋의 속만 바꾼 `TP_auto_tcp.slx` 로 폐루프를 검증했다. ROS 2 블록 직접 연동은 Windows + WSL 에서 확인이 남았다.
- **가상 센서는 어디까지인가** — LiDAR 히스토그램과 표식 검출만 월드 기하로 합성했다. GPS·IMU·추진기·유체력·접촉 판정은 가제보 그대로다.
- **7 분 30 초를 넘긴 이유** — 위치유지 접근과 탐색 선회를 접촉 여유 위주로 잡았다. 순항 속력과 정지 판정 대기를 줄이면 단축 여지가 있다.
- **파이썬 제어기(`controller_node.py`)가 저장소에 있는데** — ROS 2 단독 기준 구현용이다. Simulink 주행은 `autonomy:=false` 로 그 노드를 띄우지 않는다.
