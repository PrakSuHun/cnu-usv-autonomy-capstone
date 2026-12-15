# HANDOFF — 다른 Claude 세션이 "바로 시작해" 로 이어받기 위한 인수인계서

작성 2026-12-15 23:50 · 발표 **2026-12-16 (수) 12:30** · 작성자: Claude Code (Fable) · 사용자: 박수훈 (선박해양공학과 202001711, GitHub PrakSuHun)

> 이 파일 하나를 읽으면 프로젝트 전체 상황과 남은 작업을 알 수 있게 썼다. 먼저 **§0 → §1 → §4** 순으로 읽을 것.

---

## 0. 한 줄 요약

충남대 캡스톤 텀프로젝트(USV 7 구간 자율운항)는 **제출 가능한 상태로 완성·푸시됨** (최신 커밋 `c47a89c`, https://github.com/PrakSuHun/cnu-usv-autonomy-capstone).
남은 유일한 미완 항목은 **Simulink 모델이 실제 가제보를 모는 폐루프 실행·녹화** (Mac–Docker 간 DDS 통신 불가 때문). 이것을 TCP 중계 하네스로 해결하는 것이 "다음 작업" (§4).

## 1. 지금 상태 (무엇이 되어 있나)

| 제출물 (요구조건 8-1) | 상태 | 위치 |
|---|---|---|
| ROS 2 자율운항 (7 구간 완주, 5 회 반복 5/5, 506.0 ± 0.6 s, 접촉 0, 표식 3 색 모두 정답) | ✅ | `ros2_ws/src/usv_mission`, `run_all.sh`, `stop.sh` |
| 연속 완주 영상 (2 칸: 가제보 + 파이썬 GCS, 경과 시간 표시, rec6) | ✅ | `media/demo_haeyang.mp4` (원본 553 s), `media/demo_presentation_20x.mp4` (20 배속 27 s) |
| 발표자료 10 장 (3 장에 20 배속 영상 내장, 발표자 노트, 채점표 자기평가 90/100) | ✅ | `media/presentation.pptx` (생성기 `tools/slides/make_slides.js` + `embed_video.py`) |
| 발표 스크립트 | ✅ | `docs/presentation_script.md` |
| README (ROS 2/Simulink 실행법, 파일별 기능), 보고서, 반복 집계표, AI 활용 기록 | ✅ | `README.md`, `docs/report.md`, `docs/repeat_table.md`, `docs/agent_log.md` |
| Simulink/Stateflow 모델 `.slx` + 생성 `.m` + `setup.m` + 캡처 | ✅ 생성·컴파일 검증 | `matlab/` (`build_tp_auto.m`, `TP_auto_vrx.slx`, `img/`) |
| **Simulink 가 가제보를 실제로 모는 실행·녹화, MATLAB GCS 화면** | ❌ 미완 | §4 |
| 교수님(`wkyouncnu`) collaborator 초대 | ⏳ 수락 대기 | 사용자가 확인 |

## 2. 환경 (그대로 믿어도 되는 사실)

- **작업 폴더**: `/Volumes/D Drive/program/개인 작업 폴더/텀프로젝트` (git, `main`). 스크립트는 `scripts/`, 분석 도구 `tools/`, MATLAB `matlab/`, 교수님 자료 `official/`.
- **시뮬레이터**: Docker(OrbStack) 컨테이너 `usv` (Ubuntu 22.04 + ROS 2 Humble + Gazebo Garden 7.0.0 + VRX). 컨테이너 IP `192.168.97.2`. noVNC http://localhost:6080/vnc.html (DISPLAY=:1, 1600x900).
  - 컨테이너 안 ROS 환경: `source /opt/ros/humble/setup.bash; source ~/vrx_ws/install/setup.bash; source ~/ros2_ws/install/setup.bash`
  - 마운트: `ros2_ws` ↔ `/home/cnu/ros2_ws`, `output` ↔ `/home/cnu/output` 만 실시간 공유. **`scripts/`·`tools/`·`official/` 는 컨테이너에 복사본** → 수정하면 `docker cp 파일 usv:/home/cnu/scripts/` 로 동기화할 것.
  - 패키지 빌드: `docker exec usv bash -c 'source /opt/ros/humble/setup.bash; source ~/vrx_ws/install/setup.bash; cd ~/ros2_ws && colcon build --packages-select usv_mission'`
  - 헤드리스 1 회 검증: `docker exec usv bash /home/cnu/scripts/validate_haeyang.sh 900 <태그>` → `output/hy_<태그>_{status.csv,contacts.txt,log}`; 분석 `python3 tools/analyze_haeyang.py output/hy_<태그>_status.csv output/hy_<태그>_contacts.txt`
  - 2 칸 녹화: `docker exec usv bash /home/cnu/scripts/record_haeyang.sh <태그>` → `output/rec_<태그>.mp4`
  - Simulink 모드(판단·제어 노드 없이 측위·인지만 + 인지 요약 브리지 `/usv/percep/*`): `docker exec -d usv bash -c 'source …; export USV_REPO=$HOME/repo ROS_DOMAIN_ID=7; exec ros2 launch usv_mission haeyang_bringup.launch.py headless:=true autonomy:=false > ~/output/simulink_mode.log 2>&1'`
- **MATLAB**: `/Applications/MATLAB_R2026b.app/bin/matlab -batch "…"` (Simulink·Stateflow·ROS Toolbox·Mapping·Control 설치됨). `cd matlab; setup` 이 경로·파라미터를 깐다. GNU Octave 11.3 도 있음(`octave`).
- **발표자료 재생성**: `node tools/slides/make_slides.js` (약 5 분, Codex artifact-tool 런타임 사용) → `python3 tools/slides/embed_video.py output/ppt-redesign/draft.pptx media/presentation.pptx` → 검증 `docker exec usv bash -c 'cd ~/output && cp … ; python3 ~/pptx_scripts/office/validate.py presentation.pptx'`.

### 2-1. 함정 (이미 겪은 것 — 반복하지 말 것)
1. `docker exec usv bash -c '…'` 의 명령줄에 `ros2`, `_node`, `topic echo`, `timeout 25 python3` 같은 문자열이 있으면 `stop_sim.sh`/`pkill -f` 가 **자기 셸을 죽인다**(exit 137/143). 정지는 `docker exec usv bash /home/cnu/scripts/stop_sim.sh` 를 **단독**으로, 패턴은 `[t]opic echo` 식으로.
2. 컨테이너에 유령 노드(gcs_panel 등)와 `/dev/shm/fastrtps_*` 조각이 쌓이면 새 노드가 토픽을 못 찾는다(GPS 구독자 0, 미션이 WAIT 에서 멈춤). `stop_sim.sh` 가 정리하지만 의심되면 `rm -rf /dev/shm/fastrtps_*` 후 `ros2 daemon stop/start`.
3. 가제보 GUI(소프트웨어 렌더링)는 가끔 멈춘다(시뮬은 계속). 녹화 중 45 s 간격으로 화면 변화를 확인하는 감시를 붙일 것(이전 세션의 방법: `ffmpeg x11grab` 1 프레임 md5 비교).
4. macOS 에 `timeout` 없음(컨테이너 안에는 있음). `nc` 는 컨테이너에 없음(python 소켓 사용).
5. Mac 파이썬은 3.9 (`match` 문 불가), matplotlib 없음 → 그림은 컨테이너에서 `python3 ~/tools/plot_haeyang.py …`.
6. `ros2 topic echo --csv` 가 세그폴트·128 자 잘림을 낼 수 있음 → `--full-length`, 타입 명시.

## 3. 왜 Simulink 폐루프가 안 됐나 (재시도 금지 목록)

Mac 의 MATLAB 과 OrbStack 컨테이너 사이 **DDS 가 안 통한다**. 시도해서 실패한 것:
- Fast-DDS 디스커버리 서버 (`fastdds discovery -i 0 -l 0.0.0.0 -p 11811`, 컨테이너 `ROS_DISCOVERY_SERVER`, MATLAB `ROS_SUPER_CLIENT` + `matlab/fastdds_superclient.xml`) — **컨테이너 안에서는 동작**(UDP 전용 프로필 필요), Mac 참여자는 등록되지 않음.
- `ROS_STATIC_PEERS` (Fast-DDS) — 효과 없음.
- Cyclone DDS 유니캐스트 피어 (`rmw_cyclonedds_cpp` 양쪽, `matlab/cyclonedds_mac.xml`) — Mac→컨테이너 UDP 는 가지만 컨테이너 Cyclone 이 외부 주소 쓰기 실패(retcode −3); Mac 브리지에 IP 별칭(192.168.97.5) 추가해도 컨테이너→Mac 패킷 미전달.
- `--network host` 는 OrbStack VM 의 네트워크지 Mac 이 아님.
→ 결론: **DDS 로는 안 된다. TCP 중계로 간다 (§4).** 같은 호스트(Windows MATLAB + WSL)에서는 교수님 `TP_manual` 과 같은 방식으로 그냥 붙는다.

## 4. 다음 작업: TCP 중계 하네스로 Simulink 폐루프 실행 (예상 1.5~2 시간)

목표: **Simulink(Stateflow 판단 + 유도 + 제어 + 추력배분)가 실제 가제보 배를 몰아 7 구간을 완주**하는 녹화 + MATLAB GCS(`TP_gcs.m`) 화면 + 캡처. 제출 모델 `TP_auto_vrx.slx` 는 ROS 2 블록 그대로 두고, **시험용 복사본 `TP_auto_tcp.slx`** 에서 Navigation·Thrusters·Perception 상자만 TCP 판으로 바꾼다. README 에 "Mac 개발 환경용 검증 하네스" 로 설명.

### 4-1. 컨테이너 쪽: `ros2_ws/src/usv_mission/usv_mission/tcp_bridge_node.py` (새로 만들 것)
- TCP 서버 `0.0.0.0:7777` (Mac 에서 `192.168.97.2:7777` 로 접속 — TCP 는 Mac→컨테이너 방향으로 잘 된다. 확인됨).
- 20 Hz 로 한 줄 JSON 송신: `{"t":sim_time,"x":,"y":,"yaw":,"u":,"v":,"r":, "lat":,"lon":, "front_min":,"avoid_rel":,"avoid_clear":,"bay":, "valid":1}` — `x,y,yaw` 는 `/usv/odom`(ENU), `lat/lon` 은 `/wamv/sensors/gps/gps/fix`, 인지 4 개는 `/usv/percep/*` (percep_bridge_node 가 발행; `autonomy:=false` 런치에 포함됨).
- 수신 한 줄 JSON `{"FL":,"FR":,"FB":,"goal_rel":}` → `/wamv/thrusters/{left,right,bow}/thrust` (Float64) 와 `/usv/percep/goal_rel` 로 발행. 명령이 1 s 끊기면 추력 0.
- `setup.py` 의 `console_scripts` 에 `tcp_bridge_node` 추가, 런치의 `simulink` TimerAction(autonomy=false 일 때)에 함께 띄우기. 빌드 후 `ros2 topic hz /wamv/thrusters/left/thrust` 로 확인.

### 4-2. MATLAB 쪽: `matlab/build_tp_tcp.m` (= `build_tp_auto.m` 복사 후 상자 3 개 교체)
- `addNavigation` 대신 `addNavigationTcp`: MATLAB Function 블록 하나가 `coder.extrinsic('tcp_io')` 로 `tcp_io('read')` 를 불러 `[x_n y_n psi u v r x_true y_true valid front_min avoid_rel avoid_clear bay]` 를 낸다. ENU→NED: `x_n=y, y_n=x, psi=wrap(pi/2-yaw), v=-v_enu, r=-r_enu`. (교수님 Navigation 처럼 Goto 태그로 내보낸다: `x_n y_n psi u v r x_true y_true valid` + `front_min avoid_rel avoid_clear bay`.)
- `addThrusters` 대신 `addThrustersTcp`: 입력 FL FR FB (+ From `goal_rel`) → `tcp_io('write', FL, FR, FB, goal_rel)`.
- `addPerception` 은 제거(태그를 NavigationTcp 가 낸다). 나머지(Mission·Guidance·Control·Allocation·GCS·Logging)는 그대로.
- `matlab/tcp_io.m`: `persistent t` 에 `tcpclient('192.168.97.2',7777,'Timeout',2)`; `read` 는 버퍼의 **마지막 완전한 줄**을 `jsondecode`, 없으면 이전 값 유지; `write` 는 `writeline(t, jsonencode(struct(...)))`. 연결 실패 시 valid=0.
- InitFcn 은 `TP_auto_init` 대신 ROS 토픽 확인을 건너뛰는 `TP_tcp_init`(= `setup` + `TP_gcs('init', mdl)` + `animate` 변수 세팅). StopFcn 은 `tcp_io('write',0,0,0,0)` 후 `TP_gcs('result')` 요약.
- 페이싱: `EnablePacing on, PacingRate 1` (가제보 RTF ≈ 0.9 이므로 모델이 약간 앞설 수 있음 — `tcp_io('read')` 가 매 스텝 최신 값을 쓰므로 큰 문제 없음).

### 4-3. 실행 순서
1. `docker exec usv bash /home/cnu/scripts/stop_sim.sh`
2. 컨테이너 Simulink 모드 + GUI 로 띄우기(녹화용): `record_haeyang.sh` 를 복사해 `autonomy:=false` 로 띄우는 `record_simulink.sh` 를 만들거나, 우선 헤드리스로 검증: `… ros2 launch usv_mission haeyang_bringup.launch.py headless:=true autonomy:=false`
3. `docker exec usv bash -c 'source …; ros2 topic hz /usv/percep/front_min'` 로 인지 요약이 나오는지 확인, `python3` 로 `192.168.97.2:7777` 접속해 JSON 줄이 오는지 확인.
4. MATLAB: `cd matlab; setup; build_tp_tcp; open_system('TP_auto_tcp')` → Run. 콘솔에서 모드 전이를 보려면 `TP_mode_label` 이 GCS 창에 모드를 띄운다.
5. 성공 판정은 ROS 쪽 기록으로: `ros2 topic echo --csv --full-length /usv/status` 는 미션 노드가 없으니 없음 → 대신 `/usv/odom` 과 `/vrx/contacts` 를 기록하고 `tools/analyze_haeyang.py` 는 status 전용이라 **odom 기반 간이 판정**(종료 게이트 x ≤ −70, |y+39| < 5 통과 시각, 접촉 수)을 짧은 스크립트로.
6. 녹화: 컨테이너 GUI(`headless:=false`) + MATLAB GCS 창을 Mac 화면 녹화(QuickTime 또는 `screencapture -v`)로 2 칸처럼; 또는 가제보는 컨테이너 `ffmpeg x11grab`, GCS 는 `TP_gcs` 의 `TP_rec` 캡처(교수님 `TP_make_video.m` 참고).
7. 결과물: `media/demo_simulink.mp4`, `matlab/img/TP_gcs_run.png`, 8·9·10 장 문구/채점표 갱신(C 9→14 근거, D GCS MATLAB 반영), `docs/report.md`·README 갱신, 커밋·푸시.

### 4-4. 시간이 모자라면
- 4-1 + 4-2 + 헤드리스 폐루프 완주만 해도 "Simulink 가 가제보를 몰아 완주" 근거(로그·궤적)가 생긴다. 녹화·GCS 는 그다음.
- 아무것도 못 하면 현재 상태로 발표해도 됨(8 장·대본에 한계가 정직하게 적혀 있음).

## 5. 좌표·판정 요약 (코드와 같은 숫자)
- ENU(파이썬·가제보): x 동, y 북, yaw 반시계 +. NED(MATLAB): x_n 북, y_n 동, psi 시계 +, v 우현 +.
- 출발 (0, −32) 북향. 게이트 6: (0,−26)(2.6,−20.5)(2.6,−15)(0,−9.5)(−2.6,−4)(−2.6,1.5). WP1 (0,10), WP2 (−20,−14), 정지점 = 부표 남쪽 4 m, 반경 5 m·0.1 m/s·6 s.
- 도크: 베이 x = −8.6/0/+8.6 (파랑 네모/초록 원/빨강 삼각), 입구 y 22.5, 뒷벽 29.8, 대기선 15.5, 진입 완료 26.0, 옆걸음 선수각 0°(동향).
- 탐색: 빨강 (−31,28)·초록 (−57,23) 시계, 노랑 (−42,7) 반시계, 반경 5 m 12 점.
- 장애물: 진입 (−30,−15) → (−34.5,−16.5)(−39,−27)(−44,−37)(−49,−27)(−54,−16.5)(−59,−27)(−64,−37) → 종료 (−70,−39), 경계 x −70~−30, y −46~−8.
- 제어 게인: 전진 X_u 51.3·X_uu 72.4·PI 250/40, 선회 FF 300·P 900, 횡 FF 150·P 500 (±400 N), 추력 포화 ±1200 N.

## 6. 파일 지도 (짧게)
`run_all.sh`/`stop.sh` 원커맨드 · `ros2_ws/src/usv_mission/usv_mission/{localization,virtual_sensors,mission_haeyang,controller,percep_bridge}_node.py, avoid.py` · `config/mission_haeyang.yaml` 모든 숫자 · `scripts/{validate,repeat,record}_haeyang.sh` · `tools/{analyze,plot}_haeyang.py, gcs_panel.py` · `matlab/{setup,build_tp_auto,guide_fcn,TP_auto_init,TP_mode_label,test_guide_offline}.m` · `official/` 교수님 월드·배·TP_manual·_tools.
