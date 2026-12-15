# 텀프로젝트 보고서 — haeyangnuri 7 구간 자율운항

박수훈 (선박해양공학과 202001711) · 충남대학교 캡스톤디자인 (2026-2) · 저장소 https://github.com/PrakSuHun/cnu-usv-autonomy-capstone

## 1. 목표와 범위

교수님 공식 월드 `haeyangnuri`(3·15 해양누리공원 앞, 원점 35.1862095 N 128.5665903 E)에서 WAM-V(선미 2 + 선수 1 추진기)가 출발선(동 0, 북 −32)에서
① 항로추종(게이트 6 쌍) → ② 위치유지 WP1 → ③ 옆걸음 도킹 → ④ 탐색(부표 3 개 규정 방향 선회) → ⑤ 위치유지 WP2 → ⑥ 장애물 회피 → ⑦ 종료 게이트를
**사람 개입 없이 한 번에** 지난다 (요구조건 1·3 장). 판정 수치(반경 5 m·0.1 m/s·5 s, 선수각 오차 ≤5°, 접촉 1.83 m, 가상경계)는 요구조건 3 장의 값을 그대로 쓴다.

## 2. 개발 환경과 정직한 고지

| 항목 | 내용 |
|---|---|
| PC | MacBook (Apple M4 Pro, 24 GB). Windows/WSL·GPU 없음 |
| 시뮬레이터 | Docker(OrbStack) 컨테이너: Ubuntu 22.04 + ROS 2 Humble + Gazebo Garden 7.0.0(arm64 apt) + VRX humble + ros_gz 소스 빌드 |
| 월드·배 | 교수님 `haeyangnuri.sdf`, `make_wamv_term.sh lite` 로 만든 `wamv_term_lite.urdf` (저장소에 `official/` 로 동봉) |
| 인지 입력 | **가상 센서** — 소프트웨어 렌더링(llvmpipe)에서 Gazebo GPU LiDAR·카메라가 돌지 않아(ogre2: 출력 없음, ogre: ~1 Hz + 시뮬 정지) 월드 기하와 GPS/IMU 자선 위치로 LiDAR 스캔·표식 검출을 합성 (`virtual_sensors_node`). 실제 센서 노드(`lidar_node`, `camera_node`)는 같은 토픽으로 구현했으나 공식 월드에서는 GPU PC 가 없어 검증하지 못함 |
| 시뮬레이션 그대로인 것 | GNSS·IMU·3 추진기·선체 유체역학·파랑·접촉 센서(`/vrx/contacts`) |
| Simulink/Stateflow | `matlab/build_tp_auto.m` 이 Stateflow 12 상태 차트 + 유도·제어·추력배분 블록의 `TP_auto_vrx.slx` 를 생성(MATLAB R2026b, 컴파일 통과, 캡처 `matlab/img/`). **Mac 의 Simulink 가 컨테이너 속 가제보 배를 실제로 몰아 7 구간을 완주**했다 — DDS 가 통하지 않아 통신 상자 셋만 TCP 로 바꾼 복사본 `TP_auto_tcp.slx` + 중계 노드 `tcp_bridge_node`(제어 없음)를 썼다(5-3 절). 제출 모델의 ROS 2 블록 직접 연동은 미검증 |

## 3. 설계 요약

- **측위** `localization_node`: WGS84 → ECEF → ENU, IMU 쿼터니언 → 선수각, GPS 안테나(선체 중심 뒤 0.85 m)를 선수각으로 보정, 속도는 위치 미분 + 1 차 필터.
- **인지** `virtual_sensors_node`: 월드 SDF 의 부표(원)·차단벽(22×0.9 m 상자)·도크 벽에 광선 72 개(5°)를 쏴 `LaserScan`, 표식·부표를 핀홀(640×360, HFOV 80°)로 투영해 `{shape, color, cx, cy}` JSON.
- **판단** `mission_haeyang_node`: 상태기계 12 상태(`GATES → WP1 → DOCK_LOOK → DOCK_ALIGN → DOCK_SWAY → DOCKED → DOCK_EXIT → SEARCH → WP2 → OBS → GOAL → DONE` + `ESCAPE`). LOS 유도, VFH 축약판 회피(`avoid.py`), 표식 투표로 베이 식별, 3 자유도 PD 정지, 선수추진기 옆걸음. 모든 항해 상태에 공통 안전장치(25 s 접근 정체 · 8 s 걸림 → 6 s 후진 탈출).
- **제어** `controller_node`: 전진 PI + 항력 피드포워드(X_u 51.3, X_uu 72.4), 선회 P + 피드포워드(차동 추력), 횡 PI(선수추진기 ±400 N). 20 Hz, 명령 1 s 끊기면 0 N.
- **좌표·게인**은 전부 `ros2_ws/src/usv_mission/config/mission_haeyang.yaml` 한 곳.

## 4. 재현 절차

```bash
git clone https://github.com/PrakSuHun/cnu-usv-autonomy-capstone.git && cd cnu-usv-autonomy-capstone
bash run_all.sh                 # ROS_DOMAIN_ID=7 GZ_PARTITION=hy1 · 빌드 → URDF → 월드·노드 → 배 풀기 → 자율주행
bash stop.sh
# 반복 검증·분석
bash scripts/repeat_haeyang.sh 5 r
python3 tools/analyze_haeyang.py output/hy_r1_status.csv output/hy_r1_contacts.txt
python3 tools/plot_haeyang.py output/hy_r1_status.csv media/trajectory_haeyang.png
# 2 칸 영상 녹화 (Docker/noVNC 환경)
bash scripts/record_haeyang.sh demo
```
Docker 로 돌릴 때는 `./scripts/run.sh up → build → sim|headless|validate|demo` (README 1-2 절).

## 5. 결과

### 5-1. 대표 주행 (`output/rec_rec6_*`, 영상 `media/demo_haeyang.mp4` — 2 칸: 가제보 + GCS, 경과 시간 표시)

| 항목 | 값 |
|---|---|
| 임무 시간 (출발 → 종료 게이트) | **506.9 s** |
| 구간 시간 [s] | 항로 25.1 · WP1 16.7 · 도킹 91.5 · 탐색 178.5 · WP2 50.0 · 장애물 136.4 · 종료 8.7 |
| ① 게이트 | 6/6 통과, 중심선 x 오차 ≤ 1.05 m |
| ②⑤ 위치유지 | WP1 평균 거리 3.91 m · WP2 3.88 m (반경 5 m, ≤0.1 m/s, 6 s) |
| ③ 도킹 | 베이 2(지정 초록 원) 투표 30 표, 옆걸음 선수각 오차 최대 1.7°·평균 1.0°, 전진 |u| ≤ 0.08 m/s, 북 26.0 m 진입 |
| ④ 탐색 | 빨강 −461°(시계) · 초록 −402°(시계) · 노랑 +350°(반시계), 부표 최근접 3.13 m |
| ⑥ 장애물 | 최소 전방 여유 10.3 m, 가상경계 이탈 없음 |
| 접촉 | `/vrx/contacts` **0 건**, ESCAPE 0 회 |

### 5-2. 반복 시행 5 회 (`docs/repeat_table.md`)

**완주 5/5 · 임무 시간 506.0 ± 0.6 s · 접촉 0 · ESCAPE 0 · 경계 이탈 0.** 게이트 6/6, 위치유지 2 곳, 탐색 3/3(방향 전부 규정대로), 옆걸음 선수각 오차 최대 2.0~3.5°.
지정 표식을 파랑 네모·빨강 삼각형으로 바꿔도 각각 베이 1·3 을 식별해 옆걸음 도킹·완주했다(525.8 s · 538.9 s, 접촉 0; `docs/repeat_table.md`).
시간 편차가 작은 것은 바람·파랑 0 의 결정적 시뮬레이션에 같은 코드·파라미터를 돌렸기 때문이며, 비결정성은 가상 LiDAR 잡음(0.05 m)과 노드 타이밍뿐이다.

### 5-3. Simulink 폐루프 — Stateflow · 유도 · 제어가 가제보 배를 몬 결과

Mac 의 MATLAB R2026b 에서 `TP_auto_tcp.slx`(= `TP_auto_vrx.slx` 복사, 통신 상자 셋만 TCP)를 돌려 컨테이너 속 가제보 배를 몰았다. 컨테이너에는 측위·가상 센서·인지 요약·TCP 중계 노드만 있고 **파이썬 판단·제어 노드는 띄우지 않았다**(`autonomy:=false`). `bash scripts/sl_cycle.sh f1 gui rec`, `f3`~`f6`(헤드리스).

**전 항목 통과 5/5 · 임무 시간 515.3 ± 1.0 s · 접촉 0 · 경계 이탈 0.** 상태 전이는 Stateflow 가 보낸 mode 를 중계 노드가 시각과 함께 기록한 것이고(GATES → WP1 → DOCK_LOOK → DOCK_ALIGN → DOCK_SWAY → DOCKED → DOCK_EXIT → SEARCH → WP2 → OBS → GOAL → DONE), 게이트 통과·부표 선회 각·경계 이탈·접촉은 시뮬레이터 위치와 `/vrx/contacts` 로 따로 셌다.

| 회 | 완주 | 시간(s) | 게이트 | WP1 연속 유지(s) | 도킹(선수각 최대°) | 탐색 | WP2 연속 유지(s) | 장애물 | 경계이탈 | 접촉 (기록 파일 / 중계 노드) | 접촉·인지 토픽 연결 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | O | 514.8 | 6/6 | 8.1 O | O (4.0) | 3/3 | 8.8 O | O | X | 0 / 0 | O |
| 2 | O | 513.8 | 6/6 | 8.1 O | O (3.9) | 3/3 | 6.3 O | O | X | 0 / 0 | O |
| 3 | O | 515.8 | 6/6 | 8.7 O | O (3.8) | 3/3 | 8.6 O | O | X | 0 / 0 | O |
| 4 | O | 516.2 | 6/6 | 8.8 O | O (3.8) | 3/3 | 8.6 O | O | X | 0 / 0 | O |
| 5 | O | 516.0 | 6/6 | 8.9 O | O (4.0) | 3/3 | 8.6 O | O | X | 0 / 0 | O |

전 항목 통과 5/5 · 완주 5/5 · 시간 평균 515.3 s ± 1.0

회차 1 = f1(가제보 화면 + GCS 녹화), 2~5 = f3~f6(헤드리스).

- 파이썬 기준 구현(506.0 s)보다 약 9 s 긴 것은 위치유지 시간을 6 → 8 s 로 늘린 것(2 곳, +4 s)과 노랑 부표를 떠나기 전 궤도를 더 도는 것(+5 s 안팎) 때문이다.
- 영상: `media/demo_simulink.mp4` (1 회차, 끊김 없는 547 s — 왼쪽 가제보, 오른쪽 MATLAB GCS: 위성지도 항적·선수방향·모드 글자(= Stateflow 상태)·그래프 넷), 20 배속 `media/demo_simulink_20x.mp4`.
- 수정 전 실행(t1 접촉 1, g1 참값 유지 4.8 s, s1 접촉 1)은 6 절 표에 원인과 함께 남겼고 이 집계에는 넣지 않았다. t2·g1 은 접촉 토픽 연결 확인이 없던 기록이라 역시 뺐다.
- f2 는 집계에서 뺐다: 컨테이너 안에서 가상 센서 ↔ 인지 요약 노드의 DDS 발견이 안 돼 인지 값이 한 번도 오지 않았고(`clear` 99 고정, `percep_ok` false), Simulink 가 기본값으로 달리다 도킹장에 닿았다. 원인은 `stop_sim.sh` 가 못 죽인 VRX 보조 노드(`pose_tf_broadcaster` 등)가 120 개 넘게 쌓인 것 — 정리 스크립트를 고치고, 인지 값이 들어오는지 확인한 뒤에만 MATLAB 을 붙이게 했다(`percep_ok`, 미수신 시 `valid=0`). 모델·파라미터는 f1 과 같다.
- 한계: 통신은 TCP 중계 하네스다. 제출 모델의 ROS 2 블록으로 직접 붙는 실행은 미검증.

### 5-4. 고친 뒤의 Simulink 폐루프 3 회 (2026-12-16) — 최종

5-3 의 다섯 번은 접촉 0 이었지만, 위치 기록을 다시 재 보니 탐색 부표에 3.01~3.09 m 까지 붙어 있었고(접촉 한계 2.95 m) 같은 코드의 여섯 번째 주행(v1)에서 노랑 부표에 닿았다.
부표 궤도에 접선으로 진입하도록 유도를 고치고(`matlab/guide_fcn.m`), MATLAB GCS 그래프에 명령값을 겹쳐 그리게 한 뒤(`matlab/TP_mode_label.m`) 다시 돌렸다.

**전 항목 통과 3/3 · 임무 시간 514.0 ± 0.5 s · 접촉 0 · 경계 이탈 0 · 탐색 부표 최근접 4.50~4.56 m.**

| 회 | 완주 | 시간(s) | 게이트 | WP1 연속 유지(s) | 도킹(선수각 최대°) | 탐색 | WP2 연속 유지(s) | 장애물 | 경계이탈 | 접촉 (기록 파일 / 중계 노드) | 접촉·인지 토픽 연결 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | O | 513.4 | 6/6 | 6.4 O | O (3.6) | 3/3 | 6.4 O | O | X | 0 / 0 | O |
| 2 | O | 514.2 | 6/6 | 8.5 O | O (4.0) | 3/3 | 5.8 O | O | X | 0 / 0 | O |
| 3 | O | 514.4 | 6/6 | 8.8 O | O (4.2) | 3/3 | 5.8 O | O | X | 0 / 0 | O |

전 항목 통과 3/3 · 완주 3/3 · 시간 평균 514.0 s ± 0.5

회차 1 = v2(가제보 화면 + MATLAB GCS 녹화), 2 = r1(헤드리스), 3 = v3(가제보 화면 + MATLAB GCS 녹화 — 발표 영상).

실시간 플롯(실선 실제 · 점선 명령)의 RMS, 녹화 회차 `v3`: 헤딩 정상상태 1.75° (기준 ≤ 5°, 전 구간 15.5°) · 전진속도 0.140 m/s (≤ 0.2) · 옆걸음 횡속도 0.045 m/s (≤ 0.15) · 위치유지 WP1 0.58 m / WP2 0.59 m (≤ 1.0). 회차별 값과 정의는 `docs/repeat_table.md`.

- 영상: `media/demo_simulink.mp4` (v3, 구간을 자르지 않은 원본 — 왼쪽 가제보(구간마다 시점 전환), 오른쪽 MATLAB GCS, 아래 구간 체크리스트는 Stateflow 상태 전환 시각), 20 배속 `media/demo_simulink_20x.mp4`.
- 제한시간 가산 기준(7 분 30 초)은 넘는다. 탐색 구간이 190 s 로 가장 길다.
- 고친 뒤의 반복은 3 회뿐이다(녹화 2 + 헤드리스 1, 시간 관계로 중단).
- 가제보 화면 녹화의 한계: 소프트웨어 렌더링(llvmpipe) 가제보 화면은 수 초~수십 초씩 갱신이 멈춘다(녹화 7 개 모두; 발표 영상 v3 는 8 구간 · 합 135 s · 최장 63 s / 556 s). 그동안에도 시뮬레이션과 제어는 진행되고(상태 기록 · MATLAB GCS 는 계속 바뀜) 판정은 시뮬레이터 기록으로 했다. 영상은 자르지 않았고, 멈춘 구간은 `tools/make_demo_video.py` 가 찾아 화면에 표시한다(`output/sl_v3_gz_stalls.txt`). 원인은 고치지 못했다. 5 회 반복은 고치기 전 집계(5-3)와 ROS 2 기준 구현(5-2)에만 있다.
- 한계는 5-3 과 같다: 통신은 TCP 중계 하네스, 제출 모델의 ROS 2 블록 직접 연동은 미검증. ROS 2 기준 구현(파이썬)은 접선 진입으로 고치지 않았다.

## 6. 실패 분석 — 반복 실행에서 드러난 문제와 수정

| 회 | 증상 | 원인 | 수정 | 근거 |
|---|---|---|---|---|
| hy4~6 | 헤드리스인데 시뮬레이션이 멈춤 | 렌더링 센서 제거 정규식이 `<sensor name= type=>` 속성 순서를 가정 | 순서 무관 정규식 | 커밋 c5ff5be |
| hy6 | 배가 전혀 안 움직임 | gz-sim 7.0.0 Thruster 가 VRX `<topic>` 무시 | 기본 토픽 `/model/wamv/joint/*/cmd_thrust` 로 브리지 (bow 포함) | 로그 "Thruster listening to …" |
| hy7 | WP1 정지 중 진동·중단 | 게인 과대, 전환 거리 7 m, 부표가 비상 장애물로 잡힘 | 회피 없이 LOS 접근, 2.5 m 전환, PD 완화·불감대, 접근 감속 | 커밋 c7c7f78·860e0bd |
| hy7 | 옆걸음 중 선수각 89.8° 틀어짐 | 선미 추진기 방위각 벡터링의 과도 응답 | 선수추진기 단독 횡추력 + 선수각 오차 >25° 정지·>10° 반속 | 커밋 d7964aa |
| hy8 | DOCK_LOOK 에서 850 s 정지 | 경유점이 우측 40° 라 전진하며 돌다 3 m 앞 WP1 부표에 올라탐. 이 분기엔 정체 감시 없음 | 부표 근처는 제자리 선회 후 전진(pivot 25°), 경유점 2 개(부표 3 m 이격), **공통 걸림 감지**(전진 명령 중 8 s 정지 → ESCAPE) | 커밋 7086f20 |
| hy9 | WP2 접근 중 진입 게이트 부표(−30,−10)에 걸림 | 위치유지 접근이 거리와 무관하게 회피 OFF LOS | 6 m 밖은 회피 ON 순항, 노랑 부표 → WP2 경유점(−28, 0) | 커밋 7086f20 |
| hy10 | 자체 로그는 "성공"인데 `/vrx/contacts` 에 WP1·WP2 부표 접촉 4 s·15 s | 정지점 3 m = 선수 돌출 2.45 + 부표 0.5 → 여유 0.05 m, 제자리 선회 시 회전 중심이 선미 쪽이라 중심이 1~2 m 쓸림 | 정지점 4 m, 분석 도구가 접촉 토픽을 집계 | 커밋 43c46ce |
| hy10·11 | 경계 이탈 오탐 | 진입점(−30,−15)이 경계선 위라 진입 직후 플래그 | 구역 안에 들어온 뒤부터 감시 | 커밋 92204c3 |
| rec3·4 | 미션이 WAIT 에서 시작하지 않음 | 죽은 노드의 유령 DDS 참여자와 `/dev/shm` Fast-DDS 조각 513 개가 토픽 발견을 막음 (GPS 구독자 0) | 종료 스크립트가 유령 노드·공유메모리 정리 | 커밋 e8d6b49 |
| rec5 | 가제보 GUI 가 탐색 구간에서 멈춤 (시뮬은 계속) | 소프트웨어 렌더링 GUI 의 간헐 정지 | 녹화 중 화면 변화 감시로 조기 발견, 재녹화(rec6 정상) | output/rec_rec5 |
| sl_t1 | (Simulink) 완주했으나 WP2 부표 접촉 1 회, 참값 속력 기준 위치유지 3~4 s | Control 전진 PI 게인이 파이썬의 절반(추진기 한 쪽 ↔ 합력), 정지점 0.7 m 앞에 멈춤 | `X = FF + 2(kp·e + ∫)`, 감속 기준 `avoid_clear` 를 파이썬과 같게 | agent_log 2-10·2-11 |
| sl_g1 | (Simulink) WP2 참값 속력 기준 연속 유지 4.8 s | 유도가 보는 측위 속력이 참값보다 늦음 | 유지 시간 6 → 8 s, `tools/hold_check.py` 로 참값 판정 | agent_log 2-12 |
| sl_s1 | (Simulink) 노랑 부표 접촉 1 회 + 상태 기록 0 바이트 | 궤도를 떠나는 직선이 부표 1.6 m 옆(회피 여유에만 의존), `ros2 topic echo` 발견 실패 | 직선이 3.5 m 안이면 궤도를 더 돈다, 기록은 중계 노드가 직접(접촉 토픽 연결 수 포함) | agent_log 2-13·2-14 |
| sl_f2 | (Simulink) 인지 값 미수신 → 도킹장 접촉, 미완주 | `stop_sim.sh` 가 VRX 보조 노드(`pose_tf_broadcaster` 등)를 못 죽여 120 개 넘게 쌓임 → 컨테이너 안 DDS 발견 실패 | 정리 스크립트에 보조 노드 추가, 인지 값 수신(`percep_ok`) 확인 뒤에만 출발, 미수신이면 `valid=0` | agent_log 2-15 |
| sl_v1 | (Simulink) 노랑 부표 접촉 1 회(t = 278.9 s). 통과로 집계했던 f1·f3~f6 도 같은 자리에서 3.01~3.09 m | 궤도 첫 점을 현재 방위각에 둬 부표를 정면으로 보고 진입 → 궤도 위에서 90° 꺾으며 안쪽으로 2 m 쓸림 (접촉 한계 2.95 m) | 궤도 **접선 진입**(`atan2 ± acos(R/d)`), 집계에 부표 최근접 거리 추가 → 4.50~4.56 m | agent_log 2-16 |
| — | MATLAB GCS 그래프에 명령값이 없음 (4-D4~D7 미충족) | 교수님 GCS 를 그대로 써 실제값만 그림 | `TP_mode_label.m` 이 Guidance 명령을 점선으로 덧그리고 기록 → `tools/rms_check.py` | agent_log 2-17 |

교훈: (1) 안전장치는 상태별이 아니라 **공통 계층**에, (4) "접촉 0" 만 세지 말고 **여유 거리**를 같이 잰다, (2) 성공 판정은 자체 로그가 아니라 **시뮬레이터 기록(접촉 토픽)** 으로, (3) 좌표·여유는 **계산으로 검증**(선체 치수 포함).

## 7. 한계와 다음 단계

- 인지 입력이 가상 센서: 실제 센서 잡음·오검출·가림은 검증하지 못함 → GPU PC 에서 `virtual_sensors:=false` 로 `lidar_node`·`camera_node` 검증.
- 바람·조류 0 조건: 외란 하 위치유지·옆걸음 미검증.
- 탐색 구간(≈180 s)이 전체의 1/3 — 선회 속도 상향과 경유점 수 조정으로 단축 여지.
- Simulink 폐루프는 TCP 중계 하네스(`TP_auto_tcp.slx`)로 검증했다. 제출 모델 `TP_auto_vrx.slx` 의 ROS 2 블록이 가제보에 직접 붙는 실행(Windows MATLAB + WSL: `AUTONOMY=0 bash run_all.sh` + Run)은 미검증 — 다음 단계.
- MATLAB GCS 의 전진속도 u 와 횡속도 v 는 한 축(속도)에 같이 그려진다(명령은 각각 점선). 위치 명령은 위치유지 구간의 정지점만 그린다.
- 임무 시간이 제한시간 가산 기준(7 분 30 초)을 넘는다.
- ROS 2 기준 구현(파이썬)의 탐색 진입은 고치지 않아 부표 여유가 3.13~3.18 m 로 작다.

## 8. AI 에이전트 활용

`docs/agent_log.md` — 프롬프트 기록, 초안 → 최종 수정 사유 18 건, 자주 틀린 지점. 커밋 이력이 원본 기록.
