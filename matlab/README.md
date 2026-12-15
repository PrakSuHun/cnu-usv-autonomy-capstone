# matlab/ — Simulink · Stateflow 자율운항 모델

| 파일 | 역할 |
|---|---|
| `setup.m` | 모델 준비 스크립트: 경로(`official/_tools`, `TP_manual`)와 미션 지점·판정값·제어 게인을 베이스 워크스페이스에 올린다. 교수님 `TP_manual_setup.m`(시간·원점·추진기 배치·ROS Domain)을 먼저 부른다 |
| `build_tp_auto.m` | 생성 스크립트: `TP_auto_vrx.slx` 를 만든다 (Perception · Navigation · **Mission(Stateflow)** · Guidance · Control · Allocation · Thrusters · GCS · Logging) 와 `img/` 캡처 |
| `guide_fcn.m` | Guidance 블록의 MATLAB 함수 본문 — 파이썬 `mission_haeyang_node.py` 의 상태별 거동을 NED 로 옮긴 것 |
| `TP_auto_init.m` | 모델 InitFcn — `setup` → 교수님 `TP_manual_init`(Domain ID·토픽 확인·RTF 페이싱·GCS 창) |
| `TP_mode_label.m` | 교수님 GCS(`TP_gcs.m`, 고치지 않음) 창 위에 덧그린다: 현재 모드(= Stateflow 상태)와 경과 시간(4-D3), 그래프에 **명령값 점선**(ψ_cmd · u_cmd · v_cmd · 위치유지 정지점 x_cmd y_cmd — 4-D4~D7). 명령·실제 기록도 모아 둔다 |
| `test_guide_offline.m` | Simulink 없이 유도 함수를 운동학 모델로 끝까지 돌리는 오프라인 검증 (MATLAB·Octave 공용) → `img/offline_track.png` |
| `TP_auto_vrx.slx` | 생성된 모델 (`build_tp_auto` 가 만든다; 생성 결과도 저장소에 넣음) |
| `build_tp_tcp.m` | **Mac + Docker 검증 하네스** 생성 스크립트: `TP_auto_vrx.slx` 를 복사해 ROS 블록이 든 상자 셋(Perception · Navigation · Thrusters)의 속만 TCP 로 바꾼 `TP_auto_tcp.slx` 를 만든다. Mission(Stateflow) · Guidance · Control · Allocation · GCS · Logging 은 그대로다 |
| `tcp_io.m` | MATLAB ↔ 컨테이너 `tcp_bridge_node` 통신 (한 줄 JSON). 자료에 붙어 오는 가제보 시각에 모델 시각을 맞춘다 |
| `TP_tcp_init.m` · `TP_tcp_stop.m` · `TP_tcp_write.m` | 하네스 모델의 InitFcn(파라미터·GCS 창·접속) · StopFcn(추력 0·요약) · 추력 송신(DONE 3 s 뒤 모델 정지) |
| `run_tp_tcp.m` | 하네스 모델을 끝까지 돌리고 GCS 기록을 `output/sl_<태그>_simulink.mat`, 명령·실제 기록을 `output/sl_<태그>_cmd.csv`(→ `tools/rms_check.py`) 에 남긴다. 둘째 인자 `true` 면 GCS 창을 2 s 마다 캡처 |
| `TP_auto_tcp.slx` | 생성된 하네스 모델 |
| `img/` | Simulink 캡처(최상위·각 상자·Stateflow 차트) 와 오프라인 검증 궤적 |

## 실행

```bash
# 1) 컨테이너/WSL — 월드·배·측위·인지 노드만 (판단·제어는 Simulink 가 맡는다)
AUTONOMY=0 bash run_all.sh
```
```matlab
% 2) MATLAB (ROS Toolbox · Simulink · Stateflow 필요) — MATLAB 과 가제보가 같은 호스트(Windows + WSL)일 때. Mac + Docker 는 아래 하네스
cd matlab; setup
build_tp_auto            % 처음 한 번 (TP_auto_vrx.slx 생성)
open_system('TP_auto_vrx'); % Run — InitFcn 이 Domain ID(7)·토픽을 확인하고 GCS 창을 띄운 뒤 GATES 부터 시작한다
```

## 신호 흐름 (교수님 TP_manual_vrx 와 같은 뼈대 — ManualPad 자리에 판단·유도·제어)

```
/usv/percep/{front_min,avoid_rel,avoid_clear,bay}  ─▶ Perception ─┐
/wamv/sensors/gps · ground_truth_odometry          ─▶ Navigation ─┤ (NED x_n y_n psi u v r)
                                                                   ▼
   Mission (Stateflow 12 상태) ──mode──▶ Guidance ──u_d v_d psi_d──▶ Control ──X Y N──▶ Allocation ──FL FR FB──▶ Thrusters
            ▲                               │ done (구간 완료 번호, Unit Delay 로 되먹임)
            └───────────────────────────────┘
   GCS (TP_gcs.m 위성지도·플롯 + TP_mode_label 모드 글자·명령값 점선) · Logging (log_tp: 측위 6 + 추력·명령 + t + mode + u_d v_d psi_d)
```

- 파이썬 쪽 `percep_bridge_node` 가 `/usv/scan`·`/usv/placards` 를 숫자 네 개로 요약해 준다 (인지). 어느 점으로 갈지·언제 구간을 넘길지는 전부 Simulink/Stateflow 가 정한다.
- Guidance 는 `/usv/percep/goal_rel` 로 목표 상대방위를 보내 회피기가 그 기준으로 진행 방위를 고르게 한다.
- 추력 한계는 교수님 `TP_manual_setup.m` 의 `alloc_prm`(선미 ±500 N · 선수 ±250 N)을 그대로 쓴다. 파이썬 기준 구현(±1200 N · ±400 N)보다 낮지만 같은 임무 시간이 나온다.
- 좌표는 NED. 미션 지점은 `setup.m` 에서 [북 동] 으로 적고, `guide_fcn.m` 안에서 파이썬과 같은 ENU 로 바꿔 계산한다.

## Mac + Docker 에서 돌리기 (TCP 중계 하네스)

Mac 의 MATLAB 과 Docker(OrbStack) 컨테이너 사이에는 ROS 2(DDS) 가 통하지 않는다(아래 "DDS 시도 내역"). 그래서 컨테이너에
아무 판단도 하지 않는 중계 노드 `tcp_bridge_node`(측위·인지 요약 → TCP 7777, 받은 추력 → 추진기 토픽)를 두고,
모델의 통신 상자 셋만 TCP 로 바꾼 복사본 `TP_auto_tcp.slx` 로 가제보 배를 몬다.

```bash
bash scripts/sl_cycle.sh a1            # 한 번에: 컨테이너 시뮬레이터(autonomy:=false) → MATLAB run_tp_tcp → 시뮬레이터 기록 분석
bash scripts/sl_cycle.sh a2 gui rec    # 가제보 화면 녹화(구간마다 시점 전환) + GCS 창 캡처까지
docker exec usv bash -c 'cd ~ && python3 tools/make_demo_video.py a2 10'   # → output/sl_a2_demo.mp4 (10 배속; 배속을 빼면 원본 길이)
python3 tools/rms_check.py output/sl_a2_cmd.csv                          # 명령 대비 실제 RMS (D4~D7)
```
```matlab
% 따로 돌릴 때: 컨테이너에서  bash ~/scripts/run_simulink_mode.sh a1  을 띄운 뒤, MATLAB 창에서
cd matlab; run_tp_tcp('a1')            % GCS 창(위성지도·항적·선수방향·모드·그래프 넷)이 뜨고 배가 움직인다
```

- 제출 모델 `TP_auto_vrx.slx`(ROS 2 블록)와 하네스 `TP_auto_tcp.slx` 는 **Mission · Guidance · Control · Allocation · GCS · Logging 이 같은 블록**이다(복사). 다른 것은 값이 드나드는 문(ROS 2 블록 ↔ TCP 함수)뿐.
- 중계 노드는 제어를 하지 않는다. 받은 추력 셋을 그대로 내고, 명령이 1 s 끊기면 0 을 낸다. 판정용 기록(`/usv/status` 형식, 상태 = Stateflow 가 보낸 mode)과 접촉 수는 이 노드가 시뮬레이터 값으로 따로 센다.
- 위치·속도 입력이 다르다: 제출 모델의 Navigation 은 교수님 것(GPS 위치 + 오도메트리 선수각·속도)이고, 하네스는 파이썬 측위 노드의 `/usv/odom`(GPS + IMU, 속도는 위치 미분)을 받는다. 파이썬 기준 구현이 쓰던 것과 같은 입력이다.
- 빠르기: 페이싱 대신 `tcp_io('read')` 가 가제보 시각을 기다린다. 모델이 가제보보다 앞서 가지 않는다.

## 상태 (2026-12-16)

Mac 의 Simulink(`TP_auto_tcp.slx`: Stateflow 12 상태 차트 · 유도 · 제어 · 추력배분)가 컨테이너 속 가제보 배를 몰아 **7 구간을 3/3 전 항목 통과**했다 (임무 시간 514.0 ± 0.5 s, 접촉 0, 경계 이탈 0, 위치유지는 참값 속력 기준 연속 5.8 s 이상, 탐색 부표 최근접 4.50~4.56 m; 가제보 화면 녹화 2 회 + 헤드리스 1 회, `docs/repeat_table.md`). 판정은 시뮬레이터 기록(`/usv/status` 형식 기록 · `/vrx/contacts`)으로 했다. MATLAB GCS 그래프에 명령값을 점선으로 겹쳐 주행 중에 그리고(4-D4~D7), 명령 대비 실제 RMS 는 헤딩 정상상태 1.75° (기준 ≤ 5°, 전 구간 15.5°) · 전진속도 0.140 m/s (≤ 0.2) · 옆걸음 횡속도 0.045 m/s (≤ 0.15) · 위치유지 WP1 0.58 m / WP2 0.59 m (≤ 1.0) 이다(`tools/rms_check.py`, 녹화 회차). 영상 `media/demo_simulink.mp4`(끊김 없는 원본 — 왼쪽 가제보 · 오른쪽 MATLAB GCS · 구간 체크리스트), 20 배속 `media/demo_simulink_20x.mp4`, GCS 화면 `matlab/img/TP_gcs_run.png`.

**아직 검증하지 못한 것**: 제출 모델 `TP_auto_vrx.slx` 의 ROS 2 Subscribe/Publish 블록으로 가제보에 직접 붙는 실행. 컴파일(Update Diagram)까지만 통과했다. 같은 호스트(Windows MATLAB + WSL)에서는 교수님 `TP_manual` 과 같은 방식으로 연결된다.

실제로 돌려 보고 고친 것(`docs/agent_log.md` 2-10~2-17):
1. Control 전진 PI 게인이 절반 — 파이썬은 추진기 한 쪽 기준, Simulink 는 합력에 같은 숫자를 썼다. 정지점에 0.7 m 못 미쳐 서고 WP2 부표에 접촉 1 회.
2. 회피 감속 기준 — 파이썬은 전방 ±60° 최소 거리로 줄이는데 Simulink 로는 ±20° 값만 넘어갔다. `avoid_clear` 를 같은 기준으로 맞췄다.
3. 위치유지 시간 6 → 8 s — 유도가 보는 속력(GPS 미분)이 참값보다 늦어, 참값 기준 연속 유지가 4.8 s 인 실행이 있었다.
4. 탐색 부표를 떠날 때 — 다음 지점으로 가는 직선이 부표를 3.5 m 안으로 스치면 궤도를 더 돈 뒤 떠난다(노랑 부표 접촉 1 회).
5. 탐색 부표 궤도 진입 — 부표를 정면으로 보고 들어가 궤도 위에서 꺾으면 안쪽으로 쓸려 부표 중심 3.0~3.1 m 까지 붙는다(통과로 집계한 다섯 번 전부, 여섯 번째에 접촉). 궤도에 **접선으로 진입**하게 바꿔 최근접 4.50~4.56 m.
6. GCS 그래프에 명령값이 없었다 — `TP_mode_label.m` 이 Guidance 명령을 점선으로 덧그리고 `output/sl_<태그>_cmd.csv` 로 남긴다. RMS: 헤딩 정상상태 1.75° (기준 ≤ 5°, 전 구간 15.5°) · 전진속도 0.140 m/s (≤ 0.2) · 옆걸음 횡속도 0.045 m/s (≤ 0.15) · 위치유지 WP1 0.58 m / WP2 0.59 m (≤ 1.0).

### DDS 시도 내역 (Mac ↔ Docker, 실패)

Fast-DDS 디스커버리 서버(수퍼클라이언트 UDP 전용 프로필 — 컨테이너 안에서는 동작, Mac→컨테이너는 등록 안 됨), `ROS_STATIC_PEERS`, Cyclone DDS 유니캐스트 피어(컨테이너 쪽 Cyclone 이 외부 주소로 UDP 쓰기 실패). 시도에 쓴 프로필 파일(`fastdds_superclient.xml`, `cyclonedds_mac.xml`)은 쓰이지 않아 저장소에서 지웠다(커밋 `5ce55f3` 까지의 이력에 있다). 원인은 가상화 네트워크(멀티캐스트 불가·브리지 별칭 미전달)이지 모델이 아니다.

유도 함수 `guide_fcn.m` 은 `test_guide_offline.m`(운동학 모델, 장애물 없음)으로도 12 상태 전이·종료 게이트 도달(436 s)을 확인한다.
