# USV 자율운항 텀프로젝트 — 이안 · 장애물 회피 · 위치 유지 · 도킹

충남대학교 자율운항시스템공학과 캡스톤디자인 (2026-2) 기말 Term Project
박수훈 · GitHub: https://github.com/PrakSuHun/cnu-usv-autonomy-capstone

VRX(Virtual RobotX, Gazebo Garden) 시뮬레이터의 WAM-V 무인수상정이 **사람 개입 없이** 아래 네 임무를 연속 수행한다.

| # | 임무 | 성공 조건 | 입력 |
|---|------|-----------|------|
| 1 | 이안 | 부두 베이에서 스스로 빠져나옴 | GNSS, IMU |
| 2 | 장애물 회피 | 부표 36개 해역을 충돌 없이 통과 | 2D LiDAR 히스토그램 |
| 3 | 위치 유지 | 지정 지점 반경 5 m 안에서 5 초 정지 | GNSS, IMU |
| 4 | 도킹 | 도크 3 베이 중 **지정 표식(녹색 삼각형)** 을 찾아 접안 | 표식 검출, LiDAR |

> 📹 시연 영상 `media/demo.mp4` · 📑 발표자료 `media/presentation.pptx` · 🗺 주행 궤적 `media/trajectory.png`

> ⚠️ **정직한 고지 — 인지 입력에 가상 센서를 사용했습니다.**
> 개발 PC(Mac, GPU 없음)의 Docker 소프트웨어 렌더링에서는 Gazebo GPU LiDAR/카메라가 동작하지 않아(ogre2: 출력 없음, ogre: ~1 Hz 에 시뮬레이션 정지),
> 월드 배치와 GPS/IMU 자선 위치로 LiDAR·카메라 출력을 **기하학적으로 합성**하는 `virtual_sensors_node` 를 인지 입력으로 썼습니다.
> GNSS·IMU·추진기·선체 유체역학·파랑은 Gazebo 실제 시뮬레이션입니다. 실제 센서 처리 노드(`lidar_node`, `camera_node`)도 구현되어 있고
> 출력 형식이 같아서 GPU 가 있는 PC 에서는 `virtual_sensors:=false` 한 가지로 실제 센서 파이프라인으로 전환됩니다.

---

## 1. 실행 방법 (ROS 2)

### 1-1. 환경 준비 (Docker — Windows/Mac/Linux 공통)

수업 기본 환경은 Windows + WSL2(Ubuntu 22.04) 이지만, 이 프로젝트는 Mac(Apple Silicon)에서 개발했기 때문에
동일한 **Ubuntu 22.04 + ROS 2 Humble + Gazebo Garden + VRX(humble 브랜치)** 를 Docker 이미지로 묶었다 (arm64/amd64 모두 빌드 가능).

```bash
git clone https://github.com/PrakSuHun/cnu-usv-autonomy-capstone.git
cd cnu-usv-autonomy-capstone
docker compose -f docker/docker-compose.yml build   # 최초 1회, 20~40 분 (ros_gz · VRX 소스 빌드)
./scripts/run.sh up                                  # 컨테이너 시작
```

브라우저에서 **http://localhost:6080/vnc.html** 을 열면 컨테이너 안의 데스크톱(Gazebo 화면)이 보인다.

### 1-2. 빌드 및 실행

```bash
./scripts/run.sh build      # ros2_ws colcon build
./scripts/run.sh sim        # Gazebo(GUI) + 자율운항 노드 실행 → 약 12 초 뒤 자동으로 미션 시작
./scripts/run.sh headless   # GUI 없이
./scripts/run.sh demo       # 미션 전체를 GUI 로 실행하면서 mp4 녹화 → output/demo_*.mp4
./scripts/run.sh stop       # 시뮬레이터/노드 종료
```

주요 launch 인자 (`ros2 launch usv_mission usv_bringup.launch.py ...`):

| 인자 | 기본값 | 설명 |
|------|--------|------|
| `headless` | false | true 면 GUI 없이 |
| `world` | usv_course | `usv_course`(지형 포함) / `usv_course_lite`(지형 메시 제외, 소프트웨어 렌더링용) |
| `virtual_sensors` | true | true: 가상 LiDAR/카메라 · false: Gazebo 렌더링 센서 + lidar_node/camera_node |
| `extra_gz_args` | `--render-engine-server ogre` | gz sim 추가 인자 |

실행 중 상태 확인:

```bash
./scripts/run.sh shell
ros2 topic echo /usv/status            # 상태기계 상태, 위치, 명령값, 표식 투표 (JSON)
ros2 topic echo /usv/scan              # 2D 장애물 히스토그램 (LaserScan)
```

헤드리스 검증(완주까지 돌린 뒤 접촉 횟수·오차·시간 출력):

```bash
docker exec usv bash /home/cnu/scripts/validate_mission.sh usv_course_lite
```

### 1-3. WSL2 (Docker 없이) 에서 실행

VRX 공식 설치(ROS 2 Humble + Gazebo Garden + `vrx` humble 브랜치)가 끝난 환경에서:

```bash
cp -r ros2_ws/src/usv_mission ros2_ws/src/usv_worlds ~/vrx_ws/src/
cd ~/vrx_ws && colcon build --merge-install --packages-select usv_mission usv_worlds
source install/setup.bash
ros2 launch usv_mission usv_bringup.launch.py virtual_sensors:=false   # GPU 가 있으면 실제 센서로
```

> Gazebo Garden 7.0.0 의 Thruster 플러그인은 VRX 가 쓰는 `<topic>` 태그를 지원하지 않아 추력 명령이 전달되지 않는다.
> launch 가 `usv_worlds/config/thrust_bridge.yaml` 로 기본 토픽(`/model/wamv/joint/.../cmd_thrust`)에도 브리지를 걸어 두었으므로 그대로 동작한다.

---

## 2. 실행 방법 (Simulink)

이 프로젝트의 제어기는 **Simulink 가 아닌 ROS 2 Python 노드(`controller_node.py`)** 로 구현했다.
개발 PC(Mac) 에 MATLAB/Simulink 가 없었기 때문이며, 블록 구조는 수업에서 다룬 Simulink 제어기와 동일하다.

```
v_des ─┬─ 항력 피드포워드  X_u·v + X_uu·v|v|  ─┐
v     ─┴─ PI (Kp 250, Ki 40) ────────────────┼─▶ T_common ─┬─▶ T_left  = T_common − T_diff
r_des ─┬─ 피드포워드 300·r_des ───────────────┤             └─▶ T_right = T_common + T_diff
r     ─┴─ P  900·(r_des − r) ───▶ T_diff ────┘                    (±1200 N 포화)
```

- 입력 `/usv/cmd` (geometry_msgs/Twist): `linear.x` = 전진속도 설정값 [m/s], `angular.z` = 선회율 설정값 [rad/s]
- 출력 `/wamv/thrusters/{left,right}/thrust` (std_msgs/Float64) [N]
- 항력 계수 X_u = 51.3, X_uu = 72.4 는 VRX WAM-V 모델(`wamv_gazebo_thruster_config.xacro`) 값을 그대로 사용

Simulink 로 옮길 경우 ROS Toolbox 의 `Subscribe(/usv/cmd, /usv/odom)` → 위 블록도 → `Publish(/wamv/thrusters/*/thrust)` 로 1:1 대응되며,
`config/mission.yaml` 의 `controller_node` 게인을 그대로 쓰면 된다. Simulink 모델을 쓸 때는 launch 에서 `controller_node` 만 빼면 된다.

---

## 3. 시스템 구성

```
                 ┌──────────── Gazebo Garden + VRX (usv_course.sdf / usv_course_lite.sdf) ────────────┐
                 │  WAM-V: GPS · IMU · 좌/우 추진기 · 선체 유체역학 · 파랑   (+ 선택: LiDAR · 카메라)      │
                 └──────┬───────────────────────────────────────────────────────────▲──────────────────┘
   /wamv/sensors/gps/…  │  /wamv/sensors/imu/…                                      │ /wamv/thrusters/*/thrust [N]
                        ▼                                                           │
                localization_node ──▶ /usv/odom ──┬──▶ virtual_sensors_node ──▶ /usv/scan, /usv/placards
                GPS+IMU → ENU 위치·헤딩·속도      │     (또는 lidar_node + camera_node: 실제 센서)
                                                  ▼                        │
                                            mission_node ◀─────────────────┘
                                            상태기계 · LOS 유도 · VFH 회피 · 표식→베이 매칭 · 시각 서보
                                                  │ /usv/cmd (v, r)
                                                  ▼
                                            controller_node ──▶ 좌/우 추력
```

인지(Perception) → 판단(Guidance) → 제어(Control) 3 단계를 노드로 분리했고, 노드 간에는 토픽 인터페이스만 공유한다.

---

## 4. 파일별 기능

| 경로 | 기능 |
|------|------|
| `ros2_ws/src/usv_mission/usv_mission/localization_node.py` | GPS 위경도를 월드 원점 기준 ENU(WGS84 → ECEF → ENU)로 변환, IMU yaw·각속도, 위치 차분으로 전진속도 추정 → `/usv/odom` |
| `ros2_ws/src/usv_mission/usv_mission/virtual_sensors_node.py` | **가상 센서**: 월드의 부표·부두·도크 기하에 레이캐스팅한 2D LiDAR(`/usv/scan`)와 표식 핀홀 투영(`/usv/placards`) |
| `ros2_ws/src/usv_mission/usv_mission/lidar_node.py` | (실제 센서) 3D 포인트클라우드에서 수면 반사·자기 선체 제거 후 5° 간격 2D 히스토그램(`LaserScan`) → `/usv/scan` |
| `ros2_ws/src/usv_mission/usv_mission/camera_node.py` | (실제 센서) HSV 색 분할 + 외곽선 형상 분류(삼각형/사각형/원/십자) → `/usv/placards`(JSON), 디버그 영상 |
| `ros2_ws/src/usv_mission/usv_mission/mission_node.py` | 미션 상태기계(WAIT→UNDOCK→TRANSIT→STATION→TO_DOCK→ALIGN→APPROACH→DOCKED), 웨이포인트 LOS 유도, VFH 식 장애물 회피, 위치 유지, 표식-베이 기하 매칭 투표, 도킹 시각 서보, `/usv/status` 발행 |
| `ros2_ws/src/usv_mission/usv_mission/controller_node.py` | 속도·선회율 설정값을 좌/우 추진기 추력으로 변환 (항력 피드포워드 + PI, 차동 추력 P, 명령 두절 시 정지) |
| `ros2_ws/src/usv_mission/usv_mission/geo.py` | 좌표 변환 유틸 (ENU 변환, 각도 정규화, 쿼터니언→yaw) |
| `ros2_ws/src/usv_mission/config/mission.yaml` | 웨이포인트, 위치 유지 지점, 도크 좌표/목표 표식, 회피·제어 게인 등 모든 파라미터 |
| `ros2_ws/src/usv_mission/launch/usv_bringup.launch.py` | 시뮬레이터(월드 + 경량 WAM-V 스폰 + 브리지) + 노드 일괄 실행, `virtual_sensors`/`world`/`headless` 인자 |
| `ros2_ws/src/usv_worlds/worlds/usv_course.sdf` | 코스 월드: 출발 부두, 부표 36개, 위치 유지 링, 3-베이 도크 (sydney_regatta 지형 포함) |
| `ros2_ws/src/usv_worlds/worlds/usv_course_lite.sdf` | 위와 같되 지형 메시 제외 (소프트웨어 렌더링 개발·영상용) |
| `ros2_ws/src/usv_worlds/models/usv_dock/` | VRX dock_2022 복제, 표식 고정 (베이1 빨강 원 / 베이2 녹색 삼각형 / 베이3 파랑 십자) |
| `ros2_ws/src/usv_worlds/models/station_marker/` | 위치 유지 목표점 표식 (반경 5 m 링, 충돌 없음) |
| `ros2_ws/src/usv_worlds/urdf/wamv_lite.urdf.xacro`, `camera_lite.xacro` | 경량 센서 구성 WAM-V (카메라 1대 640×360, LiDAR 16×720; 환경변수로 on/off) |
| `ros2_ws/src/usv_worlds/config/thrust_bridge.yaml` | gz-sim 7.0.0 Thruster `<topic>` 미지원 대응 추력 브리지 |
| `tools/gen_world.py` | VRX 소스로부터 `usv_course*.sdf` 와 `usv_dock` 모델 생성 (코스 배치 변경 시) |
| `tools/plot_run.py`, `tools/analyze_run.py` | `/usv/status` 기록으로 궤적 그림·채점 지표(접촉 횟수, 위치 유지 오차, 단계별 시간) 계산 |
| `tools/status_overlay.py` | 시연 영상용 상태 오버레이 창 (단계·경과 시간·오차) |
| `tools/debug_avoid.py` | 기록된 포즈를 회피기에 재투입해 선택 방향을 재현 (튜닝용) |
| `tools/slides/make_slides.js`, `results.json` | 발표자료(pptx) 생성 스크립트와 결과 수치 |
| `scripts/run.sh` | 호스트용 원커맨드 (컨테이너 시작/빌드/실행/녹화/종료) |
| `scripts/record_mission.sh`, `validate_mission.sh`, `stop_sim.sh` | 컨테이너 안: 녹화 실행 / 헤드리스 검증 / 종료 |
| `docker/Dockerfile`, `docker-compose.yml`, `entrypoint.sh` | Ubuntu 22.04 + ROS 2 Humble + Gazebo Garden + VRX + noVNC 데스크톱 환경 |
| `media/` | 시연 영상, 발표자료, 궤적 그림, 미션 로그, 영상 프레임 |

---

## 5. 알고리즘 요약

1. **이안(UNDOCK)** — 초기 헤딩을 유지한 채 직후진으로 12 m 빠져나온 뒤 첫 웨이포인트로 선회.
2. **장애물 회피(TRANSIT)** — LiDAR 2D 히스토그램에서 ±90° 범위 5° 간격 후보 방향마다 "폭 2×2.8 m 통로(6 m 이내 장애물은 +1.2 m)의 전방 여유거리"를 계산.
   비용 = 목표 방위 차 + 이전 선택과의 차(히스테리시스) + 스침 비용 + 막힘 패널티(7 m 이내 강함, 14 m 이내 완만). 선택 방향 여유·전방 장애물 거리에 비례해 감속, 3 m 이내면 잠시 후진.
3. **위치 유지(STATION)** — 목표점까지 거리 비례 접근, 1.5 m 이내면 정지. 반경 5 m 안에 머문 시간을 누적해 8 초(요구 5 초) 이상이면 완료.
4. **도킹(TO_DOCK → ALIGN → APPROACH)** — 부표 해역과 도크 사이 통로를 지나 도크 전방 10 m 대기점으로. 헤딩을 도크 축에 맞춘 뒤 표식 검출(색+형상)을
   각 베이 표식의 예상 화소 위치(핀홀 투영)와 매칭해 **목표 표식이 있는 베이를 투표로 결정**. 베이 중심선 LOS 유도 + 표식 화소 오프셋 시각 서보로 진입, 베이 안쪽(x ≥ 1.3 m)에서 정지.

---

## 6. 결과 (media/demo.mp4, 시뮬레이션 시간 기준)

| 임무 | 결과 | 비고 |
|------|------|------|
| 이안 | ✅ 16 s | 12 m 직후진 후 선회, 부두 접촉 없음 |
| 장애물 회피 | ✅ 76 s, 웨이포인트 3/3 | 부표 접촉 0회, 최근접 2.33 m (접촉 기준 1.65 m) |
| 위치 유지 | ✅ 반경 5 m 내 8 s | 평균 오차 1.73 m (허용 5 m) |
| 도킹 | ✅ 베이 2 (정답) | 표식 투표 31표, 베이 중심선 오차 0.01 m |
| 총 소요 | 204 s | 이안 시작 → 도킹 완료 (시뮬레이션 시간, RTF ≈ 0.9) |

코스: 부표 36개를 10 × 8.8 m 격자(±1 m 흔들림)로 배치, 경유점은 부표 행·열 사이 통로(여유 ≥ 3.6 m)를 따라 북상 → 동진.
회피기는 통로에서 벗어나는 장애물에만 반응하므로 경로 설계와 회피가 함께 동작한다. 정체·끼임 시 후진 탈출(ESCAPE) 안전장치가 있다 (이번 실행에서는 미발동).

- `media/demo.mp4` — Gazebo 화면 녹화 (지형 제외 월드, 상태 오버레이 포함)
- `media/demo_topdown.mp4` — 같은 실행의 미션 로그를 2D 탑다운으로 재생 (`tools/animate_run.py`)
- `media/mission_log.csv` — 위 실행의 `/usv/status` 기록, 수치는 `tools/analyze_run.py media/mission_log.csv` 로 재계산 가능
- 재현: `docker exec usv bash /home/cnu/scripts/validate_mission.sh usv_course_lite`
