# matlab/ — Simulink · Stateflow 자율운항 모델

| 파일 | 역할 |
|---|---|
| `setup.m` | 모델 준비 스크립트: 경로(`official/_tools`, `TP_manual`)와 미션 지점·판정값·제어 게인을 베이스 워크스페이스에 올린다. 교수님 `TP_manual_setup.m`(시간·원점·추진기 배치·ROS Domain)을 먼저 부른다 |
| `build_tp_auto.m` | 생성 스크립트: `TP_auto_vrx.slx` 를 만든다 (Perception · Navigation · **Mission(Stateflow)** · Guidance · Control · Allocation · Thrusters · GCS · Logging) 와 `img/` 캡처 |
| `guide_fcn.m` | Guidance 블록의 MATLAB 함수 본문 — 파이썬 `mission_haeyang_node.py` 의 상태별 거동을 NED 로 옮긴 것 |
| `TP_auto_init.m` | 모델 InitFcn — `setup` → 교수님 `TP_manual_init`(Domain ID·토픽 확인·RTF 페이싱·GCS 창) |
| `TP_mode_label.m` | GCS 창 위에 현재 모드(Stateflow 상태)와 경과 시간을 띄운다 (4-D3) |
| `test_guide_offline.m` | Simulink 없이 유도 함수를 운동학 모델로 끝까지 돌리는 오프라인 검증 (MATLAB·Octave 공용) → `img/offline_track.png` |
| `TP_auto_vrx.slx` | 생성된 모델 (`build_tp_auto` 가 만든다; 생성 결과도 저장소에 넣음) |
| `fastdds_superclient.xml` | Mac MATLAB ↔ Docker 통신 시도용 Fast-DDS 수퍼클라이언트 프로필 (같은 호스트에서는 불필요) |
| `img/` | Simulink 캡처(최상위·각 상자·Stateflow 차트) 와 오프라인 검증 궤적 |

## 실행

```bash
# 1) 컨테이너/WSL — 월드·배·측위·인지 노드만 (판단·제어는 Simulink 가 맡는다)
AUTONOMY=0 bash run_all.sh
```
```matlab
% 2) MATLAB (ROS Toolbox · Simulink · Stateflow 필요)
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
   GCS (TP_gcs.m 위성지도·플롯 + TP_mode_label 모드 글자) · Logging (log_tp)
```

- 파이썬 쪽 `percep_bridge_node` 가 `/usv/scan`·`/usv/placards` 를 숫자 네 개로 요약해 준다 (인지). 어느 점으로 갈지·언제 구간을 넘길지는 전부 Simulink/Stateflow 가 정한다.
- Guidance 는 `/usv/percep/goal_rel` 로 목표 상대방위를 보내 회피기가 그 기준으로 진행 방위를 고르게 한다.
- 좌표는 NED. 미션 지점은 `setup.m` 에서 [북 동] 으로 적고, `guide_fcn.m` 안에서 파이썬과 같은 ENU 로 바꿔 계산한다.

## 상태 (2026-12-15)

MATLAB R2026b(Simulink·Stateflow·ROS Toolbox·Mapping Toolbox)에서 `build_tp_auto` 가 `TP_auto_vrx.slx` 를 만들고 **Update Diagram(컴파일)을 통과**했다. 캡처: `img/TP_auto_vrx*.png`(최상위·Perception·Mission 차트·Guidance·Control·Allocation).
**가제보 실시간 연동은 미검증** — Mac 의 MATLAB 과 Docker(OrbStack) 컨테이너 사이 DDS 통신이 안 됐다. 시도한 것: Fast-DDS 디스커버리 서버(`fastdds_superclient.xml`, UDP 전용 프로필 — 컨테이너 안에서는 동작, Mac→컨테이너는 등록 안 됨), `ROS_STATIC_PEERS`, Cyclone DDS 유니캐스트 피어(`cyclonedds_mac.xml` — 컨테이너 쪽 Cyclone 이 외부 주소로 UDP 쓰기 실패, OrbStack 가상 네트워크 특성으로 보임). 원인은 가상화 네트워크(멀티캐스트 불가·브리지 별칭 미전달)이지 모델 자체는 아니다. 같은 호스트(Windows MATLAB + WSL)에서는 교수님 `TP_manual` 과 같은 방식으로 연결된다.
유도 함수 `guide_fcn.m` 은 MATLAB 과 GNU Octave 11.3 에서
`test_guide_offline.m` 으로 **12 상태 전이를 모두 통과하고 425 s 에 종료 게이트에 도달**하는 것을 확인했다(운동학 모델, 장애물 없음). 교수님 빌더(`build_tp_manual.m`)의 헬퍼와 블록 구성을
그대로 따랐으므로 MATLAB 에서 `build_tp_auto` 를 돌려 나오는 오류를 보고 고치는 단계가 남아 있다. 기준 구현(검증 완료)은 ROS 2 파이썬 노드다.
