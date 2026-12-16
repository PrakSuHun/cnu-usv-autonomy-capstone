# HANDOFF — 다른 Claude 세션이 "바로 시작해" 로 이어받기 위한 인수인계서

작성 2026-12-15 23:50 · 발표 **2026-12-16 (수) 12:30** · 작성자: Claude Code (Fable) · 사용자: 박수훈 (선박해양공학과 202001711, GitHub PrakSuHun)

> 이 파일 하나를 읽으면 프로젝트 전체 상황과 남은 작업을 알 수 있게 썼다. 먼저 **§0 → §1 → §4** 순으로 읽을 것. (2026-12-15 밤 §4 완료 반영)

---

## 0. 한 줄 요약

충남대 캡스톤 텀프로젝트(USV 7 구간 자율운항)는 **제출 가능한 상태로 완성·푸시됨** (https://github.com/PrakSuHun/cnu-usv-autonomy-capstone).
2026-12-15 밤에 §4(TCP 중계 하네스)를 끝냈고, 12-16 새벽에 부표 궤도 접선 진입 · MATLAB GCS 명령값 겹침 · 영상 재녹화 · 발표자료 10 장 재구성을 했다: **Simulink 폐루프 3/3 전 항목 통과(514.0 ± 0.5 s, 접촉 0, 부표 최근접 4.50 m 이상)**, 영상 `media/demo_simulink.mp4`.
남은 미검증은 제출 모델 `TP_auto_vrx.slx` 의 **ROS 2 블록 직접 연동**(Windows MATLAB + WSL 에서만 확인 가능)뿐이다. "바로 시작해" 로 할 일은 §4-5 를 볼 것.

## 1. 지금 상태 (무엇이 되어 있나)

| 제출물 (요구조건 8-1) | 상태 | 위치 |
|---|---|---|
| ROS 2 자율운항 (7 구간 완주, 5 회 반복 5/5, 506.0 ± 0.6 s, 접촉 0, 표식 3 색 모두 정답) | ✅ | `ros2_ws/src/usv_mission`, `run_all.sh`, `stop.sh` |
| 연속 완주 영상 (2 칸: 가제보 + 파이썬 GCS, 경과 시간 표시, rec6) | ✅ | `media/demo_haeyang.mp4` (원본 553 s — ROS 2 기준 구현) |
| 발표자료 10 장 (발표 5 분 이내 · 10 장 이내 — 사용자 지시. 순서는 요구조건 8-2 절: 영상(2 장, 20 배속 내장) → Simulink 구조 2 장 → Stateflow → 파이썬 인지 → 실시간 플롯·RMS → 실패·대책 → 수업자료 대비 구현 범위 → 채점표. 글꼴은 맑은 고딕(발표 PC 가 Windows — 다른 글꼴로 바꾸지 말 것), 본문은 개조식 문어체·글자 수 최소, 넘침 확인은 실제 PowerPoint 로 PDF 를 뽑아서 한다(생성기 미리보기 PNG 는 글꼴 폭이 달라 믿을 수 없음). 발표자 노트 4 분 22 초, 마지막 장 채점표 자기평가 93/100 (사용자 결정): A 40 · B 19(제한시간 초과 −1) · C 12 · D 14 · E 8(재현 미확인 · 반복 3 회). 값은 `tools/slides/sl_results.py` 의 score) | ✅ | `media/presentation.pptx` — **2026-12-16 09:20 교체**: 사용자가 따로 디자인한 덱(어두운 바다 배경, AI 생성 콘셉트 이미지 — 표지에 표기)의 글꼴 Pretendard 를 맑은 고딕으로 바꾼 것(3,813 곳, 8 장 표 항목 이름 3 개만 15→14 pt). 실제 PowerPoint 렌더로 10 장 넘침 없음 확인, 내장 영상 = `media/demo_simulink_20x.mp4`. Windows PowerPoint 표시 · 영상 재생은 미확인. `tools/slides/` 생성기(`sl_results.py` → `prep_assets.py` → `make_slides.js` → `embed_video.py` → `write_script.py`)는 이전 판을 만들며 수치 출처(`results.json`)로 남긴다 — 그 출력으로 `media/presentation.pptx` 를 덮어쓰지 말 것 |
| 발표 스크립트 | ✅ | `docs/presentation_script.md` (손으로 쓴 대본 4 분 22 초, 발표자 노트와 같은 문장) |
| README (ROS 2/Simulink 실행법, 파일별 기능), 보고서, 반복 집계표, AI 활용 기록 | ✅ | `README.md`, `docs/report.md`, `docs/repeat_table.md`, `docs/agent_log.md` |
| Simulink/Stateflow 모델 `.slx` + 생성 `.m` + `setup.m` + 캡처 | ✅ 생성·컴파일 검증 | `matlab/` (`build_tp_auto.m`, `TP_auto_vrx.slx`, `img/`) |
| **Simulink 가 가제보를 실제로 모는 실행·녹화, MATLAB GCS 화면** | ✅ 3/3 (TCP 중계 하네스, 12-16 재검증) | `matlab/TP_auto_tcp.slx`, `scripts/sl_cycle.sh`, `media/demo_simulink.mp4`, `matlab/img/TP_gcs_run.png`, `docs/repeat_table.md` |
| 제출 모델 `TP_auto_vrx.slx` 의 ROS 2 블록 직접 연동 | ❌ 미검증 (컴파일만) | Windows MATLAB + WSL 필요 |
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
- **발표자료(생성기 판) 재생성** — 최종 `media/presentation.pptx` 는 따로 디자인한 덱이라 여기서 만들지 않는다: `node tools/slides/make_slides.js` (약 5 분, Codex artifact-tool 런타임 사용) → `python3 tools/slides/embed_video.py output/ppt-redesign/draft.pptx output/ppt-redesign/presentation_generated.pptx` → 검증 `docker exec usv bash -c 'cd ~/output && cp … ; python3 ~/pptx_scripts/office/validate.py presentation.pptx'`.

### 2-1. 함정 (이미 겪은 것 — 반복하지 말 것)
1. `docker exec usv bash -c '…'` 의 명령줄에 `ros2`, `_node`, `topic echo`, `timeout 25 python3` 같은 문자열이 있으면 `stop_sim.sh`/`pkill -f` 가 **자기 셸을 죽인다**(exit 137/143). 정지는 `docker exec usv bash /home/cnu/scripts/stop_sim.sh` 를 **단독**으로, 패턴은 `[t]opic echo` 식으로.
2. 컨테이너에 유령 노드(gcs_panel 등)와 `/dev/shm/fastrtps_*` 조각이 쌓이면 새 노드가 토픽을 못 찾는다(GPS 구독자 0, 미션이 WAIT 에서 멈춤). `stop_sim.sh` 가 정리하지만 의심되면 `rm -rf /dev/shm/fastrtps_*` 후 `ros2 daemon stop/start`. **2026-12-15 추가**: VRX 보조 노드(`pose_tf_broadcaster`·`robot_state_publisher`·`optical_frame_publisher`)는 이름에 `_node` 가 없어 예전 `stop_sim.sh` 가 못 죽였고 120 개 넘게 쌓여 발견이 깨졌다(sl_f2·f3 시작 실패). 지금은 `stop_sim.sh` 가 이름으로 죽인다. 발견이 이상하면 `docker exec usv ps -eo cmd | sort | uniq -c | sort -rn | head` 부터 본다. 실행 중에 `/dev/shm/fastrtps_*` 를 지우지 말 것.
3. 가제보 GUI(소프트웨어 렌더링)는 가끔 멈춘다(시뮬은 계속). 녹화 중 45 s 간격으로 화면 변화를 확인하는 감시를 붙일 것(이전 세션의 방법: `ffmpeg x11grab` 1 프레임 md5 비교). **2026-12-16 추가 확인**: 멈춤은 화면 캡처 탓이 아니다 — 녹화 7 개 모두에서 나왔고(v2 173 s, v3 135 s), VNC 화면(:1) 대신 전용 가상 화면(Xvfb :7)에 띄워도 같다. 멈춘 동안 llvmpipe 그리기 스레드 하나만 100 % 로 돌고 서버는 상태를 초당 약 50 개씩 정상으로 낸다. 마우스 이동·창 크기 변경으로는 안 풀린다. 시뮬레이터 안 카메라 센서로 찍는 방법(CameraVideoRecorder 플러그인, 영상 토픽 + 바깥 ffmpeg)은 **쓰지 말 것** — 같은 멈춤이 시뮬레이션 자체를 세워 Simulink 주행이 깨진다(sl_v4·v5). 배 메시·재질·그림자·파도, `LP_NUM_THREADS` 를 바꿔 봐도 없어지지 않았다(원인 미해결). 대신 `tools/make_demo_video.py` 가 멈춘 구간을 찾아 영상에 표시한다(`output/sl_<태그>_gz_stalls.txt`).
4. macOS 에 `timeout` 없음(컨테이너 안에는 있음). `nc` 는 컨테이너에 없음(python 소켓 사용).
5. Mac 파이썬은 3.9 (`match` 문 불가), matplotlib 없음 → 그림은 컨테이너에서 `python3 ~/tools/plot_haeyang.py …`.
6. `ros2 topic echo --csv` 가 세그폴트·128 자 잘림을 낼 수 있음 → `--full-length`, 타입 명시.

## 3. 왜 DDS 로는 Simulink 폐루프가 안 되나 (재시도 금지 목록)

Mac 의 MATLAB 과 OrbStack 컨테이너 사이 **DDS 가 안 통한다**. 시도해서 실패한 것:
- Fast-DDS 디스커버리 서버 (`fastdds discovery -i 0 -l 0.0.0.0 -p 11811`, 컨테이너 `ROS_DISCOVERY_SERVER`, MATLAB `ROS_SUPER_CLIENT` + `matlab/fastdds_superclient.xml`) — **컨테이너 안에서는 동작**(UDP 전용 프로필 필요), Mac 참여자는 등록되지 않음.
- `ROS_STATIC_PEERS` (Fast-DDS) — 효과 없음.
- Cyclone DDS 유니캐스트 피어 (`rmw_cyclonedds_cpp` 양쪽, `matlab/cyclonedds_mac.xml`) — Mac→컨테이너 UDP 는 가지만 컨테이너 Cyclone 이 외부 주소 쓰기 실패(retcode −3); Mac 브리지에 IP 별칭(192.168.97.5) 추가해도 컨테이너→Mac 패킷 미전달.
- `--network host` 는 OrbStack VM 의 네트워크지 Mac 이 아님.
→ 결론: **DDS 로는 안 된다. TCP 중계로 갔고 됐다 (§4).** 같은 호스트(Windows MATLAB + WSL)에서는 교수님 `TP_manual` 과 같은 방식으로 그냥 붙는다.

## 4. TCP 중계 하네스 — 완료 (2026-12-15)

### 4-1. 무엇을 만들었나
- 컨테이너 `tcp_bridge_node`(`ros2_ws/src/usv_mission/usv_mission/tcp_bridge_node.py`, `autonomy:=false` 런치에 포함): `/usv/odom`·참값 오도메트리·`/usv/percep/*` → TCP 7777 한 줄 JSON(약 20 Hz), 받은 `{FL,FR,FB,goal_rel,mode}` → 추진기 토픽·`/usv/percep/goal_rel`. **제어 없음**(1 s 끊기면 0). 판정용 기록(`/usv/status` 형식 + `speed_true`·`contacts`·`contact_pub`)을 `SL_LOG` 파일에 직접 쓴다.
- MATLAB `build_tp_tcp.m`: `TP_auto_vrx.slx` 를 복사해 Perception·Navigation·Thrusters 속만 TCP(`tcp_io.m`)로 바꾼 `TP_auto_tcp.slx`. `run_tp_tcp(tag, rec)` 가 끝까지 돌린다. 빠르기는 `tcp_io('read')` 가 가제보 시각을 기다려 맞춘다(페이싱 off).
- **`build_tp_auto` 를 다시 돌리면 반드시 `build_tp_tcp` 도 다시** (복사본이라 따라오지 않는다).

### 4-2. 돌리는 법
```bash
bash scripts/sl_cycle.sh a1             # 헤드리스 1 회: 컨테이너 시뮬 → MATLAB -batch run_tp_tcp → 분석 (약 10 분)
bash scripts/sl_cycle.sh a2 gui rec     # 가제보 GUI 녹화 + GCS 캡처. 끝난 뒤 컨테이너에서:
docker exec usv bash -c 'cd ~ && python3 tools/make_demo_video.py a2 20'   # → output/sl_a2_demo.mp4 (20 배속; Mac ffmpeg 는 x265 dylib 가 깨져 있어 컨테이너에서)
python3 tools/rms_check.py output/sl_a2_cmd.csv                              # 명령 대비 실제 RMS (D4~D7)
python3 tools/sl_table.py output/sl_f?_status.csv                            # 집계표
```
사용자가 화면으로 직접 보려면: 컨테이너에서 `bash ~/scripts/run_simulink_mode.sh a3 1200 gui` → noVNC(http://localhost:6080/vnc.html) 로 가제보, 열려 있는 MATLAB 창에서 `cd matlab; run_tp_tcp('a3')` → GCS 창이 Mac 화면에 뜬다. (`-batch` 로 돌리면 GCS 창은 화면에 안 보이고 캡처만 남는다.)

### 4-3. 결과
12-16 최종: 3/3 전 항목 통과, 임무 시간 514.0 ± 0.5 s, 접촉 0, 부표 최근접 4.50~4.56 m. RMS: 헤딩 정상상태 1.75° (기준 ≤ 5°, 전 구간 15.5°) · 전진속도 0.140 m/s (≤ 0.2) · 옆걸음 횡속도 0.045 m/s (≤ 0.15) · 위치유지 WP1 0.58 m / WP2 0.59 m (≤ 1.0). 표는 `docs/repeat_table.md` 끝. 영상은 v3(3 회차). (12-15 의 5/5 는 부표 여유 3.0 m 대라 참고용으로만 남김. 고친 뒤 반복은 3 회에서 멈춤 — 시간이 나면 `bash scripts/sl_cycle.sh r2` 로 더 채울 것.)

### 4-4. 돌려 보고 고친 것 (다시 틀리지 말 것 — `docs/agent_log.md` 2-10~2-14)
1. Control 전진 PI 게인: 파이썬 숫자는 추진기 한 쪽 기준 → Simulink 합력에는 2 배.
2. `avoid_clear` 는 min(고른 방향 여유, 전방 ±60° 최소) — 파이썬 감속 기준과 같게.
3. 위치유지 8 s (`matlab/setup.m` `mission_prm(3)`): 측위 속력이 참값보다 늦다. 판정은 `tools/hold_check.py`(참값 연속).
4. 탐색 부표를 떠날 때 직선이 부표 3.5 m 안이면 궤도를 더 돈다 (`guide_fcn.m`).
5. `ros2 topic echo` 기록은 조용히 빌 수 있다 → 중계 노드가 직접 쓰고 `contact_pub ≥ 1` 로 접촉 토픽 연결을 증명.
6. zsh 는 `for t in "a b"; do cmd $t` 에서 단어를 나누지 않는다. 반복은 `bash -c '…'` 안에서.
7. 탐색 부표 궤도는 **접선으로 진입**한다(`guide_fcn.m`). 정면 진입은 접촉 0 이어도 여유가 6~14 cm 였다 — 접촉 수와 함께 최근접 거리를 잰다(`tools/slides/sl_results.py`).
8. 녹화 중에는 컨테이너에서 무거운 작업(영상 합성)을 같이 돌리지 않는다(제어 스텝이 밀린다).

### 4-5. 남은 일 (우선순위 순)
1. (완료 12-16) MATLAB GCS 명령값 겹침 + RMS (`TP_mode_label.m`, `tools/rms_check.py`).
2. Windows MATLAB + WSL 이 생기면 `AUTONOMY=0 bash run_all.sh` + `TP_auto_vrx.slx` Run 으로 ROS 2 블록 직접 연동 확인.
3. 수치가 바뀌면 `sl_results.py` 로 `results.json` 을 갱신하고 최종 덱(`media/presentation.pptx`)의 숫자를 PowerPoint 에서 손으로 고친다. 생성기 판을 다시 만들 때: `python3 tools/slides/sl_results.py 20 33 v3 v2 r1` → `python3 tools/slides/prep_assets.py matlab/img/TP_gcs_run.png <영상 한 장면.jpg>` → `node tools/slides/make_slides.js` → `python3 tools/slides/embed_video.py output/ppt-redesign/draft.pptx output/ppt-redesign/presentation_generated.pptx` → `python3 tools/slides/write_script.py`.
4. (선택) ROS 2 기준 구현(`mission_haeyang_node.py`)의 탐색 진입도 접선으로 — 지금은 부표 여유 3.13~3.18 m.

## 5. 좌표·판정 요약 (코드와 같은 숫자)
- ENU(파이썬·가제보): x 동, y 북, yaw 반시계 +. NED(MATLAB): x_n 북, y_n 동, psi 시계 +, v 우현 +.
- 출발 (0, −32) 북향. 게이트 6: (0,−26)(2.6,−20.5)(2.6,−15)(0,−9.5)(−2.6,−4)(−2.6,1.5). WP1 (0,10), WP2 (−20,−14), 정지점 = 부표 남쪽 4 m, 반경 5 m·0.1 m/s·6 s.
- 도크: 베이 x = −8.6/0/+8.6 (파랑 네모/초록 원/빨강 삼각), 입구 y 22.5, 뒷벽 29.8, 대기선 15.5, 진입 완료 26.0, 옆걸음 선수각 0°(동향).
- 탐색: 빨강 (−31,28)·초록 (−57,23) 시계, 노랑 (−42,7) 반시계, 반경 5 m 12 점.
- 장애물: 진입 (−30,−15) → (−34.5,−16.5)(−39,−27)(−44,−37)(−49,−27)(−54,−16.5)(−59,−27)(−64,−37) → 종료 (−70,−39), 경계 x −70~−30, y −46~−8.
- 제어 게인: 전진 X_u 51.3·X_uu 72.4·PI 250/40, 선회 FF 300·P 900, 횡 FF 150·P 500 (±400 N), 추력 포화 ±1200 N (파이썬). Simulink Allocation 은 교수님 `alloc_prm` 그대로 선미 ±500 N · 선수 ±250 N.

## 6. 파일 지도 (짧게)
`run_all.sh`/`stop.sh` 원커맨드 · `ros2_ws/src/usv_mission/usv_mission/{localization,virtual_sensors,mission_haeyang,controller,percep_bridge,tcp_bridge}_node.py, avoid.py` · `config/mission_haeyang.yaml` 모든 숫자 · `scripts/{validate,repeat,record}_haeyang.sh, run_simulink_mode.sh, sl_cycle.sh` · `tools/{analyze,plot}_haeyang.py, gcs_panel.py, hold_check.py, sl_table.py, make_simulink_video.py` · `matlab/{setup,build_tp_auto,build_tp_tcp,run_tp_tcp,tcp_io,guide_fcn,TP_auto_init,TP_tcp_init,TP_tcp_stop,TP_tcp_write,TP_mode_label,test_guide_offline}.m` · `official/` 교수님 월드·배·TP_manual·_tools.
