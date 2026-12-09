# USV 자율운항 텀프로젝트 — 이안 · 장애물 회피 · 위치 유지 · 도킹

충남대학교 자율운항시스템공학과 캡스톤디자인 (2026-2) 기말 Term Project
박수훈 · GitHub: https://github.com/PrakSuHun/cnu-usv-autonomy-capstone

VRX(Virtual RobotX, Gazebo Garden) 시뮬레이터의 WAM-V 무인수상정이 **사람 개입 없이** 아래 네 임무를 연속 수행한다.

| # | 임무 | 성공 조건 | 사용 센서 |
|---|------|-----------|-----------|
| 1 | 이안 | 부두 베이에서 스스로 빠져나옴 | GNSS, IMU |
| 2 | 장애물 회피 | 부표 36개 해역을 충돌 없이 통과 | 3D LiDAR |
| 3 | 위치 유지 | 지정 지점 반경 5 m 안에서 5 초 정지 | GNSS, IMU |
| 4 | 도킹 | 도크 3 베이 중 **지정 표식(녹색 삼각형)** 을 찾아 접안 | 카메라, LiDAR |

> 📹 시연 영상: `media/demo.mp4` · 📑 발표자료: `media/presentation.pptx`

---

## 1. 실행 방법 (ROS 2)

### 1-1. 환경 준비 (Docker — Windows/Mac/Linux 공통)

수업 기본 환경은 Windows + WSL2(Ubuntu 22.04) 이지만, 이 프로젝트는 Mac(Apple Silicon)에서 개발했기 때문에
동일한 **Ubuntu 22.04 + ROS 2 Humble + Gazebo Garden + VRX(humble 브랜치)** 를 Docker 이미지로 묶었다.
WSL2 에 직접 설치한 환경에서도 `ros2_ws` 를 그대로 빌드하면 동작한다 (1-3 참고).

```bash
git clone https://github.com/PrakSuHun/cnu-usv-autonomy-capstone.git
cd cnu-usv-autonomy-capstone
docker compose -f docker/docker-compose.yml build   # 최초 1회, 20~40 분
./scripts/run.sh up                                  # 컨테이너 시작
```

브라우저에서 **http://localhost:6080/vnc.html** (비밀번호 `usv2026`) 을 열면 컨테이너 안의 데스크톱(Gazebo 화면)이 보인다.

### 1-2. 빌드 및 실행

```bash
./scripts/run.sh build      # ros2_ws colcon build
./scripts/run.sh sim        # Gazebo(GUI) + 자율운항 노드 5개 실행 → 약 12 초 뒤 자동으로 미션 시작
./scripts/run.sh headless   # GUI 없이 (영상 없이 로그만)
```

실행 중 상태 확인:

```bash
./scripts/run.sh shell
ros2 topic echo /usv/status            # 상태기계 상태, 위치, 명령값 (JSON)
ros2 run rqt_image_view rqt_image_view /usv/placard_debug   # 표식 검출 디버그 영상
```

### 1-3. WSL2 (Docker 없이) 에서 실행

VRX 공식 설치(ROS 2 Humble + Gazebo Garden + `vrx` humble 브랜치)가 끝난 환경에서:

```bash
cp -r ros2_ws/src/usv_mission ros2_ws/src/usv_worlds ~/vrx_ws/src/
cd ~/vrx_ws && colcon build --merge-install --packages-select usv_mission usv_worlds
source install/setup.bash
ros2 launch usv_mission usv_bringup.launch.py
```

### 1-4. 영상 녹화

컨테이너 안에서 `./scripts/record_demo.sh 300` → `output/demo_*.mp4` (호스트의 `output/` 폴더와 공유).

---

## 2. 실행 방법 (Simulink)

이 프로젝트의 제어기는 **Simulink 가 아닌 ROS 2 Python 노드(`controller_node.py`)** 로 구현했다.
개발 PC(Mac) 에 MATLAB/Simulink 가 없었기 때문이며, 블록 구조는 수업에서 다룬 Simulink 제어기와 동일하다.

```
v_des ─┬─ 항력 피드포워드  X_u·v + X_uu·v|v|  ─┐
v     ─┴─ PI ───────────────────────────────┼─▶ T_common ─┬─▶ T_left  = T_common − T_diff
r_des ─┬─ 피드포워드 K_ff·r_des ─────────────┤             └─▶ T_right = T_common + T_diff
r     ─┴─ P  K_p·(r_des − r) ───▶ T_diff ────┘
```

- 입력 `/usv/cmd` (geometry_msgs/Twist): `linear.x` = 전진속도 설정값 [m/s], `angular.z` = 선회율 설정값 [rad/s]
- 출력 `/wamv/thrusters/{left,right}/thrust` (std_msgs/Float64) [N], ±1200 N 포화
- 항력 계수 X_u = 51.3, X_uu = 72.4 는 VRX WAM-V 모델(`wamv_gazebo_thruster_config.xacro`) 값을 그대로 사용

Simulink 로 옮길 경우 ROS Toolbox 의 `Subscribe(/usv/cmd, /usv/odom)` → 위 블록도 → `Publish(/wamv/thrusters/*/thrust)` 로 1:1 대응되며,
`config/mission.yaml` 의 `controller_node` 게인을 그대로 쓰면 된다.

---

## 3. 시스템 구성

```
                 ┌──────────────── Gazebo Garden + VRX (usv_course.sdf) ────────────────┐
                 │  WAM-V: GPS · IMU · 16-beam LiDAR · 카메라 · 좌/우 추진기              │
                 └───────┬──────────┬─────────────┬────────────────────────▲────────────┘
                         │          │             │                        │ thrust (N)
   /wamv/sensors/gps/… ──┘  …/lidars/…/points   …/cameras/…/image_raw        │
   /wamv/sensors/imu/…                │             │                        │
            ▼                         ▼             ▼                        │
   localization_node          lidar_node       camera_node          controller_node
   GPS+IMU → ENU 좌표          3D 점 → 2D       HSV 색 + 형상        v,r 설정값 → 추력
   /usv/odom                  /usv/scan         /usv/placards        (PI + 피드포워드)
            │                         │             │                        ▲
            └─────────────────────────┴──────┬──────┘                        │
                                             ▼                               │
                                       mission_node ─────── /usv/cmd ────────┘
                             상태기계: WAIT→UNDOCK→TRANSIT→STATION→TO_DOCK→ALIGN→APPROACH→DOCKED
                             유도(LOS) + LiDAR 회피(VFH) + 표식→베이 매칭 + 시각 서보
```

인지(Perception) → 판단(Guidance) → 제어(Control) 3 단계를 노드로 분리했다.

---

## 4. 파일별 기능

| 경로 | 기능 |
|------|------|
| `ros2_ws/src/usv_mission/usv_mission/localization_node.py` | GPS 위경도를 월드 원점 기준 ENU(WGS84 → ECEF → ENU)로 변환, IMU yaw·각속도, 위치 차분으로 전진속도 추정 → `/usv/odom` |
| `ros2_ws/src/usv_mission/usv_mission/lidar_node.py` | 3D 포인트클라우드에서 수면 반사·자기 선체 제거 후 5° 간격 2D 극좌표 히스토그램(`LaserScan`) 생성 → `/usv/scan` |
| `ros2_ws/src/usv_mission/usv_mission/camera_node.py` | HSV 색 분할(빨강/녹색/파랑/노랑) + 외곽선 형상 분류(삼각형/사각형/원/십자) → `/usv/placards`(JSON), 디버그 영상 |
| `ros2_ws/src/usv_mission/usv_mission/controller_node.py` | 속도·선회율 설정값을 좌/우 추진기 추력으로 변환 (항력 피드포워드 + PI, 차동 추력 P) |
| `ros2_ws/src/usv_mission/usv_mission/mission_node.py` | 미션 상태기계, 웨이포인트 LOS 유도, VFH 식 LiDAR 장애물 회피, 위치 유지, 표식-베이 기하 매칭, 도킹 시각 서보 |
| `ros2_ws/src/usv_mission/usv_mission/geo.py` | 좌표 변환 유틸 (ENU 변환, 각도 정규화, 쿼터니언→yaw) |
| `ros2_ws/src/usv_mission/config/mission.yaml` | 웨이포인트, 위치 유지 지점, 도크 좌표/목표 표식, 제어 게인 등 모든 파라미터 |
| `ros2_ws/src/usv_mission/launch/usv_bringup.launch.py` | VRX 시뮬레이터(커스텀 월드 + WAM-V 스폰) + 노드 5개 일괄 실행 |
| `ros2_ws/src/usv_worlds/worlds/usv_course.sdf` | 코스 월드: 출발 부두, 부표 36개, 위치 유지 링, 3-베이 도크 (sydney_regatta 기반) |
| `ros2_ws/src/usv_worlds/models/usv_dock/` | VRX dock_2022 복제, 표식 고정 (베이1 빨강 원 / 베이2 녹색 삼각형 / 베이3 파랑 십자) |
| `ros2_ws/src/usv_worlds/models/station_marker/` | 위치 유지 목표점 표식 (반경 5 m 링, 충돌 없음) |
| `ros2_ws/src/usv_worlds/config/usv_wamv.yaml` | WAM-V 초기 포즈 (출발 부두 가운데 베이 안) |
| `tools/gen_world.py` | VRX 소스로부터 `usv_course.sdf` 와 `usv_dock` 모델을 생성하는 스크립트 (코스 배치 변경 시 사용) |
| `docker/Dockerfile`, `docker/docker-compose.yml`, `docker/entrypoint.sh` | Ubuntu 22.04 + ROS 2 Humble + Gazebo Garden + VRX + noVNC 데스크톱 환경 |
| `scripts/run.sh` | 호스트용 원커맨드 (컨테이너 시작/빌드/실행) |
| `scripts/record_demo.sh` | 컨테이너 화면 mp4 녹화 |
| `media/` | 시연 영상, 발표자료(PPT) |

---

## 5. 알고리즘 요약

1. **이안(UNDOCK)** — 초기 헤딩을 유지한 채 직후진으로 12 m 빠져나온 뒤 첫 웨이포인트로 선회.
2. **장애물 회피(TRANSIT)** — LiDAR 2D 히스토그램에서 ±90° 범위 5° 간격 후보 방향마다 "폭 7 m 통로의 전방 여유거리"를 계산.
   목표 방위와의 차이 + 막힘 패널티가 최소인 방향을 택하고, 여유거리에 비례해 감속. 3 m 이내 장애물은 잠시 후진.
3. **위치 유지(STATION)** — 목표점까지 거리 비례 접근, 1.5 m 이내면 정지. 반경 5 m 안에 머문 시간을 누적해 5 초 이상이면 완료(평균 오차 기록).
4. **도킹(ALIGN → APPROACH)** — 도크 전방 13 m 대기점에서 헤딩을 도크 축에 맞추고, 카메라 검출(색+형상)을
   각 베이 표식의 예상 화소 위치(핀홀 투영)와 매칭해 **목표 표식이 있는 베이를 투표로 결정**.
   이후 베이 중심선 LOS 유도 + 표식 화소 오프셋 시각 서보로 진입, 베이 안쪽 도달 또는 전방 LiDAR 2 m 이내면 정지.

---

## 6. 결과

(시연 영상과 함께 채워 넣을 것)

| 임무 | 결과 | 비고 |
|------|------|------|
| 이안 | | |
| 장애물 회피 | | 충돌 횟수 |
| 위치 유지 | | 평균 오차 |
| 도킹 | | 인식 베이 / 정답 베이 |
| 총 소요 시간 | | |
