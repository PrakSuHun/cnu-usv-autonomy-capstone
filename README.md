# USV 자율운항 텀프로젝트 — 해양누리공원(haeyangnuri) KABOAT 종합임무 7 구간

충남대학교 선박해양공학과 202001711 박수훈 · 캡스톤디자인 (2026-2) 기말 Term Project
박수훈 · GitHub: https://github.com/PrakSuHun/cnu-usv-autonomy-capstone

교수님 공식 월드 `haeyangnuri`(3·15 해양누리공원 앞 수역, 원점 35.1862095 N 128.5665903 E)에서 WAM-V(선미 2 + 선수 1, **3 추진기**)가
출발선(동 0, 북 −32)에서 **사람 개입 없이** 7 구간을 한 번에 이어 달린다.

| # | 구간 | 성공 조건 (요구조건 3 장) | 인지 입력 |
|---|------|------|------|
| ① | 항로추종 | 적·녹 게이트 6 쌍(폭 9 m) 중앙 통과 | GPS·IMU, 게이트 좌표 |
| ② | 위치유지 WP1 (0, 10) | 반경 5 m · 대지속력 ≤ 0.1 m/s · 5 s | GPS·IMU |
| ③ | 도킹 | 지정 표식(색·모양)의 베이에 **순수 옆걸음**으로 진입·정지 (선수각 오차 ≤ 5°) | 카메라 표식 검출 + 선수추진기 |
| ④ | 탐색 | 빨강·초록 부표 **우현(시계)**, 노랑 **좌현(반시계)** 반경 5 m 1 회전 | 부표 좌표·카메라 |
| ⑤ | 위치유지 WP2 (−20, −14) | ② 와 같음 | GPS·IMU |
| ⑥ | 장애물회피 | 차단벽 4 열(남·북 교대) 사이를 **무접촉** 통과, 가상경계(동 −70~−30 · 북 −46~−8) 이탈 금지 | 2D LiDAR 히스토그램(VFH) |
| ⑦ | 종료 | 종료 게이트(동 −70, 북 −34/−44) 통과 | GPS |

> 📑 발표자료 `media/presentation.pptx` (10 장, 맑은 고딕, 2 장에 20 배속 영상 내장. 배경의 배 · 바다 · 부표 그림은 AI 생성 콘셉트 이미지이고 실험 화면 · 수치는 주행 기록 그대로) · 📹 녹화영상 `media/demo_simulink.mp4` (Simulink 가 모는 연속 완주, 끊김 없는 원본 — 왼쪽 가제보 · 오른쪽 MATLAB GCS), `media/demo_simulink_20x.mp4` (20 배속), `media/demo_haeyang.mp4` (ROS 2 단독 기준 구현) · 🗺 궤적 `media/trajectory_simulink.png` (Simulink 주행) · `media/trajectory_haeyang.png` (ROS 2 기준 구현)
> 📊 반복 집계 `docs/repeat_table.md` · 📄 보고서 `docs/report.md` · 🎤 발표 스크립트 `docs/presentation_script.md` · 📝 AI 에이전트 활용 기록 `docs/agent_log.md`

> ⚠️ **정직한 고지 — 인지 입력에 가상 센서를 사용했습니다.**
> 개발 PC(Mac, GPU 없음)의 Docker 소프트웨어 렌더링(llvmpipe)에서는 Gazebo GPU LiDAR/카메라가 동작하지 않아(ogre2: 출력 없음, ogre: ~1 Hz 에 시뮬레이션 정지),
> 월드 배치(`haeyangnuri.sdf`)와 GPS/IMU 자선 위치로 LiDAR 스캔·카메라 표식 검출을 **기하학적으로 합성**하는 `virtual_sensors_node` 를 인지 입력으로 썼습니다.
> GNSS·IMU·3 추진기·선체 유체역학·파랑·접촉(`/vrx/contacts`)은 Gazebo 실제 시뮬레이션이며, 배 URDF 는 교수님 `make_wamv_term.sh` 로 만든 것을 그대로 씁니다.
> 실제 센서 처리 노드(`lidar_node`, `camera_node`)도 같은 토픽 형식으로 구현되어 있어 GPU 가 있는 PC 에서는 launch 인자 `virtual_sensors:=false` 한 가지로 전환됩니다
> (단, 공식 월드의 표식·부표에 대해서는 GPU PC 에서 검증하지 못했습니다).

---

## 1. 실행 방법 (ROS 2)

### 1-1. 전제 — 수업 표준 환경 (Ubuntu 22.04 / WSL2)

ROS 2 Humble + Gazebo Garden + VRX(humble 브랜치, `~/vrx_ws`) 가 설치된 환경 (교수님 `W01` 자료와 같음).
`ROS_DOMAIN_ID=7`, `GZ_PARTITION=hy1` 로 고정한다 (요구조건 6-1 절, `run_all.sh` 가 알아서 설정).

```bash
git clone https://github.com/PrakSuHun/cnu-usv-autonomy-capstone.git ~/usv_capstone
cd ~/usv_capstone
bash run_all.sh                       # ① 패키지 빌드 → ② 배 URDF 생성(없으면) → ③ 월드·브리지·노드 실행 → ④ 배 풀기 → 자율주행 시작
bash run_all.sh headless              # GUI 없이 (RTF 측정·반복 검증)
DOCK=red:triangle bash run_all.sh     # 지정 표식을 바꿀 때 (색:모양 — blue:square / green:circle / red:triangle)
bash stop.sh                          # 모두 종료
```

- `run_all.sh` 하나가 끝까지 한다: `colcon build` → `official/60-텀프로젝트/TP_vrx_lite/make_wamv_term.sh lite` → `ros2 launch usv_mission haeyang_bringup.launch.py` → `gz topic -t /vrx/release` 발행.
- 미션 진행은 터미널 로그(`[mission_haeyang_node]`)와 `/usv/status`(JSON) 로 볼 수 있다: `ros2 topic echo /usv/status`
- 교수님 월드·배 파일은 `official/` 에 동봉했다 (출처: `wkyouncnu/Capstone-Design` 의 `60-텀프로젝트`). launch 가 월드를 `~/capstone_ws/worlds/` 로 복사해 쓴다 (한글 경로 회피).

### 1-2. Docker 로 실행 (Windows/Mac/Linux 공통 — 이 프로젝트의 개발 환경)

```bash
./scripts/run.sh up          # 이미지 빌드(최초 20~40 분) + 컨테이너 시작. noVNC: http://localhost:6080/vnc.html
./scripts/run.sh build       # ros2_ws 빌드
./scripts/run.sh sim         # = 컨테이너 안에서 bash run_all.sh (GUI 는 noVNC 로)
./scripts/run.sh headless    # GUI 없이
./scripts/run.sh validate r1 # 헤드리스로 DONE 까지 돌리고 output/hy_r1_*.{log,status.csv,contacts.txt} 기록
./scripts/run.sh demo rec1   # GUI + GCS 패널 2 칸 화면을 output/rec_rec1.mp4 로 녹화
./scripts/run.sh stop        # 시뮬레이터·노드 종료
```

컨테이너 안에서 직접 칠 때는 `cd ~/repo && bash run_all.sh` (저장소가 `/home/cnu/repo` 에 마운트된다).

### 1-3. 반복 검증·분석 (요구조건: 5 회 반복 시행 집계)

```bash
# 컨테이너(또는 WSL) 안에서
bash scripts/repeat_haeyang.sh 5 r          # r1~r5 다섯 번 실행 → output/repeat_r.md (markdown 표)
python3 tools/analyze_haeyang.py output/hy_r1_status.csv output/hy_r1_contacts.txt   # 한 번의 기록 분석
python3 tools/plot_haeyang.py output/hy_r1_status.csv media/trajectory_haeyang.png   # 위성지도 위 궤적
python3 tools/plot_haeyang.py --speed output/hy_r1_status.csv media/speed_haeyang.png
```

판정은 전부 시뮬레이터 기록으로 한다: 구간별 시각·게이트 통과·위치유지(부표 거리·속력)·옆걸음 선수각 오차·탐색 회전 방향(방위각 누적)·경계 이탈·**접촉(`/vrx/contacts` 충돌 쌍)**.

---

## 2. 실행 방법 (Simulink / MATLAB)

판단(Stateflow) · 유도 · 제어 · 추력배분은 Simulink 가 하고, ROS 2 쪽은 월드·배·측위·인지만 띄운다(`autonomy:=false` — 파이썬 판단·제어 노드 없음).
MATLAB 과 가제보가 어디에 있느냐에 따라 실행이 두 갈래다.

### 2-1. MATLAB 과 가제보가 같은 PC (수업 표준: Windows MATLAB + WSL)

```bash
AUTONOMY=0 bash run_all.sh        # ① WSL: 월드·배·측위·인지(+인지 요약 브리지)만
```
```matlab
cd matlab; setup                  % ② 경로·파라미터 (교수님 TP_manual_setup 포함, ROS_DOMAIN_ID 7)
build_tp_auto                     %    처음 한 번: TP_auto_vrx.slx 생성 + img/ 캡처
open_system('TP_auto_vrx')        %    Run — InitFcn 이 토픽·RTF 를 확인하고 GCS 창을 띄운다
```

### 2-2. Mac + Docker (이 프로젝트의 개발 환경 — 실제로 돌려 검증한 경로)

Mac 에서는 가제보·ROS 2 가 Docker 컨테이너(Ubuntu 22.04) 안에, MATLAB 은 Mac 에 있다. 둘 사이에 ROS 2(DDS)가 통하지 않아
(디스커버리 서버 · 유니캐스트 피어 모두 실패, `matlab/README.md`) **TCP 중계 하네스**로 붙였다.

```
 Mac: MATLAB R2026b                                   Docker 컨테이너 usv (Ubuntu 22.04 · ROS 2 Humble)
 TP_auto_tcp.slx                                      Gazebo Garden + VRX (선체 · 유체력 · 센서 · 접촉 판정)
   Mission(Stateflow) · Guidance · Control · Alloc    localization · virtual_sensors · percep_bridge
   GCS(TP_gcs.m + 모드 글자 · 명령값 점선)      ◀── TCP 7777 ──▶   tcp_bridge_node (값 전달만, 제어 없음)
                                 측위 · 인지 요약 →  /  ← 추력 3 개 · mode   (한 줄 JSON, 20 Hz)
```

```bash
./scripts/run.sh up                    # 컨테이너 시작 (최초 1 회 이미지 빌드)
bash scripts/sl_cycle.sh a1            # 한 번에: 컨테이너 시뮬레이터(autonomy:=false) → MATLAB run_tp_tcp → 시뮬레이터 기록 판정 (약 10 분)
bash scripts/sl_cycle.sh a2 gui rec    # 가제보 화면 녹화(구간마다 시점 전환) + MATLAB GCS 캡처까지
docker exec usv bash -c 'cd ~ && python3 tools/make_demo_video.py a2 20'   # 녹화 합성 → output/sl_a2_demo.mp4 (20 배속; 숫자를 빼면 원본 길이)
python3 tools/sl_table.py output/sl_a1_status.csv output/sl_a2_status.csv  # 반복 집계표
python3 tools/rms_check.py output/sl_a2_cmd.csv                            # 명령 대비 실제 RMS (4-D4~D7)
```
```matlab
% GCS 창을 Mac 화면에서 직접 보려면: 컨테이너에서  bash ~/scripts/run_simulink_mode.sh a3 1200 gui  → 가제보는 http://localhost:6080/vnc.html
cd matlab; run_tp_tcp('a3')       % MATLAB 창에서 실행 — GCS 창(위성지도 · 항적 · 선수방향 · 모드 · 그래프 넷)이 뜨고 배가 움직인다
```

- `TP_auto_tcp.slx` 는 제출 모델 `TP_auto_vrx.slx` 를 복사해 ROS 블록이 든 상자 셋(Perception · Navigation · Thrusters)의 **속만** TCP 로 바꾼 것이다.
  Stateflow 차트 · 유도 · 제어 · 추력배분 · GCS · Logging 은 같은 블록이다. 컨테이너의 `tcp_bridge_node` 는 값을 나르기만 한다(명령이 1 s 끊기면 추력 0).
- Simulink 가 매 스텝 가제보 시뮬레이션 시각을 기다리므로, 실시간보다 느리게 돌아도 제어 주기(20 Hz)는 유지된다.
- 모델 구성·파일 설명은 `matlab/README.md`. 뼈대는 교수님 `TP_manual_vrx`(Navigation · Allocation · Thrusters · GCS · Logging)이고 ManualPad 자리에
  **Perception → Mission(Stateflow 12 상태) → Guidance → Control** 이 들어간다. 인지는 파이썬 `percep_bridge_node` 가 `/usv/percep/*` 숫자 토픽으로 요약해 준다.
- **현재 상태(정직하게, 2026-12-16)**: Mac 의 Simulink(`TP_auto_tcp.slx`: Stateflow 12 상태 차트 · 유도 · 제어 · 추력배분)가 컨테이너 속 가제보 배를 몰아 **7 구간을 3/3 전 항목 통과**했다 (임무 시간 514.0 ± 0.5 s, 접촉 0, 경계 이탈 0, 위치유지는 참값 속력 기준 연속 5.8 s 이상, 탐색 부표 최근접 4.50~4.56 m; 가제보 화면 녹화 2 회 + 헤드리스 1 회, `docs/repeat_table.md`). 판정은 시뮬레이터 기록(`/usv/status` 형식 기록 · `/vrx/contacts`)으로 했다. MATLAB GCS 그래프에 명령값을 점선으로 겹쳐 주행 중에 그리고(4-D4~D7), 명령 대비 실제 RMS 는 헤딩 정상상태 1.75° (기준 ≤ 5°, 전 구간 15.5°) · 전진속도 0.140 m/s (≤ 0.2) · 옆걸음 횡속도 0.045 m/s (≤ 0.15) · 위치유지 WP1 0.58 m / WP2 0.59 m (≤ 1.0) 이다(`tools/rms_check.py`, 녹화 회차). 영상 `media/demo_simulink.mp4`(끊김 없는 원본 — 왼쪽 가제보 · 오른쪽 MATLAB GCS · 구간 체크리스트), 20 배속 `media/demo_simulink_20x.mp4`, GCS 화면 `matlab/img/TP_gcs_run.png`. **아직 미검증**: 제출 모델 `TP_auto_vrx.slx` 의 ROS 2 블록으로 가제보에 직접 붙는 실행(컴파일까지만 통과 — 교수님 표준 환경인 Windows MATLAB + WSL 에서 `TP_manual` 과 같은 방식으로 연결된다). 파이썬 ROS 2 노드(`controller_node.py`, `mission_haeyang_node.py`)는 같은 블록도의 기준 구현으로 남겨 두었다(Simulink 주행에는 띄우지 않는다).

제어 블록도(파이썬 기준 구현과 Simulink 가 같은 식):

```
 측위  /usv/odom (x, y, ψ, u, v, r)  ─┐
 인지  /usv/scan (72 빈 히스토그램)   ├─▶ [Stateflow Mission] ─▶ 목표점·모드 ─▶ [Guidance: LOS·VFH·옆걸음] ─▶ u_cmd, v_cmd, ψ_cmd
       /usv/placards (표식 검출)     ─┘                                                              │
                                                                                                    ▼
 /wamv/thrusters/{left,right,bow}/thrust  ◀─ [Allocation: F_L F_R F_B] ◀─ X, Y, N ◀─ [Control: 전진 PI+FF · 선수각 P · 횡 PI]
```

- 전진: 항력 피드포워드 `X_u·u_d + X_uu·u_d|u_d|` (X_u 51.3, X_uu 72.4 — VRX WAM-V 값) + PI(250, 40)
- 선회: 차동추력 `T_diff = 300·r_d + 900·(r_d − r)`, 선수각 → 선회율은 P(1.2), 포화 0.6 rad/s
- 횡(옆걸음·위치유지): 선수추진기 `F_B = 150·v_d + 500·(v_d − v)`, 선수추진기가 만드는 요 모멘트는 추력배분에서 빼 준다
- 추력 한계: Simulink 는 교수님 `alloc_prm`(선미 ±500 N · 선수 ±250 N), 파이썬 기준 구현은 ±1200 N · ±400 N
- 게인은 `ros2_ws/src/usv_mission/config/mission_haeyang.yaml` 의 `controller_node` 항목과 같다.

---

## 3. 시스템 구성

```
            ┌──────────── Gazebo Garden 7 + VRX  (official/60-텀프로젝트/TP_haeyang/haeyangnuri.sdf) ────────────┐
            │  WAM-V (교수님 wamv_term_lite.urdf): GPS · IMU · 좌/우/선수 추진기 · 유체역학 · 파랑 · 접촉 센서     │
            └────────┬────────────────────────────────────────────────────────────▲──────────────────────────┘
  /wamv/sensors/gps  │  /wamv/sensors/imu           /vrx/contacts                  │ /wamv/thrusters/{left,right,bow}/thrust
                     ▼                                                             │   (ros_gz 브리지 thrust_bridge3.yaml)
             localization_node ──▶ /usv/odom ──┬──▶ virtual_sensors_node ──▶ /usv/scan (LaserScan 72 빈) · /usv/placards (JSON)
             WGS84→ENU, 안테나 −0.85 m 보정     │     (GPU PC: lidar_node + camera_node 로 교체)
                                               ▼                          │
                                      mission_haeyang_node ◀──────────────┘
                                      상태기계 12 상태 · LOS · VFH 회피 · 표식 투표 · 3 자유도 정지 · 옆걸음 · 걸림/정체 탈출
                                               │ /usv/cmd (Twist: u_d, v_d, r_d)        │ /usv/status (JSON: 상태·위치·명령·구간 시각)
                                               ▼                                        ▼
                                        controller_node ──▶ 3 추진기 추력          tools/gcs_panel.py (GCS)
```

인지 → 판단 → 제어를 노드로 나누고 토픽만 공유한다. 판단·제어 노드를 빼면(`autonomy:=false`) 같은 토픽을 Simulink 가 대신한다.

---

## 4. 파일별 기능

| 경로 | 기능 |
|---|---|
| `run_all.sh` / `stop.sh` | 채점자용 원커맨드 실행·종료 (ROS_DOMAIN_ID 7 · GZ_PARTITION hy1 고정, 빌드·URDF 생성 포함) |
| `ros2_ws/src/usv_mission/launch/haeyang_bringup.launch.py` | 월드 복사(GUI 패널 제거) → 배 스폰(출발선, 북향) → 추진기 브리지 → 노드 → 10 s 뒤 `/vrx/release` |
| `ros2_ws/src/usv_mission/config/mission_haeyang.yaml` | 모든 좌표·게인·판정값 (요구조건 3 장의 숫자를 그대로 적음) |
| `ros2_ws/src/usv_mission/config/thrust_bridge3.yaml` | gz-sim 7.0.0 은 VRX `<topic>` 을 무시하므로 `/model/wamv/joint/*/cmd_thrust` 로 다시 잇는 브리지 (bow 포함) |
| `usv_mission/localization_node.py` | GPS(위경도)·IMU → ENU 위치·선수각·속도 `/usv/odom` (안테나 −0.85 m 보정) |
| `usv_mission/virtual_sensors_node.py` | 월드 SDF 를 읽어 부표·차단벽·도크 벽에 광선을 쏴 LiDAR 히스토그램, 핀홀 투영으로 표식 검출을 합성 |
| `usv_mission/lidar_node.py`, `camera_node.py` | 실제 센서판: 점군 → 72 빈 히스토그램, 영상 HSV·윤곽 → 색·모양 검출 (같은 토픽) |
| `usv_mission/avoid.py` | VFH 축약판 회피기: 방위별 여유 거리 → 비용 최소 진행 방향 (9 주차 결과물) |
| `usv_mission/mission_haeyang_node.py` | 7 구간 상태기계. GATES → WP1 → DOCK_LOOK/ALIGN/SWAY/DOCKED/EXIT → SEARCH → WP2 → OBS → GOAL → DONE (+ ESCAPE) |
| `usv_mission/controller_node.py` | 전진 PI+피드포워드 · 선회 P+피드포워드 · 횡 PI(선수추진기) → 3 추진기 추력 |
| `usv_mission/percep_bridge_node.py` | Simulink 모드 인지 요약: `/usv/scan`·`/usv/placards` → `/usv/percep/{front_min,avoid_rel,avoid_clear,bay}` 숫자 넷 |
| `usv_mission/tcp_bridge_node.py` | Mac MATLAB 용 TCP 중계(7777): 측위·인지 요약을 한 줄 JSON 으로 보내고 받은 추력 셋을 추진기 토픽으로 낸다. 제어 없음(1 s 끊기면 0). 판정용 기록·접촉 수를 시뮬레이터 값으로 따로 센다 |
| `usv_mission/geo.py` | WGS84→ECEF→ENU, 각도 wrap, 쿼터니언→yaw |
| `scripts/validate_haeyang.sh` | 헤드리스 1 회 실행·기록 (상태 CSV·접촉 로그) |
| `scripts/repeat_haeyang.sh` | N 회 반복 + 집계표 |
| `scripts/record_haeyang.sh` | GUI 2 칸 녹화 (가제보 1000x850 + GCS 패널 600x820, ffmpeg x11grab) |
| `scripts/run_simulink_mode.sh` | 컨테이너: 판단·제어 노드 없이 시뮬레이터·측위·인지·TCP 중계만 띄우고 Simulink 주행을 기록 (gui 면 가제보 화면 녹화 + 구간별 시점 전환) |
| `scripts/sl_cycle.sh` | Mac: Simulink 폐루프 1 회 (컨테이너 띄우기 → MATLAB `run_tp_tcp` → 분석) |
| `scripts/run.sh`, `scripts/stop_sim.sh` | Docker 호스트용 원커맨드, 컨테이너 안 종료 |
| `tools/analyze_haeyang.py` | 기록 → 채점 수치(구간 시각·게이트·위치유지·옆걸음 선수각·탐색 방향·경계·접촉), `--table` 반복 표 |
| `tools/sl_table.py` | Simulink 폐루프 기록 여러 개를 표로 집계 (완주·게이트·유지·도킹·탐색·접촉·접촉 토픽 연결) |
| `tools/hold_check.py` | 위치유지를 엄격하게 다시 센다 (반경 5 m · 0.1 m/s 이하 **연속** 5 s, 참값 속력 기준) + 접촉 토픽 연결 확인 |
| `tools/rms_check.py` | 실시간 플롯 넷의 성능 숫자(D4~D7): Simulink 가 주행 중 남긴 명령·실제 기록 → 헤딩·전진·횡속도·위치유지 RMS |
| `tools/cam_director.py` | 녹화용: 구간(Stateflow 상태)마다 가제보 GUI 시점을 옮긴다 (교수님 `view.sh` 호출) |
| `tools/make_demo_video.py` | 가제보 녹화 + MATLAB GCS 캡처를 벽시계로 맞춰 한 화면 영상으로 (구간 체크리스트·완주 결과는 시뮬레이터 기록에서 읽어 그린다) |
| `tools/plot_haeyang.py` | 위성지도 위 상태별 궤적, 속력·선수각·여유 시계열 |
| `tools/gcs_panel.py` | GCS(파이썬판): 위성지도 항적·선수방향·모드 + ψ/u/v/추력 실시간 플롯 (영상 오른쪽 칸) |
| `tools/make_basemap.py` | Esri World Imagery 타일 → ENU 바탕지도 `basemap_haeyang.png` |
| `tools/slides/` | 발표자료 수치 추출과 이전 판 생성기(최종 `media/presentation.pptx` 는 따로 디자인한 덱이며, 수치는 여기 `results.json` 과 같다): `sl_results.py`(주행 기록 → 수치 `results.json`) · `prep_assets.py`(캡처 자르기) · `make_slides.js`(pptx) · `embed_video.py`(영상 삽입) · `write_script.py`(생성기 판 스크립트 → `output/`) |
| `docker/` | Ubuntu 22.04 + ROS 2 Humble + Gazebo Garden + VRX 이미지, noVNC 데스크톱 |
| `official/` | 교수님 레포 동봉분: 요구조건·녹화 지침·월드(`TP_haeyang`)·배(`TP_vrx_lite`)·MATLAB 수동조종/GCS(`TP_manual`) |
| `docs/agent_log.md` | AI 에이전트 프롬프트 기록, 초안→최종 수정 사유, 자주 틀린 지점 |
| `matlab/` | Simulink · Stateflow 모델과 생성 스크립트, GCS 덧그림, TCP 하네스 — 파일별 설명은 `matlab/README.md` |
| `media/` | 발표자료(`presentation.pptx`) · 시연 영상 · 궤적 그림 |
| `docs/` | 보고서(`report.md`) · 반복 집계표(`repeat_table.md`) · 발표 스크립트 · AI 활용 기록 · 인수인계서(`HANDOFF.md`) |

---

## 5. 알고리즘 요약 (구간별)

- **① 항로추종** — 게이트 중심 6 점을 LOS 로 잇되, 3 m 안에 들면 다음 게이트를 겨냥해 S 자 코스를 부드럽게 지난다. 통과 판정은 게이트 선을 북쪽으로 넘고 중심 ±4.5 m.
- **② ⑤ 위치유지** — 부표 중심 남쪽 4 m(선수 돌출 2.45 m + 여유)를 정지점으로. 6 m 밖은 회피 켜고 순항, 안쪽은 LOS 로 감속 접근(`v ≤ 0.35·거리`), 2.5 m 안에서 3 자유도 PD 정지(선수추진기 횡 성분, 불감대 0.25 m). 반경 5 m·속력 0.1 m/s 가 6 s 이어지면 성공.
- **③ 도킹** — WP1 부표를 동쪽 경유점 2 개로 비켜 대기선(북 15.5) 중앙에서 북향 정지 → 카메라 표식 검출의 화면 x 를 핀홀 모델로 베이 3 개의 예측 x 와 비교해 **투표**(≥10 표) → 베이 앞으로 횡이동 → 선수각 0°(동향) 정렬 → **옆걸음**(선수추진기 횡추력, 선수각 오차 >25° 면 정지·>10° 면 반속) 으로 북 26 m 까지 진입 → 3 s 정지 → 옆걸음 이탈.
- **④ 탐색** — 부표마다 반경 5 m 원 위 12 점을 현재 방위각에서 시작해 규정 방향(빨강·초록 시계, 노랑 반시계)으로 돌며 LOS 추종. 분석 도구가 방위각 누적(±360°)으로 방향을 검증.
- **⑥ 장애물** — 진입 게이트 → 차단벽 사이 지그재그 경유점 7 개(북·남 통로 중앙) 를 VFH 회피(전방 12 m, 반폭 2.4 m, 8 m 안 감속, 2.5 m 비상 후진)와 함께 통과. 가상경계 이탈은 기록에 플래그.
- **안전장치(모든 항해 상태 공통)** — 25 s 동안 목표에 0.5 m 도 못 다가가면, 또는 전진 명령 중 8 s 정지(걸림)면 ESCAPE(6 s 후진·선회) 후 복귀.

---

## 6. 결과

### Simulink 폐루프 3 회 (2026-12-16) — Stateflow · 유도 · 제어가 가제보 배를 몬 결과

`bash scripts/sl_cycle.sh v2 gui rec`, `r1`(헤드리스), `v3 gui rec`. **전 항목 통과 3/3 · 임무 시간 514.0 ± 0.5 s · 접촉 0 · 경계 이탈 0.** 자세한 표는 `docs/repeat_table.md`.

| 회 | 완주 | 시간(s) | 게이트 | WP1 연속 유지(s) | 도킹(선수각 최대°) | 탐색 | WP2 연속 유지(s) | 장애물 | 경계이탈 | 접촉 (기록 파일 / 중계 노드) | 접촉·인지 토픽 연결 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | O | 513.4 | 6/6 | 6.4 O | O (3.6) | 3/3 | 6.4 O | O | X | 0 / 0 | O |
| 2 | O | 514.2 | 6/6 | 8.5 O | O (4.0) | 3/3 | 5.8 O | O | X | 0 / 0 | O |
| 3 | O | 514.4 | 6/6 | 8.8 O | O (4.2) | 3/3 | 5.8 O | O | X | 0 / 0 | O |

전 항목 통과 3/3 · 완주 3/3 · 시간 평균 514.0 s ± 0.5

회차 1 = v2(가제보 화면 + MATLAB GCS 녹화), 2 = r1(헤드리스), 3 = v3(가제보 화면 + MATLAB GCS 녹화 — 발표 영상).

| 구현 | 반복 | 임무 시간 [s] | 접촉 | 탐색 부표 최근접 [m] (접촉 한계 2.95) |
|---|---|---|---|---|
| ROS 2 단독 기준 구현 (12-13) | 5/5 | 506.0 ± 0.6 | 0 | 3.13~3.18 |
| Simulink 폐루프 — 고치기 전 (12-15) | 5/5 | 515.3 ± 1.0 | 0 | 3.01~3.09 → 여섯 번째 주행(v1)에서 노랑 부표 접촉 |
| Simulink 폐루프 — 궤도 접선 진입 (12-16) | 3/3 | 514.0 ± 0.5 | 0 | 4.50~4.56 |

- 12-15 의 "5/5 무접촉" 은 여유가 6~14 cm 뿐이었다. 궤도에 접선으로 진입하게 고쳐(`matlab/guide_fcn.m`) 여유를 1.5 m 이상으로 늘렸다. ROS 2 기준 구현은 고치지 않았다(같은 정면 진입, 최근접 3.13~3.18 m).
- 실시간 플롯(MATLAB GCS, 실선 실제 · 점선 명령)의 RMS — 녹화 회차 `v3`: 헤딩 정상상태 1.75° (기준 ≤ 5°, 전 구간 15.5°) · 전진속도 0.140 m/s (≤ 0.2) · 옆걸음 횡속도 0.045 m/s (≤ 0.15) · 위치유지 WP1 0.58 m / WP2 0.59 m (≤ 1.0).
- 가제보 화면 녹화의 한계: 소프트웨어 렌더링(llvmpipe) 가제보 화면은 수 초~수십 초씩 갱신이 멈춘다(녹화 7 개 모두; 발표 영상 v3 는 8 구간 · 합 135 s · 최장 63 s / 556 s). 그동안에도 시뮬레이션과 제어는 진행되고(상태 기록 · MATLAB GCS 는 계속 바뀜) 판정은 시뮬레이터 기록으로 했다. 영상은 자르지 않았고, 멈춘 구간은 `tools/make_demo_video.py` 가 찾아 화면에 표시한다(`output/sl_v3_gz_stalls.txt`). 원인은 고치지 못했다.
- 제한시간: 15 분 이내이지만 가산 기준 7 분 30 초(450 s)는 넘는다.

### ROS 2 단독 기준 구현 (2026-12-13)

대표 주행(영상 `media/demo_haeyang.mp4`, 기록 `output/rec_rec6_*`): **임무 시간 506.9 s**, 게이트 6/6, WP1·WP2 위치유지 성공(평균 거리 3.9 m), 베이 2 옆걸음 도킹(선수각 오차 최대 1.7°·|u| ≤ 0.08 m/s), 탐색 3/3(빨강 −461°·초록 −402°·노랑 +350°), 장애물 최소 여유 10.3 m, 경계 이탈 없음, **`/vrx/contacts` 접촉 0 건**.

5 회 반복(`docs/repeat_table.md`): **완주 5/5 · 506.0 ± 0.6 s · 접촉 0 · ESCAPE 0** — 옆걸음 선수각 오차 최대 2.0~3.5°.

| 회 | 완주 | 시간(s) | 게이트 | WP1 | 도킹(선수각 최대°) | 탐색 | WP2 | 장애물 | 경계이탈 | 접촉 | ESCAPE |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | O | 506.4 | 6/6 | O | O (3.4) | 3/3 | O | O | X | 0 | 0 |
| 2 | O | 506.4 | 6/6 | O | O (2.1) | 3/3 | O | O | X | 0 | 0 |
| 3 | O | 505.5 | 6/6 | O | O (2.2) | 3/3 | O | O | X | 0 | 0 |
| 4 | O | 505.2 | 6/6 | O | O (2.0) | 3/3 | O | O | X | 0 | 0 |
| 5 | O | 506.4 | 6/6 | O | O (3.5) | 3/3 | O | O | X | 0 | 0 |

### 지정 표식 3 종 (A4 "지정 표식 베이 선택 일치" 근거 — ROS 2 기준 구현, 헤드리스 1 회씩 — `DOCK=색:모양 bash scripts/validate_haeyang.sh`)

| 지정 표식 | 식별 베이 (투표) | 옆걸음 선수각 오차 최대 | 임무 시간 | 접촉 |
|---|---|---|---|---|
| green:circle (기본) | 2 (42) ✔ | 1.7~3.5° | 505~507 s | 0 |
| blue:square | 1 (42) ✔ | 3.5° | 525.8 s | 0 |
| red:triangle | 3 (40) ✔ | 2.6° | 538.9 s | 0 |

서쪽·동쪽 베이는 대기선(중앙)에서 베이 앞까지 8.6 m 횡이동이 더 들어 20~30 s 길다. 기록 `output/hy_blue_*`, `output/hy_red_*`.

개발 중 실패(경유점 걸림·WP2 접근 걸림·부표 접촉·경계 오탐)와 수정은 `docs/report.md` 6 절, `docs/agent_log.md` 에 있다.

---

## 7. AI 에이전트 활용

`docs/agent_log.md` — 프롬프트 기록, 초안→최종 diff 와 수정 사유(18 건), 에이전트가 자주 틀린 지점. 커밋 이력(`git log`)이 원본 기록이다.
